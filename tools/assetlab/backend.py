"""Backends de génération. Les gros modules (torch, diffusers) ne sont importés qu'au chargement du modèle."""
from __future__ import annotations

import hashlib
import math

from PIL import Image, ImageDraw

PRESETS = {
    "sdxl": {"label": "SDXL base 1.0 (rapide, 16 Go OK)", "id": "stabilityai/stable-diffusion-xl-base-1.0", "kind": "sdxl", "steps": 28, "guidance": 6.5},
    "sdxl-lightning": {"label": "SDXL Lightning 4 pas (~3 s par image)", "id": "stabilityai/stable-diffusion-xl-base-1.0", "kind": "lightning", "steps": 4, "guidance": 0.0},
    "flux-schnell": {"label": "FLUX.1 schnell (Apache 2.0, plus lourd)", "id": "black-forest-labs/FLUX.1-schnell", "kind": "flux", "steps": 4, "guidance": 0.0},
    "mock": {"label": "Test sans GPU (images factices)", "id": "mock", "kind": "mock", "steps": 1, "guidance": 0.0},
}


def gen_size(w: int, h: int, budget: int = 1024 * 1024) -> tuple[int, int]:
    """Taille de génération : même ratio que la cible (bridé entre 1:2 et 2:1), ~1 mégapixel, multiples de 64."""
    r = min(2.0, max(0.5, w / h))
    gh = math.sqrt(budget / r)
    gw = gh * r
    return max(512, round(gw / 64) * 64), max(512, round(gh / 64) * 64)


class Mock:
    def load(self, cfg, log):
        log("mode test : aucune image réelle")

    def generate(self, prompt, negative, w, h, seed, steps, guidance):
        d = hashlib.sha256(f"{prompt}{seed}".encode()).digest()
        c1, c2 = tuple(d[0:3]), tuple(d[3:6])
        im = Image.new("RGB", (w, h), c1)
        dr = ImageDraw.Draw(im)
        for i in range(h):
            t = i / h
            dr.line([(0, i), (w, i)], fill=tuple(int(a * (1 - t) + b * t) for a, b in zip(c1, c2)))
        dr.ellipse([w * .3, h * .2, w * .7, h * .8], outline=(255, 215, 120), width=max(2, w // 80))
        dr.text((12, 12), f"seed {seed}", fill=(255, 255, 255))
        return im


class Diffusers:
    def __init__(self):
        self.pipe = None
        self.kind = None

    def load(self, cfg, log):
        import torch
        from diffusers import AutoPipelineForText2Image, FluxPipeline
        if not torch.cuda.is_available():
            raise RuntimeError("Aucun GPU détecté par PyTorch (ROCm/CUDA). Vérifie l'installation de torch pour ROCm.")
        log(f"GPU : {torch.cuda.get_device_name(0)}")
        mid, kind = cfg["model_path"] or PRESETS[cfg["preset"]]["id"], PRESETS[cfg["preset"]]["kind"]
        log(f"chargement de {mid} (premier lancement : téléchargement de plusieurs Go)…")
        if kind == "flux":
            self.pipe = FluxPipeline.from_pretrained(mid, torch_dtype=torch.bfloat16)
            self.pipe.enable_model_cpu_offload()
        else:
            kw = {}
            try:   # VAE fp16 sans suréchantillonnage fp32 : divise par ~3 la mémoire du décodage
                from diffusers import AutoencoderKL
                kw["vae"] = AutoencoderKL.from_pretrained("madebyollin/sdxl-vae-fp16-fix", torch_dtype=torch.float16)
            except Exception as e:
                log(f"VAE fp16 indisponible ({type(e).__name__}), VAE d'origine utilisé")
            self.pipe = AutoPipelineForText2Image.from_pretrained(mid, torch_dtype=torch.float16, variant="fp16", use_safetensors=True, **kw).to("cuda")
            if kind == "lightning":   # LoRA ByteDance SDXL-Lightning : 4 pas, sans guidance
                from diffusers import EulerDiscreteScheduler
                from huggingface_hub import hf_hub_download
                self.pipe.load_lora_weights(hf_hub_download("ByteDance/SDXL-Lightning", "sdxl_lightning_4step_lora.safetensors"))
                self.pipe.fuse_lora()
                self.pipe.scheduler = EulerDiscreteScheduler.from_config(self.pipe.scheduler.config, timestep_spacing="trailing")
            for fn in ("enable_tiling", "enable_slicing"):
                try:
                    getattr(self.pipe.vae, fn)()
                except Exception:
                    pass
        self.kind = kind
        log("modèle prêt")

    def generate(self, prompt, negative, w, h, seed, steps, guidance):
        import torch
        g = torch.Generator("cuda" if self.kind != "flux" else "cpu").manual_seed(seed)
        kw = dict(prompt=prompt, width=w, height=h, num_inference_steps=steps, guidance_scale=guidance, generator=g)
        if self.kind not in ("flux", "lightning"):
            kw["negative_prompt"] = negative
        try:
            return self.pipe(**kw).images[0]
        finally:
            import gc
            gc.collect()
            torch.cuda.empty_cache()


def make(preset: str):
    return Mock() if preset == "mock" else Diffusers()
