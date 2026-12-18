# Idea Template

Use the Artifact Contract in `forge/protocol.md`. Tier: `idea`.
Field order: `name`, `id`, `tier`, `pipeline`, `author`, `tags`, `links`,
`confidence`. Every field is mandatory; tags must be nonempty.
For a new idea, `scripts/forge-submit.py` writes this metadata: supply
only the title and the four sections below, without the checklist.
Destination: `forge/ideas/`. The root idea r01 starts the shared pipeline ID;
a reframe keeps that ID. Render the sections below as the artifact body,
replacing instructional text with evidence-backed content.

## Question and Value

One narrow question; who benefits; why it matters now; mission/subject fit.
State a provisional hypothesis, a credible alternative, and what would
show the idea is not worth pursuing. Do not claim novelty from a new name.

## Origin and Prior Work

Name direct ideation or reflection-led discovery and the subject area.
Record sources and how reflections were selected when applicable. Compare
related reflections, shared incidents, contradictions, and current state.
Separate reported observations from interpretations.

Record the duplicate search scope and compared graveyard, idea, proposal,
and Brain paths. Include accepted/pending proposal dispositions and their
exact decision references, or say that no explicit decision exists.
Explain the genuinely unresolved difference, or stop rather than duplicate.
Name the existing target this idea would improve, if any, and the strongest
alternative candidate considered and why it lost.
For a reframe, identify the evaluation/review verdict and answer its
material findings.

## Research Plan

List the questions that would change the decision, suitable evidence and
alternatives (including doing nothing), and achievable acceptance criteria.
Keep the next research unit small; record unknowns rather than conclusions.
Justify the mandatory confidence with evidence, limitations, and what would change it.

## Sources

Use the protocol's Sources Format: a numbered Library-style bibliography
with source-quality labels. External sources use author/organization, title,
known date, checked passage/use, and URL. Repository sources use a backticked
`repo:path` -- brief relevance, with the exact repo prefix for other repos
and an unprefixed path for this repo. Match every body citation to its entry.
This is the final artifact section; do not copy the checklist.

## Checklist -- Before Writing

PASS requires every item; any missing item HALTs artifact creation.

- [ ] Metadata order, pipeline, revision, and links meet the protocol contract.
- [ ] Nonempty tags and low/medium/high confidence are present; the body justifies confidence.
- [ ] LEARNINGS was read before selection; mission fit and value are clear.
- [ ] Graveyard, ideas, proposals (accepted and pending), and Brain checked.
- [ ] Existing target (if any) and strongest losing alternative candidate named.
- [ ] Relevant matches were read and the non-duplicate gap is explained.
- [ ] Reflection origin/overlap/current-state checks are recorded if used.
- [ ] Hypothesis, alternative, disconfirmation, and bounded plan are explicit.
- [ ] Reframes answer feedback and keep the same pipeline; no empty fields.
- [ ] Sources follow the protocol's format; repo entries are path-first with ` -- ` relevance, correct prefixes, and verified targets; citations and entries agree.
