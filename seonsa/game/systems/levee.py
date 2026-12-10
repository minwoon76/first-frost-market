"""둑 (마흔넷째 장 "둑을 쌓다").

- **둑**(Struct "둑", place "levee", 돌 6 · 진흙 4): 강가(물가에서 B["levee.bank"] m 안)에 쌓는다. 둑끼리는 B["levee.gap"] m 떨어져야.
- 둑 뒤(강 반대쪽), 강을 따라 위아래 B["levee.shield"] m 안은 홍수에도 잠기지 않는다 (weather.flooded 가 levee_shields 를 본다):
  불·밭·집이 쓸려 가지 않고, 사람도 떠밀리지 않는다.
- 큰물을 막을 때마다 둑이 B["levee.wear"] 씩 깎인다 (inv "튼튼", 처음 100). 0이 되면 무너진다.
  돌 2로 메우면(levee_fix) B["levee.fix"] 만큼 튼튼해진다.
- 기록: levees, levee_fixes, levee_saves(막아 낸 큰물).
"""
from ..config import B
from ..terrain import river_x, river_w

LEVEE = "둑"


class LeveeSystem:
    COMMANDS = {
        "levee_fix": ("_cmd_levee_fix", True),
    }

    def levee_check_place(self, p):
        edge = abs(p.x - river_x(p.y)) - river_w(p.y) / 2
        if edge > B["levee.bank"]:
            return f"둑은 강가(물가에서 {int(B['levee.bank'])}m 안)에 쌓는다. 물가로 가자."
        if edge < 0.5:
            return "물속에는 쌓을 수 없다. 물가 뭍으로 올라서자."
        for s in self.structs.values():
            if s.kind == LEVEE and abs(s.y - p.y) < B["levee.gap"] and (s.x > river_x(s.y)) == (p.x > river_x(p.y)):
                return "가까이에 이미 둑이 있다. 위나 아래로 조금 떨어져 쌓자."
        return None

    def levee_shields(self, x, y):
        """(x, y) 가 어느 둑 뒤에 있어 큰물을 막아 주는가"""
        for s in self.structs.values():
            if s.kind != LEVEE or abs(y - s.y) > B["levee.shield"]:
                continue
            rx = river_x(y)
            if (x > rx) != (s.x > river_x(s.y)):
                continue
            if abs(x - rx) >= abs(s.x - river_x(s.y)) - 1.0:
                return s
        return None

    def levee_flood(self):
        """큰물이 지나갈 때 (weather._flood_damage): 둑이 깎이고, 다 깎이면 무너진다."""
        for s in list(self.structs.values()):
            if s.kind != LEVEE:
                continue
            s.inv["튼튼"] = s.inv.get("튼튼", 100) - B["levee.wear"]
            self.structs_changed = True
            o = self.people.get(s.owner)
            if s.inv["튼튼"] <= 0:
                self._remove_struct(s)
                self.broadcast("큰물에 둑이 터졌다!", "danger", s.x, s.y, 150)
                continue
            if o:
                o.levee_saves = getattr(o, "levee_saves", 0) + 1
                if o.active:
                    o.out.append({"k": "good", "m": f"둑이 큰물을 막아 냈다! 둑 뒤는 멀쩡하다. (둑 튼튼함 {int(s.inv['튼튼'])})"})

    def _cmd_levee_fix(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != LEVEE:
            return p.say("둑 곁에서 메울 수 있다.")
        if s.inv.get("튼튼", 100) >= 100:
            return p.say("둑이 튼튼하다.")
        if p.inv.get("돌", 0) < 2:
            return p.say("메울 돌 2개가 필요하다.")
        p.take("돌", 2)
        s.inv["튼튼"] = min(100, s.inv.get("튼튼", 100) + B["levee.fix"])
        self.structs_changed = True
        p.levee_fixes = getattr(p, "levee_fixes", 0) + 1
        return p.say(f"깎인 둑에 돌을 박고 진흙을 덧발랐다. (튼튼함 {int(s.inv['튼튼'])})", "good")
