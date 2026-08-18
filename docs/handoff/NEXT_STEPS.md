# ThreeOS File Manager Next Steps

Last updated: 2026-02-25

Use `docs/handoff/PROJECT_CONTEXT.md` and `docs/handoff/NEXT_STEPS.md` as source of truth, summarize current state, then continue from the top open task.

Session prompt template:
- `docs/handoff/SESSION_PROMPT.md`

Platform instructions now live in:
- `docs/platforms/README.md`
- `docs/platforms/MACOS.md`
- `docs/platforms/UBUNTU.md`
- `docs/platforms/WINDOWS.md`

## Active Queue
- [x] Decide final product/binary naming strategy (`DualPaneFileManager` vs `ThreeOSFileManager`)
- [x] Verify macOS packaging flow end-to-end
- [x] Complete residual naming migration in non-macOS packaging metadata
- [ ] Verify Windows packaging flow end-to-end using current spec/workflow
- [ ] Verify Ubuntu packaging flow end-to-end
- [ ] Document one canonical release checklist for all platforms

## When Starting a New Session
1. Read `docs/handoff/PROJECT_CONTEXT.md`
2. Read this file (`docs/handoff/NEXT_STEPS.md`)
3. Pick the top unchecked item
4. Update both files before ending the session

## Handoff Notes
- Keep notes short and concrete.
- Record only decisions and actionable follow-ups.
- If a step is blocked, add blocker + required input.
- 2026-02-25: `docs/platforms/WINDOWS.md` first-time setup now starts from fresh Windows 11 (prereqs + clone + venv + dependency install + dev run).
- 2026-02-25: Completed non-macOS packaging naming migration: updated `version_info.txt`, Ubuntu build/install scripts, and Ubuntu/Windows platform docs to `ThreeOS File Manager` naming.
