"""코뚜레 (칠백아흔한째 장 "코뚜레").

- 다 자란 소는 힘이 세고 고집도 세다. 코뚜레를 꿰지 않은 소는 쟁기질 때 B["ktr.balk"] 확률로 버티고 서서
  꿈쩍하지 않는다 (cow.cow_plow: 깊이갈이 덤이 없다).
- 코뚜레(레시피, 나뭇가지 1 + 끈 1, 소를 키우고 나서): 노간주나무처럼 질긴 가지를 불에 쬐어 둥글게 휜 고리.
- 꿰기 (ktr_fit): 가방의 코뚜레를 소 코에 꿴다. 소가 아파 음매— 운다 (그날 기쁨이 B["ktr.sad"]로 내려앉는다). 한 번 꿰면 그만.
- 꿴 소는 고삐 한 번에 말을 잘 듣는다: 쟁기질에 버티지 않고, 땅심이 B["ktr.soil"] 더 오른다.
- 기록: ktr_fit(꿴 날), ktr_balks, ktr_plows.
"""
from ..config import B

RING, OX = "코뚜레", "소"


class KottureSystem:
    COMMANDS = {"ktr_fit": ("_cmd_ktr_fit", True)}

    def ktr_on(self, p):
        return getattr(p, "ktr_fit", None) is not None and bool(p.inv.get(OX))

    def ktr_plow(self, p, s):
        """cow.cow_plow 앞: (버텼나, 덤 땅심)."""
        if self.ktr_on(p):
            p.ktr_plows = getattr(p, "ktr_plows", 0) + 1
            return False, B["ktr.soil"]
        if self.rng.random() < B["ktr.balk"]:
            p.ktr_balks = getattr(p, "ktr_balks", 0) + 1
            return True, 0.0
        return False, 0.0

    def _cmd_ktr_fit(self, p, msg):
        if not p.inv.get(OX):
            return p.say("코뚜레는 다 자란 소에게 꿴다.")
        if getattr(p, "ktr_fit", None) is not None:
            return p.say("소 코엔 벌써 코뚜레가 꿰어 있다.")
        if not p.take(RING, 1):
            return p.say("꿸 코뚜레가 없다. (나뭇가지 1, 끈 1)")
        p.ktr_fit = self.day_no
        p.joy = min(getattr(p, "joy", 0.0), B["ktr.sad"])
        p.say("소 코청을 뚫고 둥근 코뚜레를 꿰었다. 음매애— 소가 서럽게 운다. 마음이 짠하다. 이제 고삐 한 번이면 말을 듣는다.", "info")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 소에게 코뚜레를 꿴다. 음매애—", p.x, p.y)
        return True

    def ktr_view(self, p):
        if not p.inv.get(OX):
            return None
        return [1 if getattr(p, "ktr_fit", None) is not None else 0, 1 if p.inv.get(RING) else 0, getattr(p, "ktr_balks", 0)]
