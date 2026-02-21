# VaultPane Project Context

Last updated: 2026-02-20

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

## Environment Notes
Use the same GitHub account on all machines and keep this file in git so context is portable.

## Decisions Log
- 2026-02-20: Repository renamed to `VaultPane` on GitHub and local remote verified.
- 2026-02-20: Adopted docs-based handoff workflow for cross-device continuity.

## Open Questions
- Should binary/product naming remain `DualPaneFileManager` or be migrated to `VaultPane` everywhere?
- Do we want one unified release naming scheme across all three OS targets?
