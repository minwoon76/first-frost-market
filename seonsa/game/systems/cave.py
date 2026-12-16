"""동굴 (백서른두째 장 "동굴").

- 벼랑(CLIFF) 밑 뭍에 굴 어귀가 B["cave.count"] 군데 있다 (seed+5151로 정해짐, 저장 안 함, 스냅샷 "cv", me.caveAll).
- 굴 곁(B["cave.reach"]m)에서 굴 속 살피기(cave_explore): 횃불이 타고 있어야 들어간다 (p.torch > 0). B["cave.time"]초 (FINISH "cave").
  - 박쥐똥(거름보다 진한 거름, 밭에 뿌리면 땅심 B["cave.guano_soil"]), 가끔 수정(귀한 돌), 석회석이 나온다.
  - 한 굴은 사람마다 하루 한 번.
  - 겨울엔 B["cave.bear"] 확률로 겨울잠 자던 곰이 깨어 할퀴고(B["cave.bear_dmg"], 갑옷이 막는다) 빈손으로 나온다.
- 기록: cave_found, cave_trips, crystals, cave_bears.
"""
import math
import random

from ..config import B
from ..terrain import CAMP, W, H, WATER, CLIFF, dist, in_wreck

LOOT = (("박쥐똥", 2, 0.55), ("석회석", 2, 0.3), ("수정", 1, 0.15))


class CaveSystem:
    COMMANDS = {
        "cave_explore": ("_cmd_cave_explore", True),
    }

    def init_cave(self):
        rng = random.Random(self.seed + 5151)
        spots = []
        for _try in range(20000):
            if len(spots) >= int(B["cave.count"]):
                break
            a, r = rng.random() * math.tau, B["cave.near"] + rng.random() * (B["cave.far"] - B["cave.near"])
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if not (20 < x < W - 20 and 20 < y < H - 20) or in_wreck(x, y):
                continue
            if self.cell(x, y) in (WATER, CLIFF) or self.cell(x, y + 3) in (WATER, CLIFF):
                continue
            if self.cell(x, y - 4) != CLIFF and _try < 16000:   # 바로 뒤(북쪽)가 벼랑
                continue
            if any(dist(x, y, sx, sy) < 100 for sx, sy in spots):
                continue
            spots.append((round(x, 1), round(y, 1)))
        self.caves = spots
        self._cave_acc = 0.0

    def cave_near(self, x, y, r):
        best, bd = None, r
        for i, (sx, sy) in enumerate(getattr(self, "caves", ())):
            d = dist(x, y, sx, sy)
            if d <= bd:
                best, bd = i, d
        return best

    def _step_cave(self, dt):
        self._cave_acc += dt
        if self._cave_acc < 2.0:
            return
        self._cave_acc = 0.0
        for p in self.people.values():
            if not p.alive or not p.present or p.bot:
                continue
            i = self.cave_near(p.x, p.y, B["cave.find"])
            if i is None:
                continue
            found = list(getattr(p, "cave_found", None) or [])
            if i not in found:
                found.append(i)
                p.cave_found = found
                p.say("벼랑 밑에 시커먼 굴 어귀가 입을 벌리고 있다. 찬 바람이 새어 나온다. 횃불을 들고 들어가 볼까?", "good")

    def _cmd_cave_explore(self, p, msg):
        i = self.cave_near(p.x, p.y, B["cave.reach"])
        if i is None:
            return p.say("굴 어귀에 서야 한다.")
        if getattr(p, "torch", 0) <= 0:
            return p.say("굴 속은 칠흑이다. 횃불을 붙여 들고 들어가자.")
        if (getattr(p, "cave_day", None) or {}).get(str(i)) == self.day_no:
            return p.say("이 굴은 오늘 이미 샅샅이 뒤졌다. 내일 다시 오자.")
        self._set_action(p, "cave", B["cave.time"], {"i": i})

    def _finish_cave(self, p, a):
        i = a["i"]
        days = dict(getattr(p, "cave_day", None) or {})
        days[str(i)] = self.day_no
        p.cave_day = days
        p.cave_trips = getattr(p, "cave_trips", 0) + 1
        self.bat_disturb(p, i)   # 박쥐가 달아난다 (bakjwi.py)
        if self.season == "겨울" and self.rng.random() < B["cave.bear"]:
            p.cave_bears = getattr(p, "cave_bears", 0) + 1
            hurt = self.beast_hit(p, B["cave.bear_dmg"])
            p.cause = "곰"
            p.say(f"어둠 속에서 거친 숨소리... 겨울잠 자던 곰이 깼다! 앞발에 할퀴어(-{int(hurt)}) 허겁지겁 굴을 빠져나왔다.", "danger")
            if p.hp <= 0:
                self._down(p, "곰")
            return
        got = []
        for item, n, ch in LOOT:
            if self.rng.random() < ch and p.add(item, n) > 0:
                got.append(f"{item} {n}")
                if item == "수정":
                    p.crystals = getattr(p, "crystals", 0) + 1
        if not got and p.add("박쥐똥", 1) > 0:
            got.append("박쥐똥 1")
        p.say("횃불을 비추며 굴 속을 더듬었다. 천장에서 박쥐가 우르르... " + (", ".join(got) + "을(를) 챙겼다." if got else "가방이 꽉 차 아무것도 못 챙겼다."), "good" if got else "warn")
