#!/usr/bin/env python3
"""Generate Past Echos' mod menu icon: a weathered stone brick house on a
grassy hill at night, still mostly standing, and the ghost of the part it lost.

The house is whole but old, the way the mod weathers a build it brings into a
new world: its bricks cracked and mossy, a spruce door, one window still
glazed and the other's glass gone, a block fallen into the grass. Its roof has
caved in at the near corner and the top of the wall under it is gone. Only that
missing corner is drawn as a pale cyan echo in place, see-through and edged in
light, so the ghost fills in what the ruin lost rather than standing over all
of it. The night sky is there so the echo glows rather than fading into a pale
one.

The scene is a handful of blocks rendered isometrically with a depth buffer,
seen the way a Minecraft inventory block is drawn. Every face is a vanilla
texture laid at 1:1 (one texture pixel to one icon pixel), sheared to the view,
never resampled or smoothed; faces are lit top, left and right like the game's
own block icons.

Pure stdlib PNG reader and writer (zlib + struct) so it runs without Pillow,
the same script generated art approach as the rest of the suite.
Deterministic: re-running produces identical bytes. Source pixels are read
straight out of the vanilla Minecraft jar.

Usage: python3 generate_icon.py [path/to/minecraft.jar]
"""

import glob
import os
import struct
import sys
import zipfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "src/main/resources/assets/past-echos-justfatlard/icon.png")

_JAR = None


def minecraft_version():
    """The version this mod targets, so the icon is cut from the same jar the
    mod is built against rather than whatever happens to be cached."""
    path = os.path.join(HERE, "gradle.properties")
    if not os.path.exists(path):
        return None
    for line in open(path):
        key, sep, value = line.partition("=")
        if sep and key.strip() == "minecraft_version":
            return value.strip()
    return None


def find_jar():
    """Loom caches the remapped Minecraft jars after a build; that is where the
    vanilla art comes from. Override with an argument or $MINECRAFT_JAR."""
    global _JAR
    if _JAR:
        return _JAR
    if len(sys.argv) > 1:
        _JAR = sys.argv[1]
        return _JAR
    if os.environ.get("MINECRAFT_JAR"):
        _JAR = os.environ["MINECRAFT_JAR"]
        return _JAR
    cache = os.path.expanduser("~/.gradle/caches/fabric-loom")
    names = ("minecraft-merged.jar", "minecraft-client.jar")
    found = []
    version = minecraft_version()
    if version:
        for name in names:
            found += glob.glob(os.path.join(cache, version, name))
    if not found:
        for name in names:
            found += glob.glob(os.path.join(cache, "*", name))
    if not found:
        sys.exit("no cached Minecraft jar found: build the mod once, "
                 "or pass a jar path as the first argument")
    _JAR = max(found, key=os.path.getmtime)
    return _JAR


def vanilla(name):
    """Read assets/minecraft/textures/<name> out of the vanilla jar."""
    with zipfile.ZipFile(find_jar()) as jar:
        return decode_png(jar.read("assets/minecraft/textures/" + name))


def decode_png(data):
    """Minimal PNG reader: no interlacing, every colour type and bit depth
    vanilla actually ships. Returns rows of RGBA tuples."""
    pos = 8
    idat = b""
    width = height = depth = ctype = None
    palette = trns = None
    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        tag = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if tag == b"IHDR":
            width, height, depth, ctype, _, _, interlace = struct.unpack(">IIBBBBB", body)
            assert interlace == 0, "interlaced PNG not supported"
        elif tag == b"PLTE":
            palette = body
        elif tag == b"tRNS":
            trns = body
        elif tag == b"IDAT":
            idat += body
        elif tag == b"IEND":
            break

    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ctype]
    stride = (width * channels * depth + 7) // 8
    step = max(1, (channels * depth) // 8)
    raw = zlib.decompress(idat)
    out = bytearray(stride * height)
    prev = bytearray(stride)
    p = 0
    for y in range(height):
        filt = raw[p]
        p += 1
        line = bytearray(raw[p:p + stride])
        p += stride
        if filt == 1:
            for i in range(step, stride):
                line[i] = (line[i] + line[i - step]) & 0xFF
        elif filt == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif filt == 3:
            for i in range(stride):
                a = line[i - step] if i >= step else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 0xFF
        elif filt == 4:
            for i in range(stride):
                a = line[i - step] if i >= step else 0
                b = prev[i]
                c = prev[i - step] if i >= step else 0
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 0xFF
        out[y * stride:(y + 1) * stride] = line
        prev = line

    pixels = []
    if depth < 8:
        per = 8 // depth
        mask = (1 << depth) - 1
        for y in range(height):
            base = y * stride
            row = []
            for x in range(width):
                i = x * channels
                value = (out[base + i // per] >> (8 - depth * (i % per + 1))) & mask
                if ctype == 3:
                    r, g, b = palette[value * 3:value * 3 + 3]
                    a = trns[value] if trns and value < len(trns) else 255
                    row.append((r, g, b, a))
                else:
                    v = value * 255 // mask
                    row.append((v, v, v, 255))
            pixels.append(row)
        return pixels

    for y in range(height):
        base = y * stride
        row = []
        for x in range(width):
            i = base + x * channels
            if ctype == 6:
                row.append(tuple(out[i:i + 4]))
            elif ctype == 2:
                row.append((out[i], out[i + 1], out[i + 2], 255))
            elif ctype == 4:
                row.append((out[i], out[i], out[i], out[i + 1]))
            elif ctype == 0:
                row.append((out[i], out[i], out[i], 255))
            else:
                r, g, b = palette[out[i] * 3:out[i] * 3 + 3]
                a = trns[out[i]] if trns and out[i] < len(trns) else 255
                row.append((r, g, b, a))
        pixels.append(row)
    return pixels


def write_png(path, pixels):
    """pixels: rows of RGBA tuples."""
    height = len(pixels)
    width = len(pixels[0])
    raw = b"".join(b"\x00" + b"".join(bytes(px) for px in row) for row in pixels)

    def chunk(tag, body):
        c = tag + body
        return struct.pack(">I", len(body)) + c + struct.pack(">I", zlib.crc32(c))

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    print("wrote %s (%dx%d)" % (path, width, height))


def shade(px, factor):
    return (min(255, int(px[0] * factor)), min(255, int(px[1] * factor)),
            min(255, int(px[2] * factor)), px[3])



def tint(px, colour):
    return (px[0] * colour[0] // 255, px[1] * colour[1] // 255,
            px[2] * colour[2] // 255, px[3])




SIZE = 128
SKY = (0x1E, 0x2A, 0x4A, 0xFF)
RIM = (0x16, 0x17, 0x1C, 0xFF)
GRASS_TINT = (0x91, 0xBD, 0x59)
TOP, LEFT, RIGHT = 1.0, 0.82, 0.6
B = 16  # one block, in icon pixels: every texture is laid at 1:1


class Canvas:
    """A 128px square in the isometric view of a Minecraft inventory block: x
    runs down to the right, z down to the left, y up, one unit to a screen
    pixel. Faces are vanilla textures laid at 1:1, sheared to the view but
    never resampled; a depth buffer sorts what hides what. Each pixel also
    remembers which face of which box it came from, so a ghost can be edged."""

    def __init__(self, ox, oy):
        self.ox, self.oy = ox, oy
        self.px = [[SKY] * SIZE for _ in range(SIZE)]
        self.depth = [[None] * SIZE for _ in range(SIZE)]
        self.face_id = [[None] * SIZE for _ in range(SIZE)]
        self.boxes = 0

    def put(self, sx, sy, d, colour, fid):
        if 0 <= sx < SIZE and 0 <= sy < SIZE and colour[3]:
            if self.depth[sy][sx] is None or d >= self.depth[sy][sx]:
                self.depth[sy][sx] = d
                self.px[sy][sx] = colour
                self.face_id[sy][sx] = fid

    def box(self, x0, y0, z0, w, h, d, left, right=None, top=None):
        """A solid box from (x0, y0, z0), w along x, h up, d along z. left is
        the texture of the face toward +z, right toward +x."""
        right = right or left
        top = top or left
        self.boxes += 1
        n = self.boxes
        x1, y1, z1 = x0 + w, y0 + h, z0 + d
        xs = [x - z for x in (x0, x1) for z in (z0, z1)]
        ys = [(x + z) / 2 - y for x in (x0, x1) for z in (z0, z1) for y in (y0, y1)]
        for sy in range(int(min(ys)) + self.oy - 1, int(max(ys)) + self.oy + 2):
            for sx in range(min(xs) + self.ox - 1, max(xs) + self.ox + 1):
                X = sx - self.ox + 0.5
                Y = sy - self.oy + 0.5
                s = 2 * (Y + y1)
                x, z = (s + X) / 2, (s - X) / 2
                if x0 <= x < x1 and z0 <= z < z1:
                    self.face(sx, sy, x + y1 + z, top, int(x), int(z), TOP, (n, 0))
                    continue
                z = x1 - X
                y = (x1 + z) / 2 - Y
                if z0 <= z < z1 and y0 <= y < y1:
                    self.face(sx, sy, x1 + y + z, right, int(z1 - z), int(y1 - y), RIGHT, (n, 1))
                    continue
                x = X + z1
                y = (x + z1) / 2 - Y
                if x0 <= x < x1 and y0 <= y < y1:
                    self.face(sx, sy, x + y + z1, left, int(x - x0), int(y1 - y), LEFT, (n, 2))

    def face(self, sx, sy, d, tex, u, v, light, fid):
        c = shade(tex[v % len(tex)][u % len(tex[0])], light)
        self.put(sx, sy, d, c, fid)

    def drawn(self, x, y):
        return 0 <= x < SIZE and 0 <= y < SIZE and self.depth[y][x] is not None


def lay_ghost(c, g, base):
    """Lay the ghost canvas g over the solid canvas c: a pale, see-through
    copy of the lost house, drawn only where it stands in front of what is
    still there, edged in a brighter line wherever one of its faces ends."""
    out = [row[:] for row in base]
    for y in range(SIZE):
        for x in range(SIZE):
            gd = g.depth[y][x]
            if gd is None:
                continue
            cd = c.depth[y][x]
            if cd is not None and cd >= gd:
                continue
            fid = g.face_id[y][x]
            edge = any(not g.drawn(x + dx, y + dy) or g.face_id[y + dy][x + dx][1] != fid[1]
                       or abs(g.depth[y + dy][x + dx] - gd) > 3
                       for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)))
            under = out[y][x]
            if edge:
                out[y][x] = GHOST_EDGE
                continue
            p = g.px[y][x]
            lum = (p[0] * 3 + p[1] * 6 + p[2]) // 10
            ghost = tuple(min(255, GHOST_BASE[i] + lum * GHOST_TINT[i] // 255) for i in range(3))
            a = GHOST_ALPHA
            out[y][x] = tuple((ghost[i] * a + under[i] * (255 - a)) // 255 for i in range(3)) + (255,)
    return out


def rim(c, px):
    out = [row[:] for row in px]
    for y in range(SIZE):
        for x in range(SIZE):
            if c.depth[y][x] is not None:
                continue
            if any(c.drawn(x + dx, y + dy) for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1))):
                out[y][x] = RIM
    return out


GHOST_BASE = (90, 170, 190)
GHOST_TINT = (140, 90, 70)
GHOST_ALPHA = 140
GHOST_EDGE = (190, 255, 250, 255)

WALL_H = 3
WEATHERED = ["stone_bricks", "mossy_stone_bricks", "cracked_stone_bricks",
             "stone_bricks", "cracked_stone_bricks", "mossy_stone_bricks",
             "stone_bricks", "mossy_cobblestone"]
# The dark inside of the house, seen through the doorway, windows and the hole.
INTERIOR = [[(0x14, 0x14, 0x1A, 0xFF)] * 16 for _ in range(16)]
# Wall blocks of a 3x3 house, (x, z, height) in blocks.
GLAZED = {(0, 2, 1)}            # a window with its glass still in
EMPTY = {(2, 1, 1)}             # a window whose glass is gone
DOORWAY = {(1, 2, 0), (1, 2, 1)}
GONE_WALL = {(2, 2, 2), (2, 1, 2)}  # the top of the near corner


def gone_roof(layer, a, b):
    """The roof is three stepped layers of half-block cells; the cells over
    the near corner have fallen in."""
    return a >= 4 and layer * 8 + b * 8 >= 24


def textures():
    t = {n: vanilla("block/%s.png" % n) for n in (
        "stone_bricks", "mossy_stone_bricks", "cracked_stone_bricks", "mossy_cobblestone",
        "grass_block_side", "grass_block_top", "spruce_planks", "glass",
        "spruce_door_top", "spruce_door_bottom")}
    t["grass_top"] = [[tint(p, GRASS_TINT) for p in row] for row in t["grass_block_top"]]
    return t


def build_icon():
    t = textures()
    c = Canvas(64, 74)
    g = Canvas(c.ox, c.oy)
    c.box(-B, -3 * B, -B, 5 * B, 3 * B, 5 * B, t["grass_block_side"], top=t["grass_top"])
    c.box(2, 0, 2, 3 * B - 4, 3 * B - 2, 3 * B - 6, INTERIOR)
    for i in range(3):
        for k in range(3):
            if (i, k) == (1, 1):
                continue
            for j in range(WALL_H):
                if (i, k, j) in DOORWAY or (i, k, j) in EMPTY:
                    continue
                if (i, k, j) in GLAZED:
                    c.box(i * B, j * B, k * B, B, B, B, t["glass"])
                    continue
                tex = t[WEATHERED[(i * 7 + k * 3 + j * 5) % len(WEATHERED)]]
                (g if (i, k, j) in GONE_WALL else c).box(i * B, j * B, k * B, B, B, B, tex)
    c.box(B, B, 2 * B + 10, B, B, 3, t["spruce_door_top"], top=INTERIOR)
    c.box(B, 0, 2 * B + 10, B, B, 3, t["spruce_door_bottom"], top=INTERIOR)
    # a stepped spruce roof, eaves out half a block, laid in half-block cells
    for n in range(3):
        for a in range(7):
            for b in range(7 - 2 * n):
                x, z = -4 + a * 8, -4 + n * 8 + b * 8
                (g if gone_roof(n, a, b) else c).box(
                    x, WALL_H * B + n * 8, z, 8, 8, 8, t["spruce_planks"])
    c.box(3 * B + 3, 0, 2 * B + 2, B, B, B, t["mossy_cobblestone"])
    return lay_ghost(c, g, rim(c, c.px))


if __name__ == "__main__":
    write_png(OUT, build_icon())
