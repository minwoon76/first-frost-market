"""농사: 강아지풀 씨앗을 밭에 뿌려 조를 거둔다 (일곱째 장 "첫 농사").

밭은 돌괭이로 가는 땅(Struct kind "밭", recipes.json place "field")이다. 밭의 상태는 짐(inv)에 적는다:
  {"씨앗": 뿌린 수, "자람": 0~100}   비어 있으면 {}.
- 봄·여름·가을에 자라고 겨울엔 멈춘다. 비가 오면 더 빨리 자란다 (farm.rain_mult).
- 울타리 밖 밭에는 토끼가 꼬여 싹을 갉아먹는다. 곁에 사람이 있으면 다가오지 않는다.
- 다 자라면 씨앗 하나에 조 farm.yield 개를 거둔다. 조는 토기에 끓여 조 죽을 쑨다.
"""
import math

from ..config import B
from ..entities import Grave
from ..terrain import dist


class FarmingSystem:
    COMMANDS = {
        "sow": ("_cmd_sow", True),
        "harvest": ("_cmd_harvest", True),
    }

    def init_farming(self):
        self._farm_acc = 0.0

    def fields(self):
        return [s for s in self.structs.values() if s.kind == "밭"]

    def _cmd_sow(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != "밭":
            return p.say("밭 곁에서 씨를 뿌릴 수 있다.")
        if not self.may_use(p, s):
            return p.say("남의 밭이다.")
        if s.inv.get("씨앗"):
            return p.say("이미 씨를 뿌린 밭이다.")
        n = min(p.inv.get("씨앗", 0), int(B["farm.max_seeds"]))
        if n <= 0:
            return p.say("뿌릴 씨앗이 없다. 마른풀을 털어 강아지풀 씨앗을 모으자.")
        for _ in range(n):
            p.take("씨앗")
        s.inv = {"씨앗": n, "자람": 0}
        self.structs_changed = True
        winter = " 겨울엔 땅이 얼어 자라지 않는다." if self.season == "겨울" else ""
        p.say(f"밭에 씨앗 {n}개를 뿌렸다. 싹이 날 때까지 토끼를 쫓자.{winter}", "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 밭에 씨를 뿌렸다.", p.x, p.y)
        return True

    def _cmd_harvest(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != "밭":
            return p.say("밭 곁에서 거둘 수 있다.")
        if not self.may_use(p, s):
            return p.say("남의 밭이다.")
        if not s.inv.get("씨앗") or s.inv.get("자람", 0) < 100:
            return p.say("아직 덜 여물었다.")
        n = s.inv["씨앗"] * int(B["farm.yield"])
        s.inv = {}
        self.structs_changed = True
        got = p.add("조", n)
        if got < n:   # 가방이 차면 나머지는 밭 곁에 둔다
            g = Grave.bundle(self.nid(), s.x, s.y + 1.5, {"조": n - got})
            self.graves[g.id] = g
            self.graves_changed = True
        p.out.append({"k": "got", "m": f"+조 {got}", "item": "조"})
        p.harvests = getattr(p, "harvests", 0) + 1
        p.say(f"조 {n}개를 거뒀다! 씨앗 한 줌이 이만큼 돌아왔다." + (" 가방에 다 안 들어가 나머지는 밭 곁에 두었다." if got < n else ""), "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 밭에서 조를 거뒀다.", p.x, p.y)
        return True

    def _step_farming(self, dt):
        self._farm_acc += dt
        if self._farm_acc < 5.0:
            return
        step, self._farm_acc = self._farm_acc, 0.0
        if self.season == "겨울":
            return
        grow = 100.0 * step / max(1.0, B["farm.grow_time"])
        if self.weather in ("rain", "storm"):
            grow *= B["farm.rain_mult"]
        for s in self.fields():
            n = s.inv.get("씨앗", 0)
            if not n or s.inv.get("자람", 0) >= 100:
                continue
            before = int(s.inv.get("자람", 0))
            s.inv["자람"] = round(min(100.0, s.inv.get("자람", 0) + grow), 2)
            if int(s.inv["자람"]) // 5 != before // 5 or s.inv["자람"] >= 100:
                s.inv["자람"] = round(s.inv["자람"], 1)
                self.structs_changed = True
                if s.inv["자람"] >= 100:
                    o = self.people.get(s.owner)
                    if o and o.active:
                        o.out.append({"k": "good", "m": "밭의 조가 누렇게 여물었다! 밭 곁에서 거두자."})
            self._field_pests(s, step)

    def _field_pests(self, s, step):
        """울타리 밖 밭의 싹은 토끼가 갉아먹는다. 사람이 곁에 있으면 오지 않는다."""
        if self.in_fence(s.x, s.y) or s.inv.get("자람", 0) < 10:
            return
        if any(p.active and dist(p.x, p.y, s.x, s.y) < B["farm.guard_range"] for p in self.people.values()):
            return
        r = B["farm.pest_range"]
        for a in self.animals.values():
            if a.kind != "rabbit":
                continue
            d = dist(a.x, a.y, s.x, s.y)
            if d > r:
                continue
            if d > 2.0 and self.t >= a.flee_until:   # 싹 냄새를 맡고 밭으로 온다
                a.wander = (s.x + self.rng.uniform(-1.5, 1.5), s.y + self.rng.uniform(-1.5, 1.5))
                continue
            if self.rng.random() < B["farm.pest_chance"] * step / 60.0:
                s.inv["씨앗"] -= 1
                self.structs_changed = True
                o = self.people.get(s.owner)
                if s.inv["씨앗"] <= 0:
                    s.inv = {}
                    if o and o.active:
                        o.out.append({"k": "warn", "m": "토끼가 밭의 싹을 모두 갉아먹었다... 울타리를 두르거나 곁을 지키자."})
                elif o and o.active:
                    o.out.append({"k": "warn", "m": f"토끼가 밭의 싹을 갉아먹는다! (남은 포기 {s.inv['씨앗']})"})
                return
