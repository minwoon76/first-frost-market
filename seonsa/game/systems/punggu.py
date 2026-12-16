"""풍구 (칠백여든셋째 장 "풍구").

- 풍구(레시피, 장작 4 + 나뭇가지 4 + 끈 2, 돌도끼, 키를 알고 나서; Struct "풍구", place "winnower"):
  나무 통 속 날개를 손잡이로 돌려 바람을 일으키는 곡식 까부는 틀. 위 깔때기에 곡식을 부으면 쭉정이는 바람에 날아가고 알곡만 떨어진다.
- 거두기(farming → pgu_yield): 풍구 B["pgu.r"]m 안 밭에서 곡식(키질 곡식)을 거두면 풍구에 한 번 더 내려 B["pgu.yield"]배 (최소 1 더).
  처마 밑에 두고 돌리니 **비가 와도** 된다 (키는 비 오면 안 됨). 마을 풍구는 누구나 쓴다.
- 바람 쐬기(pgu_cool{id}): 여름, 풍구 곁(B["pgu.reach"]m)에서 손잡이를 돌려 바람을 쐰다 — 더위가 B["pgu.cool"] 가신다. B["pgu.gap"]초에 한 번.
- 기록: pgu_winnows, pgu_cools, pgu_cool_t.
"""
from ..config import B
from ..terrain import dist
from .kii import CROPS

FAN = "풍구"


class PungguSystem:
    COMMANDS = {"pgu_cool": ("_cmd_pgu_cool", True)}

    def _pgu_near(self, x, y, r):
        best = None
        for s in self.structs.values():
            if s.kind == FAN:
                d = dist(s.x, s.y, x, y)
                if d <= r and (best is None or d < best[0]):
                    best = (d, s)
        return best[1] if best else None

    def pgu_yield(self, p, s, crop, n):
        """harvest: 풍구 곁 밭이면 한 번 더 까분다."""
        if crop not in CROPS or n <= 0 or self._pgu_near(s.x, s.y, B["pgu.r"]) is None:
            return n, ""
        p.pgu_winnows = getattr(p, "pgu_winnows", 0) + 1
        rain = self.weather in ("rain", "storm")
        return max(n + 1, round(n * B["pgu.yield"])), (" 처마 밑 풍구를 드르륵드르륵 돌려 빗속에도 알곡만 골라냈다." if rain else " 풍구를 드르륵드르륵 돌리니 쭉정이가 훨훨 날아가고 알곡만 쏟아진다.")

    def _cmd_pgu_cool(self, p, msg):
        s = self.structs.get(msg.get("id")) if msg.get("id") is not None else self._pgu_near(p.x, p.y, B["pgu.reach"])
        if not s or s.kind != FAN or dist(s.x, s.y, p.x, p.y) > B["pgu.reach"]:
            return p.say("풍구 곁에서 돌린다.") or True
        if self.season != "여름":
            return p.say("바람 쐴 철이 아니다. 풍구는 곡식 까불 때 쓰자.") or True
        if self.t - getattr(p, "pgu_cool_t", -1e9) < B["pgu.gap"]:
            return p.say("팔이 아프다. 좀 쉬었다 돌리자.") or True
        p.pgu_cool_t = self.t
        p.pgu_cools = getattr(p, "pgu_cools", 0) + 1
        p.heat = max(0.0, getattr(p, "heat", 0.0) - B["pgu.cool"])
        p.say("풍구 손잡이를 힘껏 돌리고 바람 구멍에 얼굴을 들이밀었다. 휘이잉— 시원하다! 회사 탕비실 선풍기 앞이 생각난다.", "good")
        return True

    def pgu_view(self, p):
        """곁 풍구 [id, 바람 쐴 수 있나] 또는 None."""
        if p.bot:
            return None
        s = self._pgu_near(p.x, p.y, B["pgu.reach"])
        if s is None:
            return None
        ok = self.season == "여름" and self.t - getattr(p, "pgu_cool_t", -1e9) >= B["pgu.gap"]
        return [s.id, 1 if ok else 0]
