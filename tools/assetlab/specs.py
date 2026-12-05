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
    "artefact": "a glowing inert red crystalline alien fragment on a laboratory table, blue holographic scanners, scientists in silhouette",
    "relats": "Relat pilots in sober cultural dress in front of their spaceship, facing a Vesti officer, respectful tension",
    "refugees": "a convoy of small civilian ships arriving toward a golden city, lights in the night",
    "consortium": "a gigantic orbital shipyard under construction, hulls being assembled, golden sparks",
    "sacrifice": "a lone Vesti officer facing an immense approaching hive, spaceship ready to leave, gold light against red",
    "mutiny": "jump spaceship pilots sitting with helmets on their knees, refusing to board, dark hangar",
    "code": "a captured hive immobilized in energy fields, blue data streams running through it",
    "energy": "a vast orbital power station going dark section by section above a planet, city lights switching off below, blackout, space",
    "hybrid": "a close portrait of a glowing humanoid AI silhouette, half golden machine half red organic, glowing eyes, dark background, unsettling",
    "hero": "a legendary pilot in a golden flight suit in front of their spaceship, fixed gaze, blurred crowd behind",
}
BANNERS = {
    "age_0": "the Awakening: inert Zhol hives in the dark beginning to glow faintly red, a calm golden human world below, ominous stillness",
    "age_1": "the Convergence: many Zhol hives converging in a long red stream toward a distant blue-gold star, tension building",
    "age_2": "the Assault: a fleet of golden defense ships and glowing Janus clashing with red magenta hives above a burning horizon",
    "age_3": "the Scourge: a vast dark red Zhol hive-mother filling the sky over a last golden city, apocalyptic yet dignified",
    "council": "a circular council chamber of the Vesti, holographic star map in the center, gold and blue light, grave decision",
    "dilemma": "a fallen world seen from orbit, surface turning dark red with organic veins, a small golden Janus fleet approaching, hard choice",
}
MEDALS = {
    "first": "a rocket lifting off", "survie": "an intact shield", "victoire": "a trophy cup", "contre": "two crossed golden swords",
    "totale": "a crown with a star", "sauveur": "an intact planet globe", "pacifiste": "a white dove", "meres": "an angular red Zhol hive-mother insectoid head",
    "sacrifice": "a large bright orange burning flame filling the center", "base": "a large red Zhol hive spider silhouette filling the center", "liber": "a large pair of open broken shackles with a snapped chain filling the center", "savant": "a glowing crystal vial",
    "colon": "a green sprout with two leaves on a small planet", "demi": "a large sand hourglass with golden sand filling the center", "tuto": "a large open book with white pages filling the center",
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
    for k, p in BANNERS.items():
        out.append({"file": f"ui/banner_{k}.png", "width": 960, "height": 200, "transparent": False, "section": "Bandeaux d'interface",
                    "description": f"Banner {k}", "prompt": f"ultra-wide panoramic banner, {p}"})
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
