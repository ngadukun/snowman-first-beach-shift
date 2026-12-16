"""Paint a snowman's first beach shift as a 1024x1024 PNG.

Scene design (drawn from scratch, stdlib only): a proud snowman in a
mint apron, bow tie, paper soda-jerk hat and flower lei works an ice
cream cart under a blazing sun. He grins and waves with a tray of cones
while sweat drops fly, his carrot nose droops, his coal buttons slide
diagonally, and a melt puddle spreads around his base. A crab customer
already holds a tiny cone. No text, no logos: the joke is all visual.
"""

import math
import os
import struct
import zlib
from pathlib import Path

W = H = 1024


def mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    def put(self, x, y, color, alpha=1.0):
        if 0 <= x < W and 0 <= y < H:
            i = (y * W + x) * 3
            if alpha >= 1.0:
                self.px[i:i + 3] = bytes(color)
            else:
                for k in range(3):
                    self.px[i + k] = round(self.px[i + k] * (1 - alpha) + color[k] * alpha)

    def vgrad(self, y0, y1, top, bottom):
        for y in range(max(0, y0), min(H, y1)):
            c = mix(top, bottom, (y - y0) / max(1, y1 - y0 - 1))
            row = bytes(c) * W
            self.px[y * W * 3:(y + 1) * W * 3] = row

    def rect(self, x0, y0, x1, y1, color, alpha=1.0):
        for y in range(max(0, int(y0)), min(H, int(y1))):
            for x in range(max(0, int(x0)), min(W, int(x1))):
                self.put(x, y, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        for y in range(max(0, int(cy - ry)), min(H, int(cy + ry) + 1)):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            half = rx * math.sqrt(max(0.0, 1 - t * t))
            for x in range(max(0, int(cx - half)), min(W, int(cx + half) + 1)):
                self.put(x, y, color, alpha)

    def circle(self, cx, cy, r, color, alpha=1.0):
        self.ellipse(cx, cy, r, r, color, alpha)

    def polygon(self, pts, color, alpha=1.0):
        ys = [p[1] for p in pts]
        for y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
            nodes = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for j in range(0, len(nodes) - 1, 2):
                for x in range(max(0, int(nodes[j])), min(W, int(nodes[j + 1]) + 1)):
                    self.put(x, y, color, alpha)

    def line(self, x1, y1, x2, y2, width, color, alpha=1.0):
        r = width / 2
        for y in range(max(0, int(min(y1, y2) - r - 1)), min(H, int(max(y1, y2) + r + 2))):
            for x in range(max(0, int(min(x1, x2) - r - 1)), min(W, int(max(x1, x2) + r + 2))):
                dx, dy = x2 - x1, y2 - y1
                t = 0 if dx == dy == 0 else max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy)))
                if math.hypot(x - (x1 + t * dx), y - (y1 + t * dy)) <= r:
                    self.put(x, y, color, alpha)

    def polyline(self, pts, width, color, alpha=1.0):
        for a, b in zip(pts, pts[1:]):
            self.line(a[0], a[1], b[0], b[1], width, color, alpha)

    def rrect(self, x0, y0, x1, y1, r, color, alpha=1.0):
        self.rect(x0 + r, y0, x1 - r, y1, color, alpha)
        self.rect(x0, y0 + r, x1, y1 - r, color, alpha)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.circle(cx, cy, r, color, alpha)

    def outlined_ellipse(self, cx, cy, rx, ry, fill, outline, grow=7):
        self.ellipse(cx, cy, rx + grow, ry + grow, outline)
        self.ellipse(cx, cy, rx, ry, fill)


# Palette
INK = (24, 62, 84)
WHITE = (255, 255, 255)
SNOW = (250, 253, 255)
SNOW_SH = (196, 226, 244)
CORAL = (255, 107, 107)
CORAL_D = (222, 72, 82)
CREAM = (255, 244, 214)
MINT = (64, 196, 178)
MINT_D = (32, 150, 142)
SUN = (255, 205, 66)
CARROT = (255, 133, 51)
BROWN = (110, 72, 44)
PINK = (255, 170, 190)


def cloud(c, cx, cy, s):
    for dx, dy, r in ((-70, 12, 42), (-25, -12, 56), (35, -6, 62), (85, 14, 40)):
        c.ellipse(cx + dx * s, cy + dy * s, r * s, r * 0.62 * s, WHITE, 0.92)


def cone(c, cx, cy, s, scoop):
    """Ice cream cone with its scoop centred near (cx, cy)."""
    c.polygon([(cx - 26 * s, cy + 18 * s), (cx + 26 * s, cy + 18 * s), (cx, cy + 92 * s)], (222, 164, 92))
    c.polyline([(cx - 18 * s, cy + 34 * s), (cx + 10 * s, cy + 62 * s)], 4 * s, (186, 124, 62))
    c.polyline([(cx + 18 * s, cy + 34 * s), (cx - 10 * s, cy + 62 * s)], 4 * s, (186, 124, 62))
    c.circle(cx, cy, 34 * s, scoop)
    c.circle(cx - 24 * s, cy + 18 * s, 20 * s, scoop)
    c.circle(cx + 24 * s, cy + 18 * s, 20 * s, scoop)
    c.ellipse(cx - 12 * s, cy - 14 * s, 13 * s, 8 * s, WHITE, 0.45)
    c.circle(cx, cy - 38 * s, 10 * s, CORAL_D)  # cherry


def flower(c, cx, cy, r, petal):
    for k in range(5):
        a = k * math.tau / 5 - math.pi / 2
        c.circle(cx + r * math.cos(a), cy + r * math.sin(a), r * 0.72, petal)
    c.circle(cx, cy, r * 0.55, SUN)


def drip(c, cx, cy, length, r=11):
    # Slim teardrop: narrow neck widening into a round bead at the tip.
    c.polygon([(cx - r * 0.55, cy), (cx + r * 0.55, cy),
               (cx + r * 0.95, cy + length * 0.82), (cx - r * 0.95, cy + length * 0.82)],
              (150, 212, 246), 0.9)
    c.circle(cx, cy + length * 0.88, r * 1.05, (150, 212, 246), 0.95)
    c.ellipse(cx - r * 0.32, cy + length * 0.6, r * 0.26, length * 0.2, WHITE, 0.75)


def paint():
    c = Canvas()
    # Sky, sea, sand
    c.vgrad(0, 430, (84, 190, 245), (196, 240, 252))
    c.vgrad(430, 660, (28, 170, 196), (94, 216, 208))
    c.vgrad(660, H, (255, 226, 160), (250, 196, 116))
    # Sun with rays, top right, beating down on the snowman
    for k in range(12):
        a = k * math.tau / 12
        c.line(880 + 108 * math.cos(a), 128 + 108 * math.sin(a),
               880 + 152 * math.cos(a), 128 + 152 * math.sin(a), 17, SUN, 0.85)
    c.circle(880, 128, 96, SUN)
    c.circle(880, 128, 82, (255, 222, 110))
    # Sun face: smug grin
    c.circle(852, 116, 9, INK); c.circle(908, 116, 9, INK)
    c.polyline([(852, 146), (880, 162), (910, 144)], 8, INK)
    c.ellipse(838, 140, 15, 9, (255, 170, 120), 0.8)
    c.ellipse(922, 140, 15, 9, (255, 170, 120), 0.8)
    cloud(c, 205, 118, 1.0)
    cloud(c, 520, 78, 0.72)
    # Gulls
    for gx, gy, s in ((330, 215, 1.0), (430, 262, 0.7), (120, 300, 0.8)):
        c.polyline([(gx - 34 * s, gy), (gx - 8 * s, gy - 16 * s), (gx, gy)], 6 * s, INK)
        c.polyline([(gx, gy), (gx + 10 * s, gy - 16 * s), (gx + 36 * s, gy - 2 * s)], 6 * s, INK)
    # Sailboat
    c.polygon([(150, 520), (235, 520), (218, 548), (166, 548)], CORAL_D)
    c.line(192, 520, 192, 448, 7, BROWN)
    c.polygon([(198, 452), (198, 514), (238, 514)], WHITE)
    c.polygon([(186, 462), (186, 514), (152, 514)], CREAM)
    # Sea sparkles and shoreline foam
    for x, y, ln in ((90, 470, 70), (330, 500, 90), (640, 470, 80), (830, 530, 100), (470, 575, 110), (120, 600, 90), (760, 610, 90)):
        c.line(x, y, x + ln, y, 8, WHITE, 0.55)
    foam = [(x, 652 + 14 * math.sin(x / 68)) for x in range(-20, 1060, 40)]
    c.polyline(foam, 22, WHITE, 0.9)
    foam2 = [(x, 688 + 12 * math.sin(x / 55 + 2)) for x in range(-20, 1060, 40)]
    c.polyline(foam2, 13, WHITE, 0.55)

    # Ground shadows
    c.ellipse(330, 928, 265, 40, (214, 154, 84), 0.55)
    c.ellipse(725, 936, 235, 42, (214, 154, 84), 0.55)

    # ---- Ice cream cart (left) ----
    # Umbrella pole + striped canopy
    c.line(330, 700, 330, 300, 13, BROWN)
    for i in range(8):
        x0 = 92 + i * 60
        col = CORAL if i % 2 == 0 else CREAM
        c.polygon([(330, 232), (x0, 352), (x0 + 60, 352)], col)
    c.polyline([(92, 352), (572, 352)], 10, INK)
    for i in range(8):  # scalloped edge
        c.ellipse(122 + i * 60, 356, 30, 17, CORAL if i % 2 == 0 else CREAM)
    c.circle(330, 226, 17, SUN)
    c.line(330, 226, 330, 244, 8, BROWN)
    # Cart body
    c.rrect(128, 640, 532, 872, 34, INK)
    c.rrect(138, 650, 522, 862, 28, CREAM)
    c.rrect(138, 650, 522, 712, 28, MINT)
    c.rect(138, 690, 522, 712, MINT)
    # Flavour tubs on top
    for i, col in enumerate((PINK, (150, 230, 180), (255, 220, 130), (190, 170, 255))):
        tx = 185 + i * 96
        c.rrect(tx - 42, 592, tx + 42, 660, 12, INK)
        c.rrect(tx - 36, 598, tx + 36, 654, 10, (226, 240, 248))
        c.ellipse(tx, 612, 34, 17, col)
        c.ellipse(tx - 12, 605, 12, 6, WHITE, 0.55)
    # Big cone sign on the cart front
    c.circle(330, 782, 74, WHITE)
    c.circle(330, 782, 74, INK, 0.0)
    c.ellipse(330, 782, 78, 78, INK, 0.12)
    cone(c, 330, 748, 0.78, PINK)
    # Stripes low on cart + wheels
    for i in range(6):
        c.rect(160 + i * 64, 838, 192 + i * 64, 862, CORAL if i % 2 == 0 else MINT)
    for wx in (205, 455):
        c.circle(wx, 892, 44, INK)
        c.circle(wx, 892, 30, (240, 248, 252))
        c.circle(wx, 892, 11, CORAL_D)
    c.line(532, 720, 592, 762, 15, BROWN)  # push handle toward snowman

    # ---- Snowman (right), brave and melting ----
    sx = 725
    # Melt puddle first, spreading wide
    c.ellipse(sx, 928, 232, 46, (150, 212, 246))
    c.ellipse(sx - 40, 918, 170, 32, (190, 232, 252))
    c.ellipse(sx - 150, 940, 52, 14, (190, 232, 252))
    c.ellipse(sx + 168, 944, 62, 15, (170, 222, 250))
    # Twig arms behind body: left holds tray, right waves high
    c.polyline([(sx - 105, 545), (sx - 215, 500), (sx - 268, 428)], 17, BROWN)
    c.polyline([(sx - 268, 428), (sx - 300, 392)], 10, BROWN)
    c.polyline([(sx - 268, 428), (sx - 238, 388)], 10, BROWN)
    c.polyline([(sx + 105, 540), (sx + 205, 455), (sx + 238, 350)], 17, BROWN)
    c.polyline([(sx + 238, 350), (sx + 205, 305)], 10, BROWN)
    c.polyline([(sx + 238, 350), (sx + 252, 298)], 10, BROWN)
    c.polyline([(sx + 238, 350), (sx + 282, 318)], 10, BROWN)
    # Base (squashed, slumping) and belly and head
    c.outlined_ellipse(sx, 792, 178, 138, SNOW, INK)
    c.ellipse(sx + 95, 850, 95, 62, SNOW_SH, 0.55)  # slump shading
    c.outlined_ellipse(sx, 580, 138, 128, SNOW, INK)
    c.outlined_ellipse(sx, 372, 116, 112, SNOW, INK)
    c.ellipse(sx - 48, 322, 42, 26, WHITE, 0.9)
    # Apron: mint bib over belly/base so the uniform reads on white snow
    c.polygon([(sx - 82, 520), (sx + 82, 520), (sx + 118, 812), (sx - 118, 812)], MINT)
    c.polyline([(sx - 82, 520), (sx - 118, 812), (sx + 118, 812), (sx + 82, 520)], 8, MINT_D)
    for i in range(-2, 3):  # apron stripes
        c.line(sx + i * 42, 540, sx + i * 52, 800, 9, WHITE, 0.35)
    c.rrect(sx - 52, 700, sx + 52, 772, 14, WHITE, 0.9)  # pocket
    c.polyline([(sx - 52, 700), (sx + 52, 700), (sx + 52, 772), (sx - 52, 772), (sx - 52, 700)], 6, MINT_D)
    cone(c, sx, 712, 0.34, PINK)  # pocket cone emblem
    # Gold trainee star badge pinned to the apron: first day on the job.
    badge = []
    for i in range(10):
        a = i * math.tau / 10 - math.pi / 2
        r = 30 if i % 2 == 0 else 13
        badge.append((sx - 72 + r * math.cos(a), 596 + r * math.sin(a)))
    c.polygon(badge, SUN)
    c.circle(sx - 72, 596, 8, CORAL_D)
    # Bow tie at the neck
    c.polygon([(sx, 486), (sx - 52, 462), (sx - 52, 512)], CORAL_D)
    c.polygon([(sx, 486), (sx + 52, 462), (sx + 52, 512)], CORAL_D)
    c.circle(sx, 487, 15, CORAL)
    # Coal buttons sliding diagonally off the apron edge: melting!
    for bx, by, r in ((sx + 96, 560, 13), (sx + 112, 622, 12), (sx + 126, 686, 11)):
        c.circle(bx, by, r, INK)
        c.circle(bx - 4, by - 4, 4, WHITE, 0.8)
    # Flower lei over the apron top
    for i in range(7):
        a = math.pi * (0.12 + 0.76 * i / 6)
        flower(c, sx + 92 * math.cos(a), 492 + 58 * math.sin(a), 17,
               (PINK, SUN, CORAL, (190, 170, 255))[i % 4])
    # Paper soda-jerk hat, tilted bravely
    c.polygon([(sx - 78, 300), (sx + 66, 268), (sx + 88, 196), (sx - 42, 224)], WHITE)
    c.polyline([(sx - 78, 300), (sx + 66, 268), (sx + 88, 196), (sx - 42, 224), (sx - 78, 300)], 7, INK)
    c.polyline([(sx - 70, 282), (sx + 72, 250)], 12, CORAL)
    cone(c, sx + 8, 222, 0.30, MINT)
    # Face: raised brows, one brave wink, big grin, drooping carrot
    c.polyline([(sx - 62, 330), (sx - 34, 318)], 9, INK)
    c.polyline([(sx + 34, 316), (sx + 64, 328)], 9, INK)
    c.circle(sx - 46, 356, 11, INK)
    c.circle(sx - 42, 352, 4, WHITE)
    c.polyline([(sx + 32, 356), (sx + 62, 352)], 9, INK)  # wink
    c.ellipse(sx - 78, 404, 24, 14, PINK, 0.85)
    c.ellipse(sx + 80, 402, 24, 14, PINK, 0.85)
    # Droopy carrot nose wilting down-left in the heat, tip nearly touching
    # the grin: the clearest "pretending not to melt" tell on the face.
    c.polygon([(sx - 14, 372), (sx + 18, 382), (sx - 66, 440)], CARROT)
    c.polyline([(sx - 14, 372), (sx - 66, 440), (sx + 18, 382)], 5, (214, 102, 34))
    c.line(sx - 26, 398, sx - 6, 402, 5, (214, 102, 34))
    c.line(sx - 42, 418, sx - 26, 422, 5, (214, 102, 34))
    # Wide brave grin under the nose
    grin = [(sx + 68 * math.cos(a), 404 + 46 * math.sin(a))
            for a in [math.radians(d) for d in range(15, 155, 10)]]
    c.polyline(grin, 10, INK)
    c.ellipse(sx + 14, 442, 24, 10, (214, 102, 116), 0.85)  # open-smile tongue
    # Sweat drops flying off + drips running down
    for dx, dy, s in ((-138, 300, 1.0), (-152, 372, 0.8), (140, 318, 0.9), (152, 402, 0.75), (-120, 452, 0.7)):
        drip(c, sx + dx, dy, 34 * s, 10 * s)
    drip(c, sx - 104, 430, 74, 12)
    drip(c, sx + 112, 452, 92, 12)
    drip(c, sx - 150, 720, 88, 13)
    drip(c, sx + 158, 700, 104, 13)
    drip(c, sx + 40, 872, 44, 12)
    # Tray of cones balanced on the left twig hand
    c.ellipse(sx - 272, 392, 92, 17, INK)
    c.ellipse(sx - 272, 386, 92, 16, (226, 240, 248))
    cone(c, sx - 322, 322, 0.62, PINK)
    cone(c, sx - 270, 306, 0.68, MINT)
    cone(c, sx - 218, 322, 0.62, (255, 220, 130))

    # ---- Crab customer with a tiny cone, bottom right ----
    cx, cy = 905, 950
    c.ellipse(cx, cy, 58, 34, CORAL)
    c.ellipse(cx, cy - 8, 44, 24, (255, 140, 130))
    for sgn in (-1, 1):
        c.line(cx + sgn * 20, cy - 26, cx + sgn * 26, cy - 52, 8, CORAL_D)
        c.circle(cx + sgn * 27, cy - 58, 13, WHITE)
        c.circle(cx + sgn * 27, cy - 58, 6, INK)
        c.circle(cx + sgn * 72, cy - 26, 24, CORAL_D)  # claw
        c.polygon([(cx + sgn * 72, cy - 26), (cx + sgn * 98, cy - 48), (cx + sgn * 88, cy - 14)], CORAL)
        for i in range(3):
            c.polyline([(cx + sgn * 48, cy + 14 + i * 8), (cx + sgn * 82, cy + 26 + i * 10)], 8, CORAL_D)
    c.polyline([(cx - 16, cy + 8), (cx, cy + 16), (cx + 16, cy + 8)], 6, INK)
    cone(c, cx - 78, cy - 92, 0.42, MINT)
    # Beach ball + starfish + bucket, bottom left
    c.circle(92, 938, 52, WHITE)
    c.polygon([(92, 938), (48, 902), (66, 972)], CORAL)
    c.polygon([(92, 938), (136, 904), (120, 976)], MINT)
    c.polygon([(92, 938), (70, 890), (116, 890)], SUN)
    c.circle(92, 938, 13, WHITE)
    star = []
    for i in range(10):
        a = i * math.tau / 10 - math.pi / 2
        r = 40 if i % 2 == 0 else 17
        star.append((520 + r * math.cos(a), 958 + r * math.sin(a)))
    c.polygon(star, (255, 160, 90))
    c.circle(520, 958, 7, CORAL_D)
    c.polygon([(596, 902), (656, 902), (646, 962), (606, 962)], CORAL)
    c.rect(592, 892, 660, 906, CORAL_D)
    c.polyline([(600, 894), (626, 862), (652, 894)], 7, INK)
    return c


def png_bytes(c):
    raw = b"".join(b"\x00" + bytes(c.px[y * W * 3:(y + 1) * W * 3]) for y in range(H))

    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    configured = os.environ.get("MAKEFUN_OUTPUT_DIR")
    target = (Path(configured) / "entry.png" if configured
              else Path(__file__).resolve().parent / "entry.png")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(png_bytes(paint()))


if __name__ == "__main__":
    main()
