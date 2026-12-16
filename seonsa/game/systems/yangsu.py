"""양수기 (삼백마흔다섯째 장 "양수기").

- 발명(invent): 양수기(쇠 2 + 구리 2 + 대나무 4 + 장작 2, 돌도끼; Struct "양수기", place "pump"):
  구리 줄 감은 전동기가 쇠 날개를 돌려 물을 빨아올리고, 쪼갠 대나무 홈통으로 밭까지 흘려 보낸다. 시골 논두렁 그 양수기.
- 세울 곳: 강가(B["pump.bank"]m 안)나 우물 곁(8m 안). 강이 얼면 강가 양수기는 쉰다 (우물 곁은 돈다).
- 잇기(pump_on{id}): 전지 하나로 B["pump.charge"]초 돈다 (짐 inv "전기", 많아야 두 배). 겨울이 아닐 때 돌면 닳는다.
  발전기·전기 든 전봇대 곁(grid_near)이면 전지 없이 돈다.
- 도는 양수기 B["pump.range"]m 안 밭은 물기가 B["pump.level"] 밑으로 떨어지지 않는다 (farming 마르기 뒤 pump_topup).
  도랑처럼 밭 하나에 매이지 않고 곁 밭 모두에, 강에서 먼 우물 곁 밭에도 물을 댄다.
- 기록: pump_built, pump_ons, pump_water(댄 물기).
"""
from ..config import B
from ..terrain import dist, river_x, river_w

PUMP, CELL = "양수기", "전지"


class YangsuSystem:
    COMMANDS = {"pump_on": ("_cmd_pump_on", True)}

    def _pump_well(self, x, y):
        return any(s.kind == "우물" and dist(s.x, s.y, x, y) <= 8.0 for s in self.structs.values())

    def _pump_bank(self, x, y):
        return abs(x - river_x(y)) - river_w(y) / 2 <= B["pump.bank"]

    def pump_check_place(self, p):
        if self._pump_well(p.x, p.y) or self._pump_bank(p.x, p.y):
            return None
        return f"양수기는 강가({int(B['pump.bank'])}m 안)나 우물 곁에 세운다. 빨아올릴 물이 있어야 하니."

    def pump_built(self, p, name):
        if name != PUMP:
            return
        p.pump_built = getattr(p, "pump_built", 0) + 1
        if p.pump_built <= 1 and not p.bot:
            p.say("쇠 날개 전동기에 대나무 홈통을 이었다. 전기만 들면 물이 콸콸 밭으로 흐를 것이다. 이제 물 긷는 품을 덜겠다.", "good")

    def _cmd_pump_on(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != PUMP or dist(s.x, s.y, p.x, p.y) > 3.5:
            return p.say("양수기 곁에서 전지를 잇는다.")
        if not p.has(CELL):
            return p.say("전지가 있어야 양수기가 돈다.")
        p.take(CELL)
        was = s.inv.get("전기", 0)
        s.inv["전기"] = min(B["pump.charge"] * 2, was + B["pump.charge"])
        self.structs_changed = True
        p.pump_ons = getattr(p, "pump_ons", 0) + 1
        mins = round(s.inv["전기"] / 60)
        if was:
            p.say(f"전지를 하나 더 이었다. {mins}분은 더 돌겠다.", "good")
        elif self.season == "겨울":
            p.say(f"전지를 이었다. 겨울엔 밭이 쉬니 봄이 오면 {mins}분쯤 돌 것이다.", "good")
        else:
            p.say(f"전지를 잇자 털털털- 양수기가 돌며 홈통으로 물이 콸콸 흐른다. {mins}분쯤 간다.", "good")
        return True

    def pump_source(self, s):
        return self._pump_well(s.x, s.y) or (not self.river_frozen and self._pump_bank(s.x, s.y))

    def pump_topup(self, f, w, winter):
        """farming: 마르기 뒤 밭 물기. 도는 양수기 곁이면 B["pump.level"] 까지 채운다."""
        if winter or w >= B["pump.level"]:
            return w
        for s in self.structs.values():
            if s.kind == PUMP and s.inv.get("돈다") and dist(s.x, s.y, f.x, f.y) <= B["pump.range"]:
                o = self.people.get(s.owner)
                if o is not None:
                    o.pump_water = round(getattr(o, "pump_water", 0.0) + (B["pump.level"] - w), 1)
                return B["pump.level"]
        return w

    def _step_yangsu(self, dt):
        self._pump_acc = getattr(self, "_pump_acc", 0.0) + dt
        if self._pump_acc < 1.0:
            return
        step, self._pump_acc = self._pump_acc, 0.0
        season_ok = self.season != "겨울"
        for s in self.structs.values():
            if s.kind != PUMP:
                continue
            wired = self.grid_near(s.x, s.y)   # 발전기·전봇대 전기 길 (jeonbong.py)
            spin = season_ok and self.pump_source(s) and (wired or s.inv.get("전기", 0) > 0)
            if spin and not wired:
                s.inv["전기"] = max(0.0, s.inv["전기"] - step)
                if s.inv["전기"] <= 0:
                    s.inv.pop("전기", None)
                    spin = False
                    o = self.people.get(s.owner)
                    if o and o.active and not o.bot:
                        o.out.append({"k": "", "m": "털털대던 양수기가 멎었다. 전지가 다 됐다.", "x": s.x, "y": s.y})
            if bool(s.inv.get("돈다")) != spin:
                if spin:
                    s.inv["돈다"] = 1
                else:
                    s.inv.pop("돈다", None)
                self.structs_changed = True
