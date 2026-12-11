# TERRAFORGE Agent Runtime, Agents, and Skills

## Decision

TERRAFORGE uses a provider-neutral agent workflow with the open Agent Skills folder format. The repository is the source of truth; each provider is an execution adapter, not the owner of the workflow.

- Canonical skills: `.agents/skills/<skill-name>/SKILL.md`.
- Claude Code discovery: `.claude/skills` points to the canonical directory; `CLAUDE.md` imports `AGENTS.md`.
- Agent profiles: `.ai/agents/`; registry: `.ai/AGENT_REGISTRY.json`.
- Runtime: `terraforge-agents` / `python scripts/terraforge_agents.py`.
- Work contracts remain in `.ai/work-items/*.json`.

## Lifecycle

`INTAKE → SPECIFY → IMPLEMENT → VERIFY → REVIEW → REPAIR (≤3) → COMMIT → HANDOFF`

The runtime creates an isolated Git worktree and branch per work item. The implementer and reviewer run as separate provider processes. The runtime executes an allowlisted verification command set itself, validates the review report, performs a whitespace check, and creates one coherent local commit. Host-side verification executes repository code, so live runs require the explicit `--allow-host-verification` acknowledgement; use an OS/container sandbox for untrusted code. It never pushes, opens/merges a PR, publishes a package, or changes GitHub settings.

## Providers

| Provider | Adapter invocation | Notes |
|---|---|---|
| Codex CLI | `codex exec --json --sandbox workspace-write` | Uses the workspace-write sandbox; documented for automation. |
| OpenCode | `opencode run --format json` | Does not use `--auto`; project/provider permissions remain in force. |
| Claude Code | `claude -p --output-format json --permission-mode acceptEdits` | AcceptEdits permits edits but may still ask for shell permissions; configure a narrow local allowlist if unattended execution is desired. |

The runtime uses argument arrays and `subprocess` without a shell. Provider output is captured in run logs. Install and authenticate the provider locally. Check current provider CLI flags with its own `--help` before first use; adapter compatibility can change across versions.

## Autonomy and hard boundaries

Autonomous execution applies to scoped work on a new branch/worktree. The runtime requires a clean starting tree, rejects branch collisions, limits verification commands, caps repair cycles, checks that agents do not create commits or switch branches, and leaves the branch/worktree for inspection. A live run requires `--allow-host-verification` because tests execute on the host. No auto-merge, push, release, deployment, secret access, repository permission changes, or weakening of tests/security controls.

R2 changes can be implemented and reviewed on a branch but require maintainer approval before integration. R3 actions remain prohibited without explicit authorization. A provider CLI may have broader local permissions than this runtime; use OS/container sandboxing for stronger isolation.

## Skills and provenance

Skills are short, task-focused instructions with YAML frontmatter and progressive disclosure. The TERRAFORGE skills are original and specialized for scientific software, spatial processes, Earth-observation sensors, reproducibility, and performance.

ORCINUS (`DnsQueen/orcinus-skills`) was inspected as requested. Its useful patterns are lifecycle routing, evidence-first completion, focused reviewer roles, bounded repair loops, and explicit provenance. We did **not** copy or vendor its code or third-party skills. The ORCINUS repository bundles multiple upstream projects under different licences; wholesale copying would require per-skill licence and attribution handling. TERRAFORGE implements its own smaller, domain-specific set.

## Current limitations

- Runtime is a local sequential pipeline, not a distributed scheduler or multi-machine agent swarm.
- Implementer and reviewer can use different providers, but independence is strongest when they use different models/sessions.
- The runtime does not merge or push. It creates a local commit in the isolated worktree. Host verification is an explicit opt-in and is not a substitute for OS/container isolation.
- Evidence logs prove which commands the runtime observed and their exit codes; they do not prove scientific validity or that a model's claims are true.
- Human review remains mandatory for R2/R3 integration and all publication.
