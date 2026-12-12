"""회오리바람 (사백일흔째 장 "회오리바람").

- 맑은 봄·여름·가을 한낮(어둠 < 0.2), 날마다 한 번 B["whirl.chance"] 확률로 사람 곁(25~45m) 풀밭에서
  흙먼지 회오리(돌개바람)가 인다 (w.whirl {x, y, a, until}, 저장 안 함). B["whirl.life"]초 동안
  B["whirl.speed"]m/초로 이리저리 떠돌다 숲 가장자리에선 되튕기고 물에 닿으면 흩어진다. 운동장에서 보던 그 흙먼지 회오리.
- B["whirl.see"]m 안 사람은 다가오는 회오리를 본다 (out warn, 한 회오리에 한 번, whirl_seen).
- 회오리 B["whirl.r"]m 안(집 안 빼고):
  - 사람은 휘말려 몇 걸음 밀려나고 기력이 B["whirl.stamina"] 닳는다. 가벼운 짐(마른풀·깃털·한지·솔가리·낙엽) 하나가 날아가
    곁 땅에 떨어진다 (whirl_hit, whirl_lost).
  - 땅에 내려놓은 짐(이름 없는 무덤 짐)은 B["whirl.toss"]m쯤 흩어진다.
  - 깔아 둔 돗자리는 날아가 곁에 말린 채 떨어진다 (dotjari w.mats → 짐).
  - 켜진 모닥불은 불씨가 날려 땔감이 B["whirl.fuel"] 준다.
- 기록: whirl_seen, whirl_hit, whirl_lost.
"""
import math

from ..config import B
from ..entities import Grave
from ..terrain import dist, WATER, FOREST, W, H

LIGHT = ("마른풀", "깃털", "한지", "솔가리", "낙엽")


class HoeoriSystem:
    COMMANDS = {}

    def whirl_view(self):
        w = getattr(self, "whirl", None)
        return [round(w["x"], 1), round(w["y"], 1)] if w else None

    def whirl_spawn(self, near):
        for _ in range(15):
            a = self.rng.random() * math.tau
            d = 25 + self.rng.random() * 20
            x, y = near.x + math.cos(a) * d, near.y + math.sin(a) * d
            if 5 < x < W - 5 and 5 < y < H - 5 and self.cell(x, y) not in (WATER, FOREST) and not self.in_shelter(x, y):
                self.whirl = {"x": x, "y": y, "a": math.atan2(near.y - y, near.x - x), "until": self.t + B["whirl.life"], "id": self.nid()}
                return self.whirl
        return None

    def _whirl_toss(self, x, y, k=1.0):
        a = self.rng.random() * math.tau
        d = B["whirl.toss"] * k * (0.6 + self.rng.random() * 0.8)
        return min(W - 2, max(2, x + math.cos(a) * d)), min(H - 2, max(2, y + math.sin(a) * d))

    def _step_hoeori(self, dt):
        self._whirl_acc = getattr(self, "_whirl_acc", 0.0) + dt
        if self._whirl_acc < 0.5:
            return
        step, self._whirl_acc = self._whirl_acc, 0.0
        w = getattr(self, "whirl", None)
        if not w:
            if self.dark > 0.2 or self.weather != "clear" or self.season == "겨울" or getattr(self, "_whirl_day", -1) == self.day_no:
                return
            humans = [o for o in self.people.values() if not o.bot and o.active and o.alive and not o.downed]
            if not humans:
                return
            self._whirl_day = self.day_no
            if self.rng.random() < B["whirl.chance"]:
                self.whirl_spawn(humans[int(self.rng.random() * len(humans)) % len(humans)])
            return
        # 떠돈다: 방향이 조금씩 흔들린다
        w["a"] += (self.rng.random() - 0.5) * 1.2 * step
        nx, ny = w["x"] + math.cos(w["a"]) * B["whirl.speed"] * step, w["y"] + math.sin(w["a"]) * B["whirl.speed"] * step
        if self.t > w["until"] or not (2 < nx < W - 2 and 2 < ny < H - 2) or self.cell(nx, ny) == WATER:
            self.whirl = None
            return
        if self.cell(nx, ny) == FOREST:   # 숲 가장자리에 부딪히면 되튕긴다
            w["a"] += math.pi * (0.6 + self.rng.random() * 0.8)
            return
        w["x"], w["y"] = nx, ny
        R = B["whirl.r"]
        for o in self.people.values():
            if not o.alive or not o.present:
                continue
            d = dist(o.x, o.y, w["x"], w["y"])
            if not o.bot and d <= B["whirl.see"] and getattr(o, "_whirl_seen", None) != w["id"]:
                o._whirl_seen = w["id"]
                o.whirl_seen = getattr(o, "whirl_seen", 0) + 1
                o.say("저기 흙먼지 회오리바람이 인다! 휘말리지 않게 비켜서자.", "warn")
            if d > R or o.downed or self.in_shelter(o.x, o.y):
                continue
            k = max(d, 0.3)
            o.x = min(W - 2, max(2, o.x + (o.x - w["x"]) / k * 1.5 + math.cos(w["a"] + 1.57) * 1.0))
            o.y = min(H - 2, max(2, o.y + (o.y - w["y"]) / k * 1.5 + math.sin(w["a"] + 1.57) * 1.0))
            o.stamina = max(0.0, o.stamina - B["whirl.stamina"] * step)
            if getattr(o, "_whirl_hit", None) == w["id"]:
                continue
            o._whirl_hit = w["id"]
            light = next((it for it in LIGHT if o.inv.get(it, 0) > 0), None)
            if light:
                o.take(light, 1)
                gx, gy = self._whirl_toss(o.x, o.y, 1.5)
                g = Grave.bundle(self.nid(), gx, gy, {light: 1})
                self.graves[g.id] = g
                self.graves_changed = True
            if not o.bot:
                o.whirl_hit = getattr(o, "whirl_hit", 0) + 1
                if light:
                    o.whirl_lost = getattr(o, "whirl_lost", 0) + 1
                o.say("회오리바람에 휘말렸다! 흙먼지가 눈에 들어가고 몸이 휘청인다." + (f" {light} 하나가 날아갔다." if light else ""), "warn")
        for g in list(self.graves.values()):
            if g.name is None and dist(g.x, g.y, w["x"], w["y"]) <= R and getattr(g, "_whirl", None) != w["id"]:
                g._whirl = w["id"]
                g.x, g.y = self._whirl_toss(g.x, g.y)
                self.graves_changed = True
        mats = getattr(self, "mats", None) or {}
        for k, v in list(mats.items()):
            if dist(v["x"], v["y"], w["x"], w["y"]) <= R:
                mats.pop(k, None)
                gx, gy = self._whirl_toss(v["x"], v["y"], 2.0)
                g = Grave.bundle(self.nid(), gx, gy, {"돗자리": 1})
                self.graves[g.id] = g
                self.graves_changed = True
        for f in self.fires.values():
            if f.lit and f.fuel > 0 and dist(f.x, f.y, w["x"], w["y"]) <= R:
                f.fuel = max(1.0, f.fuel - B["whirl.fuel"] * step)
