# Visual findings brief — authoring guide

Companion to `templates/infographic.html`. The template owns the look; this file
owns the judgement: whether to draw, which explanation form to use, what to verify before drawing it, and
how to stay honest about evidence.

## The point

Start with whether the change solves the stated problem, not a count of defects. Copy the opening problem-solving assessment from the canonical `report.md`: intended outcome, verdict, scope, confidence, evidence status, cited requirements and their statuses, material gaps, and reviewer verdicts or disagreements. Use the template's assessment section before finding cards. Carry the same opening into any staged PR comment. A zero-finding report can still have an unverified or unmet objective; do not convert absence of findings into evidence of success. Keep code-path inference distinct from production-path verification.

A consolidated findings section can become a wall of prose. The reader has to
hold several mechanisms in working memory to decide what to fix first. A visual
earns its place only when it makes something easier to see than the prose does:
where a boundary is crossed, which state became stale, which layers disagree,
or who is waiting on whom. If a visual does not reduce what the reader must
hold in their head, do not draw it.

**Do not draw one diagram per finding.** A row of boxes that restates the
finding title (`grant -> check -> stale -> spawn`) looks like an explanation but
teaches nothing the heading did not. Visuals that repeat the same shape for
unrelated findings also hide the differences that matter.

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

## Plan the brief before drawing

Write a short visual plan from the canonical findings before writing HTML. For
each finding, answer one question:

> **What would a reviewer misunderstand, or take longer to see, without this
> visual?**

Record the answer, the chosen form below, and why prose alone is weaker. If the
answer is "nothing", explain the finding in text or put it in a summary table.

A good brief usually has this shape:

1. **The problem-solving assessment**, unchanged from `report.md`.
2. **At most one overview visual**, when several findings belong to one system
   or rule. For example, a trust-boundary matrix showing which entry points gate
   discovery, authorization, publication, and execution. The overview answers
   "where are the gaps?" before the reader reads individual findings.
3. **Focused visuals only for the findings with a mechanism that is easier to
   see**, typically two to four. Prefer the highest-severity and most
   counterintuitive findings.
4. **Text and tables for everything else**, including missing tests,
   documentation gaps, simple error handling, and findings whose explanation is
   already one sentence.

There is no minimum figure count. A brief with one overview matrix and two
precise examples is better than a dozen interchangeable flowcharts.

Keep explanation tables in the canonical `report.md`, not just in HTML. A table about the whole review belongs under **How the findings relate** and travels to the main body of a staged PR comment or formal review. A table about one finding stays with that finding.

---

## Explanation forms

Choose a form from the question the reader needs answered. Several of these are
better as HTML or Markdown tables than SVG; use SVG only when spatial layout,
time, or containment carries meaning. Use concrete values from the finding,
such as real paths, settings, sessions, or requests, rather than abstract labels
like "check" and "result".

| Reader question | Form | Use it for | Avoid |
| --- | --- | --- | --- |
| Where is the protection complete or missing? | **Boundary or coverage matrix** | Entry points × stages (discover, authorize, publish, execute, test) | Reprinting every finding in a cell |
| Which path is in scope, and where should the rule stop? | **Annotated tree or path map** | Nested repositories, inherited permissions, directory walks, symlinks | A generic path with no boundary marker |
| What changed between the check and the action? | **Two-actor or swimlane timeline** | Revocation, workspace switches, retries, stale proofs, races | A single row of boxes with no actor or time |
| Which layers disagree about the same fact? | **"Who believes what" table** | UI versus runtime, cache versus source of truth, client versus server | Vague labels such as "state differs" |
| What did the user or system have before and after? | **Before/after state table** | Cache publication, dropped settings, overwritten config, partial failure | Before/after columns that differ only in prose |
| Which input combination produces the wrong result? | **Decision table** | Fail-open/fail-closed policy, absent/false/error, precedence | Combinations not supported by evidence |
| Which exact line loses the meaning? | **Annotated code excerpt** | A discarded error, missing version, default, or Boolean conversion | A long excerpt the reader must scan |
| Who holds a lock or waits on whom? | **Lock or wait chart** | Lock ordering, drains, queues, head-of-line blocking | A sequence chart that hides held resources |
| What leaves the producer, and what does the contract accept? | **Pipeline drift comparison** | Serialization gaps, field loss, generated contracts | Fields that were not read from source |
| What output is identical even though metadata differs? | **Identical-output comparison** | Side channels, spurious change detection, deduplication | Implying a leak without showing the observer |

### Form notes

- **Boundary or coverage matrix:** rows are public entry points or callers;
  columns are the stages of the rule. Mark cells as `gated`, `gap`, `untested`,
  `not applicable`, or `unverified`, and link gaps to finding IDs. Use text in
  each cell, not color alone.
- **Annotated tree or path map:** show the real nested structure and the point
  where the rule should stop. Pair the expected boundary with the actual result,
  for example `trusted root: /repo`, `nested .git: /repo/vendor/sub`, and
  `actual: admitted by prefix`.
- **Two-actor timeline:** give each actor a lane and number events in order.
  Mark the moment the old state should become invalid and the later action that
  still uses it. The race window is the interval, not the final box.
- **"Who believes what" table:** name the authoritative fact in the first column,
  then what each layer believes and what the user sees.
- **Before/after state table:** include the event between the states and keep
  unchanged values when they make the contrast clear.
- **Decision table:** use only cases supported by the review. Mark a case
  `unverified` rather than filling a gap with the expected behavior.
- **Annotated code excerpt:** quote the smallest relevant lines with `file:line`.
  Put the explanation beside or below the excerpt. Do not imply that a quoted
  helper proves the production path unless the trace supports it.
- **Lock or wait chart:** show resources held as spans over time, then show the
  waiting operation. Name the lock, guard, or queue.
- **Pipeline drift and identical output:** these remain useful for contract and
  side-channel findings when the field lists or outputs were read from source.

### Signs a visual should be removed

- Its boxes repeat the finding title.
- Its labels are verbs such as "check", "fail", or "publish" with no concrete
  state or value.
- Its alt text cannot explain the mechanism in one sentence.
- It uses the same layout as another figure for a different mechanism.
- It requires a legend to explain a simple point.
- It shows only the bad outcome, not the boundary, state, timing, or comparison
  that causes it.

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
- Use tables instead of SVG when the content is a comparison, decision, or
  coverage matrix. Tables are easier to read, copy, and render in a pull request.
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
- **Record model fallbacks and missing reviewers** in the footer, or state that there were none.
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

Everything else translates as before: **Markdown tables** for settings,
coverage matrices, decision tables, before/after state, and "who believes what"
comparisons,
**`<details>` blocks** per finding to keep a long comment scannable, and the same
severity emoji throughout — 🔴 high, 🟠 medium, 🟡 low, 🟢 fixed.

Drop the parts that do not survive the move: the legend, the CSS-dependent
badges, and any diagram whose meaning depended on colour alone.

**Fallback when uploading is unavailable.** `--attach` requires write access to
the target repository and is unsupported on GitHub Enterprise Server. In that
case use **Mermaid** fenced blocks (` ```mermaid `), which GitHub renders
natively from Markdown: `flowchart` covers path maps and pipeline drift,
and `sequenceDiagram` covers two-actor timelines. Mermaid cannot reproduce the brief's layout
faithfully, so re-check that each translated diagram still makes the same point.

---

## When not to draw

- **The mechanism fits in one sentence.** Use text.
- **Fewer than three findings.** Prose and tables are usually clearer; build a
  brief only when it has a useful overview or a mechanism worth drawing.
- **A finding with no mechanism**, such as a missing test, undocumented error,
  or naming concern. Put it in a summary table.
- **Docs-only reviews.**
- **The reviewers disagree about whether the finding is real.** Show the
  disagreement as text. A diagram asserts the mechanism is understood, which is
  precisely what is in dispute.

A brief with one useful overview, two precise examples, and clear tables beats
one with a diagram for every finding.
