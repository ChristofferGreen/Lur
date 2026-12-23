#import <Foundation/Foundation.h>
#import <MediaPlayer/MediaPlayer.h>

#include "lur_now_playing.h"
#include "primec/ui/NativeUi.h"

#include <mutex>

namespace {

constexpr int32_t kCmdNone = 0;
constexpr int32_t kCmdPlay = 1;
constexpr int32_t kCmdPause = 2;
constexpr int32_t kCmdToggle = 3;
constexpr int32_t kCmdNext = 4;
constexpr int32_t kCmdPrevious = 5;
constexpr int32_t kCmdSeek = 6;

constexpr size_t kQueueCapacity = 32;

struct QueuedCommand {
  int32_t cmd;
  double seekSeconds;
};

std::mutex g_queueMutex;
QueuedCommand g_queue[kQueueCapacity];
size_t g_queueHead = 0;
size_t g_queueCount = 0;

double g_lastSeekSeconds = 0.0;
bool g_initialized = false;

id g_playTarget = nil;
id g_pauseTarget = nil;
id g_toggleTarget = nil;
id g_nextTarget = nil;
id g_previousTarget = nil;
id g_seekTarget = nil;

#if !__has_feature(objc_arc)
inline id retainTarget(id target) {
  return target ? [target retain] : nil;
}
inline void releaseTarget(id &target) {
  if (target) {
    [target release];
    target = nil;
  }
}
#else
inline id retainTarget(id target) {
  return target;
}
inline void releaseTarget(id &target) {
  target = nil;
}
#endif

void pushCommand(int32_t cmd, double seekSeconds) {
  {
    std::lock_guard<std::mutex> lock(g_queueMutex);
    if (g_queueCount == kQueueCapacity) {
      // Bounded queue: drop oldest entry so recent media-key input is preserved.
      g_queueHead = (g_queueHead + 1) % kQueueCapacity;
      g_queueCount--;
    }
    const size_t tail = (g_queueHead + g_queueCount) % kQueueCapacity;
    g_queue[tail] = QueuedCommand{cmd, seekSeconds};
    g_queueCount++;
  }
  ps_ui_wake();
}

void clearQueue() {
  std::lock_guard<std::mutex> lock(g_queueMutex);
  g_queueHead = 0;
  g_queueCount = 0;
}

} // namespace

extern "C" void lur_now_playing_init(void) {
  if (g_initialized) {
    return;
  }
  @autoreleasepool {
    MPRemoteCommandCenter *cc = [MPRemoteCommandCenter sharedCommandCenter];

    cc.playCommand.enabled = YES;
    g_playTarget = retainTarget([cc.playCommand
        addTargetWithHandler:^MPRemoteCommandHandlerStatus(MPRemoteCommandEvent *event) {
          (void)event;
          pushCommand(kCmdPlay, 0.0);
          return MPRemoteCommandHandlerStatusSuccess;
        }]);

    cc.pauseCommand.enabled = YES;
    g_pauseTarget = retainTarget([cc.pauseCommand
        addTargetWithHandler:^MPRemoteCommandHandlerStatus(MPRemoteCommandEvent *event) {
          (void)event;
          pushCommand(kCmdPause, 0.0);
          return MPRemoteCommandHandlerStatusSuccess;
        }]);

    cc.togglePlayPauseCommand.enabled = YES;
    g_toggleTarget = retainTarget([cc.togglePlayPauseCommand
        addTargetWithHandler:^MPRemoteCommandHandlerStatus(MPRemoteCommandEvent *event) {
          (void)event;
          pushCommand(kCmdToggle, 0.0);
          return MPRemoteCommandHandlerStatusSuccess;
        }]);

    cc.nextTrackCommand.enabled = YES;
    g_nextTarget = retainTarget([cc.nextTrackCommand
        addTargetWithHandler:^MPRemoteCommandHandlerStatus(MPRemoteCommandEvent *event) {
          (void)event;
          pushCommand(kCmdNext, 0.0);
          return MPRemoteCommandHandlerStatusSuccess;
        }]);

    cc.previousTrackCommand.enabled = YES;
    g_previousTarget = retainTarget([cc.previousTrackCommand
        addTargetWithHandler:^MPRemoteCommandHandlerStatus(MPRemoteCommandEvent *event) {
          (void)event;
          pushCommand(kCmdPrevious, 0.0);
          return MPRemoteCommandHandlerStatusSuccess;
        }]);

    cc.changePlaybackPositionCommand.enabled = YES;
    g_seekTarget = retainTarget([cc.changePlaybackPositionCommand
        addTargetWithHandler:^MPRemoteCommandHandlerStatus(MPRemoteCommandEvent *event) {
          double seconds = 0.0;
          if ([event isKindOfClass:[MPChangePlaybackPositionCommandEvent class]]) {
            MPChangePlaybackPositionCommandEvent *posEvent =
                (MPChangePlaybackPositionCommandEvent *)event;
            seconds = posEvent.positionTime;
          }
          pushCommand(kCmdSeek, seconds);
          return MPRemoteCommandHandlerStatusSuccess;
        }]);

    g_initialized = true;
  }
}

extern "C" void lur_now_playing_update(const char *title,
                                       const char *artist,
                                       const char *album,
                                       double duration,
                                       double elapsed,
                                       int32_t playing) {
  @autoreleasepool {
    MPNowPlayingInfoCenter *center = [MPNowPlayingInfoCenter defaultCenter];
    NSMutableDictionary *info = [NSMutableDictionary dictionary];

    if (title && title[0] != '\0') {
      NSString *nsTitle = [NSString stringWithUTF8String:title];
      if (nsTitle) {
        info[MPMediaItemPropertyTitle] = nsTitle;
      }
    }
    if (artist && artist[0] != '\0') {
      NSString *nsArtist = [NSString stringWithUTF8String:artist];
      if (nsArtist) {
        info[MPMediaItemPropertyArtist] = nsArtist;
      }
    }
    if (album && album[0] != '\0') {
      NSString *nsAlbum = [NSString stringWithUTF8String:album];
      if (nsAlbum) {
        info[MPMediaItemPropertyAlbumTitle] = nsAlbum;
      }
    }

    const double safeDuration = duration >= 0.0 ? duration : 0.0;
    const double safeElapsed = elapsed >= 0.0 ? elapsed : 0.0;
    info[MPMediaItemPropertyPlaybackDuration] = @(safeDuration);
    info[MPNowPlayingInfoPropertyElapsedPlaybackTime] = @(safeElapsed);
    info[MPNowPlayingInfoPropertyPlaybackRate] = @(playing ? 1.0 : 0.0);

    center.nowPlayingInfo = info;
    if (@available(macOS 10.12.2, *)) {
      center.playbackState =
          playing ? MPNowPlayingPlaybackStatePlaying : MPNowPlayingPlaybackStatePaused;
    }
  }
}

extern "C" void lur_now_playing_clear(void) {
  @autoreleasepool {
    MPNowPlayingInfoCenter *center = [MPNowPlayingInfoCenter defaultCenter];
    center.nowPlayingInfo = nil;
    if (@available(macOS 10.12.2, *)) {
      center.playbackState = MPNowPlayingPlaybackStateStopped;
    }
  }
}

extern "C" int32_t lur_now_playing_poll_cmd(void) {
  QueuedCommand out{kCmdNone, 0.0};
  {
    std::lock_guard<std::mutex> lock(g_queueMutex);
    if (g_queueCount == 0) {
      return kCmdNone;
    }
    out = g_queue[g_queueHead];
    g_queueHead = (g_queueHead + 1) % kQueueCapacity;
    g_queueCount--;
  }
  if (out.cmd == kCmdSeek) {
    g_lastSeekSeconds = out.seekSeconds;
  }
  return out.cmd;
}

extern "C" double lur_now_playing_poll_seek(void) {
  return g_lastSeekSeconds;
}

extern "C" void lur_now_playing_shutdown(void) {
  if (g_initialized) {
    @autoreleasepool {
      MPRemoteCommandCenter *cc = [MPRemoteCommandCenter sharedCommandCenter];
      if (g_playTarget) {
        [cc.playCommand removeTarget:g_playTarget];
        releaseTarget(g_playTarget);
      }
      if (g_pauseTarget) {
        [cc.pauseCommand removeTarget:g_pauseTarget];
        releaseTarget(g_pauseTarget);
      }
      if (g_toggleTarget) {
        [cc.togglePlayPauseCommand removeTarget:g_toggleTarget];
        releaseTarget(g_toggleTarget);
      }
      if (g_nextTarget) {
        [cc.nextTrackCommand removeTarget:g_nextTarget];
        releaseTarget(g_nextTarget);
      }
      if (g_previousTarget) {
        [cc.previousTrackCommand removeTarget:g_previousTarget];
        releaseTarget(g_previousTarget);
      }
      if (g_seekTarget) {
        [cc.changePlaybackPositionCommand removeTarget:g_seekTarget];
        releaseTarget(g_seekTarget);
      }
    }
    g_initialized = false;
  }
  clearQueue();
  g_lastSeekSeconds = 0.0;
  lur_now_playing_clear();
}
