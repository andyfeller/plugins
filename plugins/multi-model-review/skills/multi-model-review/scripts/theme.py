#!/usr/bin/env python3
"""Check and export theme-aware infographics.

An infographic page declares its colors once, as light-dark() tokens in its
first :root block, and styles every SVG shape and label through classes in a
block delimited by /* figure-styles:start */ and /* figure-styles:end */.
This script relies on that contract:

  check <page.html>
      Fail when an SVG hard-codes a color, or when any text/surface pair named
      in a /* contrast: TEXT on SURFACE SURFACE...; */ comment falls below
      WCAG 4.5:1 in either theme.

  export <page.html> <output-dir> [--theme light|dark]
      Write each inline <svg> as a standalone SVG and 2x PNG (via
      rsvg-convert), with the figure styles resolved for one theme and an
      explicit background, so the image does not depend on the page or the
      destination's theme. Files are named by data-figure, or by the
      aria-label when data-figure is absent or not a lowercase slug.

  preference
      Print the preferred theme: the "theme" value in
      ~/.config/infographic/preferences.json (light, dark, or system),
      defaulting to system.

Exports default to the preferred theme, or light when it is "system".

An identical copy lives in the infographic and multi-model-review plugins so
each installs on its own. Change both together.
"""
import argparse
import html
import html.entities
import json
import pathlib
import re
import subprocess
import sys

PREFERENCES = pathlib.Path.home() / ".config" / "infographic" / "preferences.json"
THEMES = ("light", "dark")
MIN_CONTRAST = 4.5
SCALE = 2
XML_NAMED_ENTITIES = {"amp", "lt", "gt", "quot", "apos"}
HARD_CODED_COLOR = re.compile(
    r"""(?:\b(?:fill|stroke|stop-color|color)\s*=\s*["']\s*(?:\#|rgb|hsl)"""
    r"""|\b(?:fill|stroke|stop-color|color)\s*:\s*(?:\#|rgb|hsl))""",
    re.I,
)


def preferred_theme():
    try:
        theme = json.loads(PREFERENCES.read_text(encoding="utf-8")).get("theme", "system")
    except (OSError, ValueError, AttributeError):
        return "system"
    return theme if theme in (*THEMES, "system") else "system"


def split_args(text):
    depth, start, parts = 0, 0, []
    for i, ch in enumerate(text):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        elif ch == "," and depth == 0:
            parts.append(text[start:i].strip())
            start = i + 1
    parts.append(text[start:].strip())
    return parts


def resolve_light_dark(value, theme):
    match = re.search(r"light-dark\(", value)
    while match:
        depth, end = 1, match.end()
        while depth:
            depth += {"(": 1, ")": -1}.get(value[end], 0)
            end += 1
        light, dark = split_args(value[match.end():end - 1])
        value = value[:match.start()] + (light if theme == "light" else dark) + value[end:]
        match = re.search(r"light-dark\(", value)
    return value


def tokens(doc, theme):
    root = re.search(r":root\s*\{(.*?)\}", doc, re.S)
    if not root:
        sys.exit("no :root block declares the theme tokens")
    found = {}
    for name, value in re.findall(r"--([\w-]+)\s*:\s*([^;]+);", root.group(1)):
        found[name] = resolve_light_dark(value.strip(), theme)
    for _ in range(5):
        for name, value in found.items():
            found[name] = re.sub(r"var\(--([\w-]+)\)", lambda m: found.get(m.group(1), m.group(0)), value)
    return found


def resolve_vars(css, palette):
    def replace(match):
        name = match.group(1)
        if name not in palette:
            sys.exit(f"figure styles reference undefined token --{name}")
        return palette[name]

    return re.sub(r"var\(--([\w-]+)\)", replace, css)


def figure_styles(doc):
    block = re.search(r"/\*\s*figure-styles:start\s*\*/(.*?)/\*\s*figure-styles:end\s*\*/", doc, re.S)
    if not block:
        sys.exit("no /* figure-styles:start */ ... /* figure-styles:end */ block")
    return block.group(1).strip()


def rgb(color):
    color = color.strip().lstrip("#")
    if len(color) == 3:
        color = "".join(c * 2 for c in color)
    if not re.fullmatch(r"[0-9a-fA-F]{6}", color):
        raise ValueError(color)
    return [int(color[i:i + 2], 16) / 255 for i in (0, 2, 4)]


def luminance(color):
    channels = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb(color)]
    return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]


def contrast(a, b):
    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def svg_blocks(doc):
    return re.findall(r"<svg\b.*?</svg>", re.sub(r"<!--.*?-->", "", doc, flags=re.S), re.S)


def check(doc):
    problems = []
    for i, block in enumerate(svg_blocks(doc), 1):
        for match in HARD_CODED_COLOR.finditer(block):
            snippet = block[max(0, match.start() - 30):match.end() + 20].replace("\n", " ")
            problems.append(f"figure {i}: hard-coded color; use a figure-styles class: ...{snippet}...")
    pairs = re.findall(r"/\*\s*contrast:(.*?)\*/", doc, re.S)
    if not pairs:
        problems.append("no /* contrast: TEXT on SURFACE ...; */ comment declares the pairs to check")
    checked = 0
    for theme in THEMES:
        palette = tokens(doc, theme)
        for rule in ";".join(pairs).split(";"):
            if " on " not in rule:
                continue
            texts, surfaces = (part.split() for part in rule.split(" on ", 1))
            for text in texts:
                for surface in surfaces:
                    try:
                        ratio = contrast(palette[text], palette[surface])
                    except (KeyError, ValueError) as error:
                        problems.append(f"{theme}: cannot resolve --{text} on --{surface} ({error})")
                        continue
                    checked += 1
                    if ratio < MIN_CONTRAST:
                        problems.append(
                            f"{theme}: --{text} {palette[text]} on --{surface} {palette[surface]} is {ratio:.2f}:1"
                        )
    for problem in problems:
        print(problem)
    print(f"{checked} text/surface pairs checked across {len(THEMES)} themes; {len(problems)} problems")
    return 1 if problems else 0


def xml_safe_entities(markup, figure):
    def replace(match):
        name = match.group(1)
        if name in XML_NAMED_ENTITIES:
            return match.group(0)
        codepoints = html.entities.html5.get(name + ";")
        if codepoints is None:
            sys.exit(f"figure {figure}: unknown entity &{name}; in SVG markup")
        return "".join(f"&#{ord(c)};" for c in codepoints)

    return re.sub(r"&([A-Za-z][A-Za-z0-9]*);", replace, markup)


def slugify(text, fallback):
    slug = re.sub(r"[^a-z0-9]+", "-", html.unescape(text).lower()).strip("-")
    return "-".join(slug.split("-")[:6]) or fallback


def export(doc, outdir, theme):
    if check(doc):
        sys.exit("fix the problems above before exporting")
    palette = tokens(doc, theme)
    css = resolve_vars(figure_styles(doc), palette)
    background = palette.get("figure-bg") or palette.get("bg")
    if not background:
        sys.exit("define --figure-bg or --bg so exported figures get an explicit background")
    outdir.mkdir(parents=True, exist_ok=True)
    for i, block in enumerate(svg_blocks(doc), 1):
        open_tag = re.match(r"<svg\b[^>]*>", block).group(0)
        view_box = re.search(r'viewBox="([\d.\s-]+)"', open_tag)
        label = re.search(r'aria-label="([^"]*)"', open_tag)
        if not (view_box and label):
            sys.exit(f"figure {i}: needs a viewBox and an aria-label; the label becomes the alt text")
        alt = html.unescape(label.group(1))
        slug = re.search(r'data-figure="([^"]+)"', open_tag)
        name = slug.group(1) if slug and re.fullmatch(r"[a-z0-9-]+", slug.group(1)) else None
        name = name or f"{i:02d}-{slugify(alt, f'figure-{i}')}"
        x, y, width, height = (float(v) for v in view_box.group(1).split())
        new_open = re.sub(r'\s(width|height)="[^"]*"', "", open_tag)
        if "xmlns=" not in new_open:
            new_open = new_open.replace("<svg", '<svg xmlns="http://www.w3.org/2000/svg"', 1)
        new_open = new_open.replace("<svg", f'<svg width="{width:g}" height="{height:g}"', 1)
        svg = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            + new_open
            + f"<style>{css}</style>"
            + f'<rect x="{x:g}" y="{y:g}" width="{width:g}" height="{height:g}" fill="{background}"/>'
            + xml_safe_entities(block[len(open_tag):], i)
        )
        svg_path = outdir / f"{name}.svg"
        png_path = outdir / f"{name}.png"
        svg_path.write_text(svg, encoding="utf-8")
        subprocess.run(["rsvg-convert", "-w", str(int(width * SCALE)), "-o", str(png_path), str(svg_path)], check=True)
        print(f"{name} ({theme}): {png_path}")
        print(f"  alt: {alt[:88]}{'...' if len(alt) > 88 else ''}")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check").add_argument("page", type=pathlib.Path)
    export_parser = commands.add_parser("export")
    export_parser.add_argument("page", type=pathlib.Path)
    export_parser.add_argument("outdir", type=pathlib.Path)
    export_parser.add_argument("--theme", choices=THEMES)
    commands.add_parser("preference")
    args = parser.parse_args()

    if args.command == "preference":
        print(preferred_theme())
        return 0
    doc = args.page.read_text(encoding="utf-8")
    if args.command == "check":
        return check(doc)
    preference = preferred_theme()
    return export(doc, args.outdir, args.theme or (preference if preference in THEMES else "light"))


if __name__ == "__main__":
    sys.exit(main())
