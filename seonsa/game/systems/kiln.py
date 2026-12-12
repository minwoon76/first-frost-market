"""가마와 구리 (열넷째 장 "구리를 녹이다").

- 바위 지대에 푸른 줄무늬 **구리돌**(자원 copper)이 드문드문 있다.
- **가마**(Struct kind "가마", place "kiln")에 구리돌 B["kiln.ore"]개와 장작 B["kiln.wood"]개를 넣고 불을 지피면
  B["kiln.time"] 초 뒤 **구리** 한 덩이가 나온다 (가마 짐 inv: "굽는" = 남은 초, "구리" = 꺼낼 구리, smelter = 지핀 사람).
  굽는 동안 가마는 은은히 빛나고 곁이 따뜻하다 (불빛은 아니다: 호랑이는 막지 못한다).
- 구리로 **구리 도끼**(나무·돌을 빨리 캐고, 장작을 빨리 패고, 호랑이에게 더 세다)와
  **마을 종**(Struct "마을 종", place "bell")을 만든다. 종을 치면 B["bell.range"] 안의 호랑이가 놀라 달아나고
  (구덩이에 빠진 호랑이는 빼고), 가까운 사람들이 잠에서 깬다. 한 번 치면 B["bell.cooldown"] 초 쉰다.
"""
from ..config import B
from ..terrain import dist

KILN, BELL = "가마", "마을 종"


class KilnSystem:
    COMMANDS = {
        "kiln_smelt": ("_cmd_kiln_smelt", True),
        "kiln_take": ("_cmd_kiln_take", True),
        "bell_ring": ("_cmd_bell_ring", True),
    }

    def init_kiln(self):
        self._kiln_acc = 0.0

    def _cmd_kiln_smelt(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != KILN:
            return p.say("가마 곁에서 지필 수 있다.")
        if s.inv.get("굽는", 0) > 0:
            return p.say("가마가 이미 뜨겁게 타고 있다.")
        ore, wood = B["kiln.ore"], B["kiln.wood"]
        fuel = self.kiln_fuel(p, wood)   # 장작이 모자라면 숯으로 (charcoal.py)
        if p.inv.get("구리돌", 0) < ore or not fuel:
            return p.say(f"구리돌 {ore}개와 장작 {wood}개(숯이면 그 절반)가 있어야 가마를 지필 수 있다.")
        (fu, fn), mult = fuel
        p.take("구리돌", ore)
        p.take(fu, fn)
        s.inv["굽는"] = B["kiln.time"] * mult
        s.smelter = p.id
        self.structs_changed = True
        p.kiln_fires = getattr(p, "kiln_fires", 0) + 1
        p.say("가마 아가리에 구리돌과 장작을 밀어 넣었다. 불길이 하얗게 달아오른다.", "good")
        self.broadcast("", "sound", s.x, s.y, 30, snd="fire")
        return True

    def _cmd_kiln_take(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if s and s.kind == KILN and s.inv.get("청동", 0) >= 1:
            n = s.inv.pop("청동")
            got = p.add("청동", n)
            if got < n:
                s.inv["청동"] = n - got
            self.structs_changed = True
            if got:
                p.bronzes = getattr(p, "bronzes", 0) + got
                p.say(f"거푸집을 깨뜨리자 누런 청동 {got}덩이가 나왔다!", "good")
            return got > 0
        if not s or s.kind != KILN or s.inv.get("구리", 0) < 1:
            return p.say("가마에 꺼낼 구리가 없다.")
        n = s.inv.pop("구리")
        got = p.add("구리", n)
        if got < n:
            s.inv["구리"] = n - got
        self.structs_changed = True
        if got:
            p.smelts = getattr(p, "smelts", 0) + got
            p.say(f"식은 가마에서 붉은 구리 {got}덩이를 꺼냈다!", "good")
        return got > 0

    def _step_kiln(self, dt):
        self._kiln_acc += dt
        if self._kiln_acc < 1.0:
            return
        step, self._kiln_acc = self._kiln_acc, 0.0
        for s in list(self.structs.values()):
            if s.kind != KILN or s.inv.get("굽는", 0) <= 0:
                continue
            s.inv["굽는"] = max(0.0, s.inv["굽는"] - step * self.bf_k(s, step))   # 전기 풀무 (pulmu.py)
            if s.inv["굽는"] <= 0:
                s.inv.pop("굽는", None)
                self.bf_rest(s)
                self.structs_changed = True
                who = self.people.get(getattr(s, "smelter", None) or s.owner)
                if self.bronze_done(s, who):
                    continue
                s.inv["구리"] = s.inv.get("구리", 0) + 1
                if who and who.active:
                    who.out.append({"k": "good", "m": "가마가 식었다. 돌 속에서 녹아 나온 구리가 반짝인다! 가마에서 꺼내자.", "x": s.x, "y": s.y})
                if not getattr(self, "_first_copper", False):
                    self._first_copper = True
                    self.broadcast(f"{who.name if who else '누군가'}의 가마에서 처음으로 쇠붙이가 녹아 나왔다.", "legend")

    def kiln_warm(self, x, y):
        """굽는 가마 곁은 따뜻하다 (weather 가 추위를 줄인다)"""
        for s in self.structs.values():
            if s.kind == KILN and s.inv.get("굽는", 0) > 0 and dist(s.x, s.y, x, y) < B["kiln.warm_range"]:
                return True
        return False

    def _cmd_bell_ring(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.0)
        if not s or s.kind != BELL:
            return p.say("마을 종 곁에서 칠 수 있다.")
        if self.t < getattr(s, "ring_at", -1e9):
            return p.say("종이 아직 웅웅 울리고 있다.")
        s.ring_at = self.t + B["bell.cooldown"]
        self.fog_bell(p, s)   # 안개 속 종소리는 길잡이 (angae.py)
        if self.dark > 0.45:   # 밤에 친 종만 "마을을 지킨" 것으로 센다
            p.bell_rings = getattr(p, "bell_rings", 0) + 1
        scared = 0
        for tg in self.tigers.values():
            if tg.state in ("home", "waking", "trapped"):
                continue
            if dist(tg.x, tg.y, s.x, s.y) < B["bell.range"]:
                self._tiger_flee(tg, s, B["bell.flee"])
                tg.target = None
                scared += 1
        for o in self.people.values():
            if o.active and dist(o.x, o.y, s.x, s.y) < B["bell.wake_range"] and o.action and o.action.get("kind") == "sleep" and o is not p:
                o.action = None
                o.out.append({"k": "warn", "m": "댕- 댕- 마을 종소리에 잠이 깼다! 무슨 일이지?"})
        if scared:
            p.bell_scares = getattr(p, "bell_scares", 0) + scared
        self.broadcast("댕- 댕- 댕- 마을 종이 울린다!" + (" 어둠 속에서 호랑이가 놀라 달아난다." if scared else ""),
                       "sound", s.x, s.y, B["bell.hear_range"], snd="bell")
        return True
