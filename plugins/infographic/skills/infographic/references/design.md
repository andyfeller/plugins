# Design and inspection

These are working defaults derived from the session evidence, not a universal visual style. The goal is to reduce the concepts the reader must hold in memory.

## Match layout to relationships

| Relationship | Layout | What must be visible |
| --- | --- | --- |
| Ordered transformation | Pipeline | Inputs, transformation, outputs, and consequence |
| Three systems interacting | Triangle | One system per vertex; numbered exchanges on distinct edges; shared computation in the center only if accurate |
| Shared versus session-owned state | Nested or stacked scope bands | Lifetime, owner, and the boundary each operation crosses |
| Architecture across delivery tracks | Layered grid | Existing and proposed components, with a separate dependency map |
| Current versus proposed behavior | Matched side-by-side panels | Same entities and scale so the change, not the decoration, stands out |
| Ordering or early exit | Timeline or paired sequence | Committed steps, failure point, skipped work, and any race window |
| State that changes with each action | Frame-by-frame simulation | The action, the complete visible state after it, and the reason, for every version side by side |
| Caller-dependent behavior | Caller matrix plus gate | Which caller supplies the condition and which path differs |
| Contract mismatch | Source/transform/contract panels | Exact differences and their consequence |
| User journey | Numbered steps with terminal mockups | User input, visible response, branching conditions, and terminal states |
| Tradeoffs or unresolved disagreement | Table | Options, concrete examples, benefits, costs, and uncertainty |

A diagram is not required for every point. Use prose or a table when there is no mechanism to draw. Conversely, one useful diagram is enough to justify an infographic; do not import a minimum-finding count from a review-specific workflow.

## Make the explanation readable

- Start with the answer and the resulting user behavior. Explain unfamiliar technical terms when first used.
- Prefer a concise overview with optional deeper sections to one oversized poster.
- Reserve separate space for connectors and labels before sizing nodes. Route lines through gutters, never through unrelated text or boxes.
- Use consistent padding and generous separation. Wrap labels deliberately rather than squeezing them.
- Keep layout stable across current/proposed or before/after comparisons. Use the same names and colors for the same entities.
- Clearly label existing, new, proposed, and out-of-scope elements. Color alone cannot establish those distinctions.
- Use system fonts and local assets. Default HTML body text should be comfortably readable; do not compensate for a dense diagram with very small labels.
- Include exact commands and realistic terminal states in user journeys. Mark interactive prototypes and future examples as such.
- For discussion artifacts, distinguish decisions already made from recommendations and open questions. Do not invent consensus.

## SVG text geometry and paint order

SVG text does not participate in HTML layout. A `<text>` element stays on one line unless the source creates separate `<tspan>` lines, and the browser does not enlarge the surrounding rectangle when that text is too wide or tall.

- Treat every text-bearing node as measured geometry. After rendering, verify the text's actual bounds stay inside the shape with visible padding on all sides. Use the browser's rendered SVG bounds, such as `getBBox()`, when an automation path is available; never infer fit from character count.
- Split sentence-length details into explicit `<tspan x="..." dy="...">` lines before inspection. If the node still feels dense, widen it, increase its height, shorten the copy, or move supporting detail into the caption. Do not solve overflow by shrinking the whole figure or using very small text.
- Inspect each dense node and connector junction at 100% scale. A tall full-page screenshot shown fit-to-window can hide overflow that is obvious in the standalone figure.
- SVG uses document order for layering: later elements paint over earlier elements. Use a predictable order such as background, connectors, node shapes, node text, and foreground labels. Put connectors behind nodes by default, and reserve a gutter or an opaque label background when edge text must cross a line.
- Group layers explicitly when the figure is complex, for example `<g data-layer="edges">`, `<g data-layer="nodes">`, and `<g data-layer="labels">`. This makes accidental foreground connectors and obscured labels easier to spot and revise.

## Light and dark themes

The user has repeatedly opened pages whose dark boxes and code pills held text that was invisible on a light page. The cause was a dark-only stylesheet plus SVG shapes with hard-coded dark fills: once the page was shown light, the labels no longer matched what sat behind them. These rules prevent that:

- Declare every color once, as a `light-dark(LIGHT, DARK)` token in the first `:root` block, with `color-scheme: light dark`. Add `:root[data-theme="light"]` and `:root[data-theme="dark"]` rules that pin `color-scheme`. Start from [brief.html](../templates/brief.html) rather than writing a palette.
- Never write `fill`, `stroke`, `color`, or `stop-color` values in SVG markup or inline `style`. Give shapes and labels classes, and define those classes between the `/* figure-styles:start */` and `/* figure-styles:end */` markers using tokens only. The exporter copies that block into standalone figures.
- Pair every text color with the surface it sits on, and set both together. A chip, pill, badge, or `code` span sets its own background *and* text color from tokens. Never give text a theme token while its background is a fixed value, or the reverse.
- List each text/surface pair in a `/* contrast: TEXT... on SURFACE...; */` comment. `scripts/theme.py check` enforces at least 4.5:1 for every listed pair in both themes. If you add a token or a new surface, add it to that comment.
- Translucent tints (for example, a badge at 15% opacity) lower contrast. Check tinted backgrounds against the darkest surface they sit on, and darken the light-theme text color until it passes.
- The page's default theme comes from the user's preference file. The theme button saves the reader's choice in the browser, and `#theme=light` or `#theme=dark` in the URL overrides both for screenshots. Printing always uses light.
- Exported PNGs get an explicit background for one theme. Export with the preferred theme unless the user asks for another; GitHub shows the same image to light and dark readers.

## SVG that survives export

Each independently exportable figure should have:

```html
<svg xmlns="http://www.w3.org/2000/svg"
     viewBox="0 0 960 260"
     role="img"
     aria-label="A sentence explaining the relationship, not just naming the picture."
     data-figure="01-short-topic">
  <!-- Include an explicit background and self-contained styles here. -->
</svg>
```

Use unique `data-figure` filenames and unique marker IDs across the entire HTML document. Keep slugs simple: lowercase letters, digits, and hyphens. Do not derive filesystem paths from arbitrary source text.

SVG text does not wrap like HTML text. Use separate lines or `<tspan>` elements and check the rendered extents against the containing shape, with padding. Do not assume a character count guarantees a fit.

An extracted SVG must retain its namespace, viewBox, background, fonts, fills, marker definitions, and any necessary styles. `scripts/theme.py export` resolves the figure-styles block for one theme; do not reference tokens from elsewhere in figure markup. Avoid `foreignObject` when using a non-browser renderer.

HTML named entities such as `&nbsp;` are not generally defined in XML. Prefer plain text, XML-safe escapes, or numeric character references. Parse standalone SVG before rendering, but still inspect the pixels.

Write alt text that explains the mechanism and outcome. Carry it into the Markdown image reference.

## Frame-by-frame simulations

A simulation lets the reader press Next and watch a system change one action at a time, with each version side by side. It works when the problem lives in the order of events: the reader sees the moment where the versions split, instead of being told about it. The October 28 lesson in [session-lessons.md](session-lessons.md) records where this came from.

Start from [simulation.html](../templates/simulation.html). It draws the controls, panels, and a text version of every frame from one JSON block, `#simulation-data`; change the data, not the generated markup.

**Plan the story before the page.**

- Write the question the simulation answers, as the reader would ask it. Example: "Two requests add one to the same count. Does the saved count end at 7?"
- Use a concrete scenario with short, plain names: "A · Write the summary," not "message 1." Introduce each name once above the simulation.
- Base the steps on a real sequence: a regression test, a reproduction, or the code path. Note where the story departs from that sequence and why.
- Show only the state that explains the outcome, typically three to six fields. Include the field that reveals the result, such as a delivery count or the final value.
- Keep each frame to one user action or one system event. Five to nine frames is a useful range; split a longer story into two simulations.

**Write each frame as complete state.**

- Every frame lists every field for every version, even when nothing changed. Readers jump between frames, and the verifier compares whole states. The page marks what changed from the previous frame with a **Changed** label, so the author does not have to.
- Each frame has a short `step` for its button, an `action` (what the user or system did), a `title` (what happened), a `description` (why, in plain language), and an `evidence` label: `observed`, `source-confirmed`, `inference`, `proposed`, or `open`.
- Each version's state has a `reason` that explains its own result in that frame.
- Use `tone` (`bad`, `good`, or `focus`) sparingly, for the values the reader should look at. Pair a tone with a `note` that says the same thing in words, such as "Should be 7," so the meaning survives without color.
- Model each value from the source, not from intuition. In the session that introduced this pattern, the first draft showed history storing a prompt twice; the source removes duplicates before adding. A rule written from the source would have caught it.

**Check the story with rules.** When the source states something that must always be true, write it as a rule in a file like [simulation.rules.mjs](../templates/simulation.rules.mjs) and pass it to `simulation.mjs verify --rules`. Rules run against the data for every frame and version, before the browser opens.

**Keep the page honest and usable.**

- Keep the "Illustrated simulation, not a recording" line (`data-disclosure`). Put sources, simplifications, and what the simulation leaves out in the page footer.
- Keep the same versions, fields, and layout in every frame, so only the state changes.
- Do not start playing on load. The template's Play is reader-initiated, pauses when the tab is hidden, stops on the last frame, and avoids transitions when the reader prefers reduced motion.
- Keep the keyboard controls, the live region that announces each frame, and the **Read every frame as text** section. Printing shows that text version instead of the controls.
- A link ending in `#frame=4` opens the page on frame 4, which is useful when discussing one moment.
- If the state needs a shape the template does not offer, extend the renderer and its verifier together rather than hand-editing frames.

## Inspection is an iteration, not a checkbox

Inspect light and dark screenshots of every page. First view the whole image at its intended reading size. Then inspect standalone figures or crops of dense regions at 100% scale. A full-page capture viewed fit-to-window is not dense-region inspection. Large pixel dimensions improve sharpness, not information density.

When a user reports clipping, crossing lines, or an unclear relationship, revisit the layout. In the source sessions, replacing a mixed architecture/dependency poster with separate diagrams and replacing a three-column flow with a triangle were more effective than small coordinate adjustments.

For HTML, check desktop and narrow widths and any interactive controls. For a simulation, `scripts/simulation.mjs verify` does this for every frame; still inspect its screenshots. If browser automation is unavailable, open the page for human inspection and report the unverified parts. For GitHub exports, separately inspect the exported PNG; a correct local HTML page does not prove an extracted figure is correct.
