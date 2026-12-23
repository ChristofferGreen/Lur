#include "lur_now_playing.h"

void lur_now_playing_init(void) {}

void lur_now_playing_update(const char *title,
                            const char *artist,
                            const char *album,
                            double duration,
                            double elapsed,
                            int32_t playing) {
  (void)title;
  (void)artist;
  (void)album;
  (void)duration;
  (void)elapsed;
  (void)playing;
}

void lur_now_playing_clear(void) {}

int32_t lur_now_playing_poll_cmd(void) {
  return 0;
}

double lur_now_playing_poll_seek(void) {
  return 0.0;
}

void lur_now_playing_shutdown(void) {}
