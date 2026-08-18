# ThreeOS File Manager Project Context

Last updated: 2026-02-25

## Project Summary
ThreeOS File Manager is a cross-platform dual-pane file manager targeting:
- macOS
- Ubuntu/Linux
- Windows

Primary goals:
- Keep core behavior consistent across platforms
- Keep packaging/install steps reliable per OS
- Avoid platform-specific regressions

## Repository Conventions
- Main app entry: `main.py`
- Core package: `filemanager/`
- Packaging scripts/specs: `packaging/`, `*.spec`
- Build outputs are generated artifacts and should not be treated as source of truth

## Current Known Focus
- Maintain cross-platform packaging stability
- Keep naming/branding consistent as `ThreeOS File Manager` where intended
- Preserve clean handoff between sessions and machines

## Environment Notes
Use the same GitHub account on all machines and keep this file in git so context is portable.

## Decisions Log
- 2026-02-20: Repository renamed to `threeos-file-manager` on GitHub and local remote verified.
- 2026-02-20: Adopted docs-based handoff workflow for cross-device continuity.
- 2026-02-20: Final naming strategy decided: use `threeosfm` as product/app/bundle/package name across platforms.
- 2026-02-20: macOS packaging flow verified with `packaging/macos/build_zip.sh` producing `dist/ThreeOSFileManager-macOS.zip`.
- 2026-02-20: Migrated legacy `notes.txt` into platform-specific guides: `docs/platforms/MACOS.md`, `docs/platforms/UBUNTU.md`, `docs/platforms/WINDOWS.md`.
- 2026-02-25: Reworked Windows first-time developer setup to start from a fresh machine (prereqs + clone + venv + run) and aligned Windows guide naming examples to `ThreeOSFileManager`.
- 2026-02-25: Completed residual non-macOS naming migration in packaging metadata (`version_info.txt`, `packaging/ubuntu/*`, and related platform docs).

## Open Questions
- Do we want one unified release naming scheme across all three OS targets?
