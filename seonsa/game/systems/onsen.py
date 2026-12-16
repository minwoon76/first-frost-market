"""온천 (백열아홉째 장 "온천").

- 골짜기 깊은 곳(도착 지점에서 B["onsen.near"]~B["onsen.far"]m) 바위 곁 두어 군데서 뜨거운 물이 솟는다 (seed로 정해짐, 저장 안 함).
  B["onsen.sight"]m 안에 들면 하얀 김이 보이고(스냅샷 "os"), B["onsen.find"]m 안에 들면 찾았다고 적는다 (onsen_found).
- 샘 곁(B["onsen.reach"]m)에서 몸 담그기(onsen_bath): B["onsen.time"]초.
  끝나면 체온이 가득, 체력 B["onsen.heal"], 고뿔·배탈·학질·돌림병이 낫고, 기쁨 B["onsen.joy"]. 겨울이면 체력 B["onsen.winter"]배.
- 기록: onsen_found(찾은 샘 번호 목록), onsen_baths, onsen_cures.
"""
import math
import random

from ..config import B
from ..terrain import dist, in_wreck, CAMP, W, H, WATER, CLIFF, ROCK


class OnsenSystem:
    COMMANDS = {
        "onsen_bath": ("_cmd_onsen_bath", True),
    }

    def init_onsen(self):
        rng = random.Random(self.seed + 4242)
        spots = []
        for _try in range(8000):
            if len(spots) >= 2:
                break
            a, r = rng.random() * math.tau, B["onsen.near"] + rng.random() * (B["onsen.far"] - B["onsen.near"])
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if not (20 < x < W - 20 and 20 < y < H - 20) or in_wreck(x, y):
                continue
            if any(self.cell(x + dx, y + dy) in (WATER, CLIFF) for dx in (-4, 0, 4) for dy in (-4, 0, 4)):
                continue
            rocky = any(self.cell(x + dx, y + dy) == ROCK for dx in range(-12, 13, 4) for dy in range(-12, 13, 4))
            if not rocky and _try < 6000:
                continue
            if any(dist(x, y, sx, sy) < 120 for sx, sy in spots):
                continue
            spots.append((round(x, 1), round(y, 1)))
        self.onsen = spots

    def onsen_near(self, x, y, r):
        best, bd = None, r
        for i, (sx, sy) in enumerate(getattr(self, "onsen", ())):
            d = dist(x, y, sx, sy)
            if d <= bd:
                best, bd = i, d
        return best

    def onsen_view(self, p):
        return [[sx, sy] for sx, sy in getattr(self, "onsen", ()) if dist(p.x, p.y, sx, sy) < B["onsen.sight"]]

    def _step_onsen(self, dt):
        self._onsen_acc = getattr(self, "_onsen_acc", 0.0) + dt
        if self._onsen_acc < 1.0:
            return
        self._onsen_acc = 0.0
        for p in self.people.values():
            if not p.alive or not p.present or p.bot:
                continue
            i = self.onsen_near(p.x, p.y, B["onsen.find"])
            if i is None:
                continue
            found = list(getattr(p, "onsen_found", None) or [])
            if i not in found:
                found.append(i)
                p.onsen_found = found
                p.say("바위 틈에서 하얀 김이 뭉게뭉게... 손을 넣어 보니 뜨끈하다! 온천이다. 몸을 담그면 언 몸이 풀리고 병이 낫겠다.", "good")

    def _cmd_onsen_bath(self, p, msg):
        i = self.onsen_near(p.x, p.y, B["onsen.reach"])
        if i is None:
            return p.say("뜨거운 샘 곁에 서야 한다.")
        self._set_action(p, "onsen", B["onsen.time"], {"i": i})

    def _finish_onsen(self, p, a):
        i = a.get("i")
        if i is None or i >= len(self.onsen) or dist(p.x, p.y, *self.onsen[i]) > B["onsen.reach"] + 1:
            return p.say("샘에서 너무 멀어졌다.")
        winter = self.season == "겨울"
        p.warmth = 100.0
        p.hp = min(100.0, p.hp + B["onsen.heal"] * (B["onsen.winter"] if winter else 1.0))
        p.joy = max(getattr(p, "joy", 0.0), B["onsen.joy"])
        p.onsen_baths = getattr(p, "onsen_baths", 0) + 1
        cured = getattr(p, "ill", "")
        if cured:
            self.cure(p)
            p.onsen_cures = getattr(p, "onsen_cures", 0) + 1
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 온천에 몸을 담그고 콧노래를 부른다.", p.x, p.y)
        return p.say("어흐... 뜨끈한 물에 몸을 담갔다. 출근길 지하철 생각이 다 녹아내린다." + (" 눈 내리는 날의 온천이라니!" if winter else "")
                     + (f" {cured}도 씻은 듯 나았다." if cured else ""), "good")
