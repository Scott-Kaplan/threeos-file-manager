# VaultPane Next Steps

Last updated: 2026-03-13

Use `docs/PROJECT_CONTEXT.md` and `docs/NEXT_STEPS.md` as source of truth, summarize current state, then continue from the top open task.

Platform instructions now live in:
- `docs/platforms/README.md`
- `docs/platforms/MACOS.md`
- `docs/platforms/UBUNTU.md`
- `docs/platforms/WINDOWS.md`

## Active Queue
- [x] Decide final product/binary naming strategy (`DualPaneFileManager` vs `VaultPane`)
- [x] Verify macOS packaging flow end-to-end
- [x] Complete residual naming migration in non-macOS packaging metadata
- [x] Finalize/commit the Windows PyInstaller spec or generation step, then verify packaging flow end-to-end
- [ ] Verify Ubuntu packaging flow end-to-end
- [ ] Document one canonical release checklist for all platforms
- [ ] Verify the in-app updater end-to-end against a published GitHub release on each supported platform

## When Starting a New Session
1. Read `docs/PROJECT_CONTEXT.md`
2. Read this file (`docs/NEXT_STEPS.md`)
3. Pick the top unchecked item
4. Update both files before ending the session

## Handoff Notes
- Keep notes short and concrete.
- Record only decisions and actionable follow-ups.
- If a step is blocked, add blocker + required input.
- 2026-03-13: If the next session starts from Ubuntu/Linux, begin with `Verify Ubuntu packaging flow end-to-end` before any lower-priority work.
- 2026-03-13: In-app updater foundation is implemented. Remaining proof step is a real release test with GitHub-hosted zip assets for macOS, Ubuntu, and Windows.
- 2026-03-13: Auto-update currently expects platform zip assets in GitHub Releases. Windows now has `packaging/windows/build_zip.ps1` to produce `dist/VaultPane-windows.zip` for that flow.
- 2026-03-13: Added `threeosfm.spec` and unignored it in `.gitignore`, so the Windows build workflow is now repo-backed instead of local-only.
- 2026-03-13: Verified Windows packaging on Windows 11 with `./.venv/Scripts/pyinstaller.exe threeosfm.spec --noconfirm --clean`; output is `dist/VaultPane/VaultPane.exe`.
- 2026-02-25: `docs/platforms/WINDOWS.md` first-time setup now starts from fresh Windows 11 (prereqs + clone + venv + dependency install + dev run).
- 2026-02-25: Completed non-macOS packaging naming migration: updated `version_info.txt`, Ubuntu build/install scripts, and Ubuntu/Windows platform docs to `VaultPane` naming.
