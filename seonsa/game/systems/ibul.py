"""이불 (백서른여덟째 장 "이불").

- 가죽 2를 꿰매고 꿩 깃털 6을 채워 **깃털 이불**을 짓는다 (레시피).
- 내 집 곁(B["ibul.reach"]m)에서 이불 펴기(ibul_lay{id}): 집 inv "이불". 집마다 하나.
  이불 깐 집은 밤 추위가 B["ibul.cold"]배 (thatch_cold), 그 집에서 자면 B["ibul.sleep"]배 푹 자고
  꿈도 B["ibul.dream"]배 빨리 꾼다 (sleep.py).
- 남의 집에 펴 주면 고마움이 쌓인다.
- 기록: ibul_laid, ibul_gifts, ibul_sleep(이불 덮고 잔 초).
"""
from ..config import B
from .village import struct_role

ITEM = "깃털 이불"
MARK = "이불"


class IbulSystem:
    COMMANDS = {
        "ibul_lay": ("_cmd_ibul_lay", True),
    }

    def ibul_cold(self, s):
        return B["ibul.cold"] if s is not None and s.inv.get(MARK) else 1.0

    def ibul_rest(self, p, s):
        if s is None or not s.inv.get(MARK):
            return 1.0
        return B["ibul.sleep"]

    def ibul_slept(self, p, s, dt):
        if s is not None and s.inv.get(MARK):
            p.ibul_sleep = getattr(p, "ibul_sleep", 0.0) + dt
            return B["ibul.dream"]
        return 1.0

    def _cmd_ibul_lay(self, p, msg):
        s = self._struct_near(p, msg.get("id"), B["ibul.reach"])
        if not s or struct_role(s.kind) != "shelter":
            return p.say("집 곁에서 편다.")
        if s.inv.get(MARK):
            return p.say("이 집엔 벌써 이불이 깔려 있다.")
        if not p.has(ITEM):
            return p.say("깃털 이불이 없다.")
        p.take(ITEM)
        s.inv[MARK] = 1
        self.structs_changed = True
        p.ibul_laid = getattr(p, "ibul_laid", 0) + 1
        o = self.people.get(s.owner)
        if o is not None and o is not p:
            p.ibul_gifts = getattr(p, "ibul_gifts", 0) + 1
            if o.bot:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 3
            o.say(f"{self.label_for(o, p)}이(가) 내 집에 폭신한 깃털 이불을 펴 주었다!", "good")
        p.say("가죽 이불을 털어 바닥에 폈다. 깃털이 빵빵하게 부푼다. 오늘 밤은 꿀잠이다.", "good")
