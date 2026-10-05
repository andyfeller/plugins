#!/usr/bin/env python3
"""Export each inline <svg> in a review infographic as a standalone SVG + PNG.

Usage: export-figures.py <findings.html> <output-dir> [--theme light|dark]
       export-figures.py --preference

Inline SVG depends on the page for its namespace, background, and the theme
tokens behind the figure classes. theme.py re-attaches all three for one
theme, so each figure renders the same as a file, which is what
`gh --attach` uploads. It first refuses hard-coded SVG colors and any declared
text/surface pair below 4.5:1 contrast in either theme. The theme defaults to
the "theme" value in ~/.config/infographic/preferences.json, or light.
"""
import pathlib
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import theme  # noqa: E402


def main():
    args = sys.argv[1:]
    if args == ["--preference"]:
        print(theme.preferred_theme())
        return 0
    chosen = None
    if "--theme" in args:
        index = args.index("--theme")
        chosen = args[index + 1] if index + 1 < len(args) else None
        if chosen not in theme.THEMES:
            sys.exit(__doc__)
        del args[index:index + 2]
    if len(args) != 2:
        sys.exit(__doc__)
    preference = theme.preferred_theme()
    chosen = chosen or (preference if preference in theme.THEMES else "light")
    doc = pathlib.Path(args[0]).read_text(encoding="utf-8")
    return theme.export(doc, pathlib.Path(args[1]), chosen)


if __name__ == "__main__":
    sys.exit(main())
