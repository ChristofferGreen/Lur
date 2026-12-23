# Todo

Architecture and quality roadmap to bring Lur to a clean, modular, well-tested codebase.
Each item (`T1`–`T23`) is scoped to land cleanly in a single worktree.

## Phase 1: Repository Hygiene & Build Isolation

*(All Phase 1 items complete — see `completed.md`.)*

## Phase 2: Automated Test Architecture & CI

*(All Phase 2 items complete — see `completed.md`.)*

## Phase 3: Decompose `src/app.prime` & Strengthen Types

*(All Phase 3 items complete — see `completed.md`.)*

## Phase 4: Structured Multithreading (Static-Topology Workers)

*(All Phase 4 items complete — see `completed.md`.)*

## Phase 5: C/C++ FFI Integration (OS Capabilities at the Edges)

*(All Phase 5 items complete — see `completed.md`.)*

## Phase 6: Final Modularization & Compiler Integration

- [ ] **T25** — Bump `external/PrimeStruct` submodule pointer, enable Stage 2 `--lint=raise` by default in `tools/check.sh`, and reinstall `~/Applications/Lur.app`.
  - Depends on: fast `--lint=raise` in PrimeStruct.
  - Acceptance: `external/PrimeStruct/build-release/primec --lint=raise src/main.prime` completes cleanly; `./tools/check.sh` passes with Stage 2 lint enabled; `./tools/install.sh` installs the updated app cleanly.
