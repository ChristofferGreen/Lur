# Completed

<!-- Entry format: - YYYY-MM-DD (`<sha>`) — <one-line summary> -->

- 2026-12-23 (`6a52783`) — T1: Untrack `.ps/` and `tools/__pycache__` and expand `.gitignore`
- 2026-12-23 (`7b2e2a2`) — T2: Isolate `appkit` (`out/appkit/lur`) and `headless` (`out/headless/lur`) build outputs
- 2026-12-23 (`436804c`) — T3: Move demo fixtures from `test/library/` to `fixtures/library/` and update script/doc references
- 2026-12-23 (`7ba1a27`) — T6: Add 13 HTTP integration tests (`tests/integration/test_servers.py`) against `tools/serve_demo_servers.py`
- 2026-12-23 (`cf8f1e3`) — T5: Add 6-scenario headless SVG assertion suite (`tests/headless/run_scenarios.py`) and make `cairocffi` import lazy in `tools/make_demo_library.py`
- 2026-12-23 (`0009859`) — T4: Add 16 `primec --test` unit tests in `tests/unit/` (`genre_test.prime`, `text_test.prime`, `model_test.prime`)
- 2026-12-23 (`c262b8f`) — T7: Add `tools/check.sh` verification entry point and `.github/workflows/ci.yml` (`--lint=raise` opt-in via `--with-lint` due to pre-existing hang)
- 2026-12-23 (`eeabaf1`) — T8: Replace magic state/command integers with typed enums (`CommandId`, `InputFocus`, `SeekStyle`, `SeekBare`, `SeekColor`, `TimelineState`, `RequestKind`)
- 2026-12-23 (`54115ae`) — T9: Extract Plex OAuth sign-in & server probing into `src/sources/plex_auth.prime` (`PlexSignPhase`, `PlexServerCandidate`, `PlexProbeEntry`, `PlexAuthState`)
- 2026-12-23 (`c58b279`) — T10: Extract Settings window state & rendering into `src/ui/settings_view.prime` (`ChipRect`, `SettingsState`; `app.prime` -887 lines)
- 2026-12-23 (`8b92f0e`) — T11: Extract seek bar config, context menu & rendering into `src/ui/seekbar_view.prime` (`SeekBarConfig`; `app.prime` -461 lines)
- 2026-12-23 (`8ba1e80`) — T12: Extract `PlaybackQueue` into `src/domain/playback.prime` (zero UI deps, fixes shuffle `roundComplete` bug) + 6 unit tests in `tests/unit/playback_test.prime`
- 2026-12-23 (`5612070`) — T13: Extract `RatingsStore` (`src/domain/ratings.prime`) & TSV persistence (`src/domain/session.prime`) + 4 unit tests in `tests/unit/session_ratings_test.prime`
- 2026-12-23 (`39e2293`) — T14: Extract `src/sources/{types,local,plex,jellyfin}.prime` (`InFlightRequest`, `FetchJob`, `PlexShelf`, `JobQueue`; `app.prime` -340 lines)
- 2026-12-23 (`9b2b820`) — T15: Move `model`/`genre`/`text` to `src/domain/` and `draw`/`ui_types` to `src/ui/`, extract `player_view`, `playlist_view`, `sources_view`, `overlays_view`, and `input` (`app.prime` 7,859 → 3,705 lines)
- 2026-12-23 (`2b5bf742d`) — T16: Bump `external/PrimeStruct` submodule with `Channel.trySend`/`tryReceive` + `ps_ui_wake()` (`TODO-8018`) and thread-safe `ps_ui_media_artwork`/`image_{load,accent,free}` (`TODO-8020`)
- 2026-12-23 (`b1fadeb`) — T17: Offload cover loading & accent calculation to `main()`-owned artwork worker (`src/workers/artwork.prime`) over bounded channels + `ps_ui_wake()`
- 2026-12-23 (`af0c5f6`) — T18: Offload `Library.index()` to `main()`-owned indexer worker (`src/workers/indexer.prime`) with `stagingLibrary` snapshot swap + `ps_ui_wake()`
- 2026-12-23 (`dc98cb9`) — T19: Add deterministic concurrent VM tests (`tests/unit/workers_test.prime`) verified across `PRIMESTRUCT_VM_SCHEDULE_SEED=1,2,3,7,42`
- 2026-12-23 (`d7d1e9a`) — T20: Bind `NativeUi.h` via `[extern(abi="c")]` (`src/ffi/native_ui_abi.prime`) with `[thread_safe]`/`[main_thread_only]` annotations and RAII `ManagedWaveform`
- 2026-12-23 (`74c6573`) — T21: Decouple HTTP transport via `thread_safe` C FFI (`native/lur_http_{curl,fixtures}.c`, `src/ffi/http.prime`) + `main()`-owned HTTP worker (`src/workers/http_worker.prime`)
- 2026-12-23 (`7230b1e`) — T22: Store Plex/Jellyfin credentials in macOS Keychain via C FFI (`native/lur_keychain_{macos,stub}.c`, `src/ffi/keychain.prime`) with automatic migration and zeroed secret buffers
- 2026-12-23 (`1748b99`) — T23: Add macOS Now Playing & media-key support (`native/lur_now_playing_{macos.mm,stub.c}`, `src/ffi/now_playing.prime`) pushing commands through a mutex-guarded queue + `ps_ui_wake()`
- 2026-12-23 (`d1f793a`) — T24: Decompose `src/app.prime` (4,028 → 733 lines) into 9 focused modules under `src/app/` (`layout`, `playlists`, `playback`, `network`, `library_paging`, `persistence`, `plex`, `settings_controller`, `loop`); every `.prime` file in `src/` is now `<= 1,000` lines and `./tools/check.sh` passes all stages
- 2026-12-23 (`95187f1ad`) — T25: Bump `external/PrimeStruct` submodule pointer to `95187f1ad` (all new SSA optimizer passes, fast `--lint=raise`, `primec-lsp`, perf harness, Mach-O/DWARF debug info, differential fuzzer, surface-audit burn-down, parallel SSA opt/cache), enable Stage 2 `--lint=raise` by default in `tools/check.sh` (with `--no-lint` opt-out), pass all 5 `./tools/check.sh` stages, and reinstall `~/Applications/Lur.app`
- 2026-12-24 (`236ff77`) — Add persisted `playOnDoubleClick` preference with Playback card in Settings, fix singular `"1 track"` album label and read-only server playlist flash overwrite, and add headless double-click album/track scenario tests
