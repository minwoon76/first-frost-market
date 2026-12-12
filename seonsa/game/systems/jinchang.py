"""진창과 나막신 (이백스물여섯째 장 "나막신").

- 겨울이 아닌 철에 비·폭우가 오면 땅이 질척해진다. 비가 그친 뒤에도 B["jin.after"]초 동안 **진창** (wx.mud).
- 진창에선 뭍 걸음이 B["jin.slow"]배로 느려지고(돌길 위는 괜찮다), 짚신이 B["jin.shoe"]배 빨리 닳는다.
- 나막신(레시피, 장작 1 + 끈 1, 돌도끼): 통나무를 파서 굽을 높인 나무신. 가방에 있으면 진창에서 신는다:
  느려지지 않고 짚신도 안 닳는다. 마른 땅에선 짚신이 낫다 (나막신은 진창에서만 신는다).
- 기록: jin_walk(진창을 맨발·짚신으로 걸은 m), jin_clog(나막신 신고 진창을 걸은 m), jin_made.
"""
from ..config import B

CLOG = "나막신"


class JinchangSystem:
    COMMANDS = {}

    def jin_mud(self):
        if self.season == "겨울":
            return False
        if self.weather in ("rain", "storm"):
            return True
        return self.t - getattr(self, "_jin_rain_t", -1e9) <= B["jin.after"]

    def _step_jinchang(self, dt):
        if self.season != "겨울" and self.weather in ("rain", "storm"):
            self._jin_rain_t = self.t

    def jin_speed(self, p):
        """_speed 가 부른다 (뭍에서만)."""
        if not self.jin_mud() or self.road_at(p.x, p.y):
            return 1.0
        if p.has(CLOG) or self.boot_on(p) or self.stilt_on(p):   # 가죽 장화 (janghwa.py), 죽마 (jukma.py)
            return 1.0
        return B["jin.slow"]

    def jin_shoe_wear(self, p, d):
        """짚신 닳는 거리에 진창 배율을 곱한다. 나막신이면 짚신을 안 신는다."""
        if not self.jin_mud() or self.road_at(p.x, p.y):
            return d
        if p.has(CLOG):
            p.jin_clog = getattr(p, "jin_clog", 0.0) + d
            return 0.0
        if self.boot_mud(p, d):   # 가죽 장화 (janghwa.py)
            return 0.0
        return d * B["jin.shoe"]

    def jin_walked(self, p, d):
        if p.bot or d <= 0 or not self.jin_mud() or self.road_at(p.x, p.y) or p.has(CLOG):
            return
        before = getattr(p, "jin_walk", 0.0)
        p.jin_walk = before + d
        if before < 15 <= p.jin_walk and not getattr(p, "jin_made", 0):
            p.say("발이 진흙에 푹푹 빠진다. 걸음이 무겁다. 통나무를 파서 굽 높은 나막신을 만들면 진창도 성큼성큼 걷겠다.", "warn")

    def jin_made_note(self, p, name):
        """_finish_craft 에서 만든 뒤 부른다."""
        if name != CLOG:
            return
        p.jin_made = getattr(p, "jin_made", 0) + 1
        if p.jin_made <= 1:
            p.say("통나무를 파고 굽 두 개를 남겨 나막신을 깎았다. 비 온 뒤 진창에선 이걸 신자. 딸깍딸깍.", "good")
