"""전기장판 (삼백서른아홉째 장 "전기장판").

- 발명(invent): 전기장판(구리 2 + 삼베 2 + 전지 1, 돌도끼): 삼베 두 겹 사이에 가는 구리 줄을 지그재그로 꿰매고 전지에 잇는다.
  자취방 겨울을 버티게 해 준 그 전기장판.
- 지니고 자면(sleep) 바닥이 따끈하다: 밤 체온이 B["pad.k"]배로만 식고, 체온이 B["pad.cap"]보다 낮으면 초마다 B["pad.warm"]씩 오른다.
  전기(p.pad_left 초)는 잘 때만 닳는다. 다 되면 가방의 전지를 하나 저절로 갈아 끼운다 (pad_cells).
  도는 물레 발전기 B["dyn.wire"]m 안에서 자면 전기가 닳지 않는다.
- 기록: pad_nights(전기장판 깔고 잔 밤), pad_cells.
"""
from ..config import B
from ..terrain import dist

PAD, CELL = "전기장판", "전지"


class JangpanSystem:
    COMMANDS = {}

    def pad_made(self, p, name):
        if name == PAD:
            p.pad_left = getattr(p, "pad_left", 0.0) + B["pad.secs"]
            if not p.bot:
                p.say("삼베 사이로 구리 줄이 지그재그로 지나간다. 전지를 이으니 손바닥이 따끈하다. 지니고 자면 겨울밤도 거뜬하겠다.", "good")

    def _pad_sleeping(self, p):
        a = p.action
        return bool(a and a.get("kind") == "sleep" and p.inv.get(PAD))

    def pad_wired(self, p):
        return any(s.kind == "물레 발전기" and self.dyn_running(s) and dist(s.x, s.y, p.x, p.y) <= B["dyn.wire"] for s in self.structs.values())

    def pad_on(self, p):
        if not self._pad_sleeping(p):
            return False
        return getattr(p, "pad_left", 0.0) > 0 or p.inv.get(CELL, 0) > 0 or self.pad_wired(p)

    def pad_cold(self, p):
        """survival: 자는 밤 체온 식는 배율."""
        return B["pad.k"] if self.pad_on(p) else 1.0

    def _step_jangpan(self, dt):
        self._pad_acc = getattr(self, "_pad_acc", 0.0) + dt
        if self._pad_acc < 1.0:
            return
        step, self._pad_acc = self._pad_acc, 0.0
        for p in self.people.values():
            if not p.active or not self._pad_sleeping(p):
                continue
            if not self.pad_wired(p):
                if getattr(p, "pad_left", 0.0) <= 0:
                    if not p.take(CELL):
                        continue
                    p.pad_left = B["pad.secs"]
                    p.pad_cells = getattr(p, "pad_cells", 0) + 1
                p.pad_left = max(0.0, p.pad_left - step)
                if p.pad_left <= 0 and not p.inv.get(CELL) and not p.bot:
                    p.say("전기장판이 식었다. 전지가 다 됐다.", "warn")
            if p.warmth < B["pad.cap"]:
                p.warmth = min(B["pad.cap"], p.warmth + B["pad.warm"] * step)
            if getattr(p, "pad_night", None) != self.day_no:
                p.pad_night = self.day_no
                p.pad_nights = getattr(p, "pad_nights", 0) + 1
                if p.pad_nights <= 1 and not p.bot:
                    p.say("전기장판을 깔고 누웠다. 등이 뜨끈뜨끈하다. 출근 전날 밤 같다.", "good")
