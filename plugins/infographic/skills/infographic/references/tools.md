# Local tools and rendering recipes

## Inventory and evidence

Snapshot checked September 25, 2026 (UTC), on the author's macOS machine. Recheck capabilities when using this skill; these are observations, not version requirements.

| Tool | Observed installation | Role and evidence |
| --- | --- | --- |
| HTML/CSS with inline SVG | Authored directly | Main local explanation format across the September sessions; no diagram service required |
| `rsvg-convert` | 2.60.0, `/opt/homebrew/bin/rsvg-convert` | SVG rasterization; used by the `multi-model-review` exporter |
| Inkscape | 1.4.3, `/opt/homebrew/bin/inkscape` | Editable SVG and PNG/PDF export; SVG-to-PNG commands recorded in the September 10 architecture session |
| ImageMagick | 7.1.1-47, `/opt/homebrew/bin/magick` | Image inspection, cropping, resizing, and composition; crops used to inspect architecture overflow |
| Python / Pillow | Python 3.13.3, Pillow 11.3.0 | Programmatic raster drawing; the September 21 triangle session used `Image`, `ImageDraw`, and `ImageFont` |
| Node.js | 24.13.0 | Runs `scripts/simulation.mjs`, which drives Chrome through its built-in `WebSocket`; not itself an HTML renderer |
| `open` | macOS system command | Opens an HTML page or image in its associated application |
| `sips` / `qlmanage` | macOS system commands | Image metadata/conversion and Quick Look; available, not established as the primary pipeline in reviewed sessions |
| FFmpeg | 7.1.1 | Optional; builds an animated GIF from simulation frames with `simulation.mjs export --gif` (checked October 28) |
| `gh` | 2.100.0 | Source retrieval and explicitly authorized publishing; local issue/pull-request comment help confirms `--attach` |
| Google Chrome | `/Applications/Google Chrome.app` | Headless desktop and narrow HTML screenshots exercised while creating this skill; process-exit caveat below |

`dot`, `mmdc`, `d2`, and a `playwright` executable were not on PATH. Python Playwright and CairoSVG were not importable in the checked interpreter. Node Playwright, Puppeteer, and Sharp were not resolvable from the runtime checkout. This does not establish their absence in every virtual environment or project.

Do not run `npx`/`pnpm dlx` to silently download a renderer. Do not globally install tools just because an optional path is unavailable. SVG plus the installed rasterizers covers static diagrams.

## Theme check and figure export

[`scripts/theme.py`](../scripts/theme.py) needs only Python 3 and, for export, `rsvg-convert`:

```bash
python3 <skill>/scripts/theme.py preference                  # light, dark, or system
python3 <skill>/scripts/theme.py check page.html             # contrast and hard-coded color check, both themes
python3 <skill>/scripts/theme.py export page.html figures/   # standalone SVG + 2x PNG; --theme light|dark
```

The preference lives in `~/.config/infographic/preferences.json` as `{"theme": "light"}` (or `dark` or `system`). It belongs to the user, not the plugin; read it, and change it only when the user asks. Exports use it, or light when it is `system`.

To screenshot both themes, append `#theme=light` or `#theme=dark` to the `file://` URL in the Chrome capture below. The fragment overrides both the saved choice and the default.

## Choose the smallest pipeline

1. **Local discussion or walkthrough:** self-contained HTML/CSS, optionally with inline SVG; open locally.
2. **Shareable static diagram:** editable SVG, then `rsvg-convert` or Inkscape to PNG. For figures inside an HTML page, use `scripts/theme.py export`.
3. **Existing HTML figure:** export its SVG without changing the design. If essential layout lives in HTML/CSS, use an available browser capture pipeline; SVG rasterizers do not render full HTML.
4. **Programmatic raster composition:** Pillow when it genuinely simplifies the drawing; retain the generator and specify fonts explicitly.
5. **Behavior that changes over time:** a frame-by-frame simulation from `templates/simulation.html`, checked and exported with `scripts/simulation.mjs`. Use video only when requested.

## Frame-by-frame simulations

[`scripts/simulation.mjs`](../scripts/simulation.mjs) needs Node.js 22 or later and a local Chrome, Chromium, or Edge. It finds the browser at the usual macOS and Linux paths, or uses `--chrome <path>` or `CHROME`. It installs nothing.

```bash
node <skill>/scripts/simulation.mjs verify page.html --rules page.rules.mjs
node <skill>/scripts/simulation.mjs export page.html figures/ --gif
```

`verify` stops before opening the browser if the data is incomplete, a rule fails, a `{{PLACEHOLDER}}` remains, the template's example data is still marked `data-example`, or the "not a recording" line is missing. Then it checks every frame in both themes against the data, including the **Changed** markers; Back, Next, Restart, the slider, keyboard keys, Play and Pause, the theme button, and `#frame=` links; the printed text version; sideways overflow on every frame at 600 and 420 pixels; and JavaScript errors. Screenshots go to `<page>-verification/` beside the page, or `--out`. Use `--allow-placeholders` only to check the template itself.

`export` saves one PNG per frame of just the simulation, at 2x and the same height, without the playback controls. It also writes `frames.md` with an image and alt text for each frame. `--theme` overrides the preferred theme, `--width` sets the CSS width (default 1200), and `--gif` adds a looping GIF that shows each frame for `--seconds` (default 3) and holds the last frame twice as long.

Both commands use a temporary browser profile, a five-minute limit, and stop only the browser they started.

## Verified local command forms

Run from the artifact directory. The input SVG must exist; choose the output width for the intended reading size, not as a substitute for layout work.

```bash
rsvg-convert --width 2400 --output diagram.png diagram.svg
```

Alternative renderer:

```bash
inkscape diagram.svg --export-type=png --export-filename=diagram.png --export-width=2400
```

Inspect dimensions, create a crop without modifying the original, and open it:

```bash
magick identify diagram.png
magick diagram.png -crop 1000x700+0+0 +repage detail.png
open diagram.png
```

Adapt crop coordinates to the region being checked. Use an image-viewing tool to inspect the pixels when available.

Do not use a very tall full-page screenshot as the only visual check. Image viewers normally scale it down to fit the screen, which can make text overflow and connector collisions look acceptable. Treat that capture as an overview, then open each standalone figure at 100% or create crops that preserve the figure's native pixels.

For a PDF requested by the user:

```bash
rsvg-convert --format pdf --output diagram.pdf diagram.svg
```

These flags were checked against installed help. A successful renderer exit is only a format check; fonts, wrapping, and layout still require visual inspection.

## Reuse the existing review exporter carefully

The `multi-model-review` skill bundles `scripts/export-figures.py`. Read it before using it. When present and compatible with the input, run it from this repository's root:

```bash
python3 plugins/multi-model-review/skills/multi-model-review/scripts/export-figures.py brief.html figures/
```

It is a thin wrapper around its own copy of `theme.py`: it checks contrast and hard-coded colors, then resolves the page's figure styles for one theme, adds a namespace and background, rewrites HTML entities, and renders 2x PNGs through `rsvg-convert`. It requires `viewBox` and `aria-label`; use unique, safe `data-figure` values to avoid collisions.

It is not a general browser screenshot tool. It copies only the figure-styles block, not arbitrary page CSS, and does not export surrounding HTML headings, tables, and captions. Use explicit self-contained SVG styles, or a browser capture when HTML presentation is essential. Inspect the result against the page.

Do not copy or modify the review helper merely to make this skill self-contained. If it is missing or incompatible, write standalone SVG as the source and use the verified renderer commands instead.

## Browser capture, when available

First identify an existing browser automation tool and its browser executable. Verify its local help or API rather than assuming a globally installed Playwright package. Use an isolated temporary browser profile, local assets, and no authenticated browsing context.

Capture at a known viewport and device scale after fonts and layout settle. Prefer one figure or section per image over a very tall page. Inspect desktop and narrow layouts, then open the exact exported PNG at 100%. The page-level capture verifies responsive composition; the standalone figure or crop verifies text containment, connector routing, and layer order. Do not send private HTML to an online screenshot service.

If no working capture tool is available, use exportable SVG or report that full-page capture remains unavailable. Do not label a Quick Look thumbnail or an uninspected screenshot as equivalent validation.

### Observed Chrome capture caveats

The installed Chrome executable produced inspectable screenshots of this skill's template at 1200x1600 and 600x2000 using `--headless`, `--window-size`, `--screenshot`, and a `file://` URL. This did not require Playwright or Puppeteer.

However, Chrome remained running after writing the screenshot: initial calls timed out after 60 and 45 seconds. The bounded capture then waited for a decodable PNG and explicitly terminated only its own browser process before removing its isolated profile. Do not wait indefinitely or kill unrelated browsers.

A 420-pixel CLI capture cropped a wider rendered layout rather than establishing a true 420-pixel viewport. The 600-pixel capture avoided that mismatch. For exact smaller viewport checks, use device-metrics emulation through the Chrome DevTools Protocol, as `simulation.mjs` does, and verify the effective viewport.

Three more observations from building `simulation.mjs` on October 28:

- Chrome's debugging protocol works from Node.js 22 or later with the built-in `WebSocket` and `fetch`; Playwright, Puppeteer, and the `ws` package are not needed. Start Chrome with `--remote-debugging-port=0` and read the port from `DevToolsActivePort` in the temporary profile.
- Changing only the `#theme=` fragment of the current URL does not reload the page, so the theme script does not run again. Navigate to `about:blank` first.
- A full-page screenshot with `captureBeyondViewport` painted only the emulated viewport height and left the rest of a narrow page blank. Set the emulated height to the page height before capturing.

These observations are specific to this installed browser. They are not guarantees about other versions. Retain a timeout, surface failures, and verify the actual image dimensions and content.
