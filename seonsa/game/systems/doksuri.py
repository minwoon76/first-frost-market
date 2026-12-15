"""독수리 (칠백쉰일곱째 장 "독수리").

- 겨울 낮, B["dsr.chance"] 확률로 그날 들판 어딘가(마을에서 B["dsr.min"]~B["dsr.max"]m, 마을 쪽 강가 뭍)에
  눈 속에 쓰러진 짐승(dsr_spot)이 있고, 그 하늘에 독수리 떼가 빙빙 돈다. 날마다 자리가 바뀐다 (crc32, 저장 없음).
- 하늘의 독수리 떼는 멀리서도 보인다: 겨울 낮 B["dsr.see"]m 안에 바깥에 있으면 하루 한 번 "○쪽 하늘에 독수리 떼가 빙빙 돈다"
  (_step_doksuri). 하늘을 읽으면 먹을 것이 보인다.
- 뒤지기 (dsr_take): 그 자리 B["dsr.reach"]m 안. 독수리가 푸드덕 흩어지고 뼈 B["dsr.bones"]·가죽 1·
  얼어서 안 상한 생고기 B["dsr.meat"]·독수리 깃 1. 한 사람 하루 한 번 (p.dsr_day).
- 기록: dsr_seen(본 날), dsr_takes.
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, WATER, dist, river_w, river_x
from .pulpiri import dir_name


class DoksuriSystem:
    COMMANDS = {"dsr_take": ("_cmd_dsr_take", True)}

    def dsr_spot(self):
        """오늘 독수리가 도는 자리 (x, y) 또는 None."""
        if self.season != "겨울":
            return None
        key = self.day_no
        c = getattr(self, "_dsr_cache", None)
        if c is not None and c[0] == key:
            return c[1]
        out = None
        h0 = zlib.crc32(f"dsr:{key}".encode())
        if (h0 % 1000) / 1000.0 < B["dsr.chance"]:
            side = 1 if CAMP[0] >= river_x(CAMP[1]) else -1
            for k in range(60):
                h = zlib.crc32(f"dsr:{key}:{k}".encode())
                a = math.radians(h % 360)
                r = B["dsr.min"] + ((h >> 9) % 1000) / 1000.0 * (B["dsr.max"] - B["dsr.min"])
                x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
                if self.cell(x, y) != WATER and (x - river_x(y)) * side > river_w(y) / 2 + 5 and not self.in_shelter(x, y):
                    out = (round(x, 1), round(y, 1))
                    break
        self._dsr_cache = (key, out)
        return out

    def _dsr_open(self, p):
        return not self.is_night and getattr(p, "dsr_day", None) != self.day_no

    def _step_doksuri(self, dt):
        acc = getattr(self, "_dsr_acc", 0.0) + dt
        if acc < 5.0:
            self._dsr_acc = acc
            return
        self._dsr_acc = 0.0
        spot = self.dsr_spot()
        if spot is None or self.is_night:
            return
        x, y = spot
        for p in self.people.values():
            if p.bot or not p.alive or not p.active or getattr(p, "dsr_seen_day", None) == self.day_no or getattr(p, "dsr_day", None) == self.day_no:
                continue
            d = dist(x, y, p.x, p.y)
            if d > B["dsr.see"] or self.in_shelter(p.x, p.y):
                continue
            p.dsr_seen_day = self.day_no
            p.dsr_seen = getattr(p, "dsr_seen", 0) + 1
            p.say(f"{dir_name(x - p.x, y - p.y)}쪽 하늘 멀리 독수리 떼가 크게 원을 그리며 빙빙 돈다 (약 {int(d / 10) * 10}m). 저 아래 눈밭에 무언가 쓰러져 있다는 뜻이다.", "info")

    def _cmd_dsr_take(self, p, msg):
        spot = self.dsr_spot()
        if spot is None or dist(spot[0], spot[1], p.x, p.y) > B["dsr.reach"]:
            return p.say("여긴 아무것도 없다. 독수리가 도는 하늘 아래로 가자.") or True
        if getattr(p, "dsr_day", None) == self.day_no:
            return p.say("이미 다 뒤졌다. 남은 건 독수리 몫이다.") or True
        p.dsr_day = self.day_no
        got = []
        for item, n in (("생고기", int(B["dsr.meat"])), ("뼈", int(B["dsr.bones"])), ("가죽", 1), ("독수리 깃", 1)):
            g = max(0, p.add(item, n))
            if g:
                got.append(f"{item} {g}")
        p.dsr_takes = getattr(p, "dsr_takes", 0) + 1
        p.say("가까이 가자 독수리들이 커다란 날개를 푸드덕 펴고 무겁게 날아올랐다. 눈 속에 쓰러진 짐승 — 추위에 얼어 고기가 안 상했다. "
              + (", ".join(got) + "을(를) 챙겼다. 남은 건 독수리 몫으로 두자." if got else "가방이 꽉 찼다."), "good")
        if p.dsr_takes == 1:
            self.chr_add(f"{p.name}이(가) 겨울 하늘의 독수리 떼를 따라가 눈밭에서 먹을 것을 찾았다")
        return True

    def dsr_view(self, p):
        """[x, y, 거리, 뒤질 수 있나 1/0] (오늘 독수리 자리, 겨울 낮 B["dsr.see"]m 안) 또는 None."""
        if p.bot:
            return None
        spot = self.dsr_spot()
        if spot is None or self.is_night:
            return None
        d = dist(spot[0], spot[1], p.x, p.y)
        if d > B["dsr.see"]:
            return None
        open_ = self._dsr_open(p)
        return [spot[0], spot[1], int(d), 1 if open_ and d <= B["dsr.reach"] else 0, 1 if open_ else 0]
