# Visual findings brief — authoring guide

Companion to `templates/infographic.html`. The template owns the look; this file
owns the judgement: which diagram to draw, what to verify before drawing it, and
how to stay honest about evidence.

## The point

Start with whether the change solves the stated problem, not a count of defects. Copy the opening problem-solving assessment from the canonical `report.md`: intended outcome, verdict, scope, confidence, evidence status, cited requirements and their statuses, material gaps, and reviewer verdicts or disagreements. Use the template's assessment section before finding cards. Carry the same opening into any staged PR comment. A zero-finding report can still have an unverified or unmet objective; do not convert absence of findings into evidence of success. Keep code-path inference distinct from production-path verification.

A consolidated findings section can become a wall of prose. The reader has to hold six
mechanisms in working memory at once to decide what to fix first. A diagram per
finding replaces that memory load with a picture. That is the entire
justification — if a diagram does not reduce what the reader must hold in their
head, do not draw it.

---

## Before you draw: verify the settings

Every "Related settings" table must come from the source, not from the
reviewers' prose and not from memory. Reviewers describe mechanisms; they rarely
enumerate configuration keys correctly, and a plausible-looking wrong key makes
the whole brief untrustworthy.

For each finding that touches configuration:

1. Find the source struct or settings table that is authoritative.
2. Find the published/typed contract, if the finding is about drift.
3. Find any administrator-settable or policy-controlled list.
4. Build the table from what you actually read.

The column that carries the most meaning is usually "is this
administrator-settable?" — it converts a theoretical schema mismatch into
"an administrator can set a value that breaks the contract."

If a key cannot be confirmed in the source, leave it out. An incomplete table is
recoverable; a wrong one is not.

---

## Diagram archetypes

Five layouts cover almost every finding. Match the finding to an archetype
rather than inventing a layout. All use a `viewBox`, no external fonts, and the
`.sl` / `.sd` / `.st` text classes from the template.

### 1. Pipeline drift — "what leaves ≠ what is declared"

For contract drift, schema mismatch, serialization gaps.

Left panel lists fields at the source, with the offending ones in red. A
narrow middle box names the transform and what it actually touches. The right
panel is the declared contract, showing the missing fields as a dashed red gap.
A terminal box states the consequence.

The insight it delivers: the reader sees the two lists are different lengths.

```
[ source struct ] → [ transform ] → [ declared contract ] → [ verdict ]
   5 fields           touches 1          3 fields            REJECTED
```

### 2. Abort timeline — "committed, then skipped"

For error paths that abandon work after a state change already landed.

A horizontal sequence of committed steps in green, the failing step in red, then
a downward arrow labelled with the mechanism (`?`, `continue`, early return)
into a dashed red box listing what never ran. Put the user-visible consequence
in a parallel box on the left so it reads at the same level as the skipped work.

The insight it delivers: the failure is *after* the commit, so the system is
already changed when the abort happens.

### 3. Caller matrix — "who sets the flag"

For unreachable code, missing parameters, inconsistent call sites.

Stack the callers vertically, green for those that satisfy the condition and red
for those that do not. One arrow from the failing caller through the gate that
checks the condition, ending in a dashed "DEAD CODE" or "NEVER RUNS" box.

Put any *correct* behavior in a separate green panel so the diagram does not
overclaim. If one side effect is unreachable but another side effect on the same
path still works, show both. Showing only the failure would misrepresent the
finding.

### 4. Ordering comparison — "correct above, inverted below"

For race conditions and sequencing guarantees.

Two full-width bands. The top band is the correct ordering in green, ideally
naming a real function in the same codebase that gets it right. The bottom band
is the inverted ordering in red, with a dashed "RACE WINDOW" box on the right
naming what the client might do in that window.

The insight it delivers: the codebase disagrees with itself, so this is an
inconsistency rather than a design choice.

### 5. Identical output — "same payload, different metadata"

For side channels, spurious change detection, dedup-primitive violations.

Left: the comparison operating on unsanitized data, with the sensitive field
highlighted. Middle: the resulting metadata change. Right: two output payloads
side by side that are visibly identical, annotated "byte-identical". A
full-width strip underneath states what an observer learns.

The insight it delivers: identical boxes next to different revision numbers make
the leak obvious in a way prose does not.

---

## SVG mechanics

Diagrams are authored inline in the brief but exported as standalone files for
the pull request, so each one has to satisfy both contexts.

- Always `role="img"` and an `aria-label` that states the mechanism in one
  sentence. The label is the accessible substitute for the whole picture, and
  the exporter reuses it verbatim as the pull-request alt text — so write a
  sentence that explains the finding, not a caption like "Figure 3".
- `viewBox` and no width/height attributes; the template's `svg{max-width:100%}`
  handles scaling in the page, and the exporter derives file dimensions from the
  `viewBox`. A missing `viewBox` is a hard export failure.
- Add `data-figure="NN-short-slug"` to control the exported filename. Without it
  the exporter slugifies the `aria-label`, which produces long, awkward names.
- Define arrow markers once per SVG with unique ids (`ar1`, `arr1`, …). Duplicate
  ids across sibling SVGs cause the wrong marker to render in some browsers.
- Text does not wrap in SVG. Break lines manually into separate `<text>`
  elements about 45 characters wide.
- Colour is never the only signal. Pair red with a dashed border, an explicit
  label such as `SKIPPED`, or both.
- **Never write a color in SVG markup** — no `fill`, `stroke`, or `color`
  attributes or inline styles. Use the template's figure classes: `.node` plus a
  status (`high`, `med`, `low`, `ok`, `info`) and optionally `dashed` for boxes;
  `.edge` for connectors; `.arrowhead` for marker paths; `.st`, `.sl`, and `.sd`
  for titles, labels, and detail text, optionally with a status class. Example:
  `<rect class="node high dashed" .../><text class="st" ...>SKIPPED</text>`.
  These classes follow the light and dark themes. A hard-coded dark fill
  keeps its color when the page turns light, and the labels on it become
  unreadable. The exporter refuses such markup.
- If a figure needs a new class, add it between the `figure-styles` markers using
  existing tokens only, so the exporter can resolve it.
- Prefer plain ASCII in labels. HTML named entities such as `&nbsp;` are legal in
  the brief but undefined in XML; the exporter rewrites the known ones as numeric
  references and fails on anything it cannot resolve.

---

## Evidence honesty

This is the part that matters most, and the part most easily lost when output
starts looking polished. A well-designed page implies more confidence than a
multi-model review actually earns.

Rules:

- **Default to "inference".** Mark a finding `verified` only when you personally
  ran a command or read the source and confirmed it in this session. Reviewer
  confidence ratings are not verification.
- **Keep the "How to read this" box verbatim.** It tells the reader that
  agreement is corroboration, not proof.
- **Say whether any reviewer executed a test.** Usually none did. State it in the
  footer.
- **Record model substitutions** in the footer, or state that none occurred.
- **Correct your own earlier errors in the document.** If you told the user
  something during the review that later proved wrong, put the correction in the
  brief rather than letting the polished artifact quietly contradict the
  conversation. Name what the faulty reasoning was.
- **Split partially-correct findings.** When a reviewer is right about the
  mechanism but wrong about the consequence, show the verified part, the
  overstated part, and what is still open as three labelled pieces. Do not
  average them into one confident claim.

Severity in the brief follows the consolidated report. If the diagram makes you
believe a severity is wrong, say so in the chat message — do not silently
re-rank.

---

## Staging a pull-request version

The user's standing rule: **never post to a remote unless they ask in that
session.** Staging means preparing the files and telling them the exact command;
it does not mean running it.

Since `gh` v2.99.0, `--attach` uploads local media on `gh pr create`,
`gh pr edit`, and `gh pr comment`, so the pull request can carry the *same*
diagrams the brief does. Redrawing them in another notation is now a fallback,
not the default.

The pipeline:

1. `scripts/export-figures.py findings.html figures/` writes a standalone `.svg`
   and a 2× `.png` per diagram.
2. `pr-comment.md` references them as `![alt](./figures/NN-slug.png)`. `gh`
   rewrites a referenced local path in place, so each image lands where the prose
   puts it; anything attached but unreferenced is appended at the end.
3. `scripts/stage-pr-comment.sh --pr <number> --repo <host/owner/repo>` validates
   the references and prints the command for the verified base repository.
   Save it as `attach-command.sh` and leave it unrun.

**PNG is the default.** GitHub accepts SVG, and the SVG files are roughly
twenty times smaller and scale without blurring, but whether GitHub's sanitizer
preserves an uploaded SVG's internal `<style>` block is not something this skill
has confirmed. Offer SVG as an option and label it unverified rather than
quietly choosing it. Images cap at 10 MB.

Everything else translates as before: **Markdown tables** for the settings,
**`<details>` blocks** per finding to keep a long comment scannable, and the same
severity emoji throughout — 🔴 high, 🟠 medium, 🟡 low, 🟢 fixed.

Drop the parts that do not survive the move: the legend, the CSS-dependent
badges, and any diagram whose meaning depended on colour alone.

**Fallback when uploading is unavailable.** `--attach` requires write access to
the target repository and is unsupported on GitHub Enterprise Server. In that
case use **Mermaid** fenced blocks (` ```mermaid `), which GitHub renders
natively from Markdown: `flowchart LR` covers archetypes 1 and 3,
`sequenceDiagram` covers 2 and 4. Mermaid cannot reproduce the brief's layout
faithfully, so re-check that each translated diagram still makes the same point.

---

## When not to draw

- **Fewer than three findings.** Prose is clearer; offer the brief instead of
  generating it.
- **A finding with no mechanism** — a missing test, an undocumented error, a
  naming concern. Put these in a summary table. A box labelled "no test exists"
  teaches nothing.
- **Docs-only reviews.**
- **The reviewers disagree about whether it is real.** Show the disagreement as
  text. A diagram asserts the mechanism is understood, which is precisely what is
  in dispute.

A brief with three strong diagrams and two tables beats one with eight diagrams
of uneven quality.
