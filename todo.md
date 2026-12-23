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

Uses PrimeStruct's `[extern(...)]` FFI strictly at the edges for OS and C library capabilities—with header `static_assert` ABI checks, `effects(ffi)`, RAII `[opaque handle destroy(...)]` wrappers, and explicit `thread_safe` / `main_thread_only` annotations. Never wrap OS thread creation (`pthread_create`, `std::thread`, GCD) or invoke PrimeStruct callbacks from foreign threads.

### T23 — Add macOS Now Playing & media-key support via a thin C/Obj-C++ foreign library
- **Scope:** Add a small foreign `.psa` shim integrating `MPNowPlayingInfoCenter` and `MPRemoteCommandCenter` for the `appkit` build (with a no-op stub for `headless`). Have the shim push media-key commands into a thread-safe queue and call `ps_ui_wake()` rather than invoking PrimeStruct callbacks from foreign/system threads, so `Lur` drains them cleanly in the main event loop.
- **Acceptance criteria:**
  - Now Playing metadata (title, artist, album, duration, playback state, artwork) updates macOS Control Center / Lock Screen.
  - Play/Pause, Next, Previous, and Seek media keys work via the wake queue without mutating PrimeStruct state from foreign threads.
  - Headless scenarios and `appkit` build both pass.
