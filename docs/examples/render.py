#!/usr/bin/env python3
"""Rebuild documentation previews using the repository's existing renderers."""

import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


HERE = Path(__file__).resolve().parent
SKILL = HERE.parents[1] / "plugins/infographic/skills/infographic"


def run(*args):
    subprocess.run([str(arg) for arg in args], check=True)


def build_simulation():
    page = (SKILL / "templates/simulation.html").read_text(encoding="utf-8")
    # Reuse the shipped teaching model and renderer; no parallel UI implementation.
    page = re.sub(r"<!--.*?-->", "", page, flags=re.DOTALL)
    replacements = {
        "DEFAULT_THEME": "dark",
        "TITLE": "How two saves can lose one update",
        "AUDIENCE_AND_PURPOSE": "Infographic / interactive teaching example",
        "ONE_SENTENCE_ANSWER": (
            "Step through the same two requests: an unguarded write loses an update; "
            "an atomic check-and-save with retry preserves both."
        ),
        "REPOSITORY_REVISION_AND_DATE": (
            "Fictional example from andyfeller/plugins at 06c94e8. October 29, 2026."
        ),
        "TAKEAWAY_HEADING": "The save must check and write as one operation",
        "TAKEAWAY_MECHANISM": (
            "Both requests read 5. Once A saves 6, B's copy is stale. An atomic "
            "check-and-save rejects B's stale write; B reads again and saves 7."
        ),
        "DECISIONS_LIMITS_AND_QUESTIONS": (
            "This example fixes the event order so the race is easy to see. "
            "It is not a product recording, performance measurement, or database recommendation."
        ),
        "SOURCE_REFERENCES": (
            '<a href="../../plugins/infographic/skills/infographic/templates/simulation.html">'
            "The plugin's shipped simulation template</a> supplies this fictional model and UI. "
            '<a href="simulation.rules.mjs">The example rules</a> check its modeled counts. '
            '<a href="showcase.html">Return to the visual gallery.</a>'
        ),
        "WHAT_THE_MODEL_SIMPLIFIES_OR_OMITS": (
            "All frames are labeled inference because no production system was inspected. "
            "The guarded save is assumed atomic. Network errors, contention beyond two requests, "
            "and retry limits are omitted. Passing the rules checks internal consistency only."
        ),
    }
    for key, value in replacements.items():
        marker = "{{" + key + "}}"
        if marker not in page:
            raise ValueError(f"Template no longer contains {marker}")
        page = page.replace(marker, value)
    match = re.search(r'(<script type="application/json" id="simulation-data") data-example>(.*?)</script>', page, re.DOTALL)
    if not match:
        raise ValueError("Simulation template no longer contains the example model")
    model = json.loads(match[2])
    model["versions"][1]["title"] = "Atomic guarded save"
    for frame in model["frames"]:
        frame["evidence"] = "inference"
    # A stale write does not undo A's increment; it prevents B's from being counted.
    stale = next(frame for frame in model["frames"] if frame["id"] == "b-saves")
    stale["description"] = (
        "The first version writes 6 again, so B adds nothing. "
        "The second atomically checks the saved count and rejects B's stale write."
    )
    stale["states"]["before"]["b"]["note"] = "B's update is lost"
    stale["states"]["before"]["reason"] = (
        "B replaces 6 with 6. Both requests finish, but the count includes only one addition."
    )
    page = page[:match.start()] + match[1] + ">\n" + json.dumps(model, indent=2) + "\n</script>" + page[match.end():]
    if re.search(r"\{\{[A-Z_]+\}\}", page):
        raise ValueError("Unreplaced template placeholder")
    (HERE / "simulation.html").write_text(page, encoding="utf-8")


def main():
    build_simulation()
    theme = SKILL / "scripts/theme.py"
    run(sys.executable, theme, "check", HERE / "showcase.html")
    run(sys.executable, theme, "check", HERE / "simulation.html")
    figures = HERE / "figures"
    run(sys.executable, theme, "export", HERE / "showcase.html", figures, "--theme", "dark")
    # Keep one representative frame in the docs rather than seven near-duplicate PNGs.
    with tempfile.TemporaryDirectory(prefix="plugin-example-frames-") as directory:
        run("node", SKILL / "scripts/simulation.mjs", "export", HERE / "simulation.html", directory, "--theme", "dark")
        frames = sorted(Path(directory).glob("*.png"))
        if len(frames) != 7:
            raise ValueError(f"Expected seven simulation frames, got {len(frames)}")
        shutil.copyfile(frames[-1], figures / "infographic-simulation.png")


if __name__ == "__main__":
    main()
