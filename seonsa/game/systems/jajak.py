"""자작나무 숲 (오백아흔다섯째 장 "자작나무 숲").

- 불에서 B["bch.near"]~B["bch.far"]m, 북쪽 숲속에 하얀 자작나무가 모여 선 숲이 있다 (숲 칸이 가장 많이 모인 곳, crc32 — 저장 안 함).
  처음 B["bch.see"]m 안에 오면 알아본다.
- 껍질 벗기기 (bch_peel, 숲 B["bch.r"]m 안, 하루 한 번, 돌날): 종이처럼 얇은 **자작나무 껍질** B["bch.n"]장.
  겉껍질만 살살 벗기니 나무는 상하지 않는다.
- 자작나무 껍질은 기름기가 있어 젖어도 탄다 — 불쏘시개(solbang.pine_tinder)로 쓰면 불이 붙을 확률 ×B["bch.light"].
  비·눈보라 속 지붕 없는 곳에서는 마른풀·낙엽이 눅어 불붙을 확률이 ×B["bch.wet"]로 준다. 그때 자작나무 껍질을 먼저 쓴다.
- 기록: bch_seen, bch_day, bch_peels, bch_lit(껍질로 붙인 불), bch_wet_lit(비 속에서 붙인 불).
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, FOREST, dist

BARK = "자작나무 껍질"


class JajakSystem:
    COMMANDS = {"bch_peel": ("_cmd_bch_peel", True)}

    def bch_spot(self):
        c = getattr(self, "_bch_cache", None)
        if c is not None:
            return c
        best, best_n = None, -1
        for k in range(200):
            h = zlib.crc32(f"bch:{k}".encode())
            a = math.radians(200 + h % 140)   # 북쪽 반 (서북~동북)
            r = B["bch.near"] + (h >> 9) % max(1, int(B["bch.far"] - B["bch.near"]))
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if self.cell(x, y) != FOREST:
                continue
            n = sum(1 for dx in (-8, 0, 8) for dy in (-8, 0, 8) if self.cell(x + dx, y + dy) == FOREST)
            if n > best_n:
                best, best_n = (round(x, 1), round(y, 1)), n
                if n == 9:
                    break
        self._bch_cache = best or (round(CAMP[0], 1), round(CAMP[1] - B["bch.near"], 1))
        return self._bch_cache

    def _bch_in(self, p):
        x, y = self.bch_spot()
        return dist(x, y, p.x, p.y) <= B["bch.r"]

    def _cmd_bch_peel(self, p, msg):
        if not self._bch_in(p):
            return p.say("자작나무 숲으로 가야 한다.") or True
        if not p.has("돌날"):
            return p.say("돌날로 겉껍질에 금을 긋고 살살 벗겨야 한다.") or True
        if getattr(p, "bch_day", None) == self.day_no:
            return p.say("오늘은 이만 벗기자. 한 나무에서 너무 벗기면 나무가 춥다.") or True
        n = p.add(BARK, int(B["bch.n"]))
        if not n:
            return p.say("가방이 꽉 찼다.", "warn") or True
        p.bch_day = self.day_no
        first = not getattr(p, "bch_peels", 0)
        p.bch_peels = getattr(p, "bch_peels", 0) + 1
        p.out.append({"k": "got", "m": f"+{BARK} {n}", "item": BARK})
        if first:
            p.say("하얀 자작나무 줄기에 돌날로 금을 긋고 겉껍질을 살살 벗겼다. 종이처럼 얇고 반들반들하다. "
                  "기름기가 있어 젖어도 불이 붙는다더니, 비 오는 날 불쏘시개로 딱이다.", "good")
        else:
            p.say(f"자작나무 껍질 {n}장을 벗겼다.", "good")
        return True

    def bch_wet(self, p):
        """비·눈보라 속 지붕 없는 곳: 마른풀이 눅는다."""
        return self.weather in ("rain", "storm") and not self.in_shelter(p.x, p.y)

    def bch_first(self, p):
        """불쏘시개로 자작나무 껍질을 먼저 쓰나: 껍질이 있고, 젖었거나 솔방울이 없을 때."""
        return p.has(BARK) and (self.bch_wet(p) or not p.has("솔방울"))

    def bch_use(self, p):
        """solbang.pine_use: 껍질로 불을 붙였다."""
        if not p.take(BARK):
            return False
        p.bch_lit = getattr(p, "bch_lit", 0) + 1
        if self.bch_wet(p):
            p.bch_wet_lit = getattr(p, "bch_wet_lit", 0) + 1
            if p.bch_wet_lit == 1:
                p.say("빗속인데도 자작나무 껍질이 자작자작 소리를 내며 타올랐다. 이름이 그래서 자작나무구나.", "good")
                self.chr_add(f"{p.name}이(가) 빗속에서 자작나무 껍질로 불을 살렸다")
        elif p.bch_lit == 1:
            p.say("자작나무 껍질에 불똥이 닿자 자작자작 타오른다. 검은 연기에 기름 냄새.", "good")
        return True

    def _step_jajak(self, dt):
        self._bch_acc = getattr(self, "_bch_acc", 0.0) + dt
        if self._bch_acc < 5.0:
            return
        self._bch_acc = 0.0
        x, y = self.bch_spot()
        for p in self.people.values():
            if p.bot or not p.alive or not p.active or getattr(p, "bch_seen", None):
                continue
            if dist(x, y, p.x, p.y) <= B["bch.see"]:
                p.bch_seen = self.day_no
                p.say("숲 사이로 하얀 줄기들이 빼곡히 섰다. 자작나무 숲이다! 껍질이 종이처럼 벗겨져 바람에 팔랑인다.", "info")

    def bch_view(self, p):
        """[x, y, 철(0 봄 1 여름 2 가을 3 겨울), 숲 안, 벗길 수 있나] — B["bch.show"]m 안에서만."""
        if p.bot:
            return None
        x, y = self.bch_spot()
        if dist(x, y, p.x, p.y) > B["bch.show"]:
            return None
        sea = {"봄": 0, "여름": 1, "가을": 2, "겨울": 3}.get(self.season, 1)
        inn = self._bch_in(p)
        can = 1 if (inn and p.has("돌날") and getattr(p, "bch_day", None) != self.day_no) else 0
        return [x, y, sea, 1 if inn else 0, can]
