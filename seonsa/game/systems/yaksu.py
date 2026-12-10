"""약수터 (이백예순셋째 장 "약수터").

- 첫 열차가 선 곳 곁(B["yaksu.home"]m 언저리)에 한 곳은 꼭 있다 (yaksu_home).
- 골짜기 곳곳 바위틈에서 맑은 샘이 솟는다: 땅을 B["yaksu.grid"]m 칸으로 나눠 칸마다 B["yaksu.rate"] 확률로 한 곳
  (세계 씨앗으로 정해져 늘 같은 자리, 물·벼랑·강가 B["yaksu.river"]m 안은 빼고) (yaksu_spots).
- 약수 마시기(yaksu_drink, 곁 B["yaksu.reach"]m): 하루 한 번. 기운이 가득 차고 체력 B["yaksu.heal"], 기쁨.
  해 뜰 무렵(낮의 앞 B["yaksu.dawn"])에 마시면 새벽 약수: 체력 두 배, 고뿔이면 낫는다.
- 약수터에서 마주친 사람(곁 B["yaksu.meet"]m)과는 서로 이름을 알게 되고 함께 기쁘다.
- view me.yaksu: 곁 B["yaksu.view"]m 안 약수터 [[x, y]], me.yaksuDone.
- 기록: yaksu_drinks, yaksu_dawn, yaksu_met, yaksu_day.
"""
from ..config import B
import math

from ..terrain import CAMP, CLIFF, WATER, DAY_LEN, W, dist, river_x, river_w, in_wreck


class YaksuSystem:
    COMMANDS = {"yaksu_drink": ("_cmd_yaksu_drink", True)}

    def _yaksu_cell(self, i, j):
        cache = getattr(self, "_yaksu_cache", None)
        if cache is None:
            cache = self._yaksu_cache = {}
        key = (i, j, B["yaksu.grid"], B["yaksu.rate"])
        if key in cache:
            return cache[key]
        g = B["yaksu.grid"]
        h = ((i * 73856093) ^ (j * 19349663) ^ (int(getattr(self, "seed", 0)) * 83492791)) & 0xffffffff
        h = (h * 2654435761) & 0xffffffff
        out = None
        if (h % 1000) / 1000.0 < B["yaksu.rate"]:
            for k in range(6):
                hx = ((h >> (k * 3)) * 40503 + k * 977) & 0xffff
                hy = ((h >> (k * 3 + 7)) * 30011 + k * 613) & 0xffff
                x, y = i * g + 10 + (hx / 0xffff) * (g - 20), j * g + 10 + (hy / 0xffff) * (g - 20)
                if not self._yaksu_ok(x, y):
                    continue
                out = (round(x, 1), round(y, 1))
                break
        cache[key] = out
        return out

    def _yaksu_ok(self, x, y):
        return 0 < x < W and 0 < y < W and self.cell(x, y) not in (WATER, CLIFF) and not in_wreck(x, y) \
            and abs(x - river_x(y)) >= river_w(y) / 2 + B["yaksu.river"]

    def yaksu_home(self):
        """첫 열차 곁 골짜기에 한 곳은 꼭 있다 (처음 온 사람도 찾아갈 수 있게)."""
        h = getattr(self, "_yaksu_home", 0)
        if h != 0:
            return h
        out = None
        for k in range(48):
            a = k * 2.399 + 0.7
            r = B["yaksu.home"] + (k // 12) * 15.0
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if self._yaksu_ok(x, y):
                out = (round(x, 1), round(y, 1))
                break
        self._yaksu_home = out
        return out

    def yaksu_spots(self, x, y, r):
        g = B["yaksu.grid"]
        out = []
        hm = self.yaksu_home()
        if hm and dist(hm[0], hm[1], x, y) <= r:
            out.append(hm)
        for i in range(int((x - r) // g), int((x + r) // g) + 1):
            for j in range(int((y - r) // g), int((y + r) // g) + 1):
                s = self._yaksu_cell(i, j)
                if s and dist(s[0], s[1], x, y) <= r:
                    out.append(s)
        return out

    def yaksu_view(self, p):
        return [list(s) for s in self.yaksu_spots(p.x, p.y, B["yaksu.view"])]

    def yaksu_done(self, p):
        return getattr(p, "yaksu_day", None) == self.day_no

    def _cmd_yaksu_drink(self, p, msg):
        near = self.yaksu_spots(p.x, p.y, B["yaksu.reach"])
        if not near:
            return p.say("약수터 곁에서 마실 수 있다.")
        if self.yaksu_done(p):
            return p.say("오늘은 이미 약수를 마셨다. 내일 또 오자.")
        sx, sy = near[0]
        dawn = not self.is_night and self.tod < DAY_LEN * B["yaksu.dawn"]
        p.yaksu_day = self.day_no
        p.yaksu_drinks = getattr(p, "yaksu_drinks", 0) + 1
        p.stamina = 100.0
        p.hp = min(100.0, p.hp + B["yaksu.heal"] * (2 if dawn else 1))
        cured = False
        if dawn:
            p.yaksu_dawn = getattr(p, "yaksu_dawn", 0) + 1
            if getattr(p, "ill", "") == "고뿔":
                cured = self.cure(p)
        met = [o for o in self.people.values() if o is not p and o.alive and not o.downed and dist(o.x, o.y, sx, sy) <= B["yaksu.meet"]]
        p.say(("새벽 약수를 바가지로 떠 마셨다. 이가 시리게 차고 달다! 온몸이 깨어난다." if dawn else "바위틈에서 솟는 약수를 바가지로 떠 마셨다. 물맛이 달고 기운이 솟는다.")
              + (" 고뿔이 씻은 듯 가셨다." if cured else "") + (" 약수터에서 이웃을 만나 인사를 나눴다." if met else ""), "good")
        for o in met:
            o.known.add(p.id)
            p.known.add(o.id)
            o.joy = max(getattr(o, "joy", 0.0), B["yaksu.joy"])
            p.yaksu_met = getattr(p, "yaksu_met", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["yaksu.joy"])
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 약수를 떠 마셨다.", p.x, p.y)
        return True
