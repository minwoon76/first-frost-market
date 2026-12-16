"""숯 굽기 (마흔여덟째 장 "숯 굽기").

- **숯가마**(Struct, place "charcoal"): 흙으로 덮은 둥근 가마. 장작을 넣고(char_put, 한 번에 B["char.cap"]개)
  불을 막아 B["char.time"] 초 동안 뜸을 들이면 장작 둘이 **숯** 하나(B["char.yield"])가 된다 (inv "굽는"=남은 초).
  비가 와도 흙을 덮어 멈추지 않는다. 다 되면 char_take 로 꺼낸다 (기록 char_takes, char_made).
- 숯은 장작보다 오래 타고(items.json fuel) 연기가 적다. 불에 넣으면 기록 coal_burns.
- 구리·청동 가마를 장작 대신 숯으로 지피면(장작 둘 = 숯 하나) 더 뜨거워 B["char.kiln_speed"] 배 시간에 녹는다
  (kiln.py 가 kiln_fuel 을 부른다).
"""
import math

from ..config import B

KILN = "숯가마"


class CharcoalSystem:
    COMMANDS = {
        "char_put": ("_cmd_char_put", True),
        "char_take": ("_cmd_char_take", True),
    }

    def init_charcoal(self):
        self._char_acc = 0.0

    def _charkiln(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        return s if s and s.kind == KILN else None

    def _cmd_char_put(self, p, msg):
        s = self._charkiln(p, msg)
        if not s:
            return p.say("숯가마 곁에서 넣을 수 있다.")
        if s.inv.get("숯"):
            return p.say("다 구운 숯부터 꺼내자.")
        if s.inv.get("굽는", 0) > 0:
            return p.say("숯가마가 뜸을 들이는 중이다. 열면 숯이 재가 된다.")
        n = min(p.inv.get("장작", 0), int(B["char.cap"]))
        if n < 2:
            return p.say("장작이 둘은 있어야 숯을 굽는다.")
        p.take("장작", n)
        s.inv["장작"] = n
        s.inv["굽는"] = B["char.time"]
        self.structs_changed = True
        p.char_loads = getattr(p, "char_loads", 0) + 1
        p.say(f"장작 {n}개를 세워 쌓고 불을 붙인 뒤 흙으로 아가리를 막았다. 연기가 가늘게 피어오른다.", "good")
        self.broadcast("", "sound", s.x, s.y, 30, snd="fire")
        return True

    def _cmd_char_take(self, p, msg):
        s = self._charkiln(p, msg)
        if not s:
            return p.say("숯가마 곁에서 꺼낼 수 있다.")
        n = s.inv.get("숯", 0)
        if not n:
            return p.say("아직 숯이 다 되지 않았다." if s.inv.get("굽는") else "숯가마가 비었다.")
        got = max(0, p.add("숯", n))
        if not got:
            return p.say("가방이 꽉 찼다.")
        if n - got > 0:
            s.inv["숯"] = n - got
        else:
            s.inv.pop("숯")
        self.structs_changed = True
        p.char_takes = getattr(p, "char_takes", 0) + 1
        p.char_made = getattr(p, "char_made", 0) + got
        p.out.append({"k": "got", "m": f"+숯 {got}", "item": "숯"})
        p.say(f"흙을 헐자 까맣게 반짝이는 숯 {got}덩이가 나왔다. 두드리면 쇳소리가 난다.", "good")
        return True

    def coal_burned(self, p, item):
        if item == "숯":
            p.coal_burns = getattr(p, "coal_burns", 0) + 1

    def kiln_fuel(self, p, wood):
        """가마를 지필 땔감: 장작 wood 개, 모자라면 숯(장작 둘 = 숯 하나)으로. (쓸 것, 시간 배율) 또는 None."""
        if p.inv.get("장작", 0) >= wood:
            return ("장작", wood), 1.0
        coal = math.ceil(wood / 2)
        if p.inv.get("숯", 0) >= coal:
            return ("숯", coal), B["char.kiln_speed"]
        return self.coal_kiln(p, wood)   # 석탄 (seoktan.py)

    def _step_charcoal(self, dt):
        self._char_acc += dt
        if self._char_acc < 1.0:
            return
        step, self._char_acc = self._char_acc, 0.0
        for s in self.structs.values():
            if s.kind != KILN or s.inv.get("굽는", 0) <= 0:
                continue
            s.inv["굽는"] = round(s.inv["굽는"] - step, 1)
            if s.inv["굽는"] > 0:
                continue
            wood = s.inv.pop("장작", 0)
            s.inv.pop("굽는", None)
            s.inv["숯"] = s.inv.get("숯", 0) + max(1, int(wood * B["char.yield"]))
            self.structs_changed = True
            o = self.people.get(s.owner)
            if o and o.active:
                o.out.append({"k": "good", "m": "숯가마 연기가 파랗게 맑아졌다. 숯이 다 되었다! 꺼내러 가자."})
