# ORCINUS research notes and adoption decision

## Source reviewed

- Repository: https://github.com/DnsQueen/orcinus-skills
- Licence: MIT at repository root; the project explicitly lists third-party content and per-skill licences in `THIRD_PARTY_NOTICES.md`.
- Reviewed source tree and selected files on the repository's `main` branch on 2026-12-11, including README, plugin manifest, router skill, verification skill, codebase knowledge skill, reviewer agents, skill manifest, and third-party notices.
- The supplied research note `TERRAFORGE_agent_stack_research.md` was also reviewed.

## Useful ideas adopted

1. One lifecycle router rather than presenting a long, undifferentiated skill catalogue.
2. Stage-aware routing from evidence, with explicit gates.
3. Separate implementer and reviewer sessions.
4. Verification evidence recorded as structured events, with command and exit status.
5. A bounded repair loop (maximum three cycles).
6. Progressive disclosure: short skill metadata first, full skill content only when relevant.
7. Explicit provenance and licence handling for reused content.

## What was not adopted

- The entire 36-skill bundle: much of it is irrelevant to a scientific Python/Rust library, and it includes content copied from multiple upstream projects with separate licences and attribution obligations.
- ORCINUS's Claude-specific plugin packaging and agent frontmatter as the canonical agent format.
- Its evidence bundle as a claim of proof. Local logs can be incomplete or fabricated by a process with write access; the runtime records observed process outcomes but cannot prove scientific validity.
- Automatic merge or release.

## TERRAFORGE-specific skills

The initial skills cover orchestration, codebase mapping, implementation, test engineering, independent review, scientific validation, performance, and sensor modeling. They are original TERRAFORGE-specific instructions, not copied ORCINUS files.

## Research references

- ORCINUS repository: https://github.com/DnsQueen/orcinus-skills
- ORCINUS third-party notices: https://github.com/DnsQueen/orcinus-skills/blob/main/THIRD_PARTY_NOTICES.md
- Agent Skills overview/specification: https://agentskills.io
- Microsoft Agent Skills guide: https://github.com/microsoft/skills/blob/main/.github/docs/skills.md
- OpenAI Codex skills and project discovery: https://developers.openai.com/api/reference/cli
- OpenAI guidance on evaluating skills with Codex CLI: https://developers.openai.com/blog/eval-skills
- Codex CLI command uses `codex exec --json --sandbox workspace-write` in the OpenAI evaluation guidance.
- OpenCode automation: https://opencode.ai/docs/cli/commands/
- Claude Code project instructions and permission modes: https://code.claude.com/docs/en/how-claude-code-works

## Limitations of the research

Provider flags and skill discovery conventions evolve. The runtime's provider adapters are intentionally small; run each provider's `--help` and a harmless test task after installation/authentication. The source report's claims about Claude's exact AGENTS.md precedence and billing are not treated as verified here.
