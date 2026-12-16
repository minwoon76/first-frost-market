"""등대 (삼백여든여덟째 장 "등대").

- 발명(invent): 등대(돌 8 + 유리 2 + 구리 1 + 장작 2, 돌도끼; Struct "등대", place "lighthouse"):
  돌을 둥글게 높이 쌓은 탑 꼭대기에 유리 등롱, 안에 구리 반사판을 단 전등. 바닷가 아닌 강가 마을의 길잡이.
- 밤(어둠 0.5 넘음)이나 앞이 안 보일 때(안개·황사·겨울 눈보라: whiteout) 저절로 켜진다 (짐 inv "켜짐").
  전기 길(grid_near) 곁이면 그냥, 아니면 넣어 둔 전지(inv "전지", 많아야 B["lhs.cap"])를 하나에 B["lhs.cell"]초씩 쓴다.
  전지 넣기: lhs_charge{id} (곁에서, 가방의 전지).
- 켜진 등대 B["lhs.reach"]m 안은 안개·눈보라 속에서도 불빛을 보고 길을 안다:
  compass.compass_speed 가 헤매지 않게 하고, angae.fog_lost 도 거짓 (lhs_guide). 처음 이끈 사람마다 주인 lhs_guided.
- 기록: lhs_built, lhs_cells(넣은 전지), lhs_lits(켜진 밤·흐린 날 수), lhs_guided.
"""
from ..config import B
from ..terrain import dist

LHS = "등대"
CELL = "전지"


class DeungdaeSystem:
    COMMANDS = {"lhs_charge": ("_cmd_lhs_charge", True)}

    def lhs_built(self, p, name):
        if name != LHS:
            return
        p.lhs_built = getattr(p, "lhs_built", 0) + 1
        if p.lhs_built <= 1 and not p.bot:
            p.say("둥글게 쌓은 돌탑 꼭대기에 유리 등롱을 얹었다. 안개 낀 밤에도 이 불빛만 보면 집을 찾는다.", "good")

    def lhs_guide(self, p):
        """compass·angae: 켜진 등대 불빛이 닿는 곳이면 길을 안다."""
        for s in self.structs.values():
            if s.kind == LHS and s.inv.get("켜짐") and dist(s.x, s.y, p.x, p.y) <= B["lhs.reach"]:
                if not hasattr(self, "_lhs_led"):
                    self._lhs_led = {}
                seen = self._lhs_led.setdefault(s.id, set())
                if p.id not in seen and p.id != s.owner:
                    seen.add(p.id)
                    o = self.people.get(s.owner)
                    if o is not None:
                        o.lhs_guided = getattr(o, "lhs_guided", 0) + 1
                return s
        return None

    def _cmd_lhs_charge(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != LHS or dist(s.x, s.y, p.x, p.y) > 3.5:
            return p.say("등대 곁에서 전지를 넣는다.")
        room = int(B["lhs.cap"]) - int(s.inv.get(CELL, 0))
        if room <= 0:
            return p.say("등대에 전지가 가득하다.")
        n = min(room, p.inv.get(CELL, 0))
        if n <= 0:
            return p.say("넣을 전지가 없다.")
        p.take(CELL, n)
        s.inv[CELL] = s.inv.get(CELL, 0) + n
        self.structs_changed = True
        p.lhs_cells = getattr(p, "lhs_cells", 0) + n
        if p.lhs_cells == n and not p.bot:
            p.say(f"등대 등롱 밑에 전지 {n}개를 넣었다. 어두워지면 저절로 켜진다.", "good")
        else:
            p.say(f"등대에 전지 {n}개를 넣었다.", "good")
        return True

    def _step_deungdae(self, dt):
        self._lhs_acc = getattr(self, "_lhs_acc", 0.0) + dt
        if self._lhs_acc < 1.0:
            return
        step, self._lhs_acc = self._lhs_acc, 0.0
        want = self.dark > 0.5 or self.whiteout()
        for s in self.structs.values():
            if s.kind != LHS:
                continue
            on = False
            if want:
                if self.grid_near(s.x, s.y):
                    on = True
                else:
                    left = s.inv.get("불", 0.0) - step
                    if left <= 0 and s.inv.get(CELL, 0) > 0:
                        s.inv[CELL] -= 1
                        if s.inv[CELL] <= 0:
                            s.inv.pop(CELL, None)
                        left += B["lhs.cell"]
                        self.structs_changed = True
                    if left > 0:
                        s.inv["불"] = left
                        on = True
                    else:
                        s.inv.pop("불", None)
            if bool(s.inv.get("켜짐")) != on:
                self.structs_changed = True
                if on:
                    s.inv["켜짐"] = 1
                    o = self.people.get(s.owner)
                    if o is not None:
                        o.lhs_lits = getattr(o, "lhs_lits", 0) + 1
                else:
                    s.inv.pop("켜짐", None)
                    getattr(self, "_lhs_led", {}).pop(s.id, None)
