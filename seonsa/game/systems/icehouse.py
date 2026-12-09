"""얼음 굴 (마흔아홉째 장 "얼음 굴").

- 겨울 언 강에 도끼로 구멍을 뚫으면 **얼음덩이** B["ice.blocks"]개를 함께 떠낸다 (fishing._finish_ice 가 ice_blocks_from_hole 을 부른다).
  얼음덩이는 겨울이 아니면 가방 속에서 녹는다 (B["ice.bag_melt"] 초에 하나).
- **얼음 굴**(Struct, place "icehouse"): 땅을 파고 돌로 쌓아 짚(마른풀)을 덮은 굴.
  - ice_put: 얼음덩이(최대 B["ice.cap"])와 생고기·물고기(최대 B["ice.food_cap"])를 넣는다.
  - ice_take {item}: 꺼낸다.
  - 얼음이 있는 동안 굴 속 생고기·물고기는 상하지 않는다. 얼음은 여름엔 B["ice.melt"] 초에 하나, 봄·가을엔 그 두 배에 하나 녹고 겨울엔 그대로.
    얼음이 다 녹으면 굴 속 고기도 창고처럼 상한다.
- 여름에 얼음덩이를 이웃에게 건네면 무척 반긴다 (ice_gifts, social._give).
- 기록: ice_blocks(떠낸 얼음), ice_puts(굴에 넣은 얼음), ice_food_puts(굴에 넣은 고기), ice_gifts.
"""
from ..config import B

HOUSE = "얼음 굴"
ICE = "얼음덩이"
RAW = ("생고기", "물고기")


class IcehouseSystem:
    COMMANDS = {
        "ice_put": ("_cmd_ice_put", True),
        "ice_take": ("_cmd_ice_take", True),
    }

    def init_icehouse(self):
        self._ice_acc = 0.0

    def ice_blocks_from_hole(self, p):
        if not (p.has("돌도끼") or p.has("구리 도끼") or p.has("쇠도끼")):
            return
        n = max(0, p.add(ICE, int(B["ice.blocks"])))
        if n:
            p.ice_blocks = getattr(p, "ice_blocks", 0) + n
            p.out.append({"k": "got", "m": f"+{ICE} {n}", "item": ICE})

    def _icehouse(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        return s if s and s.kind == HOUSE else None

    @staticmethod
    def ice_food(s):
        return sum(s.inv.get(k, 0) for k in RAW)

    def _cmd_ice_put(self, p, msg):
        s = self._icehouse(p, msg)
        if not s:
            return p.say("얼음 굴 곁에서 넣을 수 있다.")
        put = []
        n = min(p.inv.get(ICE, 0), int(B["ice.cap"]) - s.inv.get(ICE, 0))
        if n > 0:
            p.take(ICE, n)
            s.inv[ICE] = s.inv.get(ICE, 0) + n
            s.inv["녹음"] = s.inv.get("녹음", 0.0)
            p.ice_puts = getattr(p, "ice_puts", 0) + n
            put.append(f"{ICE} {n}")
        room = int(B["ice.food_cap"]) - self.ice_food(s)
        for raw in RAW:
            k = min(p.inv.get(raw, 0), room)
            if k > 0:
                p.take(raw, k)
                s.inv[raw] = s.inv.get(raw, 0) + k
                room -= k
                p.ice_food_puts = getattr(p, "ice_food_puts", 0) + k
                put.append(f"{raw} {k}")
        if not put:
            return p.say("넣을 얼음덩이나 생고기·물고기가 없다 (굴이 찼을 수도).")
        self.structs_changed = True
        p.say("얼음 굴에 " + ", ".join(put) + "을(를) 넣고 짚으로 덮었다. 서늘한 냉기가 올라온다." + ("" if s.inv.get(ICE) else " 얼음이 없으면 고기가 상한다."), "good")
        return True

    def _cmd_ice_take(self, p, msg):
        s = self._icehouse(p, msg)
        if not s:
            return p.say("얼음 굴 곁에서 꺼낼 수 있다.")
        item = msg.get("item")
        if item not in RAW + (ICE,) or not s.inv.get(item):
            return p.say("굴에 그런 것이 없다.")
        n = min(s.inv[item], int(msg.get("n") or 1))
        got = max(0, p.add(item, n))
        if not got:
            return p.say("가방이 꽉 찼다.")
        s.inv[item] -= got
        if s.inv[item] <= 0:
            del s.inv[item]
        self.structs_changed = True
        p.out.append({"k": "got", "m": f"+{item} {got}", "item": item})
        return True

    def ice_gift(self, p, o, item):
        if item != ICE or self.season != "여름":
            return
        p.ice_gifts = getattr(p, "ice_gifts", 0) + 1
        o.joy = max(getattr(o, "joy", 0.0), B["ice.joy"])
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 2
            o.bot.line("ice")

    def _step_icehouse(self, dt):
        self._ice_acc += dt
        if self._ice_acc < 2.0:
            return
        step, self._ice_acc = self._ice_acc, 0.0
        season = self.season
        slow = {"여름": 1.0, "봄": 0.5, "가을": 0.5}.get(season, 0.0)
        if slow:   # 가방 속 얼음은 녹는다
            for p in self.people.values():
                if p.inv.get(ICE) and self.rng.random() < step / B["ice.bag_melt"] * slow:
                    p.take(ICE)
                    if p.active and not p.bot:
                        p.say("가방 속 얼음덩이 하나가 녹아 물이 되었다. 얼음 굴에 넣어 두자.", "warn")
        rot = B["food.meat_rot"] * {"여름": 1.0, "가을": 0.5, "봄": 0.5}.get(season, 0.0) * step / 60.0 * B["food.store_rot_mult"]
        for s in self.structs.values():
            if s.kind != HOUSE:
                continue
            if s.inv.get(ICE):
                if slow:
                    s.inv["녹음"] = round(s.inv.get("녹음", 0.0) + step * slow, 1)
                    if s.inv["녹음"] >= B["ice.melt"]:
                        s.inv["녹음"] = 0.0
                        s.inv[ICE] -= 1
                        if s.inv[ICE] <= 0:
                            del s.inv[ICE]
                            o = self.people.get(s.owner)
                            if o and o.active:
                                o.out.append({"k": "warn", "m": "얼음 굴의 얼음이 다 녹았다. 이제 굴 속 고기가 상할 수 있다. 겨울에 얼음을 떠 오자."})
                        self.structs_changed = True
                continue
            for raw in RAW:   # 얼음이 없으면 창고처럼 상한다
                n = s.inv.get(raw, 0)
                if n and rot > 0 and self.rng.random() < rot * n:
                    s.inv[raw] = n - 1
                    if s.inv[raw] <= 0:
                        del s.inv[raw]
                    self.structs_changed = True
