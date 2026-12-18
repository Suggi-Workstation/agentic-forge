# Agentic Forge

The Agentic Forge turns useful questions into evidence-backed proposals
through stage-based research and evaluation. Suggi and the core agents
submit the questions, on any subject they work on. A successful pipeline
ends in one evidence-backed proposal for Suggi to decide on, not an
automatic implementation; stopping an unsupported idea is also a useful
result. This repository contains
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

Suggi or a core agent writes an idea and submits it with
`scripts/forge-submit.py` (`--help` lists the arguments; `--check`
validates without writing). The research loop researches submitted ideas,
writes proposals, and condenses a READY proposal into its discovery. The
evaluation loop evaluates research, reviews final proposals, and reframes
an idea when a verdict asks for it. No loop originates ideas. Each pipeline
alternates between the two roles, and several pipelines can be open at once.
Waiting pipelines stay intact.
This is interleaved work across invocations, not permission for concurrent writes.

## Runs

A submitted idea needs no schedule. Where the Forge is deployed, a
dispatcher outside this repository starts one stage run at a time for the
active row that waited longest, until each pipeline reaches Suggi or
closes. Runs are not expected to overlap; that is not proof of mutual
exclusion. Stage runs use no file lock. Unexpected concurrent edits
require a halt.

## Canonical Skill Bundles

Research workflow (`research`, `propose`, `discover`):

- `forge-loop-research`
- `forge-loop-feynman`
- `forge-propose`
- `forge-research`
- `forge-discover`

Idea and evaluation workflow (`ideate`, `evaluate`, `final-review`):

- `forge-loop-evaluate`
- `forge-ideate` (submitting or reframing an idea; also uses `forge-loop-feynman`)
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
- A Forge result is never an automatic security recommendation or
  portfolio action.
- ASCII only. All connected artifacts share `pipeline: <idea r01 id>`;
  lean metadata and explicit links preserve immutable provenance.

Full workflow: `forge/protocol.md`. New guests: start at [terminal](https://github.com/Suggi-Workstation/terminal).