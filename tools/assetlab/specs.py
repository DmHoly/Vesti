"""Liste des assets à produire : le manifeste du dépôt + les assets décrits dans assets/TODO.md et PROMPTS.md."""
from __future__ import annotations

import json
import os
from pathlib import Path

ASSETS = Path(os.environ.get("ASSETLAB_ASSETS") or Path(__file__).resolve().parent.parent.parent / "assets")

STYLE = ("epic sober science-fiction digital painting, deep midnight blue and glowing gold palette, warm light on the horizon, "
         "suspended golden cities, elegant clean-lined ships, luminous clouds, grave solemn tone, highly detailed, no text, no letters, no logo")
NEGATIVE = "text, letters, watermark, logo, signature, cartoon, anime, low quality, blurry, deformed, extra limbs"
ZHOL = "Zhol hives are angular organo-mechanical structures, dark red and magenta, neither insect nor robot, unsettling. "

STORY = {
    1: "ZHOL inert hives floating in the dark at the edge of space, immense, angular, dark red, extinguished; a small golden human probe passes in front; silence, crushing scale",
    2: "ZHOL hives lighting up one by one with magenta glow and setting off toward a distant blue star; threat awakening",
    3: "blurry mysterious silhouette of a ZHOL form in stellar fog, deliberately indecipherable, a few red lights; mystery",
    4: "a fleet of golden defense ships in orbit around a world, and a precious jump ship surrounded by a gold-cyan halo in the foreground; fragile strength",
    5: "holographic blue staff table showing a map of worlds seen from above, hands resting on it, golden light; decision, doctrine",
}
EVENTS = {
    "artefact": "an inert Zhol fragment, crystalline, resting in a golden laboratory, blue analysis light",
    "relats": "Relat pilots in sober cultural dress in front of their ship, facing a Vesti officer, respectful tension",
    "refugees": "a convoy of small civilian ships arriving toward a golden city, lights in the night",
    "consortium": "a gigantic orbital shipyard under construction, hulls being assembled, golden sparks",
    "sacrifice": "a lone Vesti officer facing an immense approaching hive, ship ready to leave, gold light against red",
    "mutiny": "jump-ship pilots sitting with helmets on their knees, refusing to board, dark hangar",
    "code": "a captured hive immobilized in energy fields, blue data streams running through it",
    "energy": "an orbital power plant going dark sector by sector, cities dimming, cascading blackout",
    "hybrid": "a half-golden half-organic AI silhouette, glowing eyes, hesitant, unsettling",
    "hero": "a legendary pilot in a golden flight suit in front of their ship, fixed gaze, blurred crowd behind",
}
MEDALS = {
    "first": "a rocket lifting off", "survie": "an intact shield", "victoire": "a trophy cup", "contre": "two crossed swords",
    "totale": "a crown with a star", "sauveur": "an intact planet globe", "pacifiste": "a white dove", "meres": "a broken hive-mother head",
    "sacrifice": "a single flame", "base": "a red hive on a world", "liber": "a broken chain", "savant": "a glowing crystal vial",
    "colon": "a green sprout on a world", "demi": "an hourglass half full", "tuto": "an open book",
}


def _extras() -> list[dict]:
    out = []
    for n, p in STORY.items():
        out.append({"file": f"story/story_{n}.png", "width": 960, "height": 300, "transparent": False, "section": "Introduction",
                    "description": f"Intro page {n}", "prompt": f"panoramic banner, {p}"})
    for k, p in EVENTS.items():
        if p:
            out.append({"file": f"events/event_{k}.png", "width": 1280, "height": 360, "transparent": False, "section": "Événements",
                        "description": f"Event {k}", "prompt": f"ultra-wide panoramic narrative scene, {p}"})
    for k, p in MEDALS.items():
        out.append({"file": f"ui/achievement_{k}.png", "width": 96, "height": 96, "transparent": True, "section": "Succès",
                    "description": f"Medal {k}", "prompt": f"round medal, ornate gold frame with laurel, midnight blue field, a single central symbol: {p}, very readable at small size"})
    out.append({"file": "screens/game_over_total_victory.png", "width": 1920, "height": 1080, "transparent": False, "section": "Écrans",
                "description": "Total victory", "prompt": "the Zhol hives disintegrating, humanity looking at a free sky, intact golden cities, brilliant dawn, restrained solemn triumph"})
    return out


def load_specs(assets: Path | None = None) -> list[dict]:
    assets = assets or ASSETS
    entries, seen = [], set()
    mf = assets / "manifest.json"
    base = json.loads(mf.read_text(encoding="utf-8")) if mf.is_file() else []
    for e in base + _extras():
        if e["file"] in seen:
            continue
        seen.add(e["file"])
        prompt = e.get("prompt") or e.get("description", "")
        if "zhol" in prompt.lower() or "hive" in prompt.lower() or "ruche" in prompt.lower():
            prompt += ". " + ZHOL
        entries.append({"id": e["file"], "file": e["file"], "w": e["width"], "h": e["height"], "transparent": bool(e["transparent"]),
                        "section": e.get("section", "Autres"), "prompt": prompt})
    return entries
