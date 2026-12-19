---
name: pstack-setup-pstack
description: Configure pstack's native Codex agent models and reasoning effort. Use for setup-pstack, configuring pstack models, or changing its reasoning budget.
---

# Setup pstack for Codex

Read [Codex runtime conventions](../pstack-poteto-mode/references/codex-runtime.md).

Configure the native `pstack-explorer`, `pstack-worker`, and `pstack-judge` TOML files under `~/.codex/agents/` (or the active Codex home). Their `model` and `model_reasoning_effort` settings are applied by Codex when the named agent is selected. Keep the pstack-only routing section in global `AGENTS.md` consistent with these names.

1. Fetch current official custom-agent documentation and inspect the installed client's supported agent/model controls. Verify the user's requested model IDs and effort levels against the available catalog. Keep model and effort separate; never append effort suffixes to model IDs.
2. Inspect existing pstack agent files and global `AGENTS.md` / `AGENTS.override.md`. Preserve unrelated settings and instructions. A non-empty global override takes precedence; explain or resolve that before claiming the routing rule loads.
3. Apply the user's requested choices. Ask only for missing choices that materially change the result. A mixed preset assigns a fast model to exploration, an implementation model to workers, and a judgment model to judges. Panels select one of each. A single-model preset keeps all three roles but pins the same model. Effort is a separate choice applied to all roles unless the user specifies exceptions.
4. Edit only the three pstack native files and their scoped global routing section, using recoverable changes. Each TOML requires `name`, `description`, and `developer_instructions`; preserve parent permissions and other settings unless explicitly requested. Leave `config.toml`, unrelated agent files, skills, and chezmoi configuration untouched.
5. Validate TOML parsing, model/effort support, and native agent discovery without sending model requests when the client offers a diagnostic. Confirm global routing is automatically included in a new session. If named selection is unavailable, disclose that explicit spawn overrides are a compatibility path, not native enforcement.
6. Report the mapping and ask the user to start a new Codex session for automatic guidance/config discovery. The parent model remains controlled by the session, not these subagent roles.

For migration from the old local JSON convention, inspect its role choices first, map them to the native roles, and preserve a recoverable backup when retiring it. If its roles differ in ways three native agents cannot preserve, retain distinct native agents or ask before collapsing those choices. Normal workflows use native agent files, not a separate JSON configuration.

If the project lacks a harness that drives the real app, mention `$pstack-create-verification-skill` as an optional next step.
