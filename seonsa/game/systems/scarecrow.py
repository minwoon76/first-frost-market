"""허수아비와 참새 떼 (여든여섯째 장 "허수아비").

- B["bird.from_day"]일째부터 (밭이 넓어진 뒤, 밭 임자도 온 지 그만큼 지나야), 겨울이 아닌 낮, 여물어 가는(자람 B["bird.ripe"] 넘는) 밭·논엔 분마다 B["bird.rate"] 번 **참새 떼**가 내려앉는다.
  사람이 곁(B["farm.guard_range"]m)에 있으면 오지 않는다. 아니면 포기 하나를 쪼아 먹는다.
- **허수아비**(Struct "허수아비", place "scarecrow": 마른풀 4, 나뭇가지 3, 끈 1)가 B["scare.range"]m 안에 있으면
  B["scare.block"] 확률로 참새가 놀라 달아난다. 삿갓을 씌우면(scarecrow_dress) B["scare.dressed"].
  허수아비 곁 밭엔 토끼도 B["scare.rabbit"]배로 덜 꾄다 (farming._field_pests).
- 기록: scare_saves(허수아비가 쫓은 참새 떼), sparrow_losses, scarecrows_dressed.
"""
from ..config import B
from ..core import CYCLE
from ..terrain import dist
from .farming import planted

SCARE = "허수아비"


class ScarecrowSystem:
    COMMANDS = {
        "scarecrow_dress": ("_cmd_scarecrow_dress", True),
    }

    def init_scarecrow(self):
        self._scare_acc = 0.0
        self.sparrows = {}   # 밭 id → [x, y, 쫓겼나, 때]

    def scarecrow_near(self, x, y):
        best = None
        for s in self.structs.values():
            if s.kind == SCARE and dist(s.x, s.y, x, y) < B["scare.range"]:
                if not best or s.inv.get("삿갓"):
                    best = s
        return best

    def scarecrow_rabbit(self, s):
        return B["scare.rabbit"] if self.scarecrow_near(s.x, s.y) else 1.0

    def sparrow_view(self):
        return [[sid, round(v[0], 1), round(v[1], 1), v[2]] for sid, v in self.sparrows.items() if self.t - v[3] < 8]

    def _step_scarecrow(self, dt):
        self._scare_acc += dt
        if self._scare_acc < 3.0:
            return
        step, self._scare_acc = self._scare_acc, 0.0
        for sid in [k for k, v in self.sparrows.items() if self.t - v[3] > 10]:
            del self.sparrows[sid]
        if self.day_no < B["bird.from_day"] or self.season == "겨울" or self.dark > 0.4 or getattr(self, "weather", None) in ("rain", "storm"):
            return
        for s in list(self.structs.values()):
            if s.kind not in ("밭", "논") or s.inv.get("자람", 0) < B["bird.ripe"]:
                continue
            crop, n = planted(s)
            if not crop or self.rng.random() >= B["bird.rate"] * step / 60.0:
                continue
            if any(p.active and dist(p.x, p.y, s.x, s.y) < B["farm.guard_range"] for p in self.people.values()):
                continue
            o = self.people.get(s.owner)
            if o and self.t - o.born < B["bird.from_day"] * CYCLE:
                continue   # 재미 시험: 오래된 세계에 새로 온 사람의 첫 조 밭을 참새가 다 쪼아 먹었다 (r34 스물여섯째, 허수아비는 86장) → 첫 농사는 그 사람 날수로
            sc = self.scarecrow_near(s.x, s.y)
            if sc and self.rng.random() < (B["scare.dressed"] if sc.inv.get("삿갓") else B["scare.block"]):
                self.sparrows[s.id] = [s.x, s.y, 1, self.t]
                if o:
                    o.scare_saves = getattr(o, "scare_saves", 0) + 1
                    if o.active and self.t - getattr(o, "scare_told", -1e9) > 300:
                        o.scare_told = self.t
                        o.out.append({"k": "good", "m": "참새 떼가 밭에 내려앉으려다 허수아비를 보고 후드득 날아갔다."})
                continue
            self.sparrows[s.id] = [s.x, s.y, 0, self.t]
            s.inv[crop] = n - 1
            self.structs_changed = True
            if o:
                o.sparrow_losses = getattr(o, "sparrow_losses", 0) + 1
            if n - 1 <= 0:
                self._clear_field(s)
                if o and o.active:
                    o.out.append({"k": "warn", "m": "참새 떼가 밭을 다 쪼아 먹었다... 허수아비를 세우자."})
            elif o and o.active and self.t - getattr(o, "sparrow_told", -1e9) > 120:
                o.sparrow_told = self.t
                o.out.append({"k": "warn", "m": f"참새 떼가 여문 이삭을 쪼아 먹는다! (남은 포기 {n - 1}) 허수아비를 세우거나 곁을 지키자."})

    def _cmd_scarecrow_dress(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != SCARE:
            return p.say("허수아비 곁에서 씌운다.")
        if s.inv.get("삿갓"):
            return p.say("이미 삿갓을 쓰고 있다.")
        if not p.has("삿갓"):
            return p.say("삿갓이 없다. 마른풀과 나뭇가지로 엮자.")
        p.take("삿갓")
        s.inv["삿갓"] = 1
        self.structs_changed = True
        p.scarecrows_dressed = getattr(p, "scarecrows_dressed", 0) + 1
        p.say("허수아비에게 삿갓을 씌웠다. 멀리서 보면 영락없이 사람이다. 참새가 더 잘 속겠다.", "good")
        return True
