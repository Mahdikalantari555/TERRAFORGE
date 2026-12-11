"""Provider CLI adapters. Commands are argument arrays; no shell is used."""
from __future__ import annotations

import shutil
from dataclasses import dataclass


@dataclass(frozen=True)
class Provider:
    name: str
    executable: str
    args_before_prompt: tuple[str, ...]
    notes: str


PROVIDERS = {
    "codex": Provider("codex", "codex", ("exec", "--json", "--sandbox", "workspace-write"), "Codex exec with workspace-write sandbox."),
    "opencode": Provider("opencode", "opencode", ("run", "--format", "json"), "OpenCode non-interactive run; no auto-approval flag."),
    "claude": Provider("claude", "claude", ("-p", "--output-format", "json", "--permission-mode", "acceptEdits"), "Claude Code print mode; shell permissions may still require local approval."),
}


def available_providers() -> dict[str, str | None]:
    return {name: shutil.which(provider.executable) for name, provider in PROVIDERS.items()}


def preview_command(name: str, prompt: str) -> list[str]:
    if name not in PROVIDERS:
        raise ValueError(f"Unknown provider: {name}")
    if not prompt.strip():
        raise ValueError("Prompt must not be empty")
    provider = PROVIDERS[name]
    return [provider.executable, *provider.args_before_prompt, prompt]


def build_command(name: str, prompt: str) -> list[str]:
    command = preview_command(name, prompt)
    executable = shutil.which(command[0])
    if executable is None:
        raise FileNotFoundError(f"Provider executable not found: {command[0]}")
    return [executable, *command[1:]]
