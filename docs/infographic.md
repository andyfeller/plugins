# Infographic

Help someone understand a system or change without reconstructing the story from code. The plugin reads the relevant evidence, chooses a visual structure, and creates an editable explanation you can inspect locally.

## Choose the explanation that fits

| What the reader needs | Example request | Result |
| --- | --- | --- |
| Understand structure and data flow | "Show how an edit becomes saved settings. Separate the editor, validation, and disk." | Architecture or flow diagram |
| Understand what changed | "Compare malformed settings handling before and after this pull request." | Matched before-and-after panels |
| Follow an experience | "Walk a tester through the invalid-settings case, including recovery." | Numbered journey with actions and outcomes |
| Understand event ordering | "Show how two overlapping saves lose an update, then step through a guarded save and retry." | Interactive frame-by-frame simulation |
| Evaluate options or findings | "Explain these review findings visually, keeping verified facts separate from hypotheses." | Decision table or illustrated findings brief |

### Architecture: follow the data

![A settings edit passes through parsing and validation before it can replace the saved file. Invalid input returns an error instead. Fictional architecture example.](examples/figures/infographic-architecture.png)

An architecture view explains where work happens and which boundary protects saved state.

### Before and after: see the behavior change

![Matched panels show malformed input replacing preferences before validation is added, and preserving the last valid preferences after it is added. Fictional comparison.](examples/figures/infographic-comparison.png)

The same input and layout on both sides make the changed behavior easy to spot.

### User journey: know what to do next

![A tester opens settings, submits malformed input, checks the visible error, and restarts to confirm saved preferences survive. Fictional user journey.](examples/figures/infographic-journey.png)

A journey ties each action to something the reader should observe, including failure and recovery.

### Simulation: find the moment the versions split

![Final frame of an illustrated simulation: read-then-save loses an update and ends at 6; an atomic guarded save with retry ends at 7.](examples/figures/infographic-simulation.png)

Download and open [simulation.html](examples/simulation.html) locally to use **Back**, **Next**, **Play**, the frame slider, and keyboard controls. GitHub displays the HTML source, not the interactive page.

This is a fictional, deterministic teaching model, not a recording or a claim about a real product. The example uses an atomic check-and-save operation: checking and writing separately would not provide the protection shown. The [example rules](examples/simulation.rules.mjs) check the modeled counts; they do not prove an application implements those rules.

## What you receive

- Self-contained HTML with light and dark themes; no remote fonts or diagram service.
- Editable visual sources and PNG exports for static sharing.
- For simulations, complete state at each frame, playback controls, a text version, and optional per-frame PNG or GIF exports.
- Source references, evidence labels, and explicit limits on what was actually observed.

HTML is interactive; a PNG is not. Ask for the format your audience needs. Creating a local artifact does not upload it, post a comment, or publish a gist.

## Try it

After [installing the plugin](../README.md#install), ask:

> Use infographic to explain this pull request to a reviewer who has not read the code. Start with the user-visible change, show a before-and-after diagram, distinguish source-confirmed behavior from assumptions, and export a PNG.

Rendering depends on available local tools. The plugin checks for an adequate pipeline rather than silently installing one. See the [skill instructions](../plugins/infographic/skills/infographic/SKILL.md) and [rendering tools](../plugins/infographic/skills/infographic/references/tools.md).
