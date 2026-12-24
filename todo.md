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

*(All Phase 6 items complete — see `completed.md`.)*

## Playlist & Sources UX

- [ ] **Sources double-click behavior & playback preference:** Ensure double-clicking an individual song in Plex/Jellyfin/Local (even from a 1-track album) adds it as a single track entry (`isAlbum = false`), while double-clicking an album row (including 1-track albums) adds the entire album as a collapsible album entry (`isAlbum = true`, with singular `"1 track"` label). Add a persisted preference (exposed in Settings, defaulting to `true`) controlling whether double-clicking to add from Sources also starts playback or only appends to the current playlist.
