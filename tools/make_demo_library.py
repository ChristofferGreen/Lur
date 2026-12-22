#!/usr/bin/env python3
"""Writes the demo library Lur's headless renders play: the twelve albums of the design, as empty audio files with
`.tags` sidecars (the record ps_ui_media_tags gives), a cover.png per album drawn after the design's artwork, and a
`cover.png.accent` with the album's accent colour. The headless backend of PrimeStruct reads the sidecars instead of
decoding audio (docs/architecture/NativeUiPlan.md section 20).

    python3 tools/make_demo_library.py fixtures/library
"""

import math
import os
import sys


ALBUMS = [
    ("Low Orbit Lullabies", "Mira Sundqvist", 2024, "Ambient Pop", "FLAC", 44100, 1024, "ff8a3d",
     [("Halo Over Kiruna", 252), ("Satellite Hymn", 201), ("Weightless, Mostly", 318), ("The Long Night Shift", 274),
      ("Polar Hum", 189), ("Paper Moon Protocol", 236), ("Drift Correction", 297), ("Lullaby for Ground Control", 344)]),
    ("Concrete Gardens", "The Fennel Collective", 2019, "Indie Folk", "MP3", 44100, 320, "7fb069",
     [("Rooftop Tomatoes", 213), ("Ivy on the Overpass", 246), ("Municipal Bloom", 198),
      ("Greenhouse Effect (Live)", 305), ("Compost Disco", 262), ("Weeds Will Win", 231)]),
    ("Saltwater Static", "Juno Halvorsen", 2021, "Dream Pop", "FLAC", 48000, 2304, "2ec4b6",
     [("Low Tide Radio", 224), ("Kelp Forest Cathedral", 287), ("Undertow", 199),
      ("Lighthouse Keeper\u2019s Daughter", 265), ("Fog Signal", 178), ("Brine", 241), ("Harbor Lights at 4am", 310)]),
    ("Neon Paperweight", "Kodiak Drift", 1999, "Synthpop", "ALAC", 44100, 320, "ff2e88",
     [("Y2K Sunrise", 233), ("Dial-Up Romance", 219), ("Chrome Heart Arcade", 247), ("Screensaver Dreams", 301),
      ("Floppy Disk Love Letter", 204)]),
    ("Evening Ferry", "Ola & the Lanterns", 2016, "Chamber Folk", "AAC", 44100, 256, "f6bd60",
     [("Last Boat to Vaxholm", 229), ("Deck Chairs", 194), ("Gulls in Formation", 212), ("Archipelago Waltz", 268),
      ("Midsummer Engine Room", 247), ("Home by the Ninth Bell", 283)]),
    ("Northern Habits", "Mira Sundqvist", 2020, "Ambient Pop", "FLAC", 44100, 987, "9bd1e5",
     [("Snow on the Antenna", 238), ("Midwinter Bus", 214), ("Habit Forming", 262), ("Aurora, Probably", 301),
      ("Heated Seats", 197)]),
    ("Quiet Machines", "Kodiak Drift", 2003, "Electronica", "MP3", 44100, 256, "7b8cff",
     [("Idle Process", 276), ("Fan Noise Lullaby", 243), ("Sleep Mode", 318), ("Cold Boot", 205),
      ("Background Task", 289), ("Low Power Hymn", 334)]),
    ("Velvet Static", "Rosa Ekholm", 2022, "Soul", "FLAC", 96000, 3180, "e07a5f",
     [("Slow Burn Sunday", 247), ("Velvet Static", 231), ("Two Rooms Over", 268), ("Honey in the Wires", 215),
      ("Last Call Lullaby", 292)]),
    ("Paper Planets", "Tomo & the Satellites", 2018, "Indie Rock", "AAC", 44100, 256, "f2cc8f",
     [("Origami Orbit", 198), ("Gravity Is a Rumour", 224), ("Cardboard Rocket", 187),
      ("Mission Control (Is Asleep)", 256), ("Fold Here", 203), ("Paper Planets", 271), ("Re-entry", 240)]),
    ("Slow Bloom", "The Fennel Collective", 2023, "Indie Folk", "FLAC", 48000, 1536, "a7c957",
     [("Seedling", 176), ("Allotment No. 9", 239), ("Slow Bloom", 284), ("Wheelbarrow Waltz", 221),
      ("First Frost", 263)]),
    ("Midnight Laundromat", "Selma Aho", 2025, "Lo-fi", "MP3", 44100, 320, "c77dff",
     [("Spin Cycle", 154), ("Coins for the Dryer", 171), ("Lint", 132), ("Fluorescent", 189),
      ("Folding at 2am", 166), ("Warm Towels", 201)]),
    ("Coastline Radio", "Juno Halvorsen", 2018, "Dream Pop", "FLAC", 44100, 912, "48cae4",
     [("Shipping Forecast", 233), ("Coastline Radio", 251), ("Driftwood", 219), ("Ferry Lights", 277),
      ("Salt in the Speakers", 242)]),
]

EXTENSIONS = {"FLAC": "flac", "MP3": "mp3", "ALAC": "m4a", "AAC": "m4a"}
SIZE = 320


def rgb(hex_color):
    n = int(hex_color, 16)
    return ((n >> 16) & 255) / 255.0, ((n >> 8) & 255) / 255.0, (n & 255) / 255.0


def fill(ctx, hex_color, alpha=1.0):
    r, g, b = rgb(hex_color)
    ctx.set_source_rgba(r, g, b, alpha)


def disc(ctx, x, y, r, hex_color):
    fill(ctx, hex_color)
    ctx.arc(x * SIZE, y * SIZE, r * SIZE, 0, 2 * math.pi)
    ctx.fill()


def rect(ctx, x, y, w, h, hex_color):
    fill(ctx, hex_color)
    ctx.rectangle(x * SIZE, y * SIZE, w * SIZE, h * SIZE)
    ctx.fill()


def vertical(ctx, stops):
    import cairocffi as cairo
    gradient = cairo.LinearGradient(0, 0, 0, SIZE)
    for at, color in stops:
        gradient.add_color_stop_rgb(at, *rgb(color))
    ctx.set_source(gradient)
    ctx.paint()


def art_low_orbit(ctx):
    for i in range(20):
        rect(ctx, 0, i * 0.05, 1, 0.05, "14213d" if i % 2 == 0 else "1b2b4f")
    rect(ctx, 0, 0.66, 1, 0.34, "0b1222")
    disc(ctx, 0.5, 0.56, 0.225, "ff6b2c")
    disc(ctx, 0.5, 0.56, 0.21, "ff8a3d")
    disc(ctx, 0.78, 0.22, 0.012, "f4f1de")
    disc(ctx, 0.2, 0.3, 0.009, "f4f1de")


def art_concrete(ctx):
    rect(ctx, 0, 0, 0.5, 1, "b7af98")
    rect(ctx, 0.5, 0, 0.5, 1, "c9c2ae")
    disc(ctx, 0.7, 0.7, 0.26, "2d6a4f")
    disc(ctx, 0.3, 0.3, 0.18, "7fb069")
    fill(ctx, "e9e4d4")
    ctx.set_line_width(0.05 * SIZE)
    ctx.move_to(0, 0)
    ctx.line_to(SIZE, SIZE)
    ctx.stroke()


def art_saltwater(ctx):
    rect(ctx, 0, 0, 1, 1, "0f4c5c")
    for i in range(30, 0, -1):
        r = i * 0.087
        disc(ctx, 0.5, 1.3, r, "f4f1de")
        disc(ctx, 0.5, 1.3, r - 0.007, "1d7874" if i % 2 else "0f4c5c")
    disc(ctx, 0.74, 0.24, 0.07, "f4f1de")


def art_neon(ctx):
    cx, cy = 0.5 * SIZE, 0.45 * SIZE
    colors = ["ff2e88", "7b2ff7", "00d1ff", "ff2e88"]
    steps = 120
    for i in range(steps):
        t = i / steps
        seg = min(2, int(t * 3))
        local = t * 3 - seg
        a, b = rgb(colors[seg]), rgb(colors[seg + 1])
        ctx.set_source_rgb(*[a[j] + (b[j] - a[j]) * local for j in range(3)])
        start = math.radians(45 - 90) + t * 2 * math.pi
        ctx.move_to(cx, cy)
        ctx.arc(cx, cy, SIZE, start, start + 2 * math.pi / steps + 0.01)
        ctx.close_path()
        ctx.fill()
    import cairocffi as cairo
    shade = cairo.RadialGradient(cx, cy, 0.3 * 0.7 * SIZE, cx, cy, 0.7 * 0.75 * SIZE)
    shade.add_color_stop_rgba(0, 10 / 255, 4 / 255, 20 / 255, 0)
    shade.add_color_stop_rgba(1, 10 / 255, 4 / 255, 20 / 255, 0.85)
    ctx.set_source(shade)
    ctx.paint()
    disc(ctx, 0.5, 0.45, 0.05, "ffffff")


def art_ferry(ctx):
    rect(ctx, 0, 0, 1, 0.45, "f6bd60")
    rect(ctx, 0, 0.45, 1, 0.15, "f28482")
    rect(ctx, 0, 0.6, 1, 0.4, "355070")
    disc(ctx, 0.7, 0.4, 0.08, "fff3d6")
    rect(ctx, 0.32 - 0.36 * 0.32 / 0.64 * 0, 0.555, 0.36, 0.05, "1b1b2f")
    rect(ctx, 0.45, 0.5, 0.1, 0.06, "1b1b2f")


def art_northern(ctx):
    vertical(ctx, [(0, "22384a"), (1, "142430")])
    disc(ctx, 0.3, 0.68, 0.28, "9bd1e5")
    disc(ctx, 0.72, 0.3, 0.13, "e8f1f5")


def art_quiet(ctx):
    vertical(ctx, [(0, "0d0f20"), (1, "22264a")])
    disc(ctx, 0.5, 0.5, 0.3, "2b3170")
    for i in range(12):
        rect(ctx, i * 0.095 + 0.08, 0, 0.015, 1, "7b8cff")


def art_velvet(ctx):
    rect(ctx, 0, 0, 1, 1, "3d1f2b")
    ctx.save()
    ctx.translate(SIZE / 2, SIZE / 2)
    ctx.rotate(math.radians(160 - 90))
    for a, b, color in [(0.40, 0.47, "e07a5f"), (0.47, 0.50, "f2cc8f")]:
        fill(ctx, color)
        ctx.rectangle(-SIZE, (a - 0.5) * SIZE * 1.3, 2 * SIZE, (b - a) * SIZE * 1.3)
        ctx.fill()
    ctx.restore()


def art_paper(ctx):
    vertical(ctx, [(0, "1f2a33"), (1, "111820")])
    disc(ctx, 0.35, 0.4, 0.16, "f2cc8f")
    disc(ctx, 0.66, 0.63, 0.1, "81b29a")
    disc(ctx, 0.72, 0.24, 0.05, "e07a5f")


def art_bloom(ctx):
    rect(ctx, 0, 0, 1, 1, "1b2e1f")
    cx, cy = 0.5 * SIZE, SIZE
    for i, color in enumerate(["386641", "6a994e", "a7c957", "6a994e", "386641", "6a994e"]):
        fill(ctx, color)
        start = math.pi + i * math.pi / 6
        ctx.move_to(cx, cy)
        ctx.arc(cx, cy, SIZE * 1.2, start, start + math.pi / 6)
        ctx.close_path()
        ctx.fill()
    disc(ctx, 0.5, 1.0, 0.12, "f2e8cf")


def art_laundromat(ctx):
    vertical(ctx, [(0, "240046"), (1, "10002b")])
    rect(ctx, 0.18, 0.25, 0.64, 0.66, "e0d4f0")
    disc(ctx, 0.5, 0.56, 0.26, "3c096c")
    disc(ctx, 0.5, 0.56, 0.21, "c77dff")


def art_coastline(ctx):
    rect(ctx, 0, 0, 1, 0.3, "caf0f8")
    rect(ctx, 0, 0.3, 1, 0.22, "48cae4")
    rect(ctx, 0, 0.52, 1, 0.22, "0077b6")
    rect(ctx, 0, 0.74, 1, 0.26, "03045e")


ART = [art_low_orbit, art_concrete, art_saltwater, art_neon, art_ferry, art_northern, art_quiet, art_velvet,
       art_paper, art_bloom, art_laundromat, art_coastline]


def safe(name):
    return "".join("_" if ch in '/:\\' else ch for ch in name)


def main():
    import cairocffi as cairo
    root = sys.argv[1] if len(sys.argv) > 1 else "fixtures/library"
    for index, (title, artist, year, genre, fmt, rate, kbps, accent, tracks) in enumerate(ALBUMS):
        folder = os.path.join(root, safe(artist), safe(title))
        os.makedirs(folder, exist_ok=True)
        surface = cairo.ImageSurface(cairo.FORMAT_RGB24, SIZE, SIZE)
        ART[index](cairo.Context(surface))
        cover = os.path.join(folder, "cover.png")
        surface.write_to_png(cover)
        with open(cover + ".accent", "w") as out:
            out.write(accent + "\n")
        for number, (name, seconds) in enumerate(tracks, start=1):
            path = os.path.join(folder, "%02d - %s.%s" % (number, safe(name), EXTENSIONS[fmt]))
            open(path, "w").close()
            fields = [name, artist, title, artist, str(year), genre, str(number), str(len(tracks)), "1", str(seconds),
                      fmt, str(rate), str(kbps)]
            with open(path + ".tags", "w") as out:
                out.write("|".join(fields) + "\n")


if __name__ == "__main__":
    main()
