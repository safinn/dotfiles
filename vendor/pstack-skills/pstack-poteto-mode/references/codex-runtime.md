# Codex runtime conventions

This is the runtime contract for this local Codex port of pstack. Use it wherever a workflow refers to models, agents, tools, transcripts, or recurring work.

## Scope and skill routing

Explicit user instructions and the current host's tool contracts govern execution. A workflow supports the task the user requested. Reviews and investigations stay read-only unless changes are requested. Sending messages, posting tracker updates, publishing, deploying, or merging requires authorization for that action from the current conversation; a skill's autonomy wording does not supply it.

These skills live beside one another in `~/.agents/skills/pstack-<name>/`. Invoke with `$pstack-<name>`, or read the named sibling's `SKILL.md` directly when routing within a workflow. Existing unprefixed skills are independent. Resolve relative script and reference paths from the skill that owns them, not from the project's current directory.

Upstream explicit-only selection is preserved as `policy.allow_implicit_invocation: false` in each corresponding `agents/openai.yaml`. Codex has no Cursor mode/reminder metadata. Apply poteto-mode to the requested task; continuing it on later tasks requires the user's ongoing instruction.

## Agents and models

Use the native agent tools exposed by the host. In this session family these are `spawn_agent`, `send_message`, `followup_task`, `list_agents`, `interrupt_agent`, and `wait_agent`. Other Codex clients may expose different schemas. Inspect the actual contract rather than inventing parameters.

A workflow's explicit parallel steps request delegation. Launch independent agents when slots are free, collect results, and close completed agents where the host supports it before starting replacements. Queue remaining work when N exceeds capacity. If agent tools are absent, perform the slices sequentially and disclose the loss of independence.

Pass role instructions, scope, evidence paths, output path, and the completion criterion in the agent prompt. For poteto-style helpers, tell them to read `pstack-poteto-mode/SKILL.md` and `references/poteto-agent.md`. For Comment Sicko, pass the bundled `references/comment-sicko.md` prompt and require a read-only report. Named prompt files are not registered custom agent types.

Native model settings live in `~/.codex/agents/pstack-{explorer,worker,judge}.toml` (or the active Codex home). Codex loads them; workflows select the agent by its `name` using the host's actual named-agent selector. Model and reasoning settings in that selected file are runtime configuration, not prose hints. Omit explicit model/effort overrides when selecting a native agent.

| Work | Named agent |
|---|---|
| Exploration, how explorers, why investigators, swarm workers | `pstack-explorer` |
| Features, refactoring, bug fixes, perf fixes, hillclimbing, reflect tooling | `pstack-worker` |
| Judgment, prose, hardest tasks, how explanations, why synthesis, reflect judgment/divergent/synthesis | `pstack-judge` |
| Arena, architect, interrogate panels | One of each, in independent contexts |
| Blinded cross-judge, independent final audit | A fresh `pstack-judge` context |

The automatically loaded `~/.codex/AGENTS.md` pstack routing section selects these roles only during an active pstack workflow. Change model/effort choices with `$pstack-setup-pstack`; the native TOML files are their source of truth. Named prompt files remain prompt templates, not additional agent definitions.

**Client compatibility.** Some hosts expose only explicit `model` and `reasoning_effort` spawn overrides, without a named-agent selector. In that case, read the selected native TOML and translate `model` and `model_reasoning_effort` into the actual supported tool fields. When an override requires a minimal context fork, use it and provide a complete brief. Disclose that this compatibility path lacks native role enforcement. If the host cannot apply the requested model, report that limitation before running a degraded inherited-model workflow; never silently claim mixed models or the requested effort.

Panels use three independent contexts, one per named role. Cross-judges also get a fresh context and see only the rubric and sanitized candidate labels. Model diversity depends on the actual configured and available models; accurately label same-model or degraded panels.

Codex agents normally share the machine and filesystem. Create separate worktrees or scratch directories explicitly for writers. A prompt path does not move an agent's working directory; instruct the agent to run commands in that directory. Verify exact commit SHAs in that checkout. Cloud environments, automatic per-agent worktrees, branch selectors, fixed nesting depths, and agent-mode/readonly flags are not implied. Require read-only behavior in reviewer prompts; the host's sandbox and available MCP tools still apply.

## Tools and optional dependencies

Use the current host's shell, file-reading, patch, web, browser, and MCP discovery tools. A read-only brief does not imply that MCP access disappears. Use structured user questions only with parameters the exposed tool accepts; otherwise ask briefly in chat.

Use Codex's `$skill-creator` for skill authoring. `deslop`, `control-ui`, and `control-cli` are optional external skills, not bundled dependencies. If available, read them; otherwise review the diff directly and drive the real surface with repository harnesses or available browser/terminal tools. Record missing capabilities only when they prevent the required proof.

Use the host-provided monitoring or scheduling mechanism for recurring work. There is no assumed `/loop` command. While an active session waits, use resumable tool sessions and host wait tools, keep updates flowing, and recheck the terminal predicate after each wake. If persistent scheduling is unavailable, report that limitation rather than promising work after the session ends.

The bundled TypeScript helpers require Bun and their locked dependencies. Verify the runtime with `bun --version`; a mise shim alone is not proof that Bun can run. Use an already-installed Bun binary explicitly when the shim has no selected version, without changing global mise settings. Installation must stay within the authorized scope. The helpers' bootstrap may install dependencies into the skill's scripts directory. The PR watcher is GitHub-specific; preserve its Bugbot author IDs and GraphQL pagination fields.

## Session evidence

Use an explicit transcript/session path supplied by the host first. Local Codex CLI session files may be under `${CODEX_HOME:-~/.codex}/sessions` or `archived_sessions`. They are JSONL event streams, not one-message-per-line Cursor transcripts. Inspect `session_meta` records for the session ID and `cwd`, select only files matching the authorized workspace and time window, then read the relevant `response_item` and `event_msg` payloads. A date directory is not a workspace boundary.

Do not search or read other workspaces' message bodies to identify this workspace. Use the session listing or metadata first, and pass an explicit list of approved files to mining agents. If no accessible transcript is available, use the current conversation or a supplied digest and state the evidence limit. A missing session file is not permission to search unrelated chats.

The worktree audit uses transcript evidence only when an explicit workspace-scoped directory is passed as `PSTACK_TRANSCRIPTS_DIR`. Without that evidence it reports uncertainty and retains worktrees for review rather than marking them safe.

## Local maintenance

These are hand-installed copies, not chezmoi externals. Keep edits within the relevant `pstack-` skill directories. Leave existing skills, chezmoi configuration, and Codex configuration alone unless the user asks to change them. Preserve the MIT license.

Source: https://github.com/cursor/plugins/tree/23e4138daa01c42d4969f7a5465f82704e64f798/pstack
Codex skills: https://learn.chatgpt.com/docs/build-skills
Codex agents: https://learn.chatgpt.com/docs/agent-configuration/subagents
