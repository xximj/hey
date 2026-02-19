<!--
SYNC IMPACT REPORT
==================
Version change: [new] → 1.0.0
Modified principles: N/A (initial constitution creation from template)
Added sections:
  - Core Principles:
      I. Code Quality
      II. Testing Standards
      III. User Experience Consistency
      IV. Performance Requirements
  - Quality Gates
  - Governance
Removed sections: N/A (no prior version)
Templates reviewed:
  - .specify/templates/plan-template.md      ✅ Constitution Check section present; gates align
  - .specify/templates/spec-template.md      ✅ Measurable Outcomes / Success Criteria align
  - .specify/templates/tasks-template.md     ✅ Test-first task ordering and coverage tasks align
  - .specify/templates/agent-file-template.md ✅ No outdated references
  - .specify/templates/checklist-template.md ✅ No changes required
Deferred TODOs: None
-->

# ai-in-terminal Constitution

## Core Principles

### I. Code Quality (NON-NEGOTIABLE)

Every line of code submitted to this project MUST meet the following standards:

- Code MUST be readable and self-documenting. Comments are required only where the
  intent is non-obvious from the code itself.
- Functions and modules MUST have a single, clear responsibility. No function may
  exceed 50 lines without a documented justification in the relevant plan.md.
- All dead code, unused imports, and commented-out blocks MUST be removed before merge.
- Code MUST conform to the project's established style guide and linting rules without
  exception. Linting errors block merges.
- Complexity MUST be justified. Every abstraction or indirection MUST solve a current,
  concrete problem—not a hypothetical future need (YAGNI). Premature generalizations
  are treated as defects.
- No feature may introduce a new dependency without explicit approval documented in
  plan.md.

**Rationale**: Readable, focused code reduces defect rates and accelerates onboarding.
Complexity debt compounds rapidly in AI-assisted workflows where velocity is high.

### II. Testing Standards (NON-NEGOTIABLE)

Testing is a first-class deliverable, not an afterthought:

- Tests MUST be written before implementation (TDD). A feature is not considered
  "started" until its tests exist and are confirmed to fail (Red phase).
- The Red-Green-Refactor cycle MUST be followed strictly: failing test → minimal
  passing code → refactor to quality standard.
- Every user story MUST have at least one end-to-end acceptance test covering the
  primary success path and at least one negative/failure path.
- Unit test coverage MUST reach ≥ 80% for all new code. Coverage drops below 80%
  on changed files block merges.
- Integration tests MUST cover all inter-component contracts and all external API
  or service boundaries.
- Tests MUST be deterministic. Flaky tests MUST be fixed or removed within one
  sprint of detection; they MUST NOT be merged.
- Test names MUST be descriptive enough to serve as living documentation of
  expected behavior.

**Rationale**: Automated tests are the primary safety net against model-generated
regressions in AI-assisted development. High coverage is the minimum viable
verification layer.

### III. User Experience Consistency

All user-facing surfaces MUST present a coherent, predictable experience:

- Interaction patterns—navigation, error messages, loading states, confirmations,
  and feedback—MUST be consistent across all features.
- No feature may introduce a new UX pattern without documenting it as a
  project-wide standard update, subject to peer review.
- Error messages MUST be human-readable, actionable, and free of internal
  implementation details (stack traces, raw error codes) on production surfaces.
- All interactive elements MUST meet WCAG 2.1 AA accessibility standards.
  Accessibility is a baseline requirement, not an enhancement.
- Response and transition timing MUST comply with the Performance Requirements
  principle; no feature may introduce perceptibly degraded responsiveness relative
  to adjacent features.

**Rationale**: Users of terminal/AI tools build muscle memory and mental models
rapidly. Inconsistencies erode trust disproportionately and increase support burden.

### IV. Performance Requirements

Performance targets are non-negotiable acceptance criteria, not aspirational goals:

- Interactive operations (keystrokes, command invocation, navigation) MUST complete
  within **100 ms p95** as perceived by the user.
- Background operations (LLM calls, file I/O, network requests) MUST surface
  progress feedback to the user within **200 ms** of initiation.
- Cold start time MUST NOT exceed **500 ms** on reference hardware.
- Memory footprint MUST NOT grow unboundedly during a session. Memory leaks are
  treated as P1 defects and block release.
- Performance regressions exceeding **20% vs. the established baseline** MUST be
  detected by automated benchmarks in CI and block merges.
- New features MUST include benchmark definitions before they are considered
  complete.

**Rationale**: Terminal tools live or die by perceived speed. A sluggish AI
assistant negates the productivity benefit it is designed to deliver.

## Quality Gates

All pull requests MUST pass every gate below before merge:

1. **Lint gate**: Zero linting violations (enforced automatically in CI).
2. **Test gate**: All tests pass; coverage ≥ 80% on all changed files.
3. **Performance gate**: CI benchmarks confirm no regression > 20% on key
   operations vs. baseline.
4. **UX review gate**: Any change to user-facing output is reviewed against the
   UX Consistency principle. Author self-check is sufficient for non-breaking
   changes; peer review is required for new patterns.
5. **Constitution check**: The reviewer confirms no principle is violated. Any
   violation MUST be documented with justification in the Complexity Tracking
   table of the relevant plan.md before merge is approved.

## Governance

This constitution supersedes all other documented development practices. In the
event of a conflict, the constitution takes precedence.

**Amendment procedure**:
1. Open a proposal documenting the principle change, rationale, and migration plan.
2. Obtain approval from at least one additional contributor (or provide documented
   sole-author rationale for solo projects).
3. Update this file: increment `LAST_AMENDED_DATE` to today, bump
   `CONSTITUTION_VERSION` per the versioning policy below.
4. Propagate changes to all dependent templates using the consistency checklist
   in the `speckit.constitution` command.

**Versioning policy**:
- **MAJOR**: A principle is removed, fundamentally redefined, or the governance
  structure changes incompatibly.
- **MINOR**: A new principle or section is added, or existing guidance is
  materially expanded.
- **PATCH**: Clarifications, wording improvements, typo fixes, or non-semantic
  refinements.

**Compliance review**: All implementation plans MUST include a Constitution Check
section confirming adherence to each principle. Reviewers are expected to verify
compliance during code review; non-compliant PRs MUST NOT be merged.

**Version**: 1.0.0 | **Ratified**: 2026-02-20 | **Last Amended**: 2026-02-20
