---
name: deadline-safe-seams
description: Guide and review deadline-driven implementations so temporary choices remain isolated, removable, and compatible with the long-term architecture, with a concrete deadline-compatible remediation plan.
disable-model-invocation: true
---

# Deadline-Safe Seams

Ship near-term work without allowing deadline-driven implementation choices to obstruct the long-term design.

## Mandatory Gate

The first action after loading this skill MUST be an `ask_user` call. Do not inspect code, propose a design, review an implementation, or make changes before receiving confirmation.

Ask:

> Is this work constrained by a real delivery deadline that cannot reasonably be changed, and do you want to optimize for a contained, removable implementation rather than the ideal long-term implementation right now?

Use these choices:

1. `Yes - the deadline is fixed; optimize for containment (Recommended)`
2. `No - prioritize the long-term design`
3. `Unsure - discuss the tradeoff first`

Proceed with this skill only when the user selects the first choice.

- If the user selects the second choice, do not use deadline pressure to justify design debt. Follow the repository's normal long-term design process.
- If the user selects the third choice, discuss the deadline, alternatives, and cost of delay. Do not assume the deadline is fixed or begin implementation.

## Core Principle

Optimize for containment and reversibility, not architectural perfection.

- Identify the architectural seam where implementations vary.
- The seam must encompass the incumbent, which becomes an ordinary or default implementation rather than a privileged path.
- New implementations must fit behind the same seam, never beside it through parallel or special-case logic.
- Keep implementation-specific code inside clearly removable folders, modules, crates, or `impl` regions.
- Centralize implementation selection in one explicit registry, factory, or `kind` switch.
- Adding an implementation should primarily add its isolated code and central registration.

## Core-Change Rule

Changes to shared or core logic are an architectural smell and carry the burden of proof.

A legitimate core change must:

- support every implementation, including the incumbent;
- make sense independently of the new implementation;
- normally land as a separate foundational PR;
- make the overall system more modular, not less.

If a core change exists only to prop up one implementation, move it into the implementation-specific region or reconsider the seam.

## Acceptable Compromises

Tolerate imperfect internals, contained duplication, and incomplete generalization when needed to ship. Do not tolerate:

- implementation-specific branches scattered through shared code;
- implementation-specific types leaking into shared APIs;
- lifecycle or orchestration exceptions for one implementation;
- duplicated implementation knowledge outside its region;
- callers that must understand backend-specific behavior.

Correctness, error handling, and required validation are not optional deadline compromises.

## Workflow

1. Locate the variation point and name the seam.
2. Verify that the incumbent can live behind the seam without privileged bypasses.
3. Verify that the new implementation naturally fits behind the same seam.
4. Separate generally useful foundation changes from implementation-specific work.
5. Localize implementation code and centralize registration or selection.
6. Inspect all shared-code changes for leakage or special casing.
7. Apply the removal test before declaring the work complete.

If the incumbent and new implementation cannot naturally fit behind the same seam, stop and discuss rather than inventing exceptions.

## Removal Test

Deleting an implementation-specific region and its single central registration should leave the rest of the system coherent and working.

The design fails this test if removal requires undoing shared control flow, shared types, lifecycle exceptions, distributed conditionals, or implementation-specific assumptions.

## Review Output

Classification is a diagnostic, not the final review. A binary verdict without a concrete, deadline-compatible path forward is incomplete.

Classify each meaningful concern, then the overall result, as one of:

- **Pass:** implementation details are isolated and removal is localized.
- **Contained debt:** imperfections exist, but they remain inside the implementation region and do not constrain the core.
- **Architectural contamination:** implementation details leak into shared logic or the incumbent bypasses the seam.

Size, number of touched files, and cross-cutting changes are smells that trigger investigation; they are not conclusions by themselves.

For contained debt or architectural contamination, cite the concrete files and provide the smallest change that restores containment. Do not expand the task into an idealized redesign.

## Required Remediation Plan

Every review that finds contained debt or architectural contamination MUST include a deadline-compatible remediation plan. The review is not complete with classification alone.

The plan must state:

1. **Smallest viable seam:** the minimum boundary needed to contain the implementation, not the perfect final abstraction.
2. **Incumbent fit:** how the existing implementation becomes an ordinary/default implementation behind that seam.
3. **Implementation region:** which files, folders, modules, or crates will contain the new implementation.
4. **Acceptable duplication:** what logic may remain duplicated inside implementation regions to avoid an over-ambitious deadline refactor.
5. **Foundation changes:** which core changes are genuinely implementation-independent, benefit every implementation, and should normally land as separate prerequisite PRs.
6. **Implementation PR:** what remains after the foundations are removed, ideally implementation code plus one central registration.
7. **Removal test:** the exact files and registration that could be deleted, and what must continue working afterward.

When the existing PR is already large, recommend a practical extraction or stacked-PR order. Do not merely say "split this PR"; name the foundation layers and the implementation layer.

Prefer a coarse seam with contained duplication over a fine-grained framework designed under deadline pressure. The objective is to keep today's shortcuts removable, not to finish the long-term architecture now.

Use this review shape:

- **Overall classification**
- **What is already well-contained**
- **Leakage or core-change findings**, with concrete files
- **Deadline-safe remediation plan**
- **Exact removal test**
