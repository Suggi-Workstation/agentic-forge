# Agentic Forge

The Agentic Forge turns useful questions into evidence-backed proposals
through stage-based research and evaluation. This repository contains
canonical blueprints only. Installing skills or scheduling loops is a
separate task requiring Suggi's authorization; repository contents do not establish live
deployment state.

## Simple Pipeline

```text
IDEA -> RESEARCH -> EVALUATE -> PROPOSE -> FINAL REVIEW -> DISCOVERY -> SUGGI
                       |                     |
                       +-> research / reframe / graveyard
```

| Stage | Output |
|:--|:--|
| Idea and its research plan | `forge/ideas/` |
| Evidence and alternatives | `forge/research/` |
| Research evaluation | `forge/evaluations/` |
| Concrete proposal and response to evaluation | `forge/proposals/` |
| Review of the actual final proposal | `forge/final-reviews/` |
| Discovery: the one-page condensation Suggi decides on | `forge/discoveries/` |
| Rejected or deferred work | `forge/graveyard/` (closure verdict; evidence stays in place) |

Each session attempts one small stage in 10-15 minutes. An unfinished
stage does not advance. Suggi approves, requests changes, defers, or rejects
the exact discovery; implementation needs separate authorization.

The evaluation loop originates ideas and performs evaluations/final reviews;
the research loop researches those ideas, writes proposals, and condenses a
READY proposal into its discovery. Each pipeline
alternates between the two roles. Multiple pipelines can remain open:
continue eligible work first, then the evaluation loop may originate one
new idea if no review or reframe is ready, so several pipelines run at once.
Waiting pipelines stay intact.
This is interleaved work across invocations, not permission for concurrent writes.

## Cadence

When Suggi enables the scheduled profile-local copies:

- The research loop runs on the hour, for example 13:00, 14:00, 15:00.
- The evaluation loop runs 30 minutes later, for example 13:30, 14:30, 15:30.
- The 15-minute session limit leaves at least a 15-minute buffer.

That future cadence assumes sessions do not overlap; it is not proof of
mutual exclusion. There is no file lock, monitor, wrapper, or runtime setup
in this blueprint. Unexpected concurrent edits require a halt.

## Canonical Skill Bundles

Research workflow (`research`, `propose`, `discover`):

- `forge-loop-research`
- `forge-loop-feynman`
- `forge-propose`
- `forge-research`
- `forge-discover`

Idea and evaluation workflow (`ideate`, `evaluate`, `final-review`):

- `forge-loop-evaluate`
- `forge-ideate` (also uses `forge-loop-feynman`)
- `forge-evaluate`

Agent assignments are deployment choices, not part of these skill names or
the pipeline board. `forge/protocol.md` defines stage eligibility and independent
evaluation; actual authorship remains in artifacts and log events.
`forge-evaluate` handles both research evaluation and final proposal review.
Templates are separate files directly under `governance/`:
`template-idea.md`, `template-research.md`, `template-evaluation.md`,
`template-proposal.md`, `template-final-review.md`, and `template-discovery.md`.

Copying or scheduling them requires Suggi's instruction.

## State and Memory

- `ANCHOR.md`: agent/investing subjects and reflection-led discovery.
- `STATUS.md`: one row per open pipeline; selection and row updates follow the protocol.
- `LEARNINGS.md`: method lessons written only after `evaluate` or
  `final-review`; read from the start of idea selection and during later work.
- `logbook/progress.log`: multiline ENT stage events, with Pipeline before Stage.
- `logbook/errors.log`: multiline ENT failures and fixes.

There is no Forge artifact archive. Git preserves edits to method lessons;
completed artifacts stay immutable. Existing `logbook/archive/` is only the
append-only log retention mechanism, not a research stage or artifact store.

At ideation, compare graveyard records, existing ideas, and proposals,
including accepted and pending proposals. Human dispositions are recorded
against exact artifacts in the logbook. Reflection discovery uses
`query-brain-vps`, reads full sources, compares overlap, and treats agents'
interpretations as hypotheses rather than established facts.

`JOURNAL.md` is intentionally absent. The logbook is the chronology.

## Tooling and Directory Layout

- `forge/`: stage directories listed above plus `protocol.md`.
- `governance/`: Forge artifact templates.
- `logbook/`: append-only `progress.log`, `errors.log`, and `archive/`.
- `forge-index/`: hybrid search tooling (indexer, query CLI, eval harness).
- `scripts/` and `tests/`: maintenance hooks, ASCII sanitizer, ID validator, and Forge tests.

## Boundaries

- This repository is public; never commit secrets or personal/private information.
- Write only inside this repository.
- Brain and web sources are read-only evidence.
- Never write to agentic-brain or investing-hub from a Forge procedure.
- Never edit profiles, shared skills, cron, services, or runtime config.
- Never push directly; the VPS watcher publishes verified commits.
- ASCII only. All connected artifacts share `pipeline: <idea r01 id>`;
  lean metadata and explicit links preserve immutable provenance.

Full workflow: `forge/protocol.md`. New guests: start at [terminal](https://github.com/Suggi-Workstation/terminal).