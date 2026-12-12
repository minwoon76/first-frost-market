"""꿩피리 (삼백여섯째 장 "꿩피리").

- 꿩피리(레시피, 뼈 1 + 돌날): 속이 빈 새 뼈 끝을 갈아 만든 작은 피리. "꿩- 꿩-" 장끼 소리가 난다.
- 낮에 꿩피리 불기(명령 kkw_call, B["kkw.rest"]초에 한 번): 곁(B["kkw.r"]m) 꿩이 갸웃거리며 소리 난 쪽으로 걸어온다
  (a.lure_until 동안 B["kkw.time"]초, 부른 사람 B["kkw.stop"]m 앞까지). 부른 사람이 살금살금이면 꿩이 알아채는 거리가
  B["kkw.notice"]배로 준다 (animals 알아채기). 뛰면 그대로 놀라 달아난다.
- 봄엔 장끼가 짝을 찾느라 더 멀리서(B["kkw.spring"]배) 온다.
- 기록: kkw_calls, kkw_lured(다가온 꿩 수).
"""
import math

from ..config import B
from ..terrain import dist

PIPE = "꿩피리"


class KkwongSystem:
    COMMANDS = {"kkw_call": ("_cmd_kkw_call", True)}

    def kkw_notice(self, a, p):
        """animals: 꾀어 온 꿩은 부른 사람을 덜 알아챈다."""
        if getattr(a, "lure_by", None) == p.id and self.t < getattr(a, "lure_until", 0.0):
            return B["kkw.notice"]
        return 1.0

    def kkw_wander(self, a):
        """animals: 꾀인 꿩이 걸어갈 곳 (없으면 None)."""
        if self.t < getattr(a, "lure_until", 0.0):
            return getattr(a, "lure_at", None)
        return None

    def _cmd_kkw_call(self, p, msg):
        if not p.has(PIPE):
            return p.say("꿩피리가 없다. 새 뼈를 돌날로 갈아 만들자.")
        if self.dark > 0.5:
            return p.say("밤엔 꿩도 잔다.")
        if self.t < getattr(p, "kkw_until", 0.0):
            return p.say("숨을 고르자. 너무 자주 불면 꿩이 속지 않는다.")
        p.kkw_until = self.t + B["kkw.rest"]
        p.kkw_calls = getattr(p, "kkw_calls", 0) + 1
        r = B["kkw.r"] * (B["kkw.spring"] if self.season == "봄" else 1.0)
        n = 0
        for a in self.animals.values():
            if a.kind != "pheasant":
                continue
            d = dist(a.x, a.y, p.x, p.y)
            if d > r or d < 1.0:
                continue
            k = B["kkw.stop"] / d
            a.lure_at = (p.x + (a.x - p.x) * k, p.y + (a.y - p.y) * k)
            a.lure_until = self.t + B["kkw.time"]
            a.lure_by = p.id
            a.flee_until = 0.0
            a.rest_until = 0.0
            n += 1
        p.kkw_lured = getattr(p, "kkw_lured", 0) + n
        if n:
            p.say(f"\"꿩- 꿩-\" 꿩피리를 부니 풀숲에서 {n}마리가 고개를 갸웃거리며 이쪽으로 걸어온다. 가만히, 살금살금 기다리자. 뛰면 놀라 달아난다.", "good")
        else:
            p.say("\"꿩- 꿩-\" 꿩피리 소리가 풀밭에 퍼진다. 가까이엔 꿩이 없나 보다. 풀밭으로 가서 불어 보자.")
        return True
