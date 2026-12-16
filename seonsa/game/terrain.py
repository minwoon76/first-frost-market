"""지형: 강 골짜기 1.2km × 1.2km, 강, 숲, 바위, 자갈밭, 지하철 잔해.

지형 모양은 씨앗(seed)으로 정해진다. 세계 크기와 하루 길이는 서버를 다시 켜야 바뀐다.
"""
import math

from .config import B

# ── 세계 크기와 시간 (서버를 켤 때 정해짐) ──
W = H = 1200.0          # 강 골짜기 1.2km × 1.2km
CELL = 2.0              # 지형 칸 크기
GN = int(W / CELL)      # 600 × 600 칸
DAY_LEN = B["time.day_len"]
NIGHT_LEN = B["time.night_len"]
CYCLE = DAY_LEN + NIGHT_LEN
FADE = B["time.fade"]
TICK = 0.05

# 지형 문자
WATER, GRAVEL, FOREST, ROCK, MEADOW, CLIFF = "w", "g", "f", "r", "m", "c"


def clamp(v, a, b):
    return a if v < a else b if v > b else v


def dist(ax, ay, bx, by):
    return math.hypot(ax - bx, ay - by)


# ── 지형 ────────────────────────────────────────────────────
def _hash(ix, iy, seed):
    h = (ix * 374761393 + iy * 668265263 + seed * 2246822519) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0


def _vnoise(x, y, scale, seed):
    x, y = x / scale, y / scale
    ix, iy = int(math.floor(x)), int(math.floor(y))
    fx, fy = x - ix, y - iy
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = _hash(ix, iy, seed), _hash(ix + 1, iy, seed)
    c, d = _hash(ix, iy + 1, seed), _hash(ix + 1, iy + 1, seed)
    return (a + (b - a) * fx) * (1 - fy) + (c + (d - c) * fx) * fy


def noise(x, y, seed):
    return 0.6 * _vnoise(x, y, 90, seed) + 0.3 * _vnoise(x, y, 35, seed + 7) + 0.1 * _vnoise(x, y, 12, seed + 13)


def river_x(y):
    return 610 + 110 * math.sin(y / 190.0) + 35 * math.sin(y / 61.0 + 1.3)


def river_w(y):
    return 18 + 7 * math.sin(y / 95.0 + 0.4)


WRECK = (river_x(640) + 34, 640.0)   # 지하철 칸 잔해 (동쪽 강둑)
WRECK_ANGLE = math.radians(-18)
WRECK_LEN, WRECK_WID = 24.0, 5.0
CAMP = (WRECK[0] + 22, WRECK[1] + 10)  # 불 피우기 좋은 평지
DEN = (190.0, 230.0)                    # 호랑이 굴 (북서쪽 깊은 숲)


def in_wreck(x, y):
    dx, dy = x - WRECK[0], y - WRECK[1]
    c, s = math.cos(-WRECK_ANGLE), math.sin(-WRECK_ANGLE)
    lx, ly = dx * c - dy * s, dx * s + dy * c
    return abs(lx) < WRECK_LEN / 2 and abs(ly) < WRECK_WID / 2


def gen_terrain(seed):
    rows = []
    for gy in range(GN):
        y = (gy + 0.5) * CELL
        rx, rw = river_x(y), river_w(y)
        row = []
        for gx in range(GN):
            x = (gx + 0.5) * CELL
            edge = min(x, y, W - x, H - y)
            ridge = 26 + 14 * _vnoise(x + y, x - y, 40, seed + 3)
            d = abs(x - rx)
            if edge < ridge:
                row.append(CLIFF)
            elif d < rw / 2:
                row.append(WATER)
            elif d < rw / 2 + 5 + 4 * _vnoise(x, y, 20, seed + 5):
                row.append(GRAVEL)
            else:
                n = noise(x, y, seed)
                west = clamp((rx - x) / 400.0, -0.4, 0.6)     # 서쪽일수록 숲
                camp_clear = max(0.0, 1 - dist(x, y, *CAMP) / 70.0)
                f = n + west * 0.35 - camp_clear * 0.6
                r = noise(x + 911, y - 377, seed + 21)
                if r > 0.70 and x > rx:
                    row.append(ROCK)
                elif f > 0.52:
                    row.append(FOREST)
                else:
                    row.append(MEADOW)
        rows.append(row)
    return rows


def rle(row):
    out, prev, n = [], row[0], 0
    for c in row:
        if c == prev:
            n += 1
        else:
            out.append(f"{n}{prev}")
            prev, n = c, 1
    out.append(f"{n}{prev}")
    return "".join(out)
