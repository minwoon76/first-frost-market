"""칡 (백예순일곱째 장 "칡").

- 칡넝쿨이 감긴 나무(그림과 같은 해시: is_chik, 나무 다섯에 하나 꼴)가 있다. 잎 진 철(봄·가을·겨울)에 그 나무에서 가지를 주울 때
  돌괭이가 있으면 B["chik.find"] 확률로 굵은 칡뿌리를 캔다. 돌괭이가 없으면 뿌리가 보여도 못 캔다 (처음 몇 번 알려 준다).
- 칡뿌리는 질겅질겅 씹어 먹는다: 배가 조금 차고, B["chik.secs"]초 동안 배고픔이 B["chik.slow"]배로 더디 줄어든다 (보릿고개 버티기).
- 기록: chik_found, chik_eaten.
"""
from ..config import B
from .solbang import js_hash

ROOT = "칡뿌리"


def is_chik(r):
    return r.kind == "tree" and int(js_hash(r.id, 7) * 5) == 2


class ChikSystem:
    COMMANDS = {}

    def chik_find(self, p, r):
        if p.bot or not is_chik(r) or self.season == "여름":
            return False
        if not p.has("돌괭이"):
            p.chik_hint = getattr(p, "chik_hint", 0) + 1
            if p.chik_hint <= 2:
                p.say("나무 밑동에 굵은 칡넝쿨이 감겼다. 땅속 칡뿌리는 돌괭이가 있어야 캔다.", "info")
            return False
        if self.rng.random() >= B["chik.find"] or not p.add(ROOT):
            return False
        p.chik_found = getattr(p, "chik_found", 0) + 1
        p.out.append({"k": "got", "m": "+칡뿌리", "item": ROOT})
        if p.chik_found <= 3:
            p.say("돌괭이로 넝쿨 밑동을 파 들어가자 팔뚝만 한 칡뿌리가 나왔다! 씹으면 배고픔이 오래 덜하다.", "good")
        return True

    def chik_eat(self, p):
        p.chik_until = self.t + B["chik.secs"]
        p.chik_eaten = getattr(p, "chik_eaten", 0) + 1

    def chik_hunger(self, p):
        return B["chik.slow"] if self.t < getattr(p, "chik_until", 0.0) else 1.0
