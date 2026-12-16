"""냉장고 (삼백마흔넷째 장 "냉장고").

- 발명(invent): 냉장고(쇠 3 + 구리 2 + 진흙 4 + 마른풀 3, 돌도끼; Struct "냉장고", place "fridge"):
  진흙과 마른풀로 두껍게 싼 쇠 궤짝, 뒤에 구리 관을 구불구불 감은 작은 전동 펌프. 자취방 구석에서 웅웅대던 그 냉장고.
- 잇기(fr_on{id}): 전지 하나로 B["fr.charge"]초 돈다 (짐 inv "전기", 많아야 두 배). 철 가리지 않고 늘 닳는다.
  발전기·전기 든 전봇대 곁(grid_near)이면 전지 없이 돈다.
- 넣기(fr_put{id}): 생고기·물고기를 B["fr.cap"]개까지. 도는 동안엔 한여름에도 상하지 않는다.
  전기가 끊기면 얼음 굴의 얼음이 다 녹았을 때처럼 상한다.
- 꺼내기(fr_take{id,item,n}): 고기, 그리고 얼음덩이.
- 도는 냉장고는 B["fr.ice_secs"]초마다 얼음덩이 하나를 얼린다 (B["fr.ice_cap"]개까지). 여름 얼음 선물(ice_gift)이 된다.
- 기록: fr_built, fr_ons, fr_puts, fr_ice.
"""
from ..config import B
from ..terrain import dist

FRIDGE, CELL, ICE = "냉장고", "전지", "얼음덩이"
RAW = ("생고기", "물고기")


class NaengjangSystem:
    COMMANDS = {
        "fr_on": ("_cmd_fr_on", True),
        "fr_put": ("_cmd_fr_put", True),
        "fr_take": ("_cmd_fr_take", True),
    }

    def fr_built(self, p, name):
        if name != FRIDGE:
            return
        p.fr_built = getattr(p, "fr_built", 0) + 1
        if p.fr_built <= 1 and not p.bot:
            p.say("진흙과 마른풀로 두껍게 싼 쇠 궤짝 뒤에 구리 관을 감았다. 전기만 이으면 웅- 하고 찬 기운이 돌 것이다.", "good")

    def _fridge(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != FRIDGE or dist(s.x, s.y, p.x, p.y) > 3.5:
            return None
        return s

    def fr_wired(self, s):
        return self.grid_near(s.x, s.y)   # 발전기·전봇대 전기 길 (jeonbong.py)

    def fr_cold(self, s):
        return s.kind == FRIDGE and bool(s.inv.get("찬"))

    @staticmethod
    def fr_food(s):
        return sum(s.inv.get(k, 0) for k in RAW)

    def _cmd_fr_on(self, p, msg):
        s = self._fridge(p, msg)
        if not s:
            return p.say("냉장고 곁에서 전지를 잇는다.")
        if not p.has(CELL):
            return p.say("전지가 있어야 냉장고가 돈다.")
        p.take(CELL)
        was = s.inv.get("전기", 0)
        s.inv["전기"] = min(B["fr.charge"] * 2, was + B["fr.charge"])
        s.inv["찬"] = 1
        self.structs_changed = True
        p.fr_ons = getattr(p, "fr_ons", 0) + 1
        mins = round(s.inv["전기"] / 60)
        p.say(f"전지를 이었다. 웅- 하고 궤짝 안이 서늘해진다. {mins}분쯤 간다." if not was else f"전지를 하나 더 이었다. {mins}분은 더 차겠다.", "good")
        return True

    def _cmd_fr_put(self, p, msg):
        s = self._fridge(p, msg)
        if not s:
            return p.say("냉장고 곁에서 넣을 수 있다.")
        room = int(B["fr.cap"]) - self.fr_food(s)
        put = []
        for raw in RAW:
            k = min(p.inv.get(raw, 0), room)
            if k > 0:
                p.take(raw, k)
                s.inv[raw] = s.inv.get(raw, 0) + k
                room -= k
                p.fr_puts = getattr(p, "fr_puts", 0) + k
                put.append(f"{raw} {k}")
        if not put:
            return p.say("넣을 생고기·물고기가 없다 (냉장고가 찼을 수도).")
        self.structs_changed = True
        cold = self.fr_cold(s) or self.fr_wired(s)
        p.say("냉장고에 " + ", ".join(put) + "을(를) 넣었다." + (" 한여름에도 상하지 않는다." if cold else " 그런데 전기가 없어 차지 않다. 전지를 잇자."), "good" if cold else "warn")
        return True

    def _cmd_fr_take(self, p, msg):
        s = self._fridge(p, msg)
        if not s:
            return p.say("냉장고 곁에서 꺼낼 수 있다.")
        item = msg.get("item")
        if item not in RAW + (ICE,) or not s.inv.get(item):
            return p.say("냉장고에 그런 것이 없다.")
        n = min(s.inv[item], max(1, int(msg.get("n") or 1)))
        got = max(0, p.add(item, n))
        if not got:
            return p.say("가방이 꽉 찼다.")
        s.inv[item] -= got
        if s.inv[item] <= 0:
            del s.inv[item]
        self.structs_changed = True
        if item == ICE:
            p.say(f"냉장고에서 꽁꽁 언 얼음덩이 {got}개를 꺼냈다. 손이 시리다!" + (" 이웃에게 건네면 무척 반길 것이다." if self.season == "여름" else ""), "good")
        p.out.append({"k": "got", "m": f"+{item} {got}", "item": item})
        return True

    def _step_naengjang(self, dt):
        self._fr_acc = getattr(self, "_fr_acc", 0.0) + dt
        if self._fr_acc < 2.0:
            return
        step, self._fr_acc = self._fr_acc, 0.0
        rot = B["food.meat_rot"] * {"여름": 1.0, "가을": 0.5, "봄": 0.5}.get(self.season, 0.0) * step / 60.0 * B["food.store_rot_mult"]
        for s in self.structs.values():
            if s.kind != FRIDGE:
                continue
            wired = self.fr_wired(s)
            cold = wired or s.inv.get("전기", 0) > 0
            if cold and not wired:
                s.inv["전기"] = max(0.0, s.inv["전기"] - step)
                if s.inv["전기"] <= 0:
                    s.inv.pop("전기", None)
                    cold = False
                    o = self.people.get(s.owner)
                    if o and o.active and not o.bot:
                        o.out.append({"k": "warn", "m": "웅웅대던 냉장고가 조용해졌다. 전지가 다 됐다. 안의 고기가 상하기 전에 전지를 잇자.", "x": s.x, "y": s.y})
            if bool(s.inv.get("찬")) != cold:
                if cold:
                    s.inv["찬"] = 1
                else:
                    s.inv.pop("찬", None)
                self.structs_changed = True
            if cold:
                if s.inv.get(ICE, 0) < int(B["fr.ice_cap"]):
                    s.inv["얼림"] = round(s.inv.get("얼림", 0.0) + step, 1)
                    if s.inv["얼림"] >= B["fr.ice_secs"]:
                        s.inv["얼림"] = 0.0
                        s.inv[ICE] = s.inv.get(ICE, 0) + 1
                        o = self.people.get(s.owner)
                        if o:
                            o.fr_ice = getattr(o, "fr_ice", 0) + 1
                        self.structs_changed = True
                continue
            for raw in RAW:   # 전기가 끊기면 창고처럼 상한다
                n = s.inv.get(raw, 0)
                if n and rot > 0 and self.rng.random() < rot * n:
                    s.inv[raw] = n - 1
                    if s.inv[raw] <= 0:
                        del s.inv[raw]
                    self.structs_changed = True
