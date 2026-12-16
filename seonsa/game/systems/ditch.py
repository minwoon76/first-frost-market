"""도랑 (아흔일곱째 장 "도랑을 내다").

- 강가(B["ditch.bank"]m 안)에서 돌괭이로 **도랑**(Struct "도랑", place "ditch": 돌 4, 나뭇가지 2, 돌괭이)을 파면
  B["ditch.reach"]m 안의 내 밭 하나(아직 도랑이 없는 가장 가까운 밭)까지 물길이 이어진다 (도랑 짐 "밭" = 밭 id).
- 물길이 닿은 밭은 물기가 B["ditch.level"] 밑으로 떨어지지 않는다 (farming 마르기 뒤 ditch_topup). 물 긷는 품이 준다.
  강이 얼거나 겨울이면 물이 안 흐른다. 큰물이 지면 도랑이 흙에 메워져(짐 "메움") 한 번 쳐내야(ditch_clear) 다시 흐른다.
- 기록: ditches, ditch_water(도랑이 대 준 물 합), ditch_clears.
"""
from ..config import B
from ..terrain import dist, river_x, river_w

DITCH = "도랑"


class DitchSystem:
    COMMANDS = {
        "ditch_clear": ("_cmd_ditch_clear", True),
    }

    def _ditch_fed(self):
        return {s.inv.get("밭") for s in self.structs.values() if s.kind == DITCH and s.inv.get("밭")}

    def _ditch_pick(self, owner, x, y):
        fed = self._ditch_fed()
        best, bd = None, B["ditch.reach"]
        for f in self.fields():
            if f.owner != owner or f.id in fed or f.kind != "밭":
                continue
            d = dist(f.x, f.y, x, y)
            if d <= bd:
                best, bd = f, d
        return best

    def ditch_check_place(self, p):
        edge = abs(p.x - river_x(p.y)) - river_w(p.y) / 2
        if edge > B["ditch.bank"]:
            return f"도랑은 강가({int(B['ditch.bank'])}m 안)에서 판다. 물을 끌어올 곳이니."
        if not self._ditch_pick(p.id, p.x, p.y):
            return f"{int(B['ditch.reach'])}m 안에 물길을 댈 내 밭이 없다 (밭마다 도랑 하나)."
        return None

    def ditch_built(self, p, s):
        f = self._ditch_pick(p.id, s.x, s.y)
        if f:
            s.inv["밭"] = f.id
            self.structs_changed = True
        p.ditches = getattr(p, "ditches", 0) + 1
        far = round(dist(s.x, s.y, f.x, f.y)) if f else 0
        p.say(f"강에서 밭까지 {far}m 물길을 텄다. 이제 밭이 마르지 않는다 (겨울·언 강은 빼고).", "good")

    def ditch_topup(self, s, w, winter):
        """farming: 마르기 뒤 밭 물기. 물길이 닿았으면 B["ditch.level"] 까지 채운다."""
        if winter or self.river_frozen or w >= B["ditch.level"]:
            return w
        for d in self.structs.values():
            if d.kind == DITCH and d.inv.get("밭") == s.id and not d.inv.get("메움"):
                o = self.people.get(d.owner)
                if o is not None:
                    o.ditch_water = round(getattr(o, "ditch_water", 0.0) + (B["ditch.level"] - w), 1)
                return B["ditch.level"]
        return w

    def ditch_flood(self):
        """큰물: 물에 잠긴 도랑은 흙에 메워진다."""
        for d in self.structs.values():
            if d.kind == DITCH and not d.inv.get("메움") and self.flooded(d.x, d.y):
                d.inv["메움"] = 1
                self.structs_changed = True
                o = self.people.get(d.owner)
                if o and o.active:
                    o.out.append({"k": "warn", "m": "큰물에 도랑이 흙에 메워졌다. 물이 빠지면 쳐내자."})

    def ditch_relink(self):
        ids = {f.id for f in self.fields()}
        for d in self.structs.values():
            if d.kind == DITCH and d.inv.get("밭") not in ids:
                f = self._ditch_pick(d.owner, d.x, d.y)
                if f:
                    d.inv["밭"] = f.id
                else:
                    d.inv.pop("밭", None)
                self.structs_changed = True

    def _cmd_ditch_clear(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != DITCH:
            return p.say("도랑 곁에서 쳐낸다.")
        if not s.inv.get("메움"):
            return p.say("도랑에 물이 잘 흐른다.")
        if not p.inv.get("돌괭이"):
            return p.say("돌괭이가 있어야 메워진 흙을 쳐낸다.")
        if self.flooded(s.x, s.y):
            return p.say("아직 물이 덜 빠졌다.")
        s.inv.pop("메움", None)
        self.structs_changed = True
        p.ditch_clears = getattr(p, "ditch_clears", 0) + 1
        p.say("메워진 흙을 돌괭이로 쳐냈다. 물이 다시 졸졸 흐른다.", "good")
        return True
