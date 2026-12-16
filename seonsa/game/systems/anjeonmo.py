"""안전모 (삼백아흔다섯째 장 "안전모").

- 발명(invent): 안전모(쇠 2 + 가죽 1 + 끈 1, 돌도끼; 손물건, 머리에 쓴다 wear "head"):
  쇠를 두드려 둥근 바가지로 펴고, 안에 가죽 띠를 둘러 머리와 쇠 사이를 띄운다. 공사장 앞을 지날 때 보던 노란 모자.
- 지니고 있으면 위에서 떨어지는 것에 덜 다친다: 우박(hail.py), 처마 고드름(godrum.py), 산사태 흙더미(sansatae.py),
  지진에 쏟아지는 서까래(jijin.py). 다치는 양 × B["helm.k"].
- 막을 때마다 B["helm.wear"] 확률로 쇠가 찌그러져 못 쓰게 된다 (안전모 하나 사라짐).
- 기록: helm_made, helm_saves(막아 낸 번), helm_broken.
"""
from ..config import B

HELM = "안전모"


class AnjeonmoSystem:
    COMMANDS = {}

    def helm_made(self, p, name):
        if name != HELM:
            return
        p.helm_made = getattr(p, "helm_made", 0) + 1
        if p.helm_made <= 1 and not p.bot:
            p.say("쇠를 두드려 둥근 바가지로 펴고 안에 가죽 띠를 둘렀다. 공사장 앞을 지날 때 보던 그 모자. 우박도 고드름도 덜 아프겠다.", "good")

    def helm_hit(self, p, what):
        """위에서 떨어지는 것에 맞을 때 다치는 배율 (우박·고드름·산사태·지진)."""
        if not p.inv.get(HELM):
            return 1.0
        p.helm_saves = getattr(p, "helm_saves", 0) + 1
        if not p.bot and (p.helm_saves == 1 or p.helm_saves % 5 == 0):
            p.out.append({"k": "good", "m": f"땅! {what}이(가) 안전모에 맞고 튕겨 나갔다. 머리가 멀쩡하다."})
        if self.rng.random() < B["helm.wear"]:
            p.take(HELM)
            p.helm_broken = getattr(p, "helm_broken", 0) + 1
            p.out.append({"k": "warn", "m": "안전모가 우그러져 금이 갔다. 더는 못 쓰겠다."})
        return B["helm.k"]
