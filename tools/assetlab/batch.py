"""Génération en lot, une image par asset, avec le modèle rapide (SDXL Lightning).
Usage : .venv-lab/bin/python tools/assetlab/batch.py [--preset sdxl-lightning] [--only motif ...] [--seed N]
Chaque image passe par la même chaîne que l'interface (taille exacte, détourage, sauvegarde de l'ancienne)."""
from __future__ import annotations

import hashlib
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import app  # noqa: E402
import backend  # noqa: E402
import specs  # noqa: E402

BG = "isolated on a plain flat light-gray background, centered, no shadow, no text, no letters"
T = {
    "icon": "game UI icon, {s}, bold simple readable silhouette, gold and cream with subtle midnight blue shading, clean vector illustration, high contrast, " + BG,
    "sprite": "top-down 2D game sprite, {s}, crisp readable silhouette, sober science-fiction, " + BG,
    "emblem": "heraldic emblem, {s}, flat graphic design, symmetrical, strong shape, " + BG,
    "medal": "round achievement medal, ornate gold frame with laurel, midnight blue field, a single central symbol: {s}, glossy metal, very readable at small size, no ribbon, no hanging loop, " + BG,
    "scene": "{s}, epic sober science-fiction digital painting, deep midnight blue and glowing gold palette, highly detailed, cinematic composition, no text, no letters, no logo",
}
ICONS = {
    "population": "a family of three human silhouettes", "production": "a golden gear cog with a lightning bolt",
    "ship": "a sleek defense spaceship seen from above, white and gold", "janus": "a futuristic starship surrounded by a glowing cyan portal ring, gold hull",
    "research": "a glowing crystal flask with a spark", "evacuate": "three human silhouettes walking through a glowing doorway with an arrow pointing out, rescue",
    "year": "an hourglass with golden sand", "defense": "a golden shield with a star", "threat": "an angular red Zhol hive with a warning glow",
    "relat": "a turquoise conventional starship seen from above", "tech": "a circuit chip with glowing golden traces",
    "cost": "a stack of golden coins", "speed": "a bold golden fast-forward double arrow symbol", "adapt": "a glowing brain with a spiral",
    "loss": "a cracked skull and floating debris, dark red", "base": "a red infected world covered in organic veins",
    "wave": "a warning triangle with a red wave inside",
}
PLAN: dict[str, tuple[str, str]] = {f"ui/icon_{k}.png": ("icon", v) for k, v in ICONS.items()}
PLAN.update({
    "ui/icon_research_level_0.png": ("icon", "silhouette of an unknown alien city on a hill under a strange sky, mysterious"),
    "ui/icon_research_level_1.png": ("icon", "a swirling vortex of countless tiny glowing amber sparks forming one swarm, circular emblem, dark background"),
    "ui/icon_research_level_2.png": ("icon", "a glowing green and red spiral of binary digits inside a circle, virus infection, circular emblem"),
    "ui/icon_research_level_3.png": ("icon", "a network of distinct glowing nodes, an ambiguous collective mind"),
    "map/event_base.png": ("icon", "a red world being assimilated, organic veins, alarm"),
    "map/event_loss.png": ("icon", "an exploding planet, orange shards, dark core"),
    "map/event_janus.png": ("icon", "a liberated green world with a ray of light, relief"),
    "map/event_population.png": ("icon", "a turquoise sprout growing from a seed, a new colony"),
    "map/event_wave.png": ("icon", "a golden alarm siren bell ringing with radiating waves"),
    "map/hive_marker.png": ("icon", "an angular red Zhol hive with menacing glow, dark red and magenta"),
    "map/janus_marker.png": ("sprite", "ONE single Janus jump ship, golden hull with a glowing cyan ring, pointing up, only one object"),
    "map/defense_ship.png": ("sprite", "a small white and grey defense spaceship, pointing up"),
    "map/ship_relat_fleet.png": ("sprite", "ONE single large bulky turquoise warship seen from above, only one object"),
    "map/ship_relat_transit.png": ("sprite", "a conventional turquoise warship in flight, pointing up"),
    "factions/emblem_vesti.png": ("emblem", "sober institutional emblem of the Vesti, a golden star inside a laurel circle, monochrome gold on dark"),
    "factions/emblem_relats.png": ("emblem", "organic cultural emblem of the Relats pilots, a turquoise flowing spiral with feather motifs, hand-crafted"),
    "factions/emblem_zhol.png": ("emblem", "angular organo-mechanical Zhol glyph, dark red and magenta, unsettling, not insect, not robot"),
})
BIG = {
    "blockade_collapses": "in outer space with stars, a line of golden futuristic spaceships in orbit above a planet breaking apart under a swarm of red magenta alien hives, explosions, desperate last stand",
    "blockade_holds": "in outer space with stars, a line of golden futuristic spaceships in orbit above a planet holding firm, red alien hives repelled and burning, hopeful golden light",
    "hybrid_incident": "interior of a futuristic space station corridor, red emergency lights, a strange half-organic half-machine creature silhouette at the far end, unsettling",
    "planet_purged": "a world destroyed by antimatter seen from space, glowing dust ring, extinguished core, grave silence",
    "system_liberated": "in outer space, golden futuristic jump ships streaking above a liberated blue planet, survivors' lights on the surface, golden dawn, fragile relief",
}
for k, v in BIG.items():
    PLAN[f"events/{k}.png"] = ("scene", v)
for k, v in specs.EVENTS.items():
    PLAN[f"events/event_{k}.png"] = ("scene", "ultra-wide panoramic narrative scene, " + v)
for k, v in specs.BANNERS.items():
    PLAN[f"ui/banner_{k}.png"] = ("scene", "ultra-wide panoramic banner, " + v)
for k, v in specs.MEDALS.items():
    PLAN[f"ui/achievement_{k}.png"] = ("medal", v)


def seed_of(fid: str, base: int) -> int:
    return int(hashlib.sha256(fid.encode()).hexdigest()[:6], 16) + base


def main() -> None:
    a = sys.argv[1:]
    preset = a[a.index("--preset") + 1] if "--preset" in a else "sdxl-lightning"
    base = int(a[a.index("--seed") + 1]) if "--seed" in a else 0
    only = a[a.index("--only") + 1:] if "--only" in a else []
    todo = [f for f in PLAN if not only or any(o in f for o in only)]
    cfg = app.get_cfg()
    cfg["preset"] = preset
    be = backend.make(preset)
    be.load(cfg, print)
    pr = backend.PRESETS[preset]
    by_file = {s["file"]: s for s in specs.load_specs()}
    (app.OUT / "cand").mkdir(parents=True, exist_ok=True)
    t00 = time.time()
    for n, f in enumerate(todo, 1):
        sp = by_file[f]
        kind, subj = PLAN[f]
        prompt = T[kind].format(s=subj)
        sd = seed_of(f, base)
        t0 = time.time()
        im = be.generate(prompt, cfg["negative"], *backend.gen_size(sp["w"], sp["h"]), sd, pr["steps"], pr["guidance"])
        name = f"{f.replace('/', '__')[:-4]}__{int(t0)}_{sd}.png"
        im.save(app.OUT / "cand" / name)
        r = app.apply_candidate(sp["id"], name)
        print(f"[{n}/{len(todo)}] {f} {time.time() - t0:.1f}s {r}", flush=True)
    print(f"fini en {time.time() - t00:.0f}s", flush=True)


if __name__ == "__main__":
    main()
