#!/usr/bin/env python3
"""THE WORLD TODAY - front page for Thursday 26 November 2026.
Pure Python 3.13 stdlib. Deterministic: no network, no clock, no randomness.
Draws a 1024x1024 newspaper front page and writes /output/entry.png
(or $MAKEFUN_OUTPUT_DIR/entry.png). PNG, at most 1 MiB.
"""
import os
import struct
import zlib

W, H = 1024, 1024
PAPER = (253, 251, 246)
INK = (17, 17, 17)
RED = (179, 39, 30)
GREY = (96, 96, 96)
LAND = (178, 201, 215)
SEA = (233, 240, 243)
PIN = (192, 57, 43)
WHITE = (255, 255, 255)

px = bytearray(bytes(PAPER) * (W * H))


def setp(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        o = (y * W + x) * 3
        px[o], px[o + 1], px[o + 2] = c


def fill_rect(x, y, w, h, c):
    x0 = max(0, x)
    y0 = max(0, y)
    x1 = min(W, x + w)
    y1 = min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    row = bytes(c) * (x1 - x0)
    for yy in range(y0, y1):
        o = (yy * W + x0) * 3
        px[o:o + len(row)] = row


def circle(cx, cy, r, c):
    for dy in range(-r, r + 1):
        dx = int((r * r - dy * dy) ** 0.5)
        for x in range(cx - dx, cx + dx + 1):
            setp(x, cy + dy, c)


def polyfill(pts, c):
    ys = [p[1] for p in pts]
    n = len(pts)
    for y in range(min(ys), max(ys) + 1):
        xs = []
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            for x in range(int(xs[i]), int(xs[i + 1]) + 1):
                setp(x, y, c)


# 5x7 bitmap font, uppercase only. '#' = ink.
GLYPHS = {
    'A': (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'B': ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    'C': (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    'D': ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    'E': ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    'F': ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    'G': (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    'H': ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'I': (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    'J': ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    'K': ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    'L': ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    'M': ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    'N': ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    'O': (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    'P': ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    'Q': (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    'R': ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    'S': (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    'T': ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    'U': ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    'V': ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    'W': ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    'X': ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    'Y': ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    'Z': ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    '0': (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    '1': ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    '2': (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    '3': ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    '4': ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    '5': ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    '6': (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    '7': ("#####", "....#", "...#.", "...#.", "..#..", "..#..", "..#.."),
    '8': (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    '9': (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    ' ': (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    '.': (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ',': (".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    '-': (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    "'": ("..#..", "..#..", ".....", ".....", ".....", ".....", "....."),
    '!': ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    '?': (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    '%': ("#...#", "#..#.", "...#.", "..#..", ".#...", "#..#.", "#...#"),
    '$': ("..#..", ".####", "#.#.#", ".#...", "..###", "#.#.#", ".##.."),
    '&': (".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"),
    '(': ("...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."),
    ')': (".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."),
    '/': ("....#", "...#.", "...#.", "..#..", ".#...", "#....", "#...."),
    '+': (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    '=': (".....", ".....", "#####", ".....", "#####", ".....", "....."),
}


def draw_text(x, y, s, sc, c):
    cx = x
    for ch in s:
        g = GLYPHS.get(ch)
        if g is not None:
            for r in range(7):
                row = g[r]
                for col in range(5):
                    if row[col] == '#':
                        fill_rect(cx + col * sc, y + r * sc, sc, sc, c)
        cx += 6 * sc
    return cx


def tw(s, sc):
    return len(s) * 6 * sc - sc if s else 0


def center(y, s, sc, c):
    draw_text((W - tw(s, sc)) // 2, y, s, sc, c)


def wrap(s, maxch):
    lines = []
    cur = ''
    for wd in s.split():
        t = (cur + ' ' + wd).strip()
        if len(t) <= maxch:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


# --- world map (equirectangular, lon -180..180, lat 85..-60) ---
MAP_X0, MAP_Y0, MAP_X1, MAP_Y1 = 36, 322, 988, 540


def proj(lon, lat):
    x = MAP_X0 + (lon + 180) / 360 * (MAP_X1 - MAP_X0)
    y = MAP_Y0 + (85 - lat) / 145 * (MAP_Y1 - MAP_Y0)
    return int(x), int(y)


CONTINENTS = [
    # North America
    [(-168, 66), (-140, 70), (-120, 72), (-95, 80), (-75, 73), (-60, 60),
     (-55, 47), (-70, 42), (-75, 35), (-80, 25), (-90, 20), (-97, 16),
     (-105, 20), (-115, 28), (-125, 40), (-125, 49), (-140, 60), (-165, 60)],
    # South America
    [(-80, 10), (-60, 8), (-50, 0), (-40, -5), (-35, -10), (-40, -20),
     (-48, -28), (-58, -35), (-65, -41), (-70, -50), (-73, -53),
     (-70, -30), (-70, -18), (-80, -5)],
    # Europe
    [(-10, 36), (-9, 43), (-2, 48), (0, 51), (5, 58), (10, 58), (18, 56),
     (21, 55), (24, 60), (30, 60), (30, 70), (20, 70), (10, 70), (5, 60),
     (-5, 58), (-10, 50)],
    # Africa
    [(-17, 15), (-10, 30), (0, 36), (10, 37), (20, 32), (32, 31), (35, 28),
     (43, 12), (51, 11), (48, 0), (40, -10), (35, -20), (32, -29),
     (25, -34), (18, -35), (12, -18), (9, 4), (-8, 4)],
    # Asia
    [(30, 70), (40, 68), (60, 70), (80, 73), (100, 76), (120, 73),
     (140, 72), (160, 70), (178, 66), (170, 60), (162, 56), (158, 52),
     (142, 50), (140, 40), (130, 35), (127, 38), (122, 30), (120, 25),
     (110, 20), (105, 10), (100, 8), (95, 15), (90, 22), (80, 15),
     (75, 8), (70, 22), (60, 25), (55, 26), (50, 29), (48, 30),
     (40, 32), (35, 36)],
    # Australia
    [(113, -22), (114, -30), (115, -35), (120, -34), (130, -32), (137, -35),
     (140, -38), (145, -38), (150, -37), (153, -27), (150, -22), (146, -19),
     (142, -11), (136, -12), (132, -11), (126, -14), (122, -17), (118, -20)],
]

PINS = [
    (1, -77, 39), (2, 31, 30), (3, 48, 26), (4, 43, 55), (5, 126, 39),
    (6, 105, 35), (7, 4, 51), (8, 107, -6), (9, 151, -34),
]

# (headline, deck) - 15 numbered stories
STORIES = [
    ("US HITS 14 NATIONS WITH NEW TARIFFS",
     "DUTIES OF UP TO 40% ON CHINA, THE EU, JAPAN AND INDIA, ANNOUNCED ON THE EVE OF THANKSGIVING."),
    ("CAIRO TANKER FIRE KILLS AT LEAST 31",
     "A FUEL TANKER OVERTURNED AND BURST INTO FLAMES ON THE CAPITAL'S RING ROAD; 21 HURT."),
    ("HOUTHIS STRIKE SAUDI OIL REFINERY",
     "YEMEN'S HOUTHIS CLAIM ATTACKS ON SAUDI PORTS AND THE RAS TANURA REFINERY."),
    ("UKRAINE HITS 5 JETS AT RUSSIAN BASE",
     "KYIV SAYS THREE MIG-31S AND TWO SU-34S WERE DAMAGED AT SAVASLEYKA AIRFIELD."),
    ("KIM ORDERS MORE TACTICAL NUKES",
     "KIM JONG UN CALLS FOR TACTICAL NUCLEAR WEAPONS ACROSS MULTIPLE DOMAINS, KCNA SAYS."),
    ("FIRST PAKISTANI IN SPACE",
     "MUHAMMAD ZEESHAN ALI JOINS THE SHENZHOU-24 CREW ABOARD CHINA'S TIANGONG STATION."),
    ("EU SPLIT OVER 45BN UKRAINE LOAN",
     "LEADERS MEET IN BRUSSELS TO BRIDGE DIVISIONS OVER THE 2027 LOAN AND EU BUDGET."),
    ("13 MINERS TRAPPED IN JAVA FLOOD",
     "RESCUERS RACE TO REACH MINERS IN A FLOODED ILLEGAL GOLD MINE NEAR BOGOR."),
    ("AUSTRALIA SENATOR JOINS FAR RIGHT",
     "SENATOR JOINS THE EXTREME RIGHT AHEAD OF A CRUCIAL STATE POLL."),
    ("NASDAQ NEARS BEAR MARKET",
     "AI STOCKS KEEP FALLING; WALL STREET ENDS MIXED AHEAD OF THE HOLIDAY."),
    ("GAZA STRIKE KILLS HAMAS SECURITY CHIEF",
     "ISRAELI STRIKES IN GAZA KILL A HAMAS SECURITY CHIEF, REPORTS SAY."),
    ("ECUADOR IN TALKS WITH WASHINGTON",
     "MINISTER SAYS TALKS FOCUS ON REVIEWING US OPERATIONS IN THE COUNTRY."),
    ("MISS UNIVERSE - JENNIFER BARRETO WINS",
     "BARRETO TAKES THE CROWN AT MISS UNIVERSE 2026."),
    ("LIVERPOOL WIN 3-0 AT CLUB BRUGGE",
     "CHAMPIONS LEAGUE - REDS CRUISE TO A 3-0 WIN IN BELGIUM."),
    ("MACY'S PARADE DELAYED BY STORMS",
     "THE ICONIC PARADE MOVES TO SATURDAY AS SEVERE WEATHER HITS BOTH US COASTS."),
]

ALSO = [
    "LONDON TUBE STRIKE DISRUPTS THURSDAY AND FRIDAY",
    "SPAIN VOTES SUNDAY IN SNAP ELECTION",
    "SECOND JUDGE BLOCKS TRUMP BIRTHRIGHT ORDER",
    "MURMANSK GOVERNOR HELD IN CORRUPTION PROBE",
    "KENYAN CULT LEADER CONVICTED AGAIN",
    "SPACEX WINS NOD FOR A MILLION SATELLITES",
]


def rule(y, h=2):
    fill_rect(36, y, 952, h, INK)


def draw():
    # masthead
    rule(20, 3)
    center(34, "THE WORLD TODAY", 7, INK)
    center(94, "THURSDAY, 26 NOVEMBER 2026 - 21 STORIES - 6 CONTINENTS", 2, INK)
    rule(114, 2)
    # hero
    center(128, "WASHINGTON - TRADE WAR", 2, RED)
    center(152, "TRUMP'S THANKSGIVING", 6, INK)
    center(198, "TARIFFS HIT 14 NATIONS", 6, INK)
    center(250, "US PROPOSES NEW DUTIES OF UP TO 40% ON CHINA, THE EU, JAPAN AND INDIA", 2, INK)
    center(270, "ON THE EVE OF THANKSGIVING - MARKETS FALL AS THE AI SELL-OFF DEEPENS", 2, GREY)
    rule(294, 2)
    # map
    center(304, "THE DAY ON THE MAP", 2, INK)
    fill_rect(MAP_X0, MAP_Y0, MAP_X1 - MAP_X0, MAP_Y1 - MAP_Y0, SEA)
    for cont in CONTINENTS:
        polyfill([proj(lon, lat) for lon, lat in cont], LAND)
    fill_rect(MAP_X0, MAP_Y0, MAP_X1 - MAP_X0, 2, INK)
    fill_rect(MAP_X0, MAP_Y1 - 2, MAP_X1 - MAP_X0, 2, INK)
    fill_rect(MAP_X0, MAP_Y0, 2, MAP_Y1 - MAP_Y0, INK)
    fill_rect(MAP_X1 - 2, MAP_Y0, 2, MAP_Y1 - MAP_Y0, INK)
    for num, lon, lat in PINS:
        cx, cy = proj(lon, lat)
        circle(cx, cy, 11, PIN)
        circle(cx, cy, 11, INK)  # ring edge drawn as outline below
        circle(cx, cy, 10, PIN)
        s = str(num)
        draw_text(cx - tw(s, 2) // 2, cy - 7, s, 2, WHITE)
    rule(556, 2)
    # stories grid: 3 columns x 5 rows
    cols = [36, 364, 692]
    rows = [570, 634, 698, 762, 826]
    for i, (head, deck) in enumerate(STORIES):
        x = cols[i % 3]
        y = rows[i // 3]
        draw_text(x, y, "%d." % (i + 1), 2, RED)
        hl = wrap(head, 21)
        for j, line in enumerate(hl[:2]):
            draw_text(x + 42, y + j * 16, line, 2, INK)
        dl = wrap(deck, 49)
        for j, line in enumerate(dl[:2]):
            draw_text(x, y + 34 + j * 9, line, 1, GREY)
    # also today
    rule(896, 2)
    draw_text(36, 906, "ALSO TODAY", 2, RED)
    for i, item in enumerate(ALSO):
        x = cols[i % 3]
        y = 930 + (i // 3) * 18
        draw_text(x, y, "- " + item, 1, INK)
    rule(972, 2)
    center(984, "THE WORLD TODAY - THURSDAY, 26 NOVEMBER 2026 - PAGE 1", 1, GREY)


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += px[y * W * 3:(y + 1) * W * 3]

    def chunk(t, d):
        return (struct.pack('>I', len(d)) + t + d +
                struct.pack('>I', zlib.crc32(t + d) & 0xffffffff))

    data = b'\x89PNG\r\n\x1a\n'
    data += chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0))
    data += chunk(b'IDAT', zlib.compress(bytes(raw), 9))
    data += chunk(b'IEND', b'')
    with open(path, 'wb') as f:
        f.write(data)
    return len(data)


def main():
    out = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    os.makedirs(out, exist_ok=True)
    draw()
    n = write_png(os.path.join(out, 'entry.png'))
    print('entry.png', n, 'bytes')


if __name__ == '__main__':
    main()
