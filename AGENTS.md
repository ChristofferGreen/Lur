# Lur — Agent Guide

## Todo Tracking

- Open items: [todo.md](todo.md)
- Landed items: [completed.md](completed.md)
- The coordinator owns `todo.md` and `completed.md` on `master`. Do not edit these files from feature worktrees.

## Worktree & Branch Conventions

- Worktree path: `../lur-wt/<slug>`
- Branch name: `<slug>` (e.g., `t1-gitignore-cache`)
- Default branch: `master`
- **Submodule reuse:** `external/PrimeStruct` is a git submodule. Inside a worktree, pass `PRIMESTRUCT=/Users/chrgre01/src/lur/external/PrimeStruct` (or the main checkout's submodule path) to `tools/render.sh`, `tools/install.sh`, and `primec build` rather than rebuilding PrimeStruct inside each worktree.

## Build, Test & Install Commands

- **Build PrimeStruct compiler & backends** (one-time or when the submodule updates):
  ```sh
  cmake --build external/PrimeStruct/build-release --target primec primec_ui_appkit_lib primec_ui_headless_lib primec_ui_highlight_lib
  ```
- **Build macOS app binary (`appkit` backend):**
  ```sh
  external/PrimeStruct/build-release/primec build . --option backend=appkit
  ```
- **Build & run headless SVG/PNG renders:**
  ```sh
  tools/render.sh
  ```
- **Run unit tests** (once `tests/unit/` is added):
  ```sh
  external/PrimeStruct/build-release/primec --test <test_file.prime>
  ```
- **Run full verification suite:**
  ```sh
  tools/check.sh
  ```
  Runs unit tests (`primec --test`), integration tests, headless scenario assertions, and (on macOS) the `appkit` build. Supports `PRIMESTRUCT`, `PRIMESTRUCT_BUILD`, and `--with-lint` (`primec --lint=raise` is skipped by default because it currently hangs/times out in this PrimeStruct build).
- **Bundle macOS app:**
  ```sh
  tools/bundle.sh
  ```
- **Install to `~/Applications`:**
  ```sh
  tools/install.sh
  ```
  `tools/install.sh` safely swaps `~/Applications/Lur.app` and prints a notice if Lur is currently running (quit and reopen to use the new build).
