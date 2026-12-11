"""너와집 (삼백다섯째 장 "너와집").

- 너와(레시피, 장작 2 + 돌도끼 → 3장): 소나무 토막을 도끼로 얇게 쪼갠 널빤지 기와.
- 너와 지붕 얹기(명령 neowa{id}, 곁 B["neowa.reach"]m 내 집): 너와 B["neowa.need"]장과 누름돌 B["neowa.stones"]개로
  초가지붕을 너와로 바꾼다 (s.inv["너와"], 저장). 지붕이 새것(100)이 되고,
  - 날마다 삭는 것이 B["neowa.decay"]배로 준다 (thatch).
  - 폭설에 내려앉을 때·태풍에 벗겨질 때·지진에 상할 때 깎이는 지붕이 B["neowa.hit"]배다.
  기와집은 이미 기와라 얹지 않는다.
- 기록: neowa_roofs, neowa_made.
"""
from ..config import B
from ..terrain import dist
from .village import struct_role

NEOWA = "너와"


class NeowaSystem:
    COMMANDS = {"neowa": ("_cmd_neowa", True)}

    @staticmethod
    def neowa_decay(s):
        return B["neowa.decay"] if s.inv.get(NEOWA) else 1.0

    @staticmethod
    def neowa_hit(s):
        return B["neowa.hit"] if s.inv.get(NEOWA) else 1.0

    def neowa_made(self, p, name):
        if name != NEOWA:
            return
        p.neowa_made = getattr(p, "neowa_made", 0) + 1
        if p.neowa_made <= 1:
            p.say(f"장작을 결 따라 쪼개 얇은 너와를 떴다. {int(B['neowa.need'])}장 모아 누름돌로 눌러 얹으면 초가보다 오래가는 너와 지붕이 된다.", "good")

    def _cmd_neowa(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or struct_role(s.kind) != "shelter" or dist(s.x, s.y, p.x, p.y) > B["neowa.reach"]:
            return p.say("집 곁에서 지붕에 너와를 얹는다.")
        if s.owner != p.id:
            return p.say("내 집이어야 한다.")
        if s.kind in ("기와집",):
            return p.say("기와집은 이미 기와 지붕이다.")
        if s.inv.get(NEOWA):
            return p.say("벌써 너와 지붕이다.")
        need, stones = int(B["neowa.need"]), int(B["neowa.stones"])
        if p.inv.get(NEOWA, 0) < need or p.inv.get("돌", 0) < stones:
            return p.say(f"너와 {need}장, 누름돌 {stones}개가 있어야 한다 (너와 {p.inv.get(NEOWA, 0)}, 돌 {p.inv.get('돌', 0)}).")
        p.take(NEOWA, need)
        p.take("돌", stones)
        s.inv[NEOWA] = 1
        s.inv["지붕"] = 100.0
        self.structs_changed = True
        p.neowa_roofs = getattr(p, "neowa_roofs", 0) + 1
        p.say(f"삭은 이엉을 걷어 내고 너와를 비늘처럼 겹쳐 얹은 뒤 누름돌을 얹었다. {s.kind}이(가) 너와집이 되었다! 비바람과 눈에 훨씬 오래간다.", "good")
        self.witness(p, lambda w: f"{self.label_for(w, p)}이(가) 지붕에 너와를 얹었다.", s.x, s.y)
        return True
