"""경운기 (삼백쉰아홉째 장 "경운기").

- 발명(invent): 경운기(쇠 3 + 구리 2 + 장작 2 + 끈 1, 돌도끼): 구리 전동기가 쇠 갈퀴 날을 돌리는 손수레 쟁기. 시골 할아버지 댁 그 경운기.
- 말 없이도 빈 밭을 깊이 간다 (plow._cmd_plow → till_ready). 가방 전지 하나로 B["till.fields"]뙈기를 간다 (p.till_left = 남은 뙈기).
- 한 번 갈면 곁(B["till.range"]m) 내 빈 밭까지 줄줄이 간다 (전기가 남는 만큼). 땅심이 오르고 한 철 더 거두는 것은 말 쟁기와 같다.
- 기록: till_made, till_fields(경운기로 간 밭), till_cells.
"""
from ..config import B
from ..terrain import dist

TILLER, CELL = "경운기", "전지"


class GyeongunSystem:
    def till_made(self, p, name):
        if name != TILLER:
            return
        p.till_made = getattr(p, "till_made", 0) + 1
        if p.till_made <= 1 and not p.bot:
            p.say("쇠 갈퀴 날에 구리 전동기를 물렸다. 통통통- 말 없이도 밭을 갈아엎을 것이다.", "good")

    def till_ready(self, p):
        return p.has(TILLER) and (getattr(p, "till_left", 0) > 0 or p.has(CELL))

    def _till_one(self, p):
        if getattr(p, "till_left", 0) <= 0:
            if not p.has(CELL):
                return False
            p.take(CELL)
            p.till_left = int(B["till.fields"])
            p.till_cells = getattr(p, "till_cells", 0) + 1
        p.till_left -= 1
        p.till_fields = getattr(p, "till_fields", 0) + 1
        return True

    def till_plow(self, p, s, plow_one):
        """plow._cmd_plow: 경운기로 갈 때. s는 첫 밭, plow_one(밭)은 한 뙈기를 가는 함수. 간 밭 수를 돌려준다."""
        if not self._till_one(p):
            return 0
        plow_one(s)
        n = 1
        for o in sorted(self.structs.values(), key=lambda o: dist(o.x, o.y, s.x, s.y)):
            if o is s or dist(o.x, o.y, s.x, s.y) > B["till.range"]:
                continue
            if not plow_one(o, check=True):
                continue
            if not self._till_one(p):
                break
            plow_one(o)
            n += 1
        return n
