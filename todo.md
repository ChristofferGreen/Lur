# Todo

Architecture and quality roadmap to bring Lur to a clean, modular, well-tested codebase.
Each item (`T1`–`T23`) is scoped to land cleanly in a single worktree.

## Phase 1: Repository Hygiene & Build Isolation

### T1 — Clean up `.gitignore` and untrack build cache
- **Scope:** Untrack `.ps/` from git (`git rm -r --cached .ps`), expand `.gitignore` to cover `.ps/`, `.primec_test_scratch/`, and `**/__pycache__/`, and remove the empty `.primec_test_scratch/` directory.
- **Acceptance criteria:**
  - `git ls-files .ps` returns empty.
  - `.gitignore` contains `out/`, `.ps/`, `.primec_test_scratch/`, and `**/__pycache__/`.
  - Building with `primec build .` leaves `git status` clean.

### T2 — Isolate `appkit` and `headless` build outputs
- **Scope:** Update `make.prime`, `tools/render.sh`, `tools/bundle.sh`, and `tools/install.sh` so `backend=appkit` and `backend=headless` emit binaries to separate paths (e.g., `out/appkit/lur` and `out/headless/lur`) instead of clobbering `out/lur`.
- **Acceptance criteria:**
  - Running `tools/render.sh` followed by `tools/bundle.sh` (or vice versa) does not overwrite the other backend's binary.
  - `tools/install.sh` installs the `appkit` binary into `~/Applications/Lur.app`.
  - README build commands match the updated output paths.

### T3 — Move demo fixtures from `test/library/` to `fixtures/library/`
- **Scope:** Move `test/library/` to `fixtures/library/` so `tests/` is reserved exclusively for automated tests. Update references in `tools/render.sh`, `tools/make_demo_library.py`, `tools/make_demo_servers.py`, `tools/make_demo_state.py`, and `README.md`.
- **Acceptance criteria:**
  - `test/library/` no longer exists; `fixtures/library/` holds all demo albums/sidecars/covers.
  - `tools/render.sh` completes cleanly using `fixtures/library`.
  - No stale references to `test/library` remain in tracked scripts or docs.

## Phase 2: Automated Test Architecture & CI

### T4 — Add `primec --test` unit test suite for pure modules
- **Scope:** Create `tests/unit/` with fast VM-runnable `[test]` suites covering:
  - `tests/unit/genre_test.prime` (`src/genre.prime`: ID3 numeric codes, `;`-delimited multi-genre splitting, edge cases)
  - `tests/unit/text_test.prime` (`src/text.prime`: URL normalization, `X-Plex-Token` extraction, duration/bitrate formatting)
  - `tests/unit/model_test.prime` (`src/model.prime`: `Library.index()`, album grouping, sorting, source code/name conversions)
- **Acceptance criteria:**
  - All unit test files pass via `external/PrimeStruct/build-release/primec --test <file>`.
  - No macOS UI or network access is required to run them.

### T5 — Upgrade headless visual runner into an automated scenario & SVG-assertion suite
- **Scope:** Create `tests/headless/` that splits the monolithic 14-step script in `tools/render.sh` into independent, focused scenarios (e.g., playback, visualisers, seek looks, picker/menu, sources panel, settings & Plex server picker). Add deterministic SVG assertions (expected text labels, badges, counts) and optional golden SVG comparison. Keep `tools/render.sh` working (delegating to or complementing the suite).
- **Acceptance criteria:**
  - Each scenario runs independently against the headless binary and exits non-zero on failure.
  - Automated assertions verify rendered SVG contents (not just PNG generation).
  - Breaking a single view's coordinates does not cascade-fail unrelated scenarios.

### T6 — Add automated HTTP integration tests against `tools/serve_demo_servers.py`
- **Scope:** Create `tests/integration/test_servers.py` (or equivalent harness) launching `tools/serve_demo_servers.py` on an ephemeral port and verifying Plex/Jellyfin pagination, `/:/timeline` play reporting, and `/plex-demo/away` → `/plex-demo/back` error/retry behavior.
- **Acceptance criteria:**
  - Tests start and cleanly shut down the demo HTTP server automatically.
  - Covers happy-path pagination, play reporting, and refused-request handling.
  - Passes deterministically without requiring external accounts or internet access.

### T7 — Add `tools/check.sh` verification entry point and GitHub Actions CI
- **Scope:** Add `tools/check.sh` that runs: (1) `primec --test` across `tests/unit/`, (2) `primec --lint=raise`, (3) headless scenario tests, and (4) `appkit` build (when on macOS). Add `.github/workflows/ci.yml` invoking the check suite.
- **Acceptance criteria:**
  - Running `tools/check.sh` locally exits `0` and clearly reports each stage.
  - `.github/workflows/ci.yml` is valid YAML and mirrors `tools/check.sh`.

## Phase 3: Decompose `src/app.prime` & Strengthen Types

### T8 — Replace magic state and command integers with typed enums
- **Scope:** Introduce explicit `[enum]` types (e.g., `CommandId`, `InputFocus`, `SeekStyle`, `SeekBare`, `SeekColor`, `TimelineState`, `RequestKind`) and replace raw `i32` magic numbers across `src/main.prime` and `src/app.prime` (especially menu command IDs `1..15` / `41..64`, `focus`, `seekStyle`, `seekBare`, `seekColor`, `toldState`, and `requestKinds`).
- **Acceptance criteria:**
  - Zero colliding or undocumented raw integer codes remain for commands, focus, seek options, timeline state, or request kinds.
  - `primec --test`, headless scenarios, and `appkit` build all pass.

### T9 — Extract Plex OAuth sign-in & server probing into `src/sources/plex_auth.prime`
- **Scope:** Move Plex sign-in state and methods out of `src/app.prime` into `src/sources/plex_auth.prime` with a `PlexSignPhase` enum (`0..5`), a `PlexServerCandidate` struct (replacing parallel vectors `plexServerNames`, `plexServerNotes`, `plexServerTokens`, `plexServerLinks`), and a `PlexAuthState` struct composed onto `Lur`.
- **Acceptance criteria:**
  - All Plex sign-in/probing logic and state live in `src/sources/plex_auth.prime`.
  - Parallel server vectors are replaced by `vector<PlexServerCandidate>`.
  - Headless `13-plex-servers` scenario and `appkit` build pass.

### T10 — Extract Settings window state & rendering into `src/ui/settings_view.prime`
- **Scope:** Move the Settings window canvas/field/draft/pointer state and drawing/hit-testing logic out of `src/app.prime` into `src/ui/settings_view.prime`. Introduce `SettingsState` and `ChipRect` (replacing parallel vectors `chipX`, `chipRow`, `chipWidth`).
- **Acceptance criteria:**
  - `src/ui/settings_view.prime` owns Settings window state and rendering.
  - Parallel chip vectors are replaced by `vector<ChipRect>`.
  - Headless `12-sources` / `13-plex-servers` scenarios and `appkit` build pass.

### T11 — Extract seek bar rendering, config & context menu into `src/ui/seekbar_view.prime`
- **Scope:** Move seek bar drawing (`drawSeekBar`, `drawSeekBare`, `drawSeekThin`, `seekTop`, `seekAccent`, seek tooltip), seek menu setup/command handling, and `seekStyle`/`seekMirror`/`seekLive`/`seekColor`/`seekRemaining`/`seekTip`/`seekBare` fields into `src/ui/seekbar_view.prime` behind a `SeekBarConfig` struct.
- **Acceptance criteria:**
  - All seek bar rendering and menu logic live in `src/ui/seekbar_view.prime`.
  - Headless `07-seek-hover` scenario and `appkit` build pass.

### T12 — Extract playback queue, shuffle bag & history into `src/domain/playback.prime`
- **Scope:** Move queue management, shuffle-bag drawing, history walking, next/previous/repeat/seek/resume state transitions out of `src/app.prime` into `src/domain/playback.prime` (decoupled from `Painter` and `ps_ui_*` calls). Add `tests/unit/playback_test.prime` with parameterized property tests verifying shuffle-bag invariants (every track played once before refill, `previous` walks back cleanly, repeat behaviors).
- **Acceptance criteria:**
  - `src/domain/playback.prime` has no UI dependencies.
  - Property tests in `tests/unit/playback_test.prime` pass via `primec --test`.
  - Headless playback scenarios and `appkit` build pass.

### T13 — Extract session persistence and ratings into `src/domain/session.prime` and `src/domain/ratings.prime`
- **Scope:** Move `playlists.tsv`, `session.tsv`, and preferences serialization/deserialization into `src/domain/session.prime`, and local ratings storage + Plex rating sync logic into `src/domain/ratings.prime`. Add unit tests covering TSV round-trips and malformed lines.
- **Acceptance criteria:**
  - Pure TSV parsing/formatting functions live in `src/domain/session.prime` and `src/domain/ratings.prime`.
  - Unit tests pass via `primec --test`.
  - Headless scenarios and `appkit` build pass.

### T14 — Extract source fetchers & paged job queue into `src/sources/`
- **Scope:** Move local folder scanning (`src/sources/local.prime`), Plex pagination/genres/timeline reporting (`src/sources/plex.prime`), and Jellyfin pagination/auth (`src/sources/jellyfin.prime`) out of `src/app.prime`. Replace parallel vectors with typed structs: `InFlightRequest` (`requests`/`requestKinds`/`requestKeys`), `FetchJob` (`jobKinds`/`jobKeys`/`jobUrls`), and `PlexShelf` (`plexShelves`/`Names`/`Ids`/`Totals`/`Loaded`/`On`).
- **Acceptance criteria:**
  - No parallel request/job/shelf vectors remain on `Lur`.
  - Source modules cleanly separate HTTP/JSON parsing from UI drawing.
  - Unit, headless, and HTTP integration tests all pass.

### T15 — Split remaining UI views & input handling out of `src/app.prime`
- **Scope:** Extract remaining view and input sections into `src/ui/` modules (`player_view.prime`, `playlist_view.prime`, `sources_view.prime`, `overlays_view.prime`, `layout.prime`, `input.prime`) and move existing `src/model.prime`, `src/genre.prime`, `src/text.prime`, `src/draw.prime`, `src/ui_types.prime` into their target `domain/` / `ui/` folders.
- **Acceptance criteria:**
  - `src/app.prime` is a thin coordinator (~500 lines or less) composing subsystem structs and dispatching events.
  - `tools/check.sh` passes end-to-end (unit tests, lint, headless scenarios, `appkit` build).

## Phase 4: Structured Multithreading (Static-Topology Workers)

Follows PrimeStruct's strict lexical structured-concurrency philosophy: no escaping tasks, no dynamic spawning inside UI callbacks (no `effects(task)` on `Lur.handle()` / `Lur.draw()`), fixed workers owned by `main()`, bounded channels for backpressure, and deterministic VM tests.

### T16 — PrimeStruct runtime prerequisites for GUI structured concurrency
- **Scope:** Track and integrate the minimal PrimeStruct runtime additions needed for static-topology GUI workers (coordinated in `external/PrimeStruct`, not weakened to allow detached tasks):
  - Non-blocking `Channel<T>.trySend(value)` and `Channel<T>.tryReceive()`
  - Thread-safe `ps_ui_wake()` posting a wake event to `wait_ui_event()`
  - Optional split `Sender<T>` / `Receiver<T>` channel endpoints for compile-time ownership enforcement
  - Thread-safe pure image/artwork decoding (`decode_image`, `image_accent`, `media_artwork` returning sendable `ImageData`) separated from main-thread AppKit upload
- **Acceptance criteria:**
  - `external/PrimeStruct` submodule exposes `trySend`, `tryReceive`, `ps_ui_wake()`, and thread-safe image/artwork decoding with main-thread checks preserved on UI mutations.
  - No `Task<T>` escape rules or `effects(task)` requirements are weakened.

### T17 — Offload cover loading & accent calculation to a `main()`-owned artwork worker
- **Scope:** Spawn a single lexically-owned artwork worker in `src/main.prime` connected to `Lur` via bounded `artJobs` / `artDone` channels (`trySend` / `tryReceive` + `ps_ui_wake()`). Remove synchronous `load_image` and `media_artwork` calls from `draw()` / `loadCover()` so painting never stalls on disk I/O or decoding. Close `artJobs` and `wait()` the worker cleanly before `ps_ui_quit()`.
- **Acceptance criteria:**
  - `Lur.handle()` and `Lur.draw()` do not declare `effects(task)` and perform no synchronous cover disk probing or decoding during a paint pass.
  - The artwork worker is spawned and joined strictly in `main()` before `ps_ui_quit()`.
  - Headless artwork/playback scenarios and `appkit` build pass.

### T18 — Offload library indexing & server JSON parsing to a `main()`-owned indexer worker
- **Scope:** Spawn a single lexically-owned indexer worker in `src/main.prime` connected via bounded channels that parses Plex/Jellyfin pages and builds `Library` snapshots off the UI thread. Transfer completed snapshots via zero-copy `move` (or immutable `Arc<Library>` once available) and wake the UI event loop with `ps_ui_wake()`. Close the job channel and `wait()` the worker cleanly before `ps_ui_quit()`.
- **Acceptance criteria:**
  - `Library.index()` and bulk Plex/Jellyfin JSON parsing no longer block the AppKit UI thread.
  - `Lur.handle()` and `Lur.draw()` remain free of `effects(task)`.
  - Worker lifecycle is strictly scoped to `main()`, with headless, HTTP integration, and `appkit` builds passing.

### T19 — Add deterministic concurrent VM tests for worker protocols
- **Scope:** Add `tests/unit/workers_test.prime` exercising the artwork and indexer worker channel protocols on the PrimeStruct VM across multiple `--vm-schedule-seed` values. Verify bounded-channel backpressure, stale-generation dropping (e.g., superseded album/library requests), clean termination on channel close, and freedom from deadlocks.
- **Acceptance criteria:**
  - `tests/unit/workers_test.prime` passes deterministically under multiple `--vm-schedule-seed` values via `primec --test` / VM runner.
  - Tests cover full-channel backpressure, stale job discarding, and clean shutdown on `close()`.

## Phase 5: C/C++ FFI Integration (OS Capabilities at the Edges)

Uses PrimeStruct's `[extern(...)]` FFI strictly at the edges for OS and C library capabilities—with header `static_assert` ABI checks, `effects(ffi)`, RAII `[opaque handle destroy(...)]` wrappers, and explicit `thread_safe` / `main_thread_only` annotations. Never wrap OS thread creation (`pthread_create`, `std::thread`, GCD) or invoke PrimeStruct callbacks from foreign threads.

### T20 — Bind `NativeUi.h` via `[extern(abi="c")]` with ABI checks, threading annotations & RAII handles
- **Scope:** Coordinate with `external/PrimeStruct` to migrate `NativeUi.h` bindings from raw `[host]` declarations to `[extern(abi="c", header="primec/ui/NativeUi.h")]` with compile-time `static_assert` layout/signature checks, explicit `main_thread_only` / `thread_safe` annotations (keeping pure decode helpers off the main-thread lock), and `[opaque handle destroy(...)]` RAII handles replacing manual `.free()` calls (e.g., `Waveform`). Keep both `appkit` and `headless` backends behind the same C ABI so `src/ui/*` stays backend-agnostic.
- **Acceptance criteria:**
  - Signatures and `layout(c)` structs are ABI-checked against `NativeUi.h` at compile time.
  - Pure data/decode calls are marked `thread_safe`; window/canvas mutations remain `main_thread_only`.
  - Both `headless` scenarios and `appkit` builds pass with no direct AppKit imports in `src/ui/*`.

### T21 — Decouple HTTP transport from `ps_ui_*` via a `thread_safe` C FFI client + `main()`-owned HTTP worker
- **Scope:** Replace `ps_ui_http_*` usage with a small, synchronous, `thread_safe` C FFI HTTP client (e.g., `libcurl` or a thin C shim with `[opaque handle destroy(...)]`, `effects(ffi)`) driven by a lexically-owned PrimeStruct HTTP worker spawned in `src/main.prime` over bounded `httpJobs` / `httpDone` channels + `ps_ui_wake()`. Preserve fixture-based HTTP testing for the headless backend so `tests/headless/` and `tests/integration/` continue working without live servers.
- **Acceptance criteria:**
  - No UI callback makes foreign HTTP calls directly or registers completion callbacks on foreign/GCD threads.
  - HTTP transport is decoupled from `ps_ui_*` and owned by a single `main()`-scoped worker joined cleanly before `ps_ui_quit()`.
  - Headless fixture scenarios, HTTP integration tests, and `appkit` build all pass.

### T22 — Store Plex/Jellyfin credentials in macOS Keychain via a foreign `.psa` library
- **Scope:** Add a thin `[extern(abi="c")]` foreign library wrapper over `Security.framework` (`SecItem*`) for the `appkit` build, paired with an in-memory/no-op stub for `headless` tests. Migrate existing Plex/Jellyfin tokens and API keys out of plaintext preferences into Keychain while keeping `Lur`'s credential logic behind a safe PrimeStruct interface.
- **Acceptance criteria:**
  - New and migrated Plex tokens and Jellyfin API keys are stored in macOS Keychain rather than plaintext preferences.
  - Headless tests run cleanly against the stub without prompting macOS Keychain dialogs.
  - No `Security.framework` headers or raw `RawPointer` calls leak into `src/ui/*` or `src/domain/*`.

### T23 — Add macOS Now Playing & media-key support via a thin C/Obj-C++ foreign library
- **Scope:** Add a small foreign `.psa` shim integrating `MPNowPlayingInfoCenter` and `MPRemoteCommandCenter` for the `appkit` build (with a no-op stub for `headless`). Have the shim push media-key commands into a thread-safe queue and call `ps_ui_wake()` rather than invoking PrimeStruct callbacks from foreign/system threads, so `Lur` drains them cleanly in the main event loop.
- **Acceptance criteria:**
  - Now Playing metadata (title, artist, album, duration, playback state, artwork) updates macOS Control Center / Lock Screen.
  - Play/Pause, Next, Previous, and Seek media keys work via the wake queue without mutating PrimeStruct state from foreign threads.
  - Headless scenarios and `appkit` build both pass.
