"""보온병 (삼백마흔한째 장 "보온병").

- 발명(invent): 보온병(유리 1 + 대나무 1 + 가죽 1, 돌도끼): 유리 병을 대나무 통에 넣고 틈에 가죽을 감아 열이 안 새게 한다.
  출근길 가방 속 따뜻한 보리차 보온병.
- 쓰기(use "보온병"):
  - 타는 불 곁(B["flask.fire"]m)에서 물 토기가 있으면 끓인 물을 채운다: 보온병 p.flask = B["flask.cups"]잔, 물 토기는 빈 토기로.
  - 아니면 한 잔 마신다: 체온 +B["flask.warm"] (얼어 가는 겨울 나들이에). 잔은 p.flask에서 하나 준다.
- 기록: flask_fills, flask_drinks, flask_saves(체온 25 아래에서 마신 번).
"""
from ..config import B
from ..terrain import dist

FLASK = "보온병"


class BoonbyeongSystem:
    COMMANDS = {}

    def _flask_fire(self, p):
        return any(f.lit and f.fuel > 0 and dist(f.x, f.y, p.x, p.y) <= B["flask.fire"] for f in self.fires.values())

    def flask_use(self, p):
        """items._use "보온병"""
        left = getattr(p, "flask", 0)
        if left < B["flask.cups"] and p.has("물 토기") and self._flask_fire(p):
            p.take("물 토기")
            p.add("토기", 1)
            p.flask = int(B["flask.cups"])
            p.flask_fills = getattr(p, "flask_fills", 0) + 1
            return p.say(f"불에 물을 펄펄 끓여 보온병에 부었다. 뜨거운 물 {p.flask}잔. 밖에서 몸이 얼면 한 잔씩 마시자.", "good")
        if left <= 0:
            if self._flask_fire(p):
                return p.say("보온병이 비었다. 물 토기가 있어야 불에 끓여 채운다.")
            return p.say("보온병이 비었다. 타는 불 곁에서 물 토기로 끓인 물을 채우자.")
        p.flask = left - 1
        before = p.warmth
        p.warmth = min(100.0, p.warmth + B["flask.warm"])
        p.flask_drinks = getattr(p, "flask_drinks", 0) + 1
        if before < 25:
            p.flask_saves = getattr(p, "flask_saves", 0) + 1
        p.say(f"보온병 뚜껑을 열자 김이 훅 오른다. 뜨거운 물이 목을 타고 내려가 온몸이 녹는다. (남은 {p.flask}잔)", "good")
        return True
