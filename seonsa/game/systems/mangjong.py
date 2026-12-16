"""망종 (칠백스물두째 장 "망종").

- "보리는 망종 전에 베라": 보리가 누렇게 여문 날(밭 짐 "보리익은날")부터 B["mjg.ok"]일 안에 거두면 제때 벤 보리 —
  알이 꽉 차 B["mjg.bonus"]배 (mjg_timely).
- 그 뒤로는 날마다 이삭이 말라 낟알이 쏟아진다: 넘긴 날마다 B["mjg.shed"]씩 덜 거둔다 (B["mjg.floor"]까지).
  넘긴 보리에 비가 오면 이삭에서 싹이 터 버린다 (밭 짐 "보리싹", 거둘 때 B["mjg.sprout"]배 더).
- 여름 B["mjg.day"]일째는 망종: 아침에 여문 보리가 있는 밭 임자에게 알려 준다 (_step_mangjong).
- farming 거두기 → mjg_yield, 여무는 순간 → mjg_ripe.
- 기록: mjg_timely, mjg_late, mjg_lost(쏟아져 잃은 알).
"""
from ..config import B

RIPE, SPROUT, CROP = "보리익은날", "보리싹", "보리"


class MangjongSystem:
    COMMANDS = {}

    def mjg_ripe(self, s, crop):
        """farming: 자람이 100 에 닿을 때."""
        if crop == CROP and RIPE not in s.inv:
            s.inv[RIPE] = self.day_no

    def _mjg_over(self, s):
        d = s.inv.get(RIPE)
        if d is None:
            return 0
        return max(0, self.day_no - int(d) - int(B["mjg.ok"]))

    def mjg_yield(self, p, s, crop, n):
        """farming 거두기. (n, 덧붙일 글)."""
        d = s.inv.pop(RIPE, None)
        sprout = s.inv.pop(SPROUT, None)
        if crop != CROP or d is None:
            return n, ""
        over = max(0, self.day_no - int(d) - int(B["mjg.ok"]))
        if over <= 0:
            m = max(n, int(round(n * B["mjg.bonus"])))
            p.mjg_timely = getattr(p, "mjg_timely", 0) + 1
            return m, " 망종 전에 제때 벤 보리, 알이 꽉 찼다!"
        k = max(B["mjg.floor"], 1.0 - B["mjg.shed"] * over)
        if sprout:
            k *= B["mjg.sprout"]
        m = max(1, int(round(n * k)))
        p.mjg_late = getattr(p, "mjg_late", 0) + 1
        p.mjg_lost = getattr(p, "mjg_lost", 0) + (n - m)
        why = " 비를 맞아 이삭에서 싹까지 텄다." if sprout else ""
        return m, f" 너무 늦게 벴다. 마른 이삭에서 낟알이 우수수 쏟아져 {n - m}알을 잃었다.{why} 보리는 망종 전에 베야 한다."

    def _step_mangjong(self, dt):
        if getattr(self, "_mjg_day", None) == self.day_no:
            return
        if self.dark >= 0.15:
            return
        self._mjg_day = self.day_no
        rain = self.weather in ("rain", "storm") or self.t - getattr(self, "last_rain", -1e9) < 600
        mangjong = self.season == "여름" and self.season_day()[0] == int(B["mjg.day"])
        told = set()
        for s in self.structs.values():
            if s.kind != "밭" or not s.inv.get(CROP) or s.inv.get("자람", 0) < 100:
                continue
            if RIPE not in s.inv:
                s.inv[RIPE] = self.day_no
                self.structs_changed = True
            o = self.people.get(s.owner)
            over = self._mjg_over(s)
            if over > 0 and rain and not s.inv.get(SPROUT):
                s.inv[SPROUT] = 1
                self.structs_changed = True
                if o and o.active and not o.bot:
                    o.out.append({"k": "warn", "m": "베지 않고 둔 보리가 비를 맞아 이삭에서 싹이 텄다! 어서 거두자."})
            elif over > 0 and o and o.active and not o.bot and o.id not in told:
                told.add(o.id)
                o.out.append({"k": "warn", "m": "누렇게 마른 보리 이삭에서 낟알이 쏟아진다. 날마다 거둘 알이 준다. 어서 베자."})
            elif mangjong and o and o.active and not o.bot and o.id not in told:
                told.add(o.id)
                o.out.append({"k": "info", "m": "망종이다. 보리는 망종 전에 베라 했다. 여문 보리를 어서 거두자."})

    def mjg_view(self, p):
        """[[밭 id, x, y, 넘긴 날, 싹 텄나, 제때 남은 날]] 내 여문 보리밭."""
        if p.bot:
            return None
        out = []
        for s in self.structs.values():
            if s.kind == "밭" and s.owner == p.id and s.inv.get(CROP) and s.inv.get("자람", 0) >= 100 and RIPE in s.inv:
                over = self._mjg_over(s)
                left = max(0, int(B["mjg.ok"]) - (self.day_no - int(s.inv[RIPE])))
                out.append([s.id, round(s.x, 1), round(s.y, 1), over, 1 if s.inv.get(SPROUT) else 0, left])
        return out or None
