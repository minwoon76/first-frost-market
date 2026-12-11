"""탕파 (사백아홉째 장 "탕파").

- 탕파(레시피, 토기 1 + 가죽 1 + 끈 1): 배불뚝이 토기 병에 마개를 깎아 끼우고 가죽 자루를 씌운 뜨거운 물 주머니.
  어릴 적 할머니가 이불 속에 넣어 주던 그것. 전기 없이 만드는 첫 잠자리 난방.
- 채우기(use "탕파"): 타는 불 곁(3m)에서 끓는 물을 붓는다. B["tp.secs"]초 동안 뜨끈하다 (p.tp_until).
- 뜨거운 동안 몸이 덜 식는다: 밤 추위·낮 추위 × B["tp.k"] (survival). 풀 천막이든 바깥이든.
- 식으면 다시 불 곁에서 채운다.
- 기록: tp_made, tp_fills, tp_nights(뜨거운 탕파를 안고 밤을 넘긴 수, 동틀 때 센다).
"""
from ..config import B

TP = "탕파"


class TangpaSystem:
    COMMANDS = {}

    def tp_made(self, p, name):
        if name != TP:
            return
        p.tp_made = getattr(p, "tp_made", 0) + 1
        if p.tp_made <= 1 and not p.bot:
            p.say("배불뚝이 토기 병에 마개를 깎아 끼우고 가죽 자루를 씌웠다. 할머니가 이불 속에 넣어 주던 탕파다. 불 곁에서 끓는 물을 채우자.", "good")

    def tp_hot(self, p):
        return p.has(TP) and self.t < getattr(p, "tp_until", 0.0)

    def tp_cold(self, p):
        """survival: 몸이 식는 배율."""
        return B["tp.k"] if self.tp_hot(p) else 1.0

    def tp_fill(self, p):
        """items._use "탕파"."""
        if not self.fire_at(p.x, p.y, 3.0):
            return p.say("탕파는 타는 불 곁에서 끓는 물을 부어 채운다.")
        p.tp_until = self.t + B["tp.secs"]
        p.tp_fills = getattr(p, "tp_fills", 0) + 1
        p.tp_night = self.day_no
        return p.say(f"보글보글 끓는 물을 탕파에 붓고 마개를 꽉 닫았다. 품에 안으니 뜨끈하다 (약 {int(B['tp.secs'] // 60)}분).", "good")

    def _step_tangpa(self, dt):
        day = self.day_no
        if getattr(self, "_tp_day", None) == day:
            return
        first = getattr(self, "_tp_day", None) is None
        self._tp_day = day
        if first:
            return
        for p in self.people.values():   # 동틀 녘: 어젯밤 탕파를 채워 안고 잤으면 센다
            if p.alive and getattr(p, "tp_night", None) == day - 1:
                p.tp_nights = getattr(p, "tp_nights", 0) + 1
