---
name: pstack-swarm
description: "Fan out N parallel workers, drain them, and return one report. Use for $pstack-swarm, 'swarm this', or parallel coverage, races, gauntlets, and exploration."
---

Read [Codex runtime conventions](../pstack-poteto-mode/references/codex-runtime.md) before using this skill. Resolve pstack skill names to their `pstack-` counterparts in the shared skills directory.


# Swarm

Fan out N parallel Codex workers. They may cover separate slices, race the same brief, or mix both. The parent waits, aggregates, and returns one report.

## Start

Open a todolist with one entry per phase before launching anything.

1. Frame
2. Fan out
3. Aggregate
4. Report

## Phase A: Frame

1. State the done predicate and the artifact or report the swarm must return.
2. Choose the shape. Partition into slices, race N workers on identical briefs, or mix both. For a race or mixed shape, declare `first pass`, `rank all`, or `best-of` before spawning.
3. Set N from the user or derive it from the shape. N is total workers, not the available agent slots.
4. Use `pstack-explorer` for swarm workers, following the runtime conventions. A requested model race names each supported native agent or explicit model arm up front.
5. Give each worker its own writable output when it writes. When workers verify or measure commits, each brief names the exact SHAs. A measurement brief also names the method (sample count, what one sample is, order). The worker records both in its result.

## Phase B: Fan out

Spawn workers as capacity permits using native Codex agent tools. Give every writer an explicit isolated worktree or scratch directory. Read-only workers may share source files. Follow the model and isolation conventions in the runtime reference.

When a worker must start from a particular branch or SHA, create its checkout at that ref explicitly and verify `HEAD` before running work.

Every brief stands alone. Include the goal, scope, exact slice or race arm, how to verify, and what to report. Reports use `PASS`, `ISSUES`, or `BLOCKED` with evidence. A worker that can prove a defect reports `ISSUES` and lists every issue it can prove, not only the first.

If a worker drops out, proceed with N-1 and note it.

## Phase C: Aggregate

Read the terminal results. Drop a result that does not record the SHAs and method its brief names, and respawn that worker once. After a second miss, record a gap. A gap does not count as a pass. For coverage, every required slice needs a result. For a race, apply the selection rule declared up front. Use first pass, rank all, or best-of. Do not paste raw worker dumps.

Keep a compact result table, one-line evidenced issues, and explicit gaps or dropouts.

## Phase D: Report

Return one consolidated in-chat report with the table, issue one-liners, gaps or dropouts, and the race rule when used.
