# Lur

A music player for macOS in the shape of the classic Winamp main window: large album art with visualisers, a
waveform seek bar with a glass handle, a playlist under the player, and your music sources under that. Written in
[PrimeStruct](https://github.com/ChristofferGreen/PrimeStruct); the whole window is one canvas Lur draws itself
through PrimeStruct's native UI.

## What it does

- Plays local files (your Music folder, or one you choose), **Plex** and **Jellyfin** servers. Services that keep
  their audio to their own apps (Spotify, Apple Music, YouTube Music) are not sources.
- The player: album art (with Art + spectrum, Art + halo, Oscilloscope and Spectrum analyser visualisers on the hover
  arrows), title that slides when it is too long, year, format, genre, bitrate, track number and stream type, a
  volume slider, a waveform seek bar whose handle shows the time and the live spectrum, and Shuffle, Repeat and
  Playlist toggles. Shuffle draws from a bag: every track once before it refills; Previous walks back.
- The seek bar draws the track's real waveform, read from the file. A track that cannot be read ahead (a stream from
  Plex or Jellyfin) has none, and gets none invented: its bar is a thin line with a round knob, the time played
  before it and the track's length after it, and the live spectrum small around the knob. The same menu offers
  other looks for a bar without a waveform: Filled Progress, Ruler (a tick every few seconds, a taller one every
  minute or so), Segments, or Empty (the well with only the handle).
  Right-click the bar (or Control-click) to change how it looks: the waveform as Bars, Blocks, Filled, Line or None,
  mirrored about the middle or standing on the floor, the live spectrum at the handle on or off, its colour (from
  the album art, or green, amber, ice or white), time elapsed or remaining in the handle, the time under the pointer,
  and Reset to Defaults. The look is remembered.
- Ratings: five stars beside the transport buttons rate the playing track, half a star at a time (the left half of a
  star is the half). Press the rating it has to take it away. A Plex track shows the rating of your Plex account and
  a new one is sent to the server (and put back, with a red blink, if the server does not take it); the ratings of
  local and Jellyfin tracks are Lur's own, kept in `~/Library/Application Support/Lur/ratings.tsv`. A rated track
  also shows its stars, small, on its row in the playlist.
- Genre: a track may have several (up to three are kept, and as many shown as fit). A local file's come from its
  tag, where ID3's numbers ("(17)") are turned into their names and `;` parts several. A Plex server keeps genres
  with albums and artists, not tracks, so Lur reads those lists too and a track takes its album's, or else its
  artist's. Jellyfin names them with the track. A track that names none shows the genre of its album's other tracks.
- Play counts and Last.fm, by way of Plex: Lur tells your Plex server what it plays of the server's tracks, as
  Plex's own apps do, so the server counts the play and passes it on to Last.fm if it is linked there. Beside the
  artist the player shows how often your Plex account has played the track ("42 plays"). See "Last.fm" below.
- The playlist: one playlist at a time, picked from a grid grouped by source (PLAYLIST · NAME). Entries are tracks or
  whole albums (album rows open to their tracks). The playing album's record slides out of its sleeve and turns.
  Filter field; ••• menu with New Playlist (⌘N), Rename, Duplicate and Delete. Double-click or Enter plays, Delete
  removes, the list follows playback.
- The sources panel: one section per source with its server and status, and Playlists, Albums and Artists trees with
  an A–Z range filter. Double-click a track, album or artist to add it to the shown playlist and play it, or drag it
  into the playlist. Drag the divider to resize; the arrow or a double-click tucks the panel away. The footer's
  buttons list a source in the panel or take it off the list; a source that is not listed is still on, so playlists
  keep its tracks (a source goes on and off in Settings).
- Lur starts where it stopped: the shown playlist and how far it was scrolled, the playing playlist and track with
  the position in it (shown, and played from there on Play: nothing starts by itself), the open albums and artists,
  the A–Z ranges and the scroll of the sources panel, beside the window, the volume and the switches.
- Sources (Settings…, ⌘,): a window in the player's skin with a card for each source: its switch, how it is doing,
  and what it needs (the music folder; a Plex server and token; a Jellyfin server and API key). Connect, or Return,
  tries the server at once and the card says what came of it: the server's name and what it holds, or what went wrong
  (no answer, a refused token, something else answering at that address) and what to try. Tokens are hidden until
  SHOW; Forget removes a server's details. It opens at the player's scale. Plex needs neither typed: Sign in with
  Plex finds the server and its token.
- The window scales: drag a corner or a side and the whole player grows or shrinks (0.75× to 3×); drag the top or
  bottom edge to make the playlist and sources taller or shorter. A scaling drag stops at the edge of the screen,
  giving up playlist height first. The size is remembered.

## Building

PrimeStruct is a submodule. Build its compiler and the macOS UI backend once, then build Lur with PrimeStruct's build
system:

```sh
git clone --recursive https://github.com/ChristofferGreen/Lur.git && cd Lur
cmake -S external/PrimeStruct -B external/PrimeStruct/build-release -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build external/PrimeStruct/build-release --target primec primec_ui_appkit_lib primec_ui_highlight_lib
external/PrimeStruct/build-release/primec build .
tools/bundle.sh && open out/Lur.app
```

The macOS build writes `out/appkit/lur` and the headless build writes `out/headless/lur`, so both binaries can sit
side by side without overwriting each other.

`tools/install.sh` does all of it in one step and installs the app: it builds what changed of PrimeStruct and of Lur,
makes `out/Lur.app`, and puts a copy in `~/Applications` (or the folder given) in place of the one that was there. It
is what to run when a feature is finished, so that the installed Lur is the current one:

```sh
tools/install.sh
```

The app's icon, a record sliding out of its sleeve, is drawn in `macos/icon.svg`. `tools/make_icon.sh` makes
`macos/Lur.icns` from it (with `rsvg-convert` and macOS's `iconutil`); the `.icns` is in the repository, so a build
needs neither.

The submodule follows PrimeStruct's `master`, which has the canvas, audio and HTTP parts of the native UI that Lur
draws and plays with.

Lur stores its playlists in `~/Library/Application Support/lur/playlists.tsv` and its settings in the app's
preferences.

### Plex and Jellyfin

- **Plex:** press **Sign in with Plex**. Plex's own sign-in page opens in the browser (the password is typed there,
  never in Lur); once you are through, Lur lists the servers of the account, asks which one when there are several,
  and asks all of that server's addresses at once, keeping the best that answers (on this network before from
  outside, before Plex's relay), so an address that is silent from where you are costs no wait.
  What it keeps is that address and the server's token, the same two things that can be typed by hand: the server
  address and an `X-Plex-Token`
  ([how to find it](https://support.plex.tv/articles/204059436-finding-an-authentication-token-x-plex-token/)).
  Cancel, Escape or closing the window gives a sign-in up. Plex playlists show up read-only; add music to Lur's own
  playlists.
- **Plex libraries:** a server with more than one music library shows them as a row of ticked boxes in its card, each
  with its track count. Untick one to leave it out (audiobooks, say); the choice is remembered per library.
- **Jellyfin:** the server address and an API key from the dashboard (Administration → API Keys). A key belongs to no
  user, so Lur reads the library of the first user the server lists.

An address can be typed short: `192.168.1.10` becomes `http://192.168.1.10:32400` for Plex and `…:8096` for Jellyfin
(the usual ports, added when neither `http://` nor a port is typed); a path after the host is dropped. A whole Plex link
pasted into the token field leaves just its `X-Plex-Token`. The first question to a server waits 8 seconds for an
answer.

A server's library is read 100 tracks at a time, two requests at once, album by album (so an album is whole as soon
as its tracks are here), and until a page comes short, whatever total the server names. The player stays usable
meanwhile: what has arrived can be browsed and played, the source's header says how far it is ("Reading 40%") and so does its card in
Settings. If a server feels slow or its library looks wrong, Lur can write down what it read: each answer's kind,
size and time, and for each page of a library how many tracks it brought and the total the server named (never an
address, a token or a name), in `~/Library/Application Support/Lur/trace.txt`:

```sh
defaults write com.christoffergreen.lur trace -bool true
defaults delete com.christoffergreen.lur trace    # stop
```

Local servers over plain `http://` need the app to allow local networking; the bundle's `Info.plist` sets
`NSAllowsLocalNetworking`.

### Last.fm

Lur sends nothing to Last.fm itself. A program needs an API key for that, and since 1 December 2026 Last.fm
[makes keys only for accounts with its Pro subscription](https://support.last.fm/t/api-keys-will-require-pro-from-1st-december/121030),
and answers everything but the sending of plays (play counts among it) only while the key's owner has Pro.

Plays reach Last.fm through a Plex server instead:

- While a track of your Plex server plays, Lur reports it to the server as Plex's own apps do
  ([`POST /:/timeline`](https://developer.plex.tv/pms/#tag/Timeline)): when it starts, pauses, goes on, stops or
  ends, and every ten seconds while it plays. The server then shows Lur under what is playing now and keeps the play
  in its history.
- What becomes of a play is the server's business: a server whose account is linked to Last.fm, or that runs a
  scrobbler which watches it, passes the play on. Lur cannot see whether yours does; look at your Last.fm profile
  after a track.
- The player shows the count the server keeps for your account ("42 plays"), read with the library and again after
  a track stops.
- There is nothing to set up in Lur and nothing to switch: a connected Plex server is told.
- Local files and Jellyfin tracks are not sent anywhere, and show no count.
- Lur reports only while it runs: a track that is playing when Lur quits is not reported as stopped.

## Looking at it without a Mac

PrimeStruct's headless backend draws every frame as SVG. `tools/render.sh` builds Lur against it and plays a scripted
session over the demo library in `fixtures/library` (made by `tools/make_demo_library.py`: the twelve invented albums of
the design, as tag sidecars and covers), writing PNGs to `out/renders`:

```sh
tools/render.sh
```

The scripts that make the demo library draw its covers with `cairocffi`, and the PNGs come from `rsvg-convert`.

To try the Plex and Jellyfin sources on a Mac without a server, `tools/serve_demo_servers.py` answers as both over
real HTTP from the same fixtures and streams audio files you give it:

```sh
python3 tools/make_demo_servers.py out/fixtures fixtures/library
python3 tools/serve_demo_servers.py out/fixtures ~/Music/some-album 18400
```

Then enter `127.0.0.1:18400` for both servers in Settings, with any token and key.

The same script stands in for plex.tv, to try Sign in with Plex without an account: its sign-in page signs a demo
account in as soon as the browser opens it, and the account has three servers, of which only the first answers (at
the second of its two addresses). Lur asks it instead of plex.tv while the preference `plexTvLocalPort` names its port:

```sh
defaults write com.christoffergreen.lur plexTvLocalPort -int 18400
defaults delete com.christoffergreen.lur plexTvLocalPort    # back to plex.tv
```

The Plex stand-in also takes what Lur reports of playback and prints each report. A track reported past its half
counts as played once more (the stand-in's own rule, not a real server's), which shows in the count Lur reads
afterwards. `/plex-demo/away` on its address makes it refuse reports, `/plex-demo/back` take them again.

![Lur playing, rendered headless](docs/renders/01-playing.png)

![The Sources window, rendered headless](docs/renders/12-sources.png)

![Choosing a server after signing in to Plex, rendered headless](docs/renders/13-plex-servers.png)
