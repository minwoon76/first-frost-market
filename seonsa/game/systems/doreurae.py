"""도르래 (삼백아홉째 장 "도르래").

- 발명(시제품, invent): 아파트 이삿짐 사다리차·공사장 크레인에서 본 바퀴 달린 줄걸이를 떠올린다.
  도르래(장작 1 + 밧줄 1 + 돌도끼): 홈 판 나무 바퀴에 밧줄을 걸어 힘을 덜어 준다. 꿈이나 무덤 곁 그림으로도 배운다.
- 가방에 도르래가 있으면
  - 집·다리·망루처럼 오래 걸리는 큰 짓기(만드는 시간 B["dor.min_time"]초 이상)가 B["dor.build"]배 시간에 끝난다.
  - 고인돌 큰 돌 끌기(haul)가 B["dor.haul"]배 시간에 끝난다.
- 기록: dor_uses.
"""
from ..config import B, RECIPES

PULLEY = "도르래"


class DoreuraeSystem:
    COMMANDS = {}

    def dor_build(self, p, name):
        """crafting: 큰 짓기 시간 배율."""
        rec = RECIPES.get(name) or {}
        if name == PULLEY or not p.has(PULLEY) or rec.get("time", 0) < B["dor.min_time"]:
            return 1.0
        p.dor_uses = getattr(p, "dor_uses", 0) + 1
        if p.dor_uses <= 1 and not p.bot:
            p.say("도르래에 밧줄을 걸어 무거운 들보를 끌어올린다. 힘이 반만 든다. 사다리차가 이래서 있었구나.", "good")
        return B["dor.build"]

    def dor_work(self, p, kind):
        """survival._set_action: 큰 돌 끌기."""
        if kind != "haul" or not p.has(PULLEY):
            return 1.0
        p.dor_uses = getattr(p, "dor_uses", 0) + 1
        return B["dor.haul"]
