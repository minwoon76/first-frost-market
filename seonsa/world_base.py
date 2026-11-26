"""선사시대 1단계 "첫날 밤" 시뮬레이션.

서버가 모든 규칙을 판정한다. 화면(브라우저)과 AI 주민은 같은 명령(command)만 보낼 수 있다.
단위: 거리 m, 시간 초.
"""
import math
import os
import random

# ── 세계 크기와 시간 ────────────────────────────────────────────
W = H = 1200.0          # 강 골짜기 1.2km × 1.2km
CELL = 2.0              # 지형 칸 크기
GN = int(W / CELL)      # 600 × 600 칸
DAY_LEN = 2400.0        # 낮 40분
NIGHT_LEN = 1200.0      # 밤 20분
CYCLE = DAY_LEN + NIGHT_LEN
FADE = 150.0            # 해질녘·새벽 전환
TICK = 0.05

TRAIN_EVERY = float(os.environ.get("SEONSA_TRAIN_EVERY", "45"))
DUSK_IN = float(os.environ.get("SEONSA_DUSK_IN", str(14 * 60)))  # 서버 시작 후 해 질 때까지

# 지형 문자
WATER, GRAVEL, FOREST, ROCK, MEADOW, CLIFF = "w", "g", "f", "r", "m", "c"

JOBS = {
    "회사원": {"clothes": "정장 차림", "color": "#2d3a4f", "pocket": {"휴대폰": 1, "사원증": 1},
            "talent": "야근으로 단련돼 추위를 조금 더 버틴다"},
    "간호사": {"clothes": "간호복 차림", "color": "#7fb7c9", "pocket": {"반창고": 2},
            "talent": "쓰러진 사람을 두 배 빨리 일으킨다"},
    "요리사": {"clothes": "앞치마 차림", "color": "#e8e2d4", "pocket": {"라이터": 1},
            "talent": "열매를 먹어도 배가 더 부르다"},
    "체육교사": {"clothes": "체육복 차림", "color": "#3f7a4a", "pocket": {"호루라기": 1},
             "talent": "더 빠르고 오래 달린다"},
    "공대생": {"clothes": "후드티 차림", "color": "#7a5b8c", "pocket": {"볼펜": 1},
            "talent": "활비비(나무 비벼 불 피우기)를 기억한다"},
}
EXTRA_POCKET = ["초코바", "넥타이", "이어폰", "우산", "교통카드"]

ITEM_INFO = {
    "나뭇가지": "불에 넣으면 1분 탄다. 도구 재료.",
    "장작": "불에 넣으면 4분 탄다. 돌도끼로 나무에서 팬다.",
    "마른풀": "불쏘시개. 꼬면 끈이 된다.",
    "돌": "두 개를 부딪쳐 깨면 돌날이 된다.",
    "부싯돌": "돌날과 부딪치면 불똥이 튄다.",
    "열매": "먹으면 배가 조금 찬다.",
    "끈": "풀을 꼬아 만든 끈.",
    "돌날": "날카로운 돌 조각.",
    "돌도끼": "나무에서 장작을 팰 수 있다. 맞서 싸울 때도 쓴다.",
    "돌창": "호랑이에게 맞설 수 있는 유일한 물건.",
    "횃불": "불에 대면 붙는다. 들고 있으면 맹수가 덮치지 못한다.",
    "활비비": "나무를 비벼 불을 피우는 도구. 마른풀이 필요하다.",
    "휴대폰": "배터리 3%. 손전등은 잠깐 켜진다.",
    "사원증": "여기선 아무도 당신 회사를 모른다.",
    "반창고": "상처에 붙이면 조금 낫는다.",
    "라이터": "가스가 거의 없다. 두 번쯤 켜질 것 같다.",
    "호루라기": "크게 불면 맹수가 놀라 물러난다. 세 번쯤.",
    "볼펜": "쓸 종이가 없다.",
    "초코바": "출근길에 산 초코바. 배가 꽤 찬다.",
    "넥타이": "끈 대신 쓸 수 있다. 드디어 쓸모가 생겼다.",
    "이어폰": "한쪽만 있다.",
    "우산": "접이식 우산. 여기 비는 아직 안 온다.",
    "교통카드": "잔액 12,300원. 찍을 곳이 없다.",
    "호랑이 가죽": "전설이 될 물건.",
}

RECIPES = {
    "끈": {"need": {"마른풀": 3}, "time": 2.0, "hint": "풀을 꼬면 끈이 됐던 것 같다."},
    "돌날": {"need": {"돌": 2}, "time": 2.0, "hint": "돌끼리 세게 부딪치면 날카로운 조각이 떨어진다."},
    "횃불": {"need": {"나뭇가지": 1, "마른풀": 1}, "time": 2.0, "hint": "막대 끝에 풀을 감으면 오래 탄다."},
    "돌도끼": {"need": {"돌날": 1, "나뭇가지": 1, "끈": 1}, "time": 4.0, "hint": "날을 막대에 묶으면 도끼다."},
    "돌창": {"need": {"돌날": 1, "나뭇가지": 2, "끈": 1}, "time": 4.0, "hint": "긴 막대 끝에 날을 묶는다."},
    "활비비": {"need": {"나뭇가지": 2, "끈": 1}, "time": 3.0, "job": "공대생",
            "hint": "마찰열. 활줄로 막대를 빠르게 돌리면 불씨가 생긴다."},
    "모닥불 자리": {"need": {"나뭇가지": 4, "돌": 3}, "time": 5.0, "place": True,
               "hint": "돌을 둥글게 놓고 가지를 쌓는다."},
}

GATHER = {  # 자원 종류: (얻는 물건, 시간, 최대량, 재생 초)
    "tree": ("나뭇가지", 1.4, 4, 120.0),
    "bush": ("열매", 1.0, 3, 240.0),
    "grass": ("마른풀", 0.8, 2, 90.0),
    "stone": ("돌", 1.0, 2, 300.0),
    "flint": ("부싯돌", 1.5, 1, 600.0),
}
FUEL = {"나뭇가지": 60.0, "장작": 240.0, "마른풀": 15.0}
FIRE_MAX = 900.0
TORCH_TIME = 240.0
INV_LIMIT = 24
DOWNED_TIME = 45.0
NAMES_FAMILY = "김이박최정강조윤장임한오서신권황안송류홍"
NAMES_GIVEN = ["민준", "서연", "지훈", "수빈", "현우", "지민", "영숙", "정호", "미경", "상철", "은지", "동현",
               "하늘", "보람", "성민", "유진", "경수", "혜진", "태호", "소영", "재석", "나래", "준기", "다은"]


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


# ── 개체 ────────────────────────────────────────────────────
class Res:
    __slots__ = ("id", "kind", "x", "y", "amt", "max", "regrow_at")

    def __init__(self, id, kind, x, y):
        self.id, self.kind, self.x, self.y = id, kind, x, y
        self.max = GATHER[kind][2]
        self.amt = self.max
        self.regrow_at = None


class Fire:
    def __init__(self, id, x, y, builder):
        self.id, self.x, self.y = id, x, y
        self.fuel = 120.0   # 쌓은 가지
        self.lit = False
        self.pile = {}      # 옆 장작더미
        self.builder = builder

    @property
    def radius(self):
        if not self.lit:
            return 0.0
        return 4.0 + 10.0 * min(self.fuel, 600.0) / 600.0


class Grave:
    def __init__(self, id, p, cause, t):
        self.id, self.x, self.y = id, p.x, p.y
        self.name, self.job = p.name, p.job
        self.lived = t - p.born
        self.cause = cause
        self.inv = dict(p.inv)


class Tiger:
    def __init__(self, id, x, y):
        self.id, self.x, self.y = id, x, y
        self.state = "prowl"
        self.target = None
        self.state_t = 0.0
        self.hp = 5.0
        self.wander = None
        self.facing = 0.0
        self.warned = set()
        self.cool = 0.0
        self.circle_dir = 1


class Person:
    def __init__(self, id, name, job, born, token=None):
        self.id, self.name, self.job, self.token = id, name, job, token
        self.clothes = JOBS[job]["clothes"]
        self.color = JOBS[job]["color"]
        self.x = self.y = 0.0
        self.mx = self.my = 0.0
        self.run = False
        self.facing = 0.0
        self.hp, self.hunger, self.warmth, self.stamina = 100.0, 70.0, 80.0, 100.0
        self.inv = dict(JOBS[job]["pocket"])
        self.torch = 0.0
        self.phone_on = False
        self.phone_batt = 180.0 if "휴대폰" in self.inv else 0.0
        self.lighter = 2 if "라이터" in self.inv else 0
        self.whistle = 3 if "호루라기" in self.inv else 0
        self.alive = True
        self.downed = False
        self.downed_left = 0.0
        self.action = None
        self.known = set()
        self.born = born
        self.bot = None
        self.connected = False
        self.waiting_train = False
        self.out = []          # 이 사람에게만 보낼 사건
        self.cause = None
        self.nights = 0
        self.last_move = born
        self.kills = 0

    def count(self):
        return sum(self.inv.values())

    def add(self, item, n=1):
        room = INV_LIMIT - self.count()
        n = min(n, room)
        if n > 0:
            self.inv[item] = self.inv.get(item, 0) + n
        return n

    def take(self, item, n=1):
        have = self.inv.get(item, 0)
        if have < n:
            return False
        if have == n:
            del self.inv[item]
        else:
            self.inv[item] = have - n
        return True

    def has(self, item, n=1):
        return self.inv.get(item, 0) >= n

    @property
    def present(self):
        """세계에 몸이 있는가. 접속이 끊긴 사람은 잠시 세계에서 빠진다 (끊긴 사이에 죽지 않게)."""
        return self.alive and not self.waiting_train and (self.connected or self.bot is not None)

    @property
    def active(self):
        return self.present and not self.downed

    def say(self, text, kind="info"):
        self.out.append({"k": kind, "m": text})


# ── 세계 ────────────────────────────────────────────────────
class BaseWorld:
    def __init__(self, seed=20261126):
        self.seed = seed
        self.rng = random.Random(seed)
        self.terrain = gen_terrain(seed)
        self.rle = [rle(r) for r in self.terrain]
        self.t = DAY_LEN - DUSK_IN
        self.DAY_LEN_START = self.t
        self.next_id = 1
        self.res = {}
        self.buckets = {}
        self.fires = {}
        self.graves = {}
        self.people = {}
        self.tigers = {}
        self.events = []        # 모두에게 보낼 사건
        self.res_changed = set()
        self.graves_changed = True
        self.next_train = self.t + 8.0
        self.train_count = 0
        self.night_index = -1
        self.was_night = False
        self.used_names = set()
        self._regrow_acc = 0.0
        self.flood = 0.0
        self._gen_resources()
        self._p2_init()

    def nid(self):
        self.next_id += 1
        return self.next_id

    # 지형 조회
    def cell(self, x, y):
        gx, gy = int(x / CELL), int(y / CELL)
        if gx < 0 or gy < 0 or gx >= GN or gy >= GN:
            return CLIFF
        c = self.terrain[gy][gx]
        if self.flood > 0 and c != CLIFF and c != WATER and self.flooded(x, y):
            return WATER
        return c

    def _gen_resources(self):
        rng = random.Random(self.seed + 99)
        dens = {FOREST: (("tree", 0.026), ("bush", 0.007), ("grass", 0.004)),
                MEADOW: (("grass", 0.016), ("bush", 0.004), ("tree", 0.003), ("stone", 0.002)),
                ROCK: (("stone", 0.050), ("grass", 0.006)),
                GRAVEL: (("stone", 0.030), ("flint", 0.010))}
        for gy in range(0, GN, 2):
            for gx in range(0, GN, 2):
                c = self.terrain[gy][gx]
                for kind, p in dens.get(c, ()):
                    if kind == "flint" and gy * CELL > 760:
                        p *= 0.3   # 부싯돌은 상류(북쪽) 자갈밭에 많다
                    if rng.random() < p * 4:
                        x = (gx + rng.random() * 2) * CELL
                        y = (gy + rng.random() * 2) * CELL
                        if in_wreck(x, y) or dist(x, y, *CAMP) < 10:
                            continue
                        self._add_res(kind, x, y)
        # 도착 지점 근처에 첫 재료를 조금 보장
        for kind, n, rad in (("grass", 10, 35), ("stone", 6, 35), ("tree", 6, 50), ("bush", 3, 45), ("flint", 1, 25)):
            for _ in range(n):
                for _try in range(30):
                    a = rng.random() * math.tau
                    r = 12 + rng.random() * rad
                    x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
                    want = GRAVEL if kind == "flint" else None
                    c = self.cell(x, y)
                    if c in (WATER, CLIFF) or in_wreck(x, y):
                        continue
                    if want and c != want:
                        x, y = river_x(CAMP[1]) + river_w(CAMP[1]) / 2 + 2.5, CAMP[1] + rng.uniform(-30, 30)
                        y = clamp(y, 30, H - 30)
                        x = river_x(y) + river_w(y) / 2 + 2.5
                    self._add_res(kind, x, y)
                    break

    def _add_res(self, kind, x, y):
        r = Res(self.nid(), kind, x, y)
        self.res[r.id] = r
        self.buckets.setdefault((int(x // 20), int(y // 20)), []).append(r)
        return r

    def res_near(self, x, y, radius, kind=None, need_amt=True):
        out = []
        r = int(radius // 20) + 1
        bx, by = int(x // 20), int(y // 20)
        for i in range(bx - r, bx + r + 1):
            for j in range(by - r, by + r + 1):
                for res in self.buckets.get((i, j), ()):
                    if kind and res.kind != kind:
                        continue
                    if need_amt and res.amt <= 0:
                        continue
                    d = dist(x, y, res.x, res.y)
                    if d <= radius:
                        out.append((d, res))
        out.sort(key=lambda e: e[0])
        return out

    # 시간
    @property
    def tod(self):
        return self.t % CYCLE

    @property
    def day_no(self):
        return int(self.t // CYCLE) + 1

    @property
    def is_night(self):
        return self.tod >= DAY_LEN

    @property
    def dark(self):
        tod = self.tod
        if tod >= DAY_LEN:
            if tod > CYCLE - FADE:
                return (CYCLE - tod) / FADE
            return 1.0
        if tod > DAY_LEN - FADE:
            return (tod - (DAY_LEN - FADE)) / FADE
        return 0.0

    def until_dusk(self):
        tod = self.tod
        return DAY_LEN - tod if tod < DAY_LEN else CYCLE - tod + DAY_LEN

    # 사람
    def new_name(self):
        for _ in range(200):
            n = self.rng.choice(NAMES_FAMILY) + self.rng.choice(NAMES_GIVEN)
            if n not in self.used_names:
                self.used_names.add(n)
                return n
        return "이름모를" + str(self.nid())

    def create_person(self, name, job, token=None):
        if job not in JOBS:
            job = "회사원"
        name = (name or "").strip()[:8] or self.new_name()
        p = Person(self.nid(), name, job, self.t, token)
        extra = self.rng.choice(EXTRA_POCKET)
        p.add(extra)
        if extra == "휴대폰":
            p.phone_batt = 180.0
        p.waiting_train = True
        p.known.add(p.id)
        self.learn_memories(p)
        self.people[p.id] = p
        return p

    def light_fires(self):
        return [f for f in self.fires.values() if f.lit and f.fuel > 0]

    def fire_at(self, x, y, extra=0.0):
        for f in self.fires.values():
            if f.lit and f.fuel > 0 and dist(x, y, f.x, f.y) < f.radius + extra:
                return f
        return None

    def lit_by(self, x, y):
        """사람 눈에 보일 만큼 밝은가"""
        if self.dark < 0.6:
            return True
        if self.fire_at(x, y, 2):
            return True
        for p in self.people.values():
            if p.active and (p.torch > 0 or p.phone_on) and dist(x, y, p.x, p.y) < 8:
                return True
        return False

    def is_safe(self, p):
        if self.fire_at(p.x, p.y):
            return "fire"
        if in_wreck(p.x, p.y):
            return "wreck"
        if self.in_shelter(p.x, p.y):
            return "shelter"
        if p.torch > 0:
            return "torch"
        group = sum(1 for o in self.people.values() if o is not p and o.active and dist(o.x, o.y, p.x, p.y) < 6)
        if group >= 2:
            return "group"
        return None

    def label_for(self, viewer, p):
        if viewer is None or p.id in viewer.known:
            return p.name
        return f"낯선 사람 ({p.clothes})"

    def witness(self, actor, text_fn, x, y, exclude=()):
        """주변에서 본 사람의 기억에 남긴다. text_fn(viewer) -> str"""
        rng = 25 if self.dark < 0.6 else 12
        if not self.lit_by(x, y):
            rng = 4
        for o in self.people.values():
            if o is actor or o.id in exclude or not o.active:
                continue
            if dist(o.x, o.y, x, y) <= rng:
                txt = text_fn(o)
                o.out.append({"k": "memory", "m": txt, "who": actor.id})
                if o.bot:
                    o.bot.on_witness(actor, txt)

    def broadcast(self, text, kind="world", x=None, y=None, radius=None, **extra):
        ev = {"k": kind, "m": text}
        ev.update(extra)
        if x is None:
            self.events.append(ev)
        else:
            for o in self.people.values():
                if o.alive and not o.waiting_train and dist(o.x, o.y, x, y) <= radius:
                    o.out.append(dict(ev))

    # ── 명령 처리 (사람과 AI 주민 공통) ──────────────────────────
    def command(self, p, msg):
        t = msg.get("t")
        if t in self.P2_COMMANDS:
            return self._p2_command(p, msg)
        if t == "chat":
            return self._chat(p, str(msg.get("m", ""))[:120])
        if t == "respawn":
            if not p.alive:
                return self._queue_respawn(p)
            return
        if t == "input":
            try:
                mx, my = float(msg.get("x", 0) or 0), float(msg.get("y", 0) or 0)
            except (TypeError, ValueError):
                mx = my = 0.0
            if not (math.isfinite(mx) and math.isfinite(my)):
                mx = my = 0.0
            l = math.hypot(mx, my)
            if l > 1:
                mx, my = mx / l, my / l
            p.mx, p.my = mx, my
            p.run = bool(msg.get("run"))
            return
        if not p.active:
            return
        if t == "gather":
            return self._start_gather(p, msg.get("id"), msg.get("mode"))
        if t == "craft":
            p._pending_name = msg.get("name")
            return self._start_craft(p, msg.get("r"))
        if t == "use":
            return self._use(p, msg.get("item"))
        if t == "drop":
            return self._drop(p, msg.get("item"))
        if t == "fuel":
            return self._fuel(p, msg.get("id"), msg.get("item"))
        if t == "pile_put":
            return self._pile_put(p, msg.get("id"), msg.get("item"), int(msg.get("n", 1) or 1))
        if t == "pile_take":
            return self._pile_take(p, msg.get("id"), msg.get("item"), int(msg.get("n", 1) or 1))
        if t == "light":
            return self._start_light(p, msg.get("id"))
        if t == "torch":
            return self._light_torch(p, msg.get("id"))
        if t == "greet":
            return self._greet(p, msg.get("id"))
        if t == "give":
            return self._give(p, msg.get("id"), msg.get("item"))
        if t == "steal":
            return self._start_steal(p, msg.get("id"))
        if t == "revive":
            return self._start_revive(p, msg.get("id"))
        if t == "loot":
            return self._loot(p, msg.get("id"))
        if t == "attack":
            return self._attack(p)
        if t == "cancel":
            p.action = None

    def _chat(self, p, text):
        text = text.strip()
        if not text or not p.alive or p.waiting_train:
            return
        for o in self.people.values():
            if o.alive and not o.waiting_train and dist(o.x, o.y, p.x, p.y) <= 40:
                o.out.append({"k": "chat", "who": p.id, "name": self.label_for(o, p), "m": text})
                if o.bot and o is not p:
                    o.bot.on_chat(p, text)

    def _busy(self, p):
        return p.action is not None

    def _set_action(self, p, kind, dur, data):
        p.action = {"kind": kind, "end": self.t + dur, "dur": dur, "x": p.x, "y": p.y, **data}
        p.mx = p.my = 0.0

    def _start_gather(self, p, rid, mode=None):
        r = self.res.get(rid)
        if not r or dist(p.x, p.y, r.x, r.y) > 2.8:
            return p.say("너무 멀다.")
        if r.amt <= 0:
            return p.say("남은 게 없다. 시간이 지나면 다시 생긴다.")
        item, dur, _, _ = GATHER[r.kind]
        if mode == "log":
            if r.kind != "tree" or not p.has("돌도끼"):
                return
            if r.amt < 2:
                return p.say("이 나무는 더 팰 게 없다.")
            item, dur = "장작", 3.0
        if p.count() >= INV_LIMIT:
            return p.say("더 들 수 없다.")
        self._set_action(p, "gather", dur, {"id": rid, "item": item})

    def _finish_gather(self, p, a):
        r = self.res.get(a["id"])
        if not r or r.amt <= 0:
            return
        cost = 2 if a["item"] == "장작" else 1
        if r.amt < cost:
            return
        if p.add(a["item"]) == 0:
            return p.say("더 들 수 없다.")
        r.amt -= cost
        if r.regrow_at is None:
            r.regrow_at = self.t + GATHER[r.kind][3]
        self.res_changed.add(r.id)
        p.out.append({"k": "got", "m": f"+{a['item']}", "item": a["item"]})

    def can_craft(self, p, name):
        rec = RECIPES.get(name)
        if not rec:
            return False
        if rec.get("job") and p.job != rec["job"] and not p.has("활비비"):
            return False
        if not self.knows(p, name):
            return False
        for tool in rec.get("tools", ()):
            if not p.has(tool):
                return False
        for item, n in rec["need"].items():
            have = p.inv.get(item, 0)
            if item == "끈":
                have += p.inv.get("넥타이", 0)
            if have < n:
                return False
        return True

    def _start_craft(self, p, name):
        rec = RECIPES.get(name)
        if not rec or not self.can_craft(p, name):
            return p.say("재료가 모자란다.")
        if rec.get("job") and p.job != rec["job"]:
            return p.say("어떻게 만드는지 기억나지 않는다.")
        if rec.get("fire") and not self.fire_at(p.x, p.y, 3.0):
            return p.say("불 곁에서만 할 수 있다.")
        if rec.get("place") and name != "모닥불 자리":
            why = self.check_place(p, name)
            if why:
                return p.say(why)
        elif rec.get("place"):
            if self.cell(p.x, p.y) in (WATER, GRAVEL, CLIFF):
                return p.say("여기는 불을 피우기에 너무 축축하다.")
            if in_wreck(p.x, p.y):
                return p.say("열차 칸 안에서 불을 피우면 연기에 질식한다.")
            for f in self.fires.values():
                if dist(f.x, f.y, p.x, p.y) < 8:
                    return p.say("가까이에 이미 모닥불 자리가 있다.")
        dur = rec["time"] * (0.7 if p.job == "공대생" else 1.0)
        self._set_action(p, "craft", dur, {"r": name, "name": str(getattr(p, "_pending_name", "") or "")})

    def _finish_craft(self, p, a):
        name = a["r"]
        rec = RECIPES[name]
        if not self.can_craft(p, name):
            return
        if rec.get("invent") and not self.invent_roll(p, name):
            # 시제품 실패: 재료 절반을 잃는다
            for item, n in rec["need"].items():
                for _ in range(max(1, n // 2)):
                    if not p.take(item) and item == "끈":
                        p.take("넥타이")
            p.say(rec.get("fail", "실패했다.") + " 다시 해 보자. 할수록 손에 익는다.", "warn")
            p.out.append({"k": "fx", "fx": "spark", "x": p.x, "y": p.y})
            return
        for item, n in rec["need"].items():
            for _ in range(n):
                if item == "끈" and not p.has("끈"):
                    p.take("넥타이")
                else:
                    p.take(item)
        if rec.get("invent"):
            self.record_invention(p, name)
            self._witness_craft(p, name)
        if rec.get("place") and name != "모닥불 자리":
            if self.check_place(p, name):
                for item, n in rec["need"].items():
                    p.add(item, n)
                return p.say(self.check_place(p, name))
            self._place_struct(p, name, a.get("name"))
            p.say(f"{name}을(를) 지었다.", "good")
            self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) {name}을(를) 지었다.", p.x, p.y)
        elif rec.get("place"):
            ang = p.facing
            fx, fy = p.x + math.cos(ang) * 1.6, p.y + math.sin(ang) * 1.6
            f = Fire(self.nid(), fx, fy, p.id)
            self.fires[f.id] = f
            p.say("모닥불 자리를 만들었다. 이제 불을 붙여야 한다.", "good")
            self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 모닥불 자리를 만들었다.", p.x, p.y)
        else:
            p.add(name, rec.get("yield", 1))
            p.out.append({"k": "got", "m": f"+{name}", "item": name})

    def _use(self, p, item):
        if not p.has(item):
            return
        if item == "생고기":
            p.take(item)
            p.hunger = min(100.0, p.hunger + 10)
            if self.rng.random() < 0.3:
                p.hp -= 15
                p.cause = "배탈"
                p.say("날고기를 먹고 배탈이 났다... 다음엔 구워 먹자.", "warn")
            else:
                p.out.append({"k": "eat", "m": "날고기를 씹어 삼켰다. 비리다."})
        elif item in ("구운 고기", "고기 국"):
            p.take(item)
            p.hunger = min(100.0, p.hunger + (40 if item == "구운 고기" else 60))
            if item == "고기 국":
                p.warmth = min(100.0, p.warmth + 30)
            p.out.append({"k": "eat", "m": f"{item}을(를) 먹었다. 든든하다."})
        elif item in ("열매", "초코바"):
            gain = 35 if item == "초코바" else (18 if p.job == "요리사" else 12)
            p.take(item)
            p.hunger = min(100.0, p.hunger + gain)
            p.out.append({"k": "eat", "m": f"{item}을(를) 먹었다."})
        elif item == "반창고":
            p.take(item)
            p.hp = min(100.0, p.hp + 30)
            p.say("상처에 반창고를 붙였다.", "good")
        elif item == "휴대폰":
            if p.phone_batt <= 0:
                return p.say("배터리가 다 됐다. 이제 그냥 돌이다.")
            p.phone_on = not p.phone_on
        elif item == "호루라기":
            if p.whistle <= 0:
                return p.say("호루라기가 갈라져 소리가 안 난다.")
            p.whistle -= 1
            self.broadcast("삐익-! 날카로운 호루라기 소리가 골짜기에 울린다.", "sound", p.x, p.y, 120, snd="whistle")
            for tg in self.tigers.values():
                if dist(tg.x, tg.y, p.x, p.y) < 20:
                    self._tiger_flee(tg, p, 25)
            if p.whistle == 0:
                p.take("호루라기")
        elif item == "횃불" and p.torch > 0:
            p.say("이미 횃불을 들고 있다.")
        else:
            p.say(ITEM_INFO.get(item, "쓸 데를 모르겠다."))

    def _drop(self, p, item):
        if not p.has(item):
            return
        # 땅에 내려놓은 물건은 작은 '짐'으로 남는다 (무덤과 같은 구조)
        g = Grave.__new__(Grave)
        g.id, g.x, g.y = self.nid(), p.x + math.cos(p.facing), p.y + math.sin(p.facing)
        g.name, g.job, g.lived, g.cause = None, None, 0, "drop"
        n = p.inv[item]
        p.take(item, n)
        if item == "휴대폰":
            p.phone_on = False
        g.inv = {item: n}
        self.graves[g.id] = g
        self.graves_changed = True

    def _loot(self, p, gid):
        g = self.graves.get(gid)
        if not g or dist(p.x, p.y, g.x, g.y) > 2.8:
            return
        took = []
        for item in list(g.inv):
            n = p.add(item, g.inv[item])
            if n:
                took.append(f"{item} {n}")
                g.inv[item] -= n
                if g.inv[item] <= 0:
                    del g.inv[item]
        if took:
            p.say("주웠다: " + ", ".join(took))
            if g.name:
                self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) {g.name}의 무덤에서 물건을 챙겼다.", p.x, p.y)
        if not g.inv and g.cause == "drop":
            del self.graves[gid]
        self.graves_changed = True

    def _fire_near(self, p, fid, rng=3.5):
        f = self.fires.get(fid)
        if not f or dist(p.x, p.y, f.x, f.y) > rng:
            return None
        return f

    def _fuel(self, p, fid, item):
        f = self._fire_near(p, fid)
        if not f or item not in FUEL or not p.take(item):
            return
        f.fuel = min(FIRE_MAX, f.fuel + FUEL[item])
        p.out.append({"k": "fuel", "m": f"불에 {item}을(를) 넣었다."})
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 불에 {item}을(를) 넣었다.", f.x, f.y)
        if f.lit:
            for o in self.people.values():
                if o.bot and o is not p and dist(o.x, o.y, f.x, f.y) < 20:
                    o.bot.on_helped_fire(p)

    def _pile_put(self, p, fid, item, n):
        f = self._fire_near(p, fid)
        if not f or not item:
            return
        n = max(1, min(n, p.inv.get(item, 0)))
        if not p.take(item, n):
            return
        f.pile[item] = f.pile.get(item, 0) + n
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 장작더미에 {item} {n}개를 보탰다.", f.x, f.y)
        for o in self.people.values():
            if o.bot and o is not p and dist(o.x, o.y, f.x, f.y) < 20:
                o.bot.on_helped_fire(p)

    def _pile_take(self, p, fid, item, n):
        f = self._fire_near(p, fid)
        if not f or f.pile.get(item, 0) <= 0:
            return
        n = min(max(1, n), f.pile[item], INV_LIMIT - p.count())
        if n <= 0:
            return p.say("더 들 수 없다.")
        f.pile[item] -= n
        if f.pile[item] <= 0:
            del f.pile[item]
        p.add(item, n)
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 장작더미에서 {item} {n}개를 가져갔다.", f.x, f.y)

    def _start_light(self, p, fid):
        f = self._fire_near(p, fid)
        if not f:
            return
        if f.lit:
            return p.say("이미 타고 있다.")
        if f.fuel <= 0:
            return p.say("탈 것이 없다. 가지를 먼저 넣자.")
        if p.torch > 0:
            return self._ignite(p, f, "횃불")
        if p.lighter > 0:
            p.lighter -= 1
            if p.lighter == 0:
                p.take("라이터")
                p.say("라이터 가스가 다 됐다.")
            return self._ignite(p, f, "라이터")
        if not p.has("마른풀"):
            return p.say("불쏘시개(마른풀)가 있어야 불씨가 옮겨 붙는다.")
        if p.has("활비비"):
            return self._set_action(p, "light", 4.0, {"id": fid, "tool": "활비비", "chance": 0.6})
        if p.has("부싯돌") and (p.has("돌날") or p.has("돌")):
            return self._set_action(p, "light", 3.0, {"id": fid, "tool": "부싯돌", "chance": 0.4})
        p.say("불을 붙일 도구가 없다. 부싯돌과 돌날, 또는 활비비가 필요하다.")

    def _finish_light(self, p, a):
        f = self.fires.get(a["id"])
        if not f or f.lit or not p.has("마른풀"):
            return
        if self.rng.random() < a["chance"]:
            p.take("마른풀")
            self._ignite(p, f, a["tool"])
        else:
            p.say("불똥이 튀었지만 붙지 않았다. 다시 해보자.", "warn")
            p.out.append({"k": "fx", "fx": "spark", "x": f.x, "y": f.y})

    def _ignite(self, p, f, how):
        f.lit = True
        p.say(f"{how}(으)로 불을 붙였다! 불길이 살아난다.", "good")
        self.broadcast("어딘가에서 불빛이 피어오른다.", "fire", f.x, f.y, 200, x2=f.x, y2=f.y)
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 모닥불을 피웠다.", f.x, f.y)
        for o in self.people.values():
            if o.bot and o is not p and dist(o.x, o.y, f.x, f.y) < 60:
                o.bot.on_helped_fire(p, big=True)

    def _light_torch(self, p, fid):
        f = self._fire_near(p, fid)
        if not f or not f.lit:
            return p.say("불이 붙어 있는 곳에서만 횃불을 붙일 수 있다.")
        if not p.has("횃불"):
            return p.say("횃불이 없다. 나뭇가지와 마른풀로 만들 수 있다.")
        p.take("횃불")
        p.torch = TORCH_TIME
        p.say("횃불에 불을 옮겼다. 4분쯤 탈 것 같다.", "good")

    def _person_near(self, p, pid, rng=3.0, alive=True):
        o = self.people.get(pid)
        if not o or o is p or not o.present or dist(p.x, p.y, o.x, o.y) > rng:
            return None
        return o

    def _greet(self, p, pid):
        o = self._person_near(p, pid, 5.0)
        if not o:
            return
        first = p.id not in o.known
        o.known.add(p.id)
        o.out.append({"k": "greet", "who": p.id, "m": f"{p.name}: \"안녕하세요, {p.name}입니다. 전에 {p.job}였어요.\""})
        p.out.append({"k": "info", "m": f"{self.label_for(p, o)}에게 인사했다."})
        if o.bot:
            o.bot.on_greet(p, first)

    def introduce(self, p, o, line):
        """p가 o에게 자기 이름을 알린다 (AI 주민 응답용)"""
        o.known.add(p.id)
        o.out.append({"k": "greet", "who": p.id, "m": f"{p.name}: \"{line}\""})

    def _give(self, p, pid, item):
        o = self._person_near(p, pid, 3.5)
        if not o or not p.has(item):
            return
        if o.add(item) == 0:
            return p.say("상대가 더 들 수 없다.")
        p.take(item)
        if item == "휴대폰":
            p.phone_on = False
            o.phone_batt = max(o.phone_batt, p.phone_batt)
        if item == "라이터":
            o.lighter, p.lighter = p.lighter, 0
        if item == "호루라기":
            o.whistle, p.whistle = p.whistle, 0
        o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) {item}을(를) 건넸다."})
        p.out.append({"k": "info", "m": f"{item}을(를) 건넸다."})
        self.witness(p, lambda w: f"{self.label_for(w, p)}이(가) {self.label_for(w, o)}에게 {item}을(를) 나눠 줬다.",
                     p.x, p.y, exclude=(o.id,))
        if o.bot:
            o.bot.on_gift(p, item)

    def _start_steal(self, p, pid):
        o = self._person_near(p, pid, 2.2)
        if not o or o.downed:
            return
        if not o.inv:
            return p.say("빈 주머니다.")
        self._set_action(p, "steal", 2.0, {"id": pid})

    def _finish_steal(self, p, a):
        o = self._person_near(p, a["id"], 2.6)
        if not o or not o.inv:
            return p.say("눈치를 챘는지 멀어졌다.")
        choices = [i for i in o.inv if not (i == "휴대폰" and o.phone_on)]
        if not choices:
            return
        item = self.rng.choice(choices)
        if p.add(item) == 0:
            return
        o.take(item)
        if item == "라이터":
            p.lighter, o.lighter = o.lighter, 0
        if item == "호루라기":
            p.whistle, o.whistle = o.whistle, 0
        p.say(f"몰래 {item}을(를) 챙겼다.", "warn")
        caught = self.rng.random() < 0.5 or not o.bot and o.action is None and math.hypot(o.mx, o.my) == 0 and self.rng.random() < 0.3
        if caught:
            o.out.append({"k": "alarm", "m": f"{self.label_for(o, p)}이(가) 당신 주머니에서 {item}을(를) 빼 가는 걸 느꼈다!", "who": p.id})
            if o.bot:
                o.bot.on_stolen(p, item, True)
        else:
            o.out.append({"k": "warn", "m": f"주머니가 가벼워진 것 같다... {item}이(가) 없어졌다."})
            if o.bot:
                o.bot.on_stolen(p, item, False)
        self.witness(p, lambda w: f"{self.label_for(w, p)}이(가) {self.label_for(w, o)}의 주머니에서 {item}을(를) 훔쳤다!",
                     p.x, p.y, exclude=(o.id,))

    def _start_revive(self, p, pid):
        o = self.people.get(pid)
        if not o or not o.downed or dist(p.x, p.y, o.x, o.y) > 2.8:
            return
        dur = 2.0 if p.job == "간호사" else 4.0
        self._set_action(p, "revive", dur, {"id": pid})

    def _finish_revive(self, p, a):
        o = self.people.get(a["id"])
        if not o or not o.downed or dist(p.x, p.y, o.x, o.y) > 3.2:
            return
        o.downed = False
        o.hp = 25.0
        o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 당신을 일으켜 세웠다. 살았다."})
        p.say(f"{self.label_for(p, o)}을(를) 일으켜 세웠다.", "good")
        o.known.add(p.id)  # 생명의 은인 이름은 기억한다
        self.witness(p, lambda w: f"{self.label_for(w, p)}이(가) 쓰러진 {self.label_for(w, o)}을(를) 구했다.", p.x, p.y,
                     exclude=(o.id,))
        if o.bot:
            o.bot.on_revived(p)

    def _attack(self, p):
        weapon = "돌창" if p.has("돌창") else "돌도끼" if p.has("돌도끼") else None
        dmg = {"돌창": 2.0, "돌도끼": 1.5}.get(weapon, 0.25)
        reach = 3.0 if weapon == "돌창" else 2.2
        if p.action:
            return
        p.action = {"kind": "swing", "end": self.t + 0.6, "dur": 0.6, "x": p.x, "y": p.y}
        hit = None
        for tg in self.tigers.values():
            if dist(tg.x, tg.y, p.x, p.y) <= reach:
                hit = tg
                break
        if not hit:
            for an in self.animals.values():
                if dist(an.x, an.y, p.x, p.y) <= reach + 0.3:
                    return self._hit_animal(p, an, 2 if weapon == "돌창" else 1 if weapon else 0.5)
            self._attack_person(p, weapon, reach)
            return
        hit.hp -= dmg
        self.broadcast("호랑이가 비명을 지른다!", "sound", hit.x, hit.y, 60, snd="roar")
        if hit.hp <= 0:
            self._kill_tiger(p, hit)
        else:
            self._tiger_flee(hit, p, 6 if weapon else 3)

    def _queue_respawn(self, p):
        p.waiting_train = True

    # ── 매 틱 ─────────────────────────────────────────────
    def step(self, dt=TICK):
        self.t += dt
        night = self.is_night
        if night and not self.was_night:
            self.night_index += 1
            self.broadcast("해가 졌다. 숲 쪽이 조용해졌다.", "dusk", snd="dusk")
            n = 1 + self.night_index // 2
            for i in range(n):
                tg = Tiger(self.nid(), DEN[0] + i * 15, DEN[1])
                tg.state_t = self.t + 30 + i * 60
                tg.state = "waking"
                self.tigers[tg.id] = tg
        if not night and self.was_night:
            self.broadcast(f"동이 튼다. {self.day_no}일째 아침.", "dawn", snd="dawn")
            for p in self.people.values():
                if p.active:
                    p.nights += 1
                    p.out.append({"k": "survived", "m": f"밤을 버텼다! ({p.nights}번째 밤)", "n": p.nights})
            for tg in self.tigers.values():
                tg.state, tg.target = "home", None
        self.was_night = night

        if self.t >= self.next_train:
            self._train()

        for p in list(self.people.values()):
            self._step_person(p, dt)
        for f in self.fires.values():
            self._step_fire(f, dt)
        for tg in list(self.tigers.values()):
            self._step_tiger(tg, dt)
        self._p2_step(dt)
        self._regrow_acc += dt
        if self._regrow_acc >= 1.0:
            self._regrow_acc = 0.0
            for r in self.res.values():
                if r.regrow_at is not None and self.t >= r.regrow_at:
                    r.amt += 1
                    self.res_changed.add(r.id)
                    r.regrow_at = self.t + GATHER[r.kind][3] if r.amt < r.max else None

    def _train(self):
        self.next_train = self.t + TRAIN_EVERY
        riders = [p for p in self.people.values() if p.waiting_train and (p.connected or p.bot) and p.alive]
        dead_waiting = [p for p in self.people.values() if not p.alive and p.waiting_train and (p.connected or p.bot)]
        for old in dead_waiting:
            riders.append(self._reincarnate(old))
        if not riders:
            return
        self.train_count += 1
        for i, p in enumerate(riders):
            a = -0.6 + i * 0.55
            p.x = WRECK[0] + math.cos(WRECK_ANGLE) * (i * 3 - 4) + 4 * math.cos(a + 1.2)
            p.y = WRECK[1] + math.sin(WRECK_ANGLE) * (i * 3 - 4) + 5 + i * 0.8
            p.waiting_train = False
            p.born = self.t
            p.facing = 0.3
            p.out.append({"k": "arrive", "m": "...눈을 떴다.", "train": self.train_count})
        self.broadcast(f"멀리서 쇳소리가 울린다. 강가에 열차 칸이 하나 더 처박혔다. ({len(riders)}명)",
                       "train", snd="train", x2=WRECK[0], y2=WRECK[1], n=len(riders))

    def _reincarnate(self, old):
        """죽은 사람이 다음 열차로 새 캐릭터가 되어 온다. 같은 접속(토큰)과 AI 성격을 이어받는다."""
        job = old.next_job if getattr(old, "next_job", None) else old.job
        name = getattr(old, "next_name", None)
        p = self.create_person(name, job, old.token)
        p.connected, p.bot = old.connected, old.bot
        if p.bot:
            p.bot.person = p
            p.bot.reset()
        p.lives = getattr(old, "lives", 1) + 1
        p.ws = getattr(old, "ws", None)
        old.token = None
        old.bot = None
        old.connected = False
        old.waiting_train = False
        old.replaced_by = p.id
        del self.people[old.id]
        return p

    def _speed(self, p):
        base = 3.6
        if p.run and p.stamina > 1:
            base = 6.6 if p.job == "체육교사" else 6.0
        c = self.cell(p.x, p.y)
        if c == WATER:
            base *= 1.1 if p.has("떼배") else 0.45
        elif c == FOREST:
            base *= 0.9
        if p.hunger < 20:
            base *= 0.85
        if p.warmth < 25:
            base *= 0.8
        if p.hp < 30:
            base *= 0.85
        return base

    def _step_person(self, p, dt):
        if not p.present:
            return
        if p.downed:
            p.downed_left -= dt
            if p.downed_left <= 0:
                self._die(p, p.cause or "상처")
            return
        moving = abs(p.mx) + abs(p.my) > 0.01
        if moving:
            if p.action and p.action["kind"] != "swing":
                p.action = None
            sp = self._speed(p)
            nx, ny = p.x + p.mx * sp * dt, p.y + p.my * sp * dt
            if self.cell(nx, p.y) != CLIFF:
                p.x = nx
            if self.cell(p.x, ny) != CLIFF:
                p.y = ny
            p.facing = math.atan2(p.my, p.mx)
            p.last_move = self.t
            if p.run:
                drain = 7 if p.job == "체육교사" else 10
                p.stamina = max(0.0, p.stamina - drain * dt)
                if p.stamina <= 0:
                    p.run = False
        if not (moving and p.run):
            p.stamina = min(100.0, p.stamina + 8 * dt)

        a = p.action
        if a and self.t >= a["end"]:
            p.action = None
            k = a["kind"]
            if k == "gather":
                self._finish_gather(p, a)
            elif k == "craft":
                self._finish_craft(p, a)
            elif k == "light":
                self._finish_light(p, a)
            elif k == "steal":
                self._finish_steal(p, a)
            elif k == "revive":
                self._finish_revive(p, a)
            elif k == "teach":
                self._finish_teach(p, a)

        # 몸 상태
        p.hunger = max(0.0, p.hunger - dt * 100.0 / 2400.0)
        fire = self.fire_at(p.x, p.y, 1.0)
        c = self.cell(p.x, p.y)
        if fire:
            p.warmth = min(100.0, p.warmth + 1.0 * dt)
        elif self.dark > 0.5:
            loss = 0.12
            if in_wreck(p.x, p.y):
                loss = 0.08
            elif p.torch > 0:
                loss = 0.06
            if p.job == "회사원":
                loss *= 0.8
            p.warmth = max(0.0, p.warmth - loss * self.weather_cold(p) * dt)
        else:
            cold = self.weather_cold(p)
            if cold > 1.3:   # 한겨울 낮이나 비 맞을 때는 낮에도 식는다
                p.warmth = max(0.0, p.warmth - 0.05 * cold * dt)
            elif p.warmth < 75:
                p.warmth = min(75.0, p.warmth + 0.06 * dt)
        if c == WATER and not p.has("떼배"):
            p.warmth = max(0.0, p.warmth - 0.5 * dt)
        if p.torch > 0:
            p.torch -= dt
            if c == WATER and self.rng.random() < dt * 0.5:
                p.torch = 0
            if p.torch <= 0:
                p.torch = 0
                p.say("횃불이 꺼졌다.", "warn")
        if p.phone_on:
            p.phone_batt -= dt
            if p.phone_batt <= 0:
                p.phone_batt = 0
                p.phone_on = False
                p.say("휴대폰 화면이 꺼졌다. 배터리 0%.", "warn")
        if p.hunger <= 0:
            p.hp -= 0.2 * dt
            p.cause = "굶주림"
        if p.warmth <= 0:
            p.hp -= 0.3 * dt
            p.cause = "추위"
        if p.hunger > 40 and p.warmth > 40 and p.hp < 100:
            p.hp = min(100.0, p.hp + 0.15 * dt)
        if p.hp <= 0:
            self._down(p, p.cause or "상처")

    def _down(self, p, cause):
        p.hp = 0
        p.downed = True
        p.downed_left = DOWNED_TIME
        p.cause = cause
        p.action = None
        p.mx = p.my = 0
        p.torch = 0
        p.phone_on = False
        p.say(f"쓰러졌다... ({cause}) 누군가 일으켜 주지 않으면 {int(DOWNED_TIME)}초 뒤 숨이 멎는다.", "danger")
        self.broadcast("누군가 비명을 지르며 쓰러졌다!", "scream", p.x, p.y, 60, snd="scream", who=p.id)
        for o in self.people.values():
            if o.bot and o is not p and dist(o.x, o.y, p.x, p.y) < 60:
                o.bot.on_downed(p)

    def _die(self, p, cause):
        p.alive = False
        p.downed = False
        g = Grave(self.nid(), p, cause, self.t)
        p.inv = {}
        self.graves[g.id] = g
        self.graves_changed = True
        lived = g.lived
        self.record_life(p, cause)
        p.out.append({"k": "dead", "m": cause, "lived": lived, "name": p.name, "job": p.job, "nights": p.nights})
        self.broadcast(f"{p.name}({p.job})이(가) 숨을 거뒀다. 사인: {cause}.", "death", who=p.id)
        if p.bot:
            p.waiting_train = True
            p.bot.on_dead()

    def _step_fire(self, f, dt):
        if not f.lit:
            return
        f.fuel -= dt * self.fire_burn_rate(f)   # 밤바람·비에 더 빨리 탄다
        if f.fuel <= 0:
            f.fuel = 0
            f.lit = False
            self.broadcast("모닥불이 꺼졌다.", "fireout", f.x, f.y, 60)

    # ── 호랑이 ────────────────────────────────────────────
    def _tiger_flee(self, tg, from_p, secs):
        tg.state = "flee"
        tg.state_t = self.t + secs
        tg.target = None
        tg.flee_from = (from_p.x, from_p.y)

    def _tiger_move(self, tg, tx, ty, speed, dt):
        dx, dy = tx - tg.x, ty - tg.y
        d = math.hypot(dx, dy)
        if d < 0.01:
            return d
        step = min(d, speed * dt * (0.55 if self.cell(tg.x, tg.y) == WATER else 1.0))
        nx, ny = tg.x + dx / d * step, tg.y + dy / d * step
        # 불빛 안으로는 들어가지 않는다
        for f in self.light_fires():
            fd = dist(nx, ny, f.x, f.y)
            r = f.radius + 0.5
            if fd < r:
                nx = f.x + (nx - f.x) / max(fd, 0.01) * r
                ny = f.y + (ny - f.y) / max(fd, 0.01) * r
        for p in self.people.values():
            if p.active and p.torch > 0:
                pd = dist(nx, ny, p.x, p.y)
                if pd < 4.0:
                    nx = p.x + (nx - p.x) / max(pd, 0.01) * 4.0
                    ny = p.y + (ny - p.y) / max(pd, 0.01) * 4.0
        if self.cell(nx, ny) != CLIFF and not in_wreck(nx, ny):
            tg.x, tg.y = nx, ny
        tg.facing = math.atan2(dy, dx)
        return d

    def _tiger_pick(self, tg):
        best, bd = None, 600.0   # 혼자 다니는 사람은 멀리서도 냄새를 맡는다
        for p in self.people.values():
            if not p.active or self.is_safe(p):
                continue
            d = dist(p.x, p.y, tg.x, tg.y)
            if d < bd:
                best, bd = p, d
        return best

    def _step_tiger(self, tg, dt):
        t = self.t
        if tg.state == "waking":
            if t >= tg.state_t:
                tg.state = "prowl"
                self.broadcast("멀리 숲에서 낮게 우는 소리가 들린다.", "growl_far", snd="growl_far")
            return
        if tg.state == "home":
            d = self._tiger_move(tg, *DEN, 5.0, dt)
            if d < 3:
                del self.tigers[tg.id]
            return
        if tg.state == "flee":
            fx, fy = getattr(tg, "flee_from", DEN)
            ang = math.atan2(tg.y - fy, tg.x - fx)
            self._tiger_move(tg, tg.x + math.cos(ang) * 10, tg.y + math.sin(ang) * 10, 7.5, dt)
            if t >= tg.state_t:
                tg.state = "prowl"
            return
        if tg.state == "fed":
            self._tiger_move(tg, *DEN, 3.0, dt)
            if t >= tg.state_t:
                tg.state = "prowl"
            return

        target = self.people.get(tg.target) if tg.target else None
        if target and (not target.active or self.is_safe(target)):
            if target.active and tg.state in ("stalk", "charge"):
                target.say("호랑이가 낮게 으르렁거리며 물러난다.", "warn")
            target = None
            tg.target = None
            tg.state = "prowl"
            tg.wander = None
        if tg.state == "prowl":
            if not target and self.rng.random() < dt * 0.8:
                target = self._tiger_pick(tg)
                if target:
                    tg.target = target.id
                    tg.state = "approach"
            if not target:
                if not tg.wander or dist(tg.x, tg.y, *tg.wander) < 4 or self.t > getattr(tg, "wander_until", 0):
                    tg.wander_until = self.t + 25
                    # 사람 사는 곳 근처를 맴돈다
                    cx, cy = CAMP
                    alive = [p for p in self.people.values() if p.active]
                    if alive and self.rng.random() < 0.7:
                        q = self.rng.choice(alive)
                        cx, cy = q.x, q.y
                    a = self.rng.random() * math.tau
                    r = 30 + self.rng.random() * 40
                    tg.wander = (clamp(cx + math.cos(a) * r, 40, W - 40), clamp(cy + math.sin(a) * r, 40, H - 40))
                self._tiger_move(tg, *tg.wander, 3.2, dt)
            return
        if not target:
            tg.state = "prowl"
            return
        d = dist(tg.x, tg.y, target.x, target.y)
        if tg.state == "approach":
            self._tiger_move(tg, target.x, target.y, 4.0, dt)
            if d < 26:
                tg.state = "stalk"
                tg.state_t = t + self.rng.uniform(4.5, 7.5)
                tg.circle_dir = self.rng.choice((-1, 1))
                target.out.append({"k": "growl", "m": "가까운 풀숲에서 낮은 숨소리가 들린다... 뭔가 지켜보고 있다.",
                                   "snd": "growl", "x": tg.x, "y": tg.y})
                self.broadcast("어둠 속에서 짐승 숨소리가 들린다.", "growl", tg.x, tg.y, 40, snd="growl")
                for o in self.people.values():
                    if o.bot and dist(o.x, o.y, tg.x, tg.y) < 45:
                        o.bot.on_tiger(tg)
        elif tg.state == "stalk":
            ang = math.atan2(tg.y - target.y, tg.x - target.x) + tg.circle_dir * 0.6
            want = 18.0
            self._tiger_move(tg, target.x + math.cos(ang) * want, target.y + math.sin(ang) * want, 3.4, dt)
            if t >= tg.state_t:
                tg.state = "charge"
                tg.state_t = t + 5.0
                target.out.append({"k": "danger", "m": "호랑이가 덮쳐 온다! 불빛으로 뛰거나 맞서라!", "snd": "roar"})
        elif tg.state == "charge":
            self._tiger_move(tg, target.x, target.y, 8.5, dt)
            if d < 1.5 and t >= tg.cool:
                tg.cool = t + 2.0
                dmg = 45.0
                target.hp -= dmg
                target.action = None
                self.broadcast("호랑이가 누군가를 덮쳤다!", "attack", target.x, target.y, 40, snd="roar")
                target.out.append({"k": "hurt", "m": "호랑이에게 물렸다!", "snd": "hit"})
                if target.hp <= 0:
                    self._down(target, "호랑이")
                    tg.state = "fed"
                    tg.state_t = t + 90
                    tg.target = None
                else:
                    tg.state = "stalk"
                    tg.state_t = t + self.rng.uniform(3, 5)
            elif t >= tg.state_t:
                tg.state = "stalk"
                tg.state_t = t + self.rng.uniform(3, 6)

    # ── 화면에 보낼 상태 ───────────────────────────────────
    def welcome(self, p):
        return {
            "t": "welcome", "you": p.id, "W": W, "H": H, "cell": CELL, "terrain": self.rle,
            "res": [[r.id, r.kind, round(r.x, 1), round(r.y, 1), r.amt] for r in self.res.values()],
            "wreck": [WRECK[0], WRECK[1], WRECK_ANGLE, WRECK_LEN, WRECK_WID],
            "recipes": {k: {"need": v["need"], "hint": v["hint"], "job": v.get("job"), "place": v.get("place", False),
                            "invent": v.get("invent", False), "fire": v.get("fire", False), "tools": v.get("tools", []),
                            "after": v.get("after"), "yield": v.get("yield", 1)}
                        for k, v in RECIPES.items()},
            "memories": self.memories_for(p),
            "items": ITEM_INFO, "jobs": {k: {"clothes": v["clothes"], "talent": v["talent"], "color": v["color"]}
                                          for k, v in JOBS.items()},
            "day": DAY_LEN, "night": NIGHT_LEN,
        }

    def graves_list(self):
        return [[g.id, round(g.x, 1), round(g.y, 1), g.name, g.job, int(g.lived), g.cause, g.inv]
                for g in self.graves.values()]

    def snapshot(self, viewer, res_diff, graves, structs=None):
        ps = []
        for p in self.people.values():
            if not p.present:
                continue
            flags = 0
            if p.run and abs(p.mx) + abs(p.my) > 0: flags |= 1
            if p.downed: flags |= 2
            if p.torch > 0: flags |= 4
            if p.phone_on: flags |= 8
            if p.action: flags |= 16
            if p.warmth < 25: flags |= 32
            if p.hp < 35: flags |= 64
            ps.append([p.id, round(p.x, 2), round(p.y, 2), round(p.facing, 2), flags,
                       self.label_for(viewer, p), p.color,
                       p.action["kind"] if p.action else None])
        tod = self.tod
        s = {
            "t": "s", "time": round(self.t, 2), "tod": round(tod, 1), "dark": round(self.dark, 3),
            "dayNo": self.day_no, "night": self.is_night, "dusk": round(self.until_dusk()),
            "train": round(self.next_train - self.t, 1),
            "ps": ps,
            "ti": [[tg.id, round(tg.x, 2), round(tg.y, 2), round(tg.facing, 2), tg.state] for tg in self.tigers.values()
                   if tg.state not in ("waking",)],
            "fi": [[f.id, round(f.x, 2), round(f.y, 2), round(f.fuel), f.lit, f.pile, round(f.radius, 2)]
                   for f in self.fires.values()],
        }
        if res_diff:
            s["r"] = res_diff
        if graves is not None:
            s["g"] = graves
        if structs is not None:
            s["st"] = structs
            s["vl"] = self.villages_list()
        if viewer:
            a = viewer.action
            s["me"] = {
                "id": viewer.id, "name": viewer.name, "job": viewer.job,
                "alive": viewer.alive, "downed": viewer.downed, "downedLeft": round(viewer.downed_left, 1),
                "waiting": viewer.waiting_train,
                "hp": round(viewer.hp, 1), "hunger": round(viewer.hunger, 1), "warmth": round(viewer.warmth, 1),
                "stamina": round(viewer.stamina), "inv": viewer.inv, "torch": round(viewer.torch),
                "phone": round(viewer.phone_batt), "phoneOn": viewer.phone_on, "lighter": viewer.lighter,
                "whistle": viewer.whistle, "lived": round(self.t - viewer.born), "nights": viewer.nights,
                "act": [a["kind"], round(1 - (a["end"] - self.t) / a["dur"], 2)] if a else None,
                "safe": self.is_safe(viewer) if viewer.active else None,
            }
            if viewer.out:
                s["ev"] = viewer.out
        self.p2_snapshot(viewer, s)
        return s
