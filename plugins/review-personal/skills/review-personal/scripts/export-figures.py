#!/usr/bin/env python3
"""Export each inline <svg> in a review infographic as a standalone SVG + PNG.

Inline SVG inside the infographic relies on the page for three things that do not
survive extraction: the SVG namespace, the dark page background, and the CSS
custom properties behind the .st/.sl/.sd text classes. This script re-attaches all
three so each figure renders correctly as a file, which is what `gh --attach`
uploads.

Usage: export-figures.py <findings.html> <output-dir>
"""
import html
import html.entities
import pathlib
import re
import subprocess
import sys

# XML predefines only these five named entities. HTML named entities such as
# &nbsp; are legal in the infographic but make a standalone .svg unparseable,
# so they are rewritten as numeric character references on the way out.
XML_NAMED_ENTITIES = {"amp", "lt", "gt", "quot", "apos"}

BG = "#0d1117"
FIGURE_CSS = (
    '<style>'
    '.st{font-family:Menlo,Consolas,monospace;font-size:12px;font-weight:700}'
    '.sl{font-family:Menlo,Consolas,monospace;font-size:11px;fill:#e6edf3}'
    '.sd{font-family:Menlo,Consolas,monospace;font-size:10px;fill:#9198a1}'
    '</style>'
)
SCALE = 2  # 2x raster keeps 10px labels legible on high-density displays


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


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src, outdir = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    outdir.mkdir(parents=True, exist_ok=True)
    doc = src.read_text(encoding="utf-8")

    blocks = re.findall(r"<svg\b.*?</svg>", doc, re.S)
    if not blocks:
        sys.exit(f"no <svg> blocks found in {src}")

    manifest = []
    for i, block in enumerate(blocks, 1):
        open_tag = re.match(r"<svg\b[^>]*>", block).group(0)

        vb = re.search(r'viewBox="([\d.\s-]+)"', open_tag)
        if not vb:
            sys.exit(f"figure {i}: <svg> has no viewBox; cannot size a standalone file")
        w, h = (float(v) for v in vb.group(1).split()[2:4])

        alt_m = re.search(r'aria-label="([^"]*)"', open_tag)
        if not alt_m:
            sys.exit(f"figure {i}: <svg> has no aria-label; alt text is required for attachments")
        alt = html.unescape(alt_m.group(1))

        name_m = re.search(r'data-figure="([^"]+)"', open_tag)
        name = name_m.group(1) if name_m else f"{i:02d}-{slugify(alt, f'figure-{i}')}"

        new_open = open_tag
        if "xmlns=" not in new_open:
            new_open = new_open.replace("<svg", '<svg xmlns="http://www.w3.org/2000/svg"', 1)
        new_open = re.sub(r'\s(width|height)="[^"]*"', "", new_open)
        new_open = new_open.replace(
            "<svg", f'<svg width="{w:g}" height="{h:g}"', 1
        )

        body = xml_safe_entities(block[len(open_tag):], i)
        svg = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            + new_open
            + FIGURE_CSS
            + f'<rect x="0" y="0" width="{w:g}" height="{h:g}" fill="{BG}"/>'
            + body
        )

        svg_path = outdir / f"{name}.svg"
        png_path = outdir / f"{name}.png"
        svg_path.write_text(svg, encoding="utf-8")
        subprocess.run(
            ["rsvg-convert", "-w", str(int(w * SCALE)), "-o", str(png_path), str(svg_path)],
            check=True,
        )
        manifest.append((name, alt, svg_path, png_path))

    print(f"{len(manifest)} figures -> {outdir}")
    for name, alt, svg_path, png_path in manifest:
        print(f"  {name}")
        print(f"    alt: {alt[:88]}{'...' if len(alt) > 88 else ''}")
        print(f"    svg {svg_path.stat().st_size:>7} B   png {png_path.stat().st_size:>7} B")


if __name__ == "__main__":
    main()
