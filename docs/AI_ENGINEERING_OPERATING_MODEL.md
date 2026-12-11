# TERRAFORGE AI Engineering Operating Model

**Operating choice:** autonomous execution, balanced optimization across engineering quality, delivery speed, and scientific value.

## 1. Purpose

This document defines how a solo maintainer can operate a disciplined AI-assisted engineering organization. Agents may independently plan, implement, test, review, and prepare changes. They do not gain unrestricted authority over the repository or scientific claims.

The system is provider-agnostic: Codex, Claude Code, OpenCode, or another capable agent can follow the same repository contract. The repository is the shared source of truth; chat history is not.

## 2. Organization and responsibility

| Role | Owns | Must not |
|---|---|---|
| Maintainer / Product owner | Product direction, priority, scientific ambition, final high-impact decisions | Delegate accountability for published claims |
| Orchestrator / Architect | Decompose goals, map dependencies, define interfaces, assign work items | Implement and approve the same high-risk change without independent review |
| Implementer | Production code, tests, examples, docs for a scoped item | Expand scope or alter acceptance criteria silently |
| QA / Verification | Reproduce defects, test edge cases, run integration checks | Weaken tests to make a change pass |
| Independent reviewer | Inspect correctness, API, maintainability, security, regression risk | Assume author tests are sufficient |
| Scientific reviewer | Check equations, units, assumptions, calibration, validity domain, evidence | Infer physical validity from plausible-looking outputs |
| Performance reviewer | Profile representative workloads and evaluate CPU/memory behavior | Add native/GPU complexity without measured benefit |
| Documentation/release agent | User-facing docs, migration notes, changelog, release checklist | Publish or tag releases without maintainer authorization |

One agent may hold multiple low-risk roles, but implementation and independent review should be separate passes, preferably separate model sessions.

## 3. Work lifecycle

`INTAKE → SPECIFIED → READY → IMPLEMENTING → VERIFYING → REVIEWING → ACCEPTED → INTEGRATED`

Exceptional states: `BLOCKED`, `REJECTED`, `DEFERRED`.

1. **Intake:** capture user outcome and roadmap alignment.
2. **Specification:** define scope, non-goals, dependencies, risk, acceptance criteria, and resource budget.
3. **Ready:** ensure the work item is complete and machine-valid.
4. **Implementation:** agent works on a dedicated branch and updates tests/docs with code.
5. **Verification:** run targeted checks, full relevant test suites, CLI/example smoke tests, and benchmarks when applicable.
6. **Independent review:** reviewer inspects diff and evidence, not just the implementation summary.
7. **Acceptance:** all required criteria and gates pass; limitations are recorded.
8. **Integration:** maintainer merges or explicitly authorizes automation to do so.

A failed gate returns the item to implementation with a concrete finding. After three unsuccessful repair cycles, mark it blocked and report the evidence instead of looping indefinitely.

## 4. Balanced optimization

Use this priority order when trade-offs conflict:
1. Scientific integrity and data correctness.
2. Reliability, security, reproducibility, and API coherence.
3. User-visible usefulness and milestone completion.
4. Runtime and memory efficiency, guided by profiling.
5. Delivery speed and implementation convenience.

Do not optimize a single metric at the expense of the others. A small end-to-end capability is preferable to a large collection of empty abstractions.

## 5. Risk tiers and autonomy

| Tier | Examples | Agent authority |
|---|---|---|
| R0 — routine | Docs, examples, isolated tests, non-breaking fixes | Implement, test, review, and prepare PR autonomously |
| R1 — bounded | New module, additive API, reference process, benchmark | Implement on branch; independent review and CI required |
| R2 — consequential | Public API redesign, numerical core, storage format, dependencies, performance architecture | Prepare proposal and implementation branch; maintainer approval before integration |
| R3 — protected | Credentials, permissions, licensing, destructive data operations, releases, deployment, billing, security-policy weakening | No autonomous action; explicit maintainer authorization required |

Autonomous does not mean unrestricted. Agents may progress without asking about routine implementation details, but must escalate R2 integration decisions and all R3 actions.

## 6. Branch, commit, and pull-request policy

- Use one branch per coherent work item: `ai/<work-item-id>-<short-slug>`.
- Keep commits meaningful and grouped by related change, not by file.
- Never force-push or push directly to `main`.
- PRs must include outcome, design summary, tests and exact results, risks, screenshots/benchmarks if relevant, and limitations.
- No self-approval for R2/R3. Required CI must pass before integration.
- Keep the main branch releasable; incomplete work remains in branches or clearly marked work-in-progress PRs.

## 7. Verification contract

Minimum checks for Python changes:
```bash
python -m pip install -e '.[test]'
pytest -q
terraforge demo --seed 7 --steps 4 --size 12
```

Rust changes:
```bash
cargo test --manifest-path rust/terraforge-kernels/Cargo.toml --release
```

Also run the AI work-item validator:
```bash
python scripts/validate_ai_work_item.py .ai/work-items/portable-experiments.json
```

Add targeted tests for changed behavior. For numerical code, include boundary cases, invalid inputs, conservation/stability properties where relevant, and deterministic-seed checks. For cross-language kernels, test behavioral parity. Report skipped checks and why; never imply local execution if only CI was inspected.

## 8. Scientific integrity

Every scientific component must declare:
- model maturity (reference/educational, calibrated, validated, or operational);
- equations and assumptions;
- units, parameter ranges, initial/boundary conditions;
- spatial and temporal scale;
- known failure modes and validity domain;
- verification and validation evidence.

Synthetic truth is known by construction but does not prove real-world fidelity. Report numerical verification, process validation, observation fidelity, and downstream task utility separately.

## 9. Parallel work and conflict control

Parallelize only tasks with explicit file/API boundaries. Assign a single owner to each shared file and public interface. Integrate in dependency order. If two agents need the same interface, architect agent defines the contract first. Never ask multiple agents to independently edit the same working tree or shared files concurrently.

## 10. Operating metrics

Track a small dashboard per milestone:
- acceptance rate: work items accepted / completed;
- escaped defects: regressions found after acceptance;
- reproducibility: repeated runs with equivalent configuration;
- test health: pass/fail and coverage of changed behavior;
- performance: wall time and peak memory on named workloads;
- scientific evidence: maturity and validation status per model;
- delivery: user-visible outcomes completed, not lines of code.

Do not use lines of code, number of agents, or raw commit count as success metrics.

## 11. Runtime implementation boundary

The repository now includes a local provider-neutral runtime, agent profiles, portable skills, and a work-item validator. The runtime can create an isolated Git worktree, invoke supported local provider CLIs, execute a restricted verification allowlist, request a separate reviewer process, record JSONL evidence, and create one local commit.

It is not a distributed scheduler or a hosted multi-agent service. It does not push, open or merge PRs, publish releases, deploy, manage credentials, or change GitHub settings. Provider permission behavior must be checked locally; a CLI may have broader host access than this orchestrator. Human review remains mandatory for R2/R3 integration and all publication.
