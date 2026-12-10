"""징검다리 (백마흔여섯째 장 "징검다리").

- **징검다리**(돌 8, place "bridge")는 강폭이 B["jing.max_w"]m 넘지 않는 얕은 여울에만 놓는다 (다리보다 훨씬 싸다).
  강 한가운데로 놓여, 돌을 디디면 물에 젖지 않고 건넌다. 다만 깡충깡충 건너니 걸음이 B["jing.speed"]배.
  다리처럼 건넌 횟수(bridge_crossings)·남이 건넌 수(bridge_users)를 센다.
- 큰물이 나면 돌이 물에 잠겨 못 디디고(on_bridge에서 빠짐), 큰물마다 B["jing.flood_break"] 확률로 쓸려 간다.
- 기록: jing_built.
"""
from ..config import B

JING = "징검다리"


class JinggeomSystem:
    COMMANDS = {}

    def jing_speed(self, b):
        return B["jing.speed"] if b is not None and b.kind == JING else 1.0

    def jing_submerged(self, s):
        return s.kind == JING and self.flood >= B["jing.flood"]

    def jing_flood(self, s):
        if self.flood < B["bridge.flood_level"] or getattr(s, "flood_rolled", False):
            return True
        s.flood_rolled = True
        if self.rng.random() >= B["jing.flood_break"]:
            return True
        self._remove_struct(s)
        self.broadcast("불어난 강물이 징검돌을 굴려 갔다!", "danger", s.x, s.y, 200)
        return False

    def jing_built_note(self, p, s):
        if s is not None and s.kind == JING:
            p.jing_built = getattr(p, "jing_built", 0) + 1
