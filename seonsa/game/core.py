"""세계의 뼈대: 시간, 지형 조회, 자원 배치, 사람 만들기, 보기·목격·알림, 명령 배달, 매 틱 순서.

규칙은 systems/ 의 각 모듈이 맡는다. 모듈은 COMMANDS 표로 자기가 받는 명령을 알리고,
World 가 모든 모듈의 표를 모아 명령을 배달한다. 새 기능은 새 모듈 하나를 만들어 World 에 끼우면 된다.
"""
import math
import random

from . import config as cfg
from .config import B, WORLD, RESOURCES
from .entities import Res, Person

COPPER_ID0 = 8_000_000   # 구리돌 번호 (나중에 더해진 자원이라 따로 센다)
HEMP_ID0 = 8_100_000     # 강가 삼 번호
RICE_ID0 = 8_200_000     # 강 하류 습지의 들벼 번호
HERB_ID0 = 8_300_000     # 숲 그늘의 약초 번호
TIN_ID0 = 8_400_000      # 강 건너편의 주석돌 번호
SALT_ID0 = 8_500_000     # 먼 소금밭 번호
HIVE_ID0 = 8_600_000     # 숲 나무의 벌집 번호
ACORN_ID0 = 8_700_000    # 참나무 밑 도토리 번호
MUSH_ID0 = 8_800_000     # 숲 버섯·독버섯 번호
INDIGO_ID0 = 8_900_000   # 들판 쪽 번호
JADE_ID0 = 9_000_000     # 강가 옥돌 번호
MULB_ID0 = 9_100_000     # 숲 가장자리 뽕나무 번호
GINSENG_ID0 = 9_200_000  # 깊은 숲 산삼 번호 (백셋째 장 "심마니")
from .terrain import (W, H, CELL, GN, DAY_LEN, CYCLE, FADE, TICK, WATER, GRAVEL, FOREST, ROCK, MEADOW, CLIFF,
                      CAMP, DEN, river_x, river_w, in_wreck, gen_terrain, rle, dist, clamp)


class WorldCore:
    # 각 시스템 모듈이 자기 명령을 적는 표: {"명령": ("메서드 이름", 살아서 움직일 수 있어야 하는가)}
    COMMANDS = {}

    def __init__(self, seed=20261126):
        self.seed = seed
        self.rng = random.Random(seed)
        self.terrain = gen_terrain(seed)
        self.rle = [rle(r) for r in self.terrain]
        self.t = DAY_LEN - B["time.dusk_in"]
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
        self.on_life_end = None   # 서버가 운영 지표용으로 넣는 함수 (사람, 사인)
        self._gen_resources()
        self._gen_copper()
        self._gen_hemp()
        self._gen_rice()
        self._gen_herb()
        self._gen_tin()
        self._gen_salt()
        self._gen_hive()
        self._gen_acorn()
        self._gen_mushroom()
        self._gen_indigo()
        self._gen_jade()
        self._gen_mulberry()
        self._gen_ginseng()
        self._init_systems()
        cfg.listen(self._on_config_changed)

    # 모든 시스템 모듈의 명령 표를 하나로 모은다
    @classmethod
    def command_table(cls):
        if "_cmd_table" not in cls.__dict__:
            table = {}
            for klass in reversed(cls.__mro__):
                table.update(klass.__dict__.get("COMMANDS", {}))
            cls._cmd_table = table
        return cls._cmd_table

    def _init_systems(self):
        """모듈마다 init_<이름> 이 있으면 정해진 순서로 부른다 (World.SYSTEM_INIT)."""
        for name in self.SYSTEM_INIT:
            getattr(self, name)()

    def _on_config_changed(self):
        """관리자가 값을 바꾸면: 자원 최대량을 맞추고, 화면에 새 테이블을 보낸다."""
        for r in self.res.values():
            spec = RESOURCES.get(r.kind)
            if spec and r.max != spec["max"]:
                r.max = spec["max"]
                if r.amt > r.max:
                    r.amt = r.max
                    self.res_changed.add(r.id)
                elif r.amt < r.max and r.regrow_at is None:
                    r.regrow_at = self.t + spec["regrow"]

    def nid(self):
        self.next_id += 1
        return self.next_id

    # ── 지형 조회 ──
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
                GRAVEL: (("stone", 0.030), ("flint", 0.010), ("shell", 0.014))}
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
        for kind, n, rad in (("grass", 10, 35), ("stone", 6, 35), ("tree", 6, 50), ("bush", 3, 45), ("flint", 1, 25), ("shell", 4, 25)):
            for _ in range(n):
                for _try in range(30):
                    a = rng.random() * math.tau
                    r = 12 + rng.random() * rad
                    x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
                    want = GRAVEL if kind in ("flint", "shell") else None
                    c = self.cell(x, y)
                    if c in (WATER, CLIFF) or in_wreck(x, y):
                        continue
                    if want and c != want:
                        x, y = river_x(CAMP[1]) + river_w(CAMP[1]) / 2 + 2.5, CAMP[1] + rng.uniform(-30, 30)
                        y = clamp(y, 30, H - 30)
                        x = river_x(y) + river_w(y) / 2 + 2.5
                    self._add_res(kind, x, y)
                    break

    def _gen_copper(self):
        """구리돌: 바위 지대에 드문드문. 다른 자원 뒤에, 따로 떨어진 번호로 만든다 (예전 저장 파일의 번호와 겹치지 않게)"""
        rng = random.Random(self.seed + 1414)
        n = 0
        near = []
        for gy in range(0, GN, 2):
            for gx in range(0, GN, 2):
                if self.terrain[gy][gx] != ROCK or rng.random() >= 0.006 * 4:
                    continue
                x, y = (gx + rng.random() * 2) * CELL, (gy + rng.random() * 2) * CELL
                n += 1
                self._add_res("copper", x, y, rid=COPPER_ID0 + n)
                near.append(dist(x, y, *CAMP))
        if not near or min(near) > 160:   # 도착 지점에서 너무 멀면 가까운 바위(없으면 강가 자갈밭)에 몇 개 보장
            for k in range(3):
                for _try in range(200):
                    a, r = rng.random() * math.tau, 60 + rng.random() * 90
                    x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
                    if self.cell(x, y) in (ROCK, GRAVEL) and not in_wreck(x, y):
                        n += 1
                        self._add_res("copper", x, y, rid=COPPER_ID0 + n)
                        break

    def _gen_hemp(self):
        """삼: 강가 둔치에 무리 지어 자란다 (양쪽 강둑, 몇십 m마다 한 무리). 도착 지점 가까이에 한 무리 보장."""
        rng = random.Random(self.seed + 1515)
        n = 0
        y = 20.0
        while y < H - 20:
            y += 25 + rng.random() * 45
            if rng.random() < 0.55:
                side = 1 if rng.random() < 0.5 else -1
                for k in range(2 + int(rng.random() * 3)):
                    yy = clamp(y + rng.uniform(-6, 6), 10, H - 10)
                    x = river_x(yy) + side * (river_w(yy) / 2 + 2.0 + rng.random() * 4)
                    if self.cell(x, yy) in (WATER, CLIFF) or in_wreck(x, yy):
                        continue
                    n += 1
                    self._add_res("hemp", x, yy, rid=HEMP_ID0 + n)
        for k in range(3):
            yy = CAMP[1] + 40 + k * 3
            x = river_x(yy) + (river_w(yy) / 2 + 2.5) * (1 if CAMP[0] > river_x(CAMP[1]) else -1)
            if self.cell(x, yy) not in (WATER, CLIFF) and not in_wreck(x, yy):
                n += 1
                self._add_res("hemp", x, yy, rid=HEMP_ID0 + n)

    def _gen_rice(self):
        """들벼: 도착 지점에서 꽤 먼 강가 습지 몇 곳에 무리 지어 자란다 (멀리 나가 볼 까닭)"""
        rng = random.Random(self.seed + 1717)
        n = 0
        spots = 0
        for _try in range(400):
            if spots >= 5:
                break
            y = rng.uniform(30, H - 30)
            side = 1 if rng.random() < 0.5 else -1
            x0 = river_x(y) + side * (river_w(y) / 2 + 2.5)
            if not (220 < dist(x0, y, *CAMP) < 520) or self.cell(x0, y) in (WATER, CLIFF):
                continue
            spots += 1
            for k in range(3 + int(rng.random() * 2)):
                yy = clamp(y + rng.uniform(-5, 5), 10, H - 10)
                x = river_x(yy) + side * (river_w(yy) / 2 + 1.5 + rng.random() * 3)
                if self.cell(x, yy) in (WATER, CLIFF):
                    continue
                n += 1
                self._add_res("wildrice", x, yy, rid=RICE_ID0 + n)

    def _gen_herb(self):
        """약초: 큰 나무 그늘에 드문드문 (도착 지점 곁 나무 몇 그루 밑엔 꼭)."""
        rng = random.Random(self.seed + 1919)
        trees = sorted((r for r in self.res.values() if r.kind == "tree"), key=lambda r: r.id)
        near = sorted(trees, key=lambda r: dist(r.x, r.y, *CAMP))
        pick = [t for t in near if 25 < dist(t.x, t.y, *CAMP) < 90][:3] + [t for t in trees if rng.random() < 0.05]
        n = 0
        for t in pick:
            a = rng.random() * 6.283
            x, y = clamp(t.x + math.cos(a) * 2.4, 10, W - 10), clamp(t.y + math.sin(a) * 2.4, 10, H - 10)
            if self.cell(x, y) in (WATER, CLIFF) or in_wreck(x, y):
                continue
            n += 1
            self._add_res("herb", x, y, rid=HERB_ID0 + n)

    def _gen_tin(self):
        """주석돌: 강 건너편(도착 지점 반대쪽) 기슭에만. 도착 지점 곁 건너편 둔덕에 몇 덩이 + 건너편 바위 지대에 드문드문."""
        rng = random.Random(self.seed + 2222)
        side = -1 if CAMP[0] > river_x(CAMP[1]) else 1   # 건너편
        n = 0
        def put(x, y):
            nonlocal n
            if not (10 < x < W - 10 and 10 < y < H - 10) or self.cell(x, y) in (WATER, CLIFF) or in_wreck(x, y):
                return False
            n += 1
            self._add_res("tin", x, y, rid=TIN_ID0 + n)
            return True
        for k in range(6):   # 도착 지점 건너편: 강에서 18~60m
            for _try in range(40):
                yy = CAMP[1] + rng.uniform(-90, 90)
                if put(river_x(yy) + side * (river_w(yy) / 2 + 18 + rng.random() * 42), yy):
                    break
        for gy in range(0, GN, 3):   # 건너편 바위 지대에 드문드문
            for gx in range(0, GN, 3):
                if self.terrain[gy][gx] != ROCK or rng.random() >= 0.01 * 9:
                    continue
                x, y = (gx + rng.random() * 3) * CELL, (gy + rng.random() * 3) * CELL
                if (x - river_x(y)) * side > river_w(y) / 2 + 5:
                    put(x, y)

    def _gen_salt(self):
        """소금밭: 도착 지점에서 멀리(B 없이 450~750m), 강의 이쪽 기슭 너른 땅에 하얗게 소금이 앉은 곳 몇 군데. 호랑이 굴 곁은 피한다."""
        rng = random.Random(self.seed + 2626)
        side = 1 if CAMP[0] > river_x(CAMP[1]) else -1
        n, flats = 0, 0
        for _try in range(4000):
            if flats >= 3:
                break
            a, r = rng.random() * math.tau, 450 + rng.random() * 300
            cx, cy = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if not (20 < cx < W - 20 and 20 < cy < H - 20) or (cx - river_x(cy)) * side < river_w(cy) / 2 + 12:
                continue
            if self.cell(cx, cy) not in (MEADOW, GRAVEL) or dist(cx, cy, *DEN) < 220 or in_wreck(cx, cy):
                continue
            flats += 1
            for k in range(5):   # 한 소금밭에 다섯 무더기
                x, y = cx + rng.uniform(-6, 6), cy + rng.uniform(-6, 6)
                if self.cell(x, y) in (WATER, CLIFF):
                    continue
                n += 1
                self._add_res("salt", x, y, rid=SALT_ID0 + n)

    def _gen_acorn(self):
        """도토리: 참나무(숲 나무 몇 그루) 밑에 떨어진다. 도착 지점 40~120m 나무 네 그루엔 꼭."""
        rng = random.Random(self.seed + 4141)
        trees = sorted((r for r in self.res.values() if r.kind == "tree"), key=lambda r: r.id)
        near = sorted(trees, key=lambda r: dist(r.x, r.y, *CAMP))
        pick = [t for t in near if 40 < dist(t.x, t.y, *CAMP) < 120][:4] + [t for t in trees if rng.random() < 0.03]
        n = 0
        for t in pick:
            x, y = t.x - 1.2, t.y + 0.8
            if self.cell(x, y) in (WATER, CLIFF) or in_wreck(x, y):
                continue
            n += 1
            self._add_res("acorn", x, y, rid=ACORN_ID0 + n)

    def _gen_mulberry(self):
        """뽕나무: 숲 가장자리(들판과 맞닿은 숲)에 드문드문. 도착 지점 40~90m에 셋은 꼭."""
        rng = random.Random(self.seed + 8181)
        n = 0
        got = 0
        for _try in range(4000):
            if got >= 3:
                break
            a, r = rng.random() * math.tau, 40 + rng.random() * 50
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if self.cell(x, y) == MEADOW and not in_wreck(x, y) and any(self.cell(x + dx, y + dy) == FOREST for dx, dy in ((6, 0), (-6, 0), (0, 6), (0, -6))):
                n += 1
                got += 1
                self._add_res("mulberry", x, y, rid=MULB_ID0 + n)
        for gy in range(0, GN, 4):
            for gx in range(0, GN, 4):
                if self.terrain[gy][gx] != MEADOW or rng.random() >= 0.004:
                    continue
                x, y = (gx + rng.random() * 4) * CELL, (gy + rng.random() * 4) * CELL
                if self.cell(x, y) == MEADOW and not in_wreck(x, y):
                    n += 1
                    self._add_res("mulberry", x, y, rid=MULB_ID0 + n)

    def _gen_ginseng(self):
        """산삼: 사방이 숲인 깊은 숲에만 아주 드물게. 도착 지점 150~320m 깊은 숲에 둘은 꼭."""
        rng = random.Random(self.seed + 9393)
        n = 0
        def deep(x, y):
            return self.cell(x, y) == FOREST and not in_wreck(x, y) and all(self.cell(x + dx, y + dy) == FOREST for dx, dy in ((8, 0), (-8, 0), (0, 8), (0, -8)))
        got = 0
        for _try in range(6000):
            if got >= 2:
                break
            a, r = rng.random() * math.tau, 150 + rng.random() * 170
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if 10 < x < W - 10 and 10 < y < H - 10 and deep(x, y):
                n += 1
                got += 1
                self._add_res("ginseng", x, y, rid=GINSENG_ID0 + n)
        for gy in range(0, GN, 5):
            for gx in range(0, GN, 5):
                if self.terrain[gy][gx] != FOREST or rng.random() >= 0.0015:
                    continue
                x, y = (gx + rng.random() * 5) * CELL, (gy + rng.random() * 5) * CELL
                if 10 < x < W - 10 and 10 < y < H - 10 and deep(x, y) and dist(x, y, *CAMP) > 150:
                    n += 1
                    self._add_res("ginseng", x, y, rid=GINSENG_ID0 + n)

    def _gen_jade(self):
        """옥돌: 강가 자갈밭에 아주 드물게. 도착 지점 50~160m 자갈밭·바위에 셋은 꼭."""
        rng = random.Random(self.seed + 7171)
        n = 0
        for gy in range(0, GN, 3):
            for gx in range(0, GN, 3):
                if self.terrain[gy][gx] != GRAVEL or rng.random() >= 0.01:
                    continue
                x, y = (gx + rng.random() * 3) * CELL, (gy + rng.random() * 3) * CELL
                if self.cell(x, y) != GRAVEL or in_wreck(x, y):
                    continue
                n += 1
                self._add_res("jade", x, y, rid=JADE_ID0 + n)
        got = 0
        for _try in range(3000):
            if got >= 3:
                break
            a, r = rng.random() * math.tau, 50 + rng.random() * 110
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if self.cell(x, y) in (GRAVEL, ROCK) and not in_wreck(x, y):
                n += 1
                got += 1
                self._add_res("jade", x, y, rid=JADE_ID0 + n)

    def _gen_indigo(self):
        """쪽: 들판 덤불 곁에 포기째 자란다. 도착 지점 30~130m 덤불 네 곳엔 꼭."""
        rng = random.Random(self.seed + 6161)
        bushes = sorted((r for r in self.res.values() if r.kind == "bush"), key=lambda r: r.id)
        near = sorted(bushes, key=lambda r: dist(r.x, r.y, *CAMP))
        pick = [b for b in near if 30 < dist(b.x, b.y, *CAMP) < 130][:4] + [b for b in bushes if rng.random() < 0.03]
        n = 0
        for b in pick:
            x, y = b.x + 1.6, b.y - 0.6
            if self.cell(x, y) in (WATER, CLIFF) or in_wreck(x, y):
                continue
            n += 1
            self._add_res("indigo", x, y, rid=INDIGO_ID0 + n)

    def _gen_mushroom(self):
        """버섯과 독버섯: 숲 나무 밑 그늘에 섞여 난다. 도착 지점 30~110m 나무 여섯 그루엔 꼭 (버섯·독버섯 번갈아)."""
        rng = random.Random(self.seed + 5151)
        trees = sorted((r for r in self.res.values() if r.kind == "tree"), key=lambda r: r.id)
        near = sorted(trees, key=lambda r: dist(r.x, r.y, *CAMP))
        pick = [t for t in near if 30 < dist(t.x, t.y, *CAMP) < 110][:6] + [t for t in trees if rng.random() < 0.03]
        n = 0
        for i, t in enumerate(pick):
            kind = "mushroom" if i % 2 == 0 else "toadstool"
            x, y = t.x + 0.9, t.y + 1.3
            if self.cell(x, y) in (WATER, CLIFF) or in_wreck(x, y):
                continue
            n += 1
            self._add_res(kind, x, y, rid=MUSH_ID0 + n)

    def _gen_hive(self):
        """벌집: 숲 큰 나무에 드문드문 (도착 지점에서 60~160m 나무 몇 그루엔 꼭, 호랑이 굴 곁은 빼고)."""
        rng = random.Random(self.seed + 3131)
        trees = sorted((r for r in self.res.values() if r.kind == "tree"), key=lambda r: r.id)
        near = sorted(trees, key=lambda r: dist(r.x, r.y, *CAMP))
        pick = [t for t in near if 60 < dist(t.x, t.y, *CAMP) < 160][:3] + [t for t in trees if rng.random() < 0.006]
        n = 0
        for t in pick:
            if dist(t.x, t.y, *DEN) < 120:
                continue
            x, y = t.x + 1.0, t.y + 0.5   # 나무 앞쪽 가지에 매달려 보이게
            if self.cell(x, y) in (WATER, CLIFF) or in_wreck(x, y) or any(q.kind == "hive" and dist(q.x, q.y, x, y) < 20 for q in self.res.values()):
                continue
            n += 1
            self._add_res("hive", x, y, rid=HIVE_ID0 + n)

    def _add_res(self, kind, x, y, rid=None):
        r = Res(rid if rid is not None else self.nid(), kind, x, y)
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

    # ── 시간 ──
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
            return max((tod - (DAY_LEN - FADE)) / FADE, self.ilsik_dark())
        return self.ilsik_dark()   # 한낮 일식 (ilsik.py)

    def until_dusk(self):
        tod = self.tod
        return DAY_LEN - tod if tod < DAY_LEN else CYCLE - tod + DAY_LEN

    # ── 사람 ──
    def new_name(self):
        for _ in range(200):
            n = self.rng.choice(WORLD["names_family"]) + self.rng.choice(WORLD["names_given"])
            if n not in self.used_names:
                self.used_names.add(n)
                return n
        return "이름모를" + str(self.nid())

    def create_person(self, name, job, token=None):
        from .config import JOBS
        if job not in JOBS:
            job = "회사원"
        name = (name or "").strip()[:8] or self.new_name()
        p = Person(self.nid(), name, job, self.t, token)
        extra = self.rng.choice(WORLD["extra_pocket"])
        p.add(extra)
        if extra == "휴대폰":
            p.phone_batt = B["tools.phone_battery"]
        p.waiting_train = True
        p.known.add(p.id)
        self.learn_memories(p)
        self.people[p.id] = p
        return p

    def lit_by(self, x, y):
        """사람 눈에 보일 만큼 밝은가"""
        if self.dark < 0.6:
            return True
        if self.fire_at(x, y, 2) or self.torchpost_at(x, y, 1) or self.fly_lit(x, y):
            return True
        for p in self.people.values():
            if p.active and (p.torch > 0 or p.phone_on) and dist(x, y, p.x, p.y) < 8:
                return True
        return False

    def is_safe(self, p):
        """맹수가 덮치지 못하는 곳인가. 이유를 돌려준다."""
        if p.action and p.action.get("kind") in ("balloon", "glide", "rail", "plane"):   # 행글라이더 (geullaideo.py)도
            return "sky"   # 열기구 위 (yeolgi.py)
        if p.action and p.action.get("kind") == "climb" and self.t < p.action["end"]:   # 사다리로 오른 나무 위 (sadari.py)
            return "tree"
        if self.fire_at(p.x, p.y):
            return "fire"
        if in_wreck(p.x, p.y):
            return "wreck"
        if self.in_shelter(p.x, p.y):
            return "shelter"
        if self.in_fence(p.x, p.y):
            return "fence"
        if p.torch > 0:
            return "torch"
        if self.beacon_safe(p.x, p.y) or self.torchpost_at(p.x, p.y) or self.daljip_at(p.x, p.y) or self.deung_at(p.x, p.y):   # 타는 달집 (daljip.py), 켜진 연등 (yeondeung.py)
            return "fire"
        group = sum(1 for o in self.people.values() if o is not p and o.active and dist(o.x, o.y, p.x, p.y) < 6)
        if hasattr(self, "gd_guard"):
            group += self.gd_guard(p)   # 길동무는 혼자라도 무리로 친다 (487장)
        if group >= B["tiger.group_size"]:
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
                seen = getattr(o, "_wit_seen", None)
                if seen is None:
                    seen = o._wit_seen = {}   # 재미 시험: 이웃이 장작더미 가지를 불에 넣을 때마다 "기억:" 알림 서른두 번 → 같은 사람의 같은 일은 한동안 한 번만 알린다 (주민 기억은 그대로)
                if self.t - seen.get((actor.id, txt), -1e9) >= B["witness.repeat_gap"]:
                    seen[(actor.id, txt)] = self.t
                    if len(seen) > 200:
                        for k in sorted(seen, key=seen.get)[:100]:
                            del seen[k]
                    o.out.append({"k": "memory", "m": txt, "who": actor.id})
                if o.bot:
                    o.bot.on_witness(actor, txt)

    def broadcast(self, text, kind="world", at_x=None, at_y=None, radius=None, /, **extra):
        """at_x/at_y/radius 를 주면 그 둘레 사람에게만. extra 는 사건에 그대로 실린다 (x, y 도 실을 수 있다)."""
        ev = {"k": kind, "m": text}
        ev.update(extra)
        if at_x is None:
            self.events.append(ev)
        else:
            for o in self.people.values():
                if o.alive and not o.waiting_train and dist(o.x, o.y, at_x, at_y) <= radius:
                    o.out.append(dict(ev))

    def bots_near(self, x, y, r, exclude=None):
        return [o for o in self.people.values() if o.bot and o is not exclude and dist(o.x, o.y, x, y) < r]

    # ── 명령 배달 (사람과 AI 주민 공통) ──
    def command(self, p, msg):
        entry = self.command_table().get(msg.get("t"))
        if not entry:
            return
        method, need_active = entry
        if need_active and not p.active:
            return
        return getattr(self, method)(p, msg)

    # ── 낮과 밤이 바뀌는 순간 ──
    def _step_clock(self, dt):
        night = self.is_night
        if night and not self.was_night:
            self.night_index += 1
            self.broadcast("해가 졌다. 숲 쪽이 조용해졌다.", "dusk", snd="dusk")
            self.on_dusk()
        if not night and self.was_night:
            self.broadcast(f"동이 튼다. {self.day_no}일째 아침.", "dawn", snd="dawn")
            for p in self.people.values():
                if p.active:
                    p.nights += 1
                    p.out.append({"k": "survived", "m": f"밤을 버텼다! ({p.nights}번째 밤)", "n": p.nights})
            self.on_dawn()
        self.was_night = night

    # ── 매 틱: World.SYSTEM_STEPS 순서대로 ──
    def step(self, dt=TICK):
        self.t += dt
        steps = self.__dict__.get("_bound_steps")
        if steps is None or steps[0] is not self.SYSTEM_STEPS or steps[2] is not self:   # 매 틱 850번 getattr 하지 않게 한 번 묶어 둔다
            steps = (self.SYSTEM_STEPS, [getattr(self, name) for name in self.SYSTEM_STEPS], self)
            self.__dict__["_bound_steps"] = steps
        for fn in steps[1]:
            fn(dt)
