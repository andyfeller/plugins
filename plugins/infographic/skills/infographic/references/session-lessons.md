# Evidence behind this skill

This file explains where the skill's rules came from. It records preferences, failure modes, and reusable techniques from real infographic work. It doesn't describe current product behavior, and the skill doesn't need it to run.

## Coverage and limitations

The rules came from a review of 14 Copilot CLI sessions between August 24 and September 25, 2026 that mentioned infographics, plus later sessions recorded individually below. Most of the activity happened between September 10 and September 24. Some sessions overlapped, so this isn't a count of 14 separate graphics.

The evidence came from session turns, tool calls, existing infographic templates and export helpers, sample HTML output, and the help for installed tools. Session references and private project details were removed from this version.

## Lessons

| Date | Observation | Rule carried into the skill |
| --- | --- | --- |
| September 10 | An SVG and PNG architecture diagram made with Inkscape had clipped and hidden text, weak arrows, and poor spacing. Splitting it into separate dependency and architecture diagrams, adding space for connectors, wrapping text by hand, and inspecting cropped renders fixed it. | Inspect rendered output. Change the structure before nudging coordinates or raising resolution. |
| September 17 | An explanation of layered lifetimes still needed a concrete account of how shared availability and per-session choices coexist. | Show who owns state, how long it lives, and a concrete interaction, not just abstract layer names. |
| September 18 | The user asked to replace a standalone SVG with an HTML page, and repeatedly asked to have it opened. | Default local explanations to HTML and open the result. Keep SVG as a drawing and export format. |
| September 18 | The user wanted slash commands, prompts, interactive elements, and mockups for an experience on another operating system. | User journeys need exact actions and visible states, not architecture alone. Distinguish mockups from observed behavior. |
| September 19 | The request explicitly asked for the problem, approach, affected scope, and result. | Use those four questions as the default explanation for an issue or pull request. |
| September 20 | A findings brief separated source-confirmed facts from inference and recorded corrections. Later Mermaid substitutions were rejected in favor of the original rendered graphics. | Keep evidence labels, and reuse the approved visuals when publishing. |
| September 20 | Building a reusable template, design guide, SVG exporter, and staging helper exposed lost CSS, backgrounds, namespaces, and XML entity problems in extracted figures. | Reuse existing helpers where compatible. Validate standalone figures separately from the HTML. |
| September 21 | Markdown was delivered when a PNG was requested, and lines crossed elements. The user asked for a triangle to show a three-system interaction, then asked to remove diagnostic guesses from the neutral explanation. | Deliver the requested format, match the layout to the relationships, and keep explanation separate from diagnosis. |
| September 22 | PNG images uploaded earlier rendered inside a pull request review body, even though `gh pr review` has no `--attach` flag. | Distinguish upload support from Markdown rendering support. |
| September 23 | Absolute attachment paths didn't match relative Markdown image references, which produced broken images and duplicate attachments. | Use identical path strings, and inspect the saved comment after an authorized post. |
| October 5 | The user had to point out several times that labels inside dark diagram boxes and code pills were invisible when a findings page was viewed in light mode. The template was dark-only and its SVG boxes had hard-coded dark fills. | Every page supports both themes from paired tokens, SVG markup has no color values, a script enforces 4.5:1 contrast in both themes, and the user's preferred theme sets the default. |
| September 24 | A detailed local discussion turned into a summary with decisions and tradeoffs, but the local HTML files it mentioned weren't accessible from the posted comment. | Keep a detailed local source and a short version for sharing. Say whether each visual is local, uploaded, or embedded. |
| October 28 | Asked to "simulate what happens frame by frame" for a pull request about a key that could replace a recalled prompt, a page with matched before-and-after panels and playback controls explained the bug better than a static diagram. The user asked to make it a reusable pattern. The first draft showed history storing a prompt twice, which the source does not do; a browser check written from the source caught it. | Offer frame-by-frame simulations for behavior that depends on order. Model every frame's complete state from the source, check stated rules automatically, and label the page as an illustration, not a recording. |

## Maintenance

When explicit feedback reveals a reusable lesson, add the smallest relevant rule and a short description of where it came from. Keep preferences separate from facts about tools. Recheck commands and installed tools before refreshing the tool inventory. Don't treat past assistant claims as verified facts, and don't copy private engineering details into this shared skill.

Skill structure was checked against [Adding agent skills for GitHub Copilot CLI](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills).
