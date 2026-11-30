# Claude Code Setup — ΑΛΙΚΑΝΤΖΑΡΟΣ

This folder is an **instruction pack**. It does not contain application code or automatically change GitHub.

## Install in the existing repository

Copy `CLAUDE.md` to the root of `healthcare-ai-thesis/`. Copy the enclosed `docs/claude/` folder to `healthcare-ai-thesis/docs/claude/`. Do not replace any existing files without inspecting differences.

From the repository root, inspect `git status`; choose an appropriate feature branch before committing the instruction files. Stage only `CLAUDE.md` and `docs/claude/`, review diff, then commit / open a PR through the normal workflow. Do not include raw datasets, secrets or model binaries.

## First Claude Code interaction

Open Claude Code **from the repository root**, then paste the contents of `docs/claude/MASTER_PROMPT.md` (or ask Claude to read and follow that path). Ask it to complete the **reconnaissance phase first** and report before major code edits. The `CLAUDE.md` file is the persistent repository instruction file.

## Notes

The instructions were based on the connected GitHub `main` branch on 2026-11-30, Alice's uploaded thesis proposal and the project discussion. Git and files may have changed; the agent must verify the live tree. No training was run while creating this instruction package.
