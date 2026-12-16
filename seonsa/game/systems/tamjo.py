"""탐조등 (삼백쉰둘째 장 "탐조등").

- 발명(invent): 탐조등(유리 2 + 구리 2 + 쇠 1, 돌도끼): 큰 유리 렌즈 뒤에 전등 둘, 쇠 테에 돌림축.
- 망루 곁에서 쓰면(use "탐조등") 망루 꼭대기에 단다 (망루 짐 inv "탐조등" = 1).
- 잇기(sl_on{id}): 전지 하나로 밤 B["sl.charge"]초 (짐 inv "전기", 많아야 두 배). 발전기·전기 든 전봇대 곁이면 전지 없이.
- 밤(dark > 0.5)에 전기가 든 탐조등은 빙빙 돌며 둘레를 비춘다 (짐 inv "비춤" = 1):
  B["sl.range"]m 안 호랑이는 눈부신 빛에 놀라 B["sl.flee"]초 달아난다 (호랑이마다 B["sl.again"]초에 한 번).
  마을 둘레 밤길이 한결 안전해진다.
- 기록: sl_fits, sl_ons, sl_scares(쫓은 번, 망루 임자).
"""
from ..config import B
from ..terrain import dist

LIGHT, CELL, TOWER = "탐조등", "전지", "망루"


class TamjoSystem:
    COMMANDS = {"sl_on": ("_cmd_sl_on", True)}

    def sl_fit(self, p):
        """items._use "탐조등": 곁 망루에 단다"""
        s = min((s for s in self.structs.values() if s.kind == TOWER and not s.inv.get(LIGHT) and dist(s.x, s.y, p.x, p.y) <= 3.5),
                key=lambda s: dist(s.x, s.y, p.x, p.y), default=None)
        if not s:
            return p.say("탐조등은 망루 곁에서 꼭대기에 단다 (탐조등을 안 단 망루).")
        p.take(LIGHT)
        s.inv[LIGHT] = 1
        self.structs_changed = True
        p.sl_fits = getattr(p, "sl_fits", 0) + 1
        p.say("망루 꼭대기에 탐조등을 달았다." + (" 전봇대 전기가 들어 밤이면 저절로 돈다." if self.grid_near(s.x, s.y) else " 전지를 이으면 밤마다 빙빙 돌며 둘레를 비춘다."), "good")
        return True

    def _cmd_sl_on(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != TOWER or not s.inv.get(LIGHT) or dist(s.x, s.y, p.x, p.y) > 3.5:
            return p.say("탐조등 단 망루 곁에서 전지를 잇는다.")
        if not p.has(CELL):
            return p.say("전지가 있어야 탐조등이 켜진다.")
        p.take(CELL)
        s.inv["전기"] = min(B["sl.charge"] * 2, s.inv.get("전기", 0) + B["sl.charge"])
        self.structs_changed = True
        p.sl_ons = getattr(p, "sl_ons", 0) + 1
        p.say(f"전지를 이었다. 밤이 되면 탐조등이 {round(s.inv['전기'] / 60)}분쯤 둘레를 비춘다.", "good")
        return True

    def _step_tamjo(self, dt):
        self._sl_acc = getattr(self, "_sl_acc", 0.0) + dt
        if self._sl_acc < 2.0:
            return
        step, self._sl_acc = self._sl_acc, 0.0
        night = self.dark > 0.5
        for s in self.structs.values():
            if s.kind != TOWER or not s.inv.get(LIGHT):
                continue
            wired = self.grid_near(s.x, s.y)
            on = night and (wired or s.inv.get("전기", 0) > 0)
            if on and not wired:
                s.inv["전기"] = max(0.0, s.inv["전기"] - step)
                if s.inv["전기"] <= 0:
                    s.inv.pop("전기", None)
                    on = False
            if bool(s.inv.get("비춤")) != on:
                if on:
                    s.inv["비춤"] = 1
                else:
                    s.inv.pop("비춤", None)
                self.structs_changed = True
            if not on:
                continue
            seen = getattr(s, "sl_seen_", None)
            if seen is None:
                seen = s.sl_seen_ = {}
            for tg in list(self.tigers.values()):
                if tg.state == "trapped" or dist(tg.x, tg.y, s.x, s.y) > B["sl.range"] or seen.get(tg.id, -1e9) > self.t - B["sl.again"]:
                    continue
                seen[tg.id] = self.t
                self._tiger_flee(tg, s, B["sl.flee"])
                o = self.people.get(s.owner)
                if o is not None:
                    o.sl_scares = getattr(o, "sl_scares", 0) + 1
                for q in self.people.values():
                    if q.active and not q.bot and dist(q.x, q.y, s.x, s.y) < B["sl.range"] + 20:
                        q.out.append({"k": "good", "m": "망루 탐조등 빛줄기가 덤불 속 호랑이를 비추자, 호랑이가 눈이 부셔 달아난다!", "x": tg.x, "y": tg.y})
