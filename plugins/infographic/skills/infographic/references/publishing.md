# Stage the same visuals for GitHub

Creation, staging, uploading, and posting are separate actions. By default, stop after local staging. Never use a temporary public issue, gist, or comment as an upload workaround.

## Prepare the artifacts

Keep the editable HTML/SVG and place exports in `figures/` with stable names such as `01-current-flow.png`. Put concise accompanying prose and alt text in a local Markdown file. Explain each figure where it appears rather than appending an unlabeled image gallery.

PNG is the default for predictable reproduction of the approved visual. Do not substitute Mermaid just because it is easy to paste. If an upload route is unavailable, retain the PNGs and explain the limitation; ask before changing formats.

For a simulation, a local HTML page cannot be shared as an interactive attachment. Use `scripts/simulation.mjs export` and choose what the reader needs: the key two or three frame PNGs for a comment that makes one point, every frame for a full walkthrough, or the GIF for a quick overview. A GIF cannot be paused and loses some color detail, so place the frame images after it. Keep the "illustrated simulation" wording in the accompanying prose, and edit the generated `frames.md` down to the frames you use.

Recheck current help for the exact destination:

```bash
gh pr comment --help
gh issue comment --help
gh pr review --help
gh discussion comment --help
```

The checked `gh` 2.100.0 installation supports `--attach` on issue and pull-request comments. Its review and discussion-comment help do not offer that flag. Do not assume all commands share attachment support.

## Preserve exact path matching

A Markdown body can contain:

```markdown
![A validated candidate replaces the saved configuration only after every check passes.](./figures/01-current-flow.png)
```

When explicitly authorized to post a new pull-request comment, the corresponding command shape is:

```bash
cd "<absolute-artifact-directory>"
gh pr comment <number> --repo <owner/repository> \
  --body-file ./comment.md \
  --attach './figures/01-current-flow.png#A validated candidate replaces the saved configuration only after every check passes.'
```

This is a publishing command, not a validation command. Do not execute it during staging. For an issue comment, use `gh issue comment` with the correct repository and issue number.

**The image path in the body and the path before `#` in `--attach` must match exactly.** Do not replace one with an absolute path or drop its `./`. The local command help says referenced files are rewritten in place and unreferenced attachments are appended. A prior session's absolute-versus-relative mismatch left broken references and duplicate appended images.

Check file existence, nonzero size, current upload limits, supported format, destination permissions, alt text, and exact path matching before uploading. Local help currently advertises up to 50 files per comment command; recheck rather than treating this as permanent.

The existing `review-personal/scripts/stage-pr-comment.sh` prints a command without posting, but is specialized for its layout. Read its output before use. In particular, its inspected `--kind svg` path changes attachment suffixes without rewriting a PNG-referencing body; that does not satisfy exact matching. Do not blindly execute it for alternate formats, and add an explicit repository destination when staging outside the checkout.

## Review bodies and discussions

Lack of `--attach` on `gh pr review` does **not** mean review bodies cannot display images. A review body can reference an already-hosted image URL. The successful September 22 session uploaded figures through the media workflow, then embedded the hosted URLs directly in the review.

When the user explicitly requests uploading or embedding media, invoke the available `github-pr-media` skill and follow its current supported authentication and upload procedure. Do not invent an attachment endpoint or extract browser cookies. Capture returned URLs exactly and use them in the approved destination.

For discussions, confirm the available upload path and target with current help or documentation. If none is available, provide the files for manual upload. Do not post a companion pull-request comment merely to obtain URLs unless that separate action is authorized.

If updating existing content, read it fresh and identify the exact object before writing. Avoid `--edit-last` unless you have verified that the most recent comment is precisely the intended one. Preserve unrelated prose, inline comments, and review state.

After authorized publication, retrieve the saved body and confirm it contains the expected hosted references, each exactly once, with no local paths remaining. Check the destination rendering and media access with the intended authentication context. An unauthenticated error alone does not establish that repository-protected media is broken.

## Sources

Command behavior was checked against local `--help` and official documentation on September 25, 2026 (UTC):

- `https://cli.github.com/manual/gh_pr_comment`
- `https://cli.github.com/manual/gh_issue_comment`
- `https://cli.github.com/manual/gh_pr_review`

The path-matching failure and successful review-body embedding are recorded in [session-lessons.md](session-lessons.md). Historical assistant explanations that reviews cannot display images were contradicted by that successful workflow; do not repeat them.
