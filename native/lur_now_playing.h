#ifndef LUR_NOW_PLAYING_H
#define LUR_NOW_PLAYING_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

// Media key / remote command codes returned by lur_now_playing_poll_cmd().
//   0 = none
//   1 = play
//   2 = pause
//   3 = toggle
//   4 = next
//   5 = previous
//   6 = seek (associated target seconds returned by lur_now_playing_poll_seek())

// Initializes MPNowPlayingInfoCenter and registers MPRemoteCommandCenter handlers.
// Safe to call multiple times (idempotent). Must be called on the main thread.
void lur_now_playing_init(void);

// Updates the system Now Playing metadata and playback state.
// Strings may be NULL (treated as empty). Must be called on the main thread.
void lur_now_playing_update(const char *title,
                            const char *artist,
                            const char *album,
                            double duration,
                            double elapsed,
                            int32_t playing);

// Clears Now Playing metadata and sets playback state to Stopped.
// Must be called on the main thread.
void lur_now_playing_clear(void);

// Pops and returns the oldest queued media command code (0 if queue is empty).
// When returning 6 (seek), saves its target seconds for lur_now_playing_poll_seek().
// Must be called on the main thread.
int32_t lur_now_playing_poll_cmd(void);

// Returns the target seek time in seconds associated with the most recently polled
// seek command (code 6). Must be called on the main thread.
double lur_now_playing_poll_seek(void);

// Removes registered MPRemoteCommandCenter targets and clears Now Playing info.
// Safe to call multiple times. Must be called on the main thread.
void lur_now_playing_shutdown(void);

#ifdef __cplusplus
}
#endif

#endif // LUR_NOW_PLAYING_H
