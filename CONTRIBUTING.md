# Contributing to Forge

Thank you for your interest in contributing to **Forge (天工)**!

Forge is released under the [MIT License](LICENSE). By submitting a contribution, you agree that your work will be licensed under the same MIT License.

## Branching & Pull Requests

- Target your Pull Requests against the **`dev`** branch (`main` holds verified releases only).
- Keep commits focused and descriptive, and preserve clear attribution.
- Do not include build artifacts (`build/`, `bin/`, `site/dist/`), logs, or editor temporary files in your PR.

## Architecture & Boundary Invariants

Forge enforces strict modularity and standalone compilation:

1. **10-package acyclic dependency DAG**: `core` → `i18n` → `platform` → `text` → `syntax` → `search` → `tools` → `render` → `editor` → `app`. Run `python3 scripts/check_layering.py` to verify.
2. **Modular file cap**: Every `.xu` source file must remain strictly under **800 lines**.
3. **Standalone boundary**: Zero `#xuos/*` or `../xuos` references. Forge must check and build cleanly in isolation across all 10 targets.
4. **Version alignment**: Keep `xu.xun`, `manifest.xun`, and `core/primitives.xu` (`FORGE_VERSION`) in sync.

## Required Local Checks

Before opening a Pull Request, run:

```bash
python3 scripts/check_layering.py
python3 scripts/check_version.py
python3 scripts/check_git_hygiene.py
make build
make test
make smoke
make check
make verify-standalone
```

For UI or theme changes, also capture and inspect a headless screenshot (`make screenshot`).

## Code Style & Licensing

- Follow existing Xu idioms in the repository (zero-GC friendly, explicit error handling, clean helper decomposition).
- When introducing algorithms, protocols, or formal standards from papers or specifications, update [REFERENCES.md](REFERENCES.md) with accurate citations and source module mappings.
