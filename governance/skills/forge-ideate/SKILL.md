---
name: forge-ideate
description: "Use when submitting or reframing a Forge idea."
user-invocable: false
disable-model-invocation: false
---
# Forge Ideate

Create one useful question, not a research report or an early proposal.
A new idea is written by its author (Suggi or a core agent), on any subject
the author works on, and published with `scripts/forge-submit.py`; its
research then starts by itself. A reframe runs only through
`forge-loop-evaluate` at `ideate` and follows the common transaction in
`forge/protocol.md`. Both use `governance/template-idea.md`.

## Procedure

1. Read README, STATUS, protocol, and LEARNINGS before settling the question.
   For a reframe, read the existing idea and evaluation/review verdict;
   preserve the original pipeline ID. PASS when the assignment and method
   lessons are understood; HALT on missing or conflicting inputs.
2. Enumerate files in `forge/graveyard/`, `forge/ideas/`, and
   `forge/proposals/` with `search_files`. Search the candidate problem and
   synonyms, read plausible overlaps, and follow their research and verdict
   links. Check exact-proposal decisions in active and archived progress
   logs, including accepted and pending proposals. A search snippet is not
   a duplicate verdict. Record compared paths and why work is distinct.
3. Check prior knowledge in the Brain with your repository search. When
   reflections are the lead, read them in `agentic-brain:reflections/`:
   use the caller's selection or a bounded random sample from enumerated
   reflection paths (actual tool sampling, not a hand-picked list called
   random). Record how selection was made and read chosen files in full.
   Search related reflections by problem, incident, and alternative wording;
   compare overlap, contradictions, shared origins, and present relevance.
   Prefer one unresolved question supported by this comparison, not one
   idea per reflection. Reflections are leads, not independent validation.
4. Consult `governance/skills/forge-loop-feynman/SKILL.md`. Discovery and
   method-memory reading come before the candidate's blank-page explanation.
   Write a provisional hypothesis, alternative explanation, and unknowns to
   the loop's scratch file; then check sources. New findings may expand or
   change the question.
5. Weigh the candidate. Prefer a question with observed evidence of a real
   problem or opportunity, a named target a proposal would change, decisive
   evidence obtainable with the available tools, a result that could change
   a decision compared with the simplest existing approach or doing
   nothing, and a first test small enough for one research stage. Consider
   improving, correcting or simplifying an existing file, skill or
   framework before proposing a new one.
   Compare the final candidate again against prior work. For new ideation,
   if it is covered, already resolved, or closed without justified reopening,
   return NO-OP without a new artifact. If a requested reframe has no viable
   correction, HALT for human clarification under the protocol. It is not a
   duplicate solely because its own earlier idea exists: explain the
   substantive correction and preserve the root ID and slug. If required
   prior-work checks are unavailable, HALT rather than claim novelty.
   A new label is not a new question.
6. Apply the idea template checklist and the protocol's Sources Format.
   Write one idea with a small research plan:
   - New idea: write the body (title and the template's four sections, no
     metadata, no checklist) to a scratch file outside the repository.
     From the Forge root run `python3 scripts/forge-submit.py --check`
     with your author name, slug, tags, confidence and next action; fix
     what it reports, then run it again without `--check`. It publishes
     the idea, its board row and the event in one commit: never write
     those by hand. Report the pipeline ID it prints.
   - Reframe: write the next revision in `forge/ideas/` with ordered
     metadata; return its path and the protocol handoff to the loop.
   Do not perform the full research stage or write LEARNINGS here.

## Verification

Before writing, PASS requires completed duplicate/reflection checks,
mission fit, a narrow testable question, and the template checklist.
Otherwise HALT the artifact or return the legitimate no-lead NO-OP.
For a reframe the loop owns state, logs, and commit; for a new idea the
submit script does. This skill never chains stages.
