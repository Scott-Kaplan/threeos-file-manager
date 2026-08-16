# VaultPane Project Context

Last updated: 2026-03-13

## Project Summary
VaultPane is a cross-platform dual-pane file manager targeting:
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
- Keep naming/branding consistent as `VaultPane` where intended
- Preserve clean handoff between sessions and machines
- Verify the remaining non-macOS packaging flows and document one canonical release checklist
- When running from Ubuntu/Linux, prioritize the Ubuntu packaging verification task first
- Validate the new in-app updater against real published GitHub release assets on each platform

## Environment Notes
Use the same GitHub account on all machines and keep this file in git so context is portable.

## Decisions Log
- 2026-02-20: Repository renamed to `VaultPane` on GitHub and local remote verified.
- 2026-02-20: Adopted docs-based handoff workflow for cross-device continuity.
- 2026-02-20: Final naming strategy decided: use `VaultPane` as product/app/bundle/package name across platforms.
- 2026-02-20: macOS packaging flow verified with `packaging/macos/build_zip.sh` producing `dist/VaultPane-macOS.zip`.
- 2026-02-20: Migrated legacy `notes.txt` into platform-specific guides: `docs/platforms/MACOS.md`, `docs/platforms/UBUNTU.md`, `docs/platforms/WINDOWS.md`.
- 2026-03-13: Added and committed the Windows PyInstaller spec workflow (`VaultPane.spec`) and allowed that file through `.gitignore`.
- 2026-03-13: Windows packaging flow verified on Windows 11 with `./.venv/Scripts/pyinstaller.exe VaultPane.spec --noconfirm --clean`, producing `dist/VaultPane/VaultPane.exe`.
- 2026-03-13: Added an app-integrated updater foundation that checks GitHub Releases, notifies the user in-app, downloads matching platform zip assets, and hands off installation to platform-specific helper scripts after app exit.

## Open Questions
- Do we want one unified release naming scheme across all three OS targets?
- What release/tagging convention should be enforced so the updater can rely on stable platform asset names every release?
