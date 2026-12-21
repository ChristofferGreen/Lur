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
  Plex or Jellyfin) has none, and gets none invented: its bar shows the live spectrum at the handle only.
  Right-click the bar (or Control-click) to change how it looks: the waveform as Bars, Blocks, Filled, Line or None,
  mirrored about the middle or standing on the floor, the live spectrum at the handle on or off, its colour (from
  the album art, or green, amber, ice or white), time elapsed or remaining in the handle, the time under the pointer,
  and Reset to Defaults. The look is remembered.
- Ratings: five stars beside the transport buttons rate the playing track, half a star at a time (the left half of a
  star is the half). Press the rating it has to take it away. A Plex track shows the rating of your Plex account and
  a new one is sent to the server (and put back, with a red blink, if the server does not take it); the ratings of
  local and Jellyfin tracks are Lur's own, kept in `~/Library/Application Support/Lur/ratings.tsv`.
- Last.fm: beside the artist the player shows how often you have played the track ("♡ 42 plays"); the heart loves
  it on Last.fm, or takes that back. Lur tells Last.fm what is playing and sends each play once it counts as one
  (a track over 30 seconds, heard for half its length or four minutes). See "Last.fm" below.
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
  and what it needs (the music folder; a Plex server and token; a Jellyfin server and API key), and a card for Last.fm. Connect, or Return,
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

Last.fm gives every program that talks to it an API account of its own, and Lur ships with none, so you make one
(free, a minute): [last.fm/api/account/create](https://www.last.fm/api/account/create); a name is all it needs. It
shows an **API key** and a **shared secret**.

- Paste both into the Last.fm card in Sources (Settings…, ⌘,) and press **Sign in with Last.fm**. Last.fm's own page
  opens in the browser and asks whether Lur may use your account (the password is typed there, never in Lur); say
  yes and come back. Lur keeps the session Last.fm gives it beside the key and secret, in its preferences.
- Signed in, the card has a box for each source under **Send plays**: Local files, Plex, Jellyfin. Only the plays of
  a ticked source are sent to Last.fm, as "now playing" and as plays. All three are ticked to begin with. Play
  counts and the heart show for every track either way.
- A play is sent once the track counts as played by Last.fm's rule: it is longer than 30 seconds and you heard half
  of it, or four minutes. Paused time does not count. Only tracks that name their artist and title are sent; a name
  is never guessed from a file's.
- A play that cannot be sent (no network, Last.fm away) waits in `~/Library/Application Support/Lur/scrobbles.tsv`
  and goes with the next one, a minute later while music plays, or at the next launch; the card says how many wait.
  Up to 50 go in one call.
- **Sign out** forgets the session and keeps the key and secret. To take Lur's permission away for good, remove it
  under Applications in your Last.fm settings; Lur then asks you to sign in again.

## Looking at it without a Mac

PrimeStruct's headless backend draws every frame as SVG. `tools/render.sh` builds Lur against it and plays a scripted
session over the demo library in `test/library` (made by `tools/make_demo_library.py`: the twelve invented albums of
the design, as tag sidecars and covers), writing PNGs to `out/renders`:

```sh
tools/render.sh
```

The scripts that make the demo library draw its covers with `cairocffi`, and the PNGs come from `rsvg-convert`.

To try the Plex and Jellyfin sources on a Mac without a server, `tools/serve_demo_servers.py` answers as both over
real HTTP from the same fixtures and streams audio files you give it:

```sh
python3 tools/make_demo_servers.py out/fixtures test/library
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

And it stands in for Last.fm: it takes the demo API account whose key and secret are `LASTFM_KEY` and `LASTFM_SECRET` in the script,
allows the sign-in as soon as the browser opens its page, checks every signature, and prints the plays it is sent.
Lur asks it instead of Last.fm while the preference `lastfmLocalPort` names its port:

```sh
defaults write com.christoffergreen.lur lastfmLocalPort -int 18400
defaults delete com.christoffergreen.lur lastfmLocalPort    # back to Last.fm
```

![Lur playing, rendered headless](docs/renders/01-playing.png)

![The Sources window, rendered headless](docs/renders/12-sources.png)

![Choosing a server after signing in to Plex, rendered headless](docs/renders/13-plex-servers.png)
