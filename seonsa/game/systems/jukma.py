"""죽마 (사백스물일곱째 장 "죽마").

- 죽마(레시피, 대나무 2 + 끈 2): 긴 대나무 두 대에 발 디딤 마디를 남기고 끈으로 감았다. 운동회 날 타던 그 죽마.
- 타기·내리기(use "죽마", p.stilt_on): 타면 키가 훌쩍 커진다.
  · 진창(jinchang)·깊은 눈(seolpi)에 발이 빠지지 않는다 (그 느려짐이 없다).
  · 홍수 물이 차도 물살에 덜 밀리고(B["stilt.push"]배) 다치지 않는다 (weather 물살, B["stilt.flood"] 아래 물일 때).
  · 대신 걸음은 B["stilt.speed"]배. 걸을 때 1m마다 B["stilt.fall"] 확률로 휘청 넘어진다 (체력 B["stilt.dmg"],
    죽마에서 떨어진다, 부러질 수도: bumok.bone_break B["stilt.bone"]). 빙판이면 B["stilt.ice"]배 잘 넘어진다.
    탄 거리(stilt_m)가 B["stilt.learn"]m 쌓일수록 덜 넘어진다 (최소 20%).
- 기록: stilt_made, stilt_m, stilt_falls, stilt_floods.
"""
from ..config import B

STILT = "죽마"


class JukmaSystem:
    COMMANDS = {}

    def stilt_made(self, p, name):
        if name != STILT:
            return
        p.stilt_made = getattr(p, "stilt_made", 0) + 1
        if p.stilt_made <= 1 and not p.bot:
            p.say("긴 대나무 두 대에 발 디딤 마디를 남기고 끈으로 감았다. 운동회 날 타던 죽마다! 진창도 눈밭도 물이 찬 길도 성큼성큼.", "good")

    def stilt_on(self, p):
        return bool(getattr(p, "stilt_on_", False)) and p.has(STILT)

    def stilt_use(self, p):
        """items._use "죽마"."""
        if self.stilt_on(p):
            p.stilt_on_ = False
            return p.say("죽마에서 폴짝 내려섰다.")
        p.stilt_on_ = True
        p.ski_on_ = False   # 스키 (seuki.py)
        return p.say("죽마에 올라섰다. 키가 훌쩍! 진창도 눈밭도 물 찬 길도 발이 빠지지 않는다. 휘청이지 않게 천천히.", "good")

    def stilt_speed(self, p):
        """survival._speed."""
        return B["stilt.speed"] if self.stilt_on(p) else 1.0

    def stilt_flood(self, p, push, hurt):
        """weather._step_flood_current: 물살."""
        if not self.stilt_on(p) or self.flood > B["stilt.flood"]:
            return push, hurt
        p.stilt_floods = getattr(p, "stilt_floods", 0.0) + 1
        return push * B["stilt.push"], 0.0

    def stilt_walked(self, p, d):
        if d <= 0 or not self.stilt_on(p):
            return
        p.stilt_m = getattr(p, "stilt_m", 0.0) + d
        p._stilt_acc = getattr(p, "_stilt_acc", 0.0) + d
        if p._stilt_acc < 1.0:
            return
        steps = int(p._stilt_acc)
        p._stilt_acc -= steps
        skill = max(0.2, 1.0 - p.stilt_m / max(1.0, B["stilt.learn"]))
        chance = B["stilt.fall"] * skill * (B["stilt.ice"] if self.icy() else 1.0)
        for _ in range(steps):
            if self.rng.random() < chance:
                p.stilt_on_ = False
                p.hp -= B["stilt.dmg"]
                p.cause = "죽마"
                p.mx = p.my = 0.0
                p.stop_at = None
                p.stilt_falls = getattr(p, "stilt_falls", 0) + 1
                if not p.bot:
                    p.say("휘청- 꽈당! 죽마에서 떨어졌다. 엉덩이가 얼얼하다.", "warn")
                self.bone_break(p, B["stilt.bone"], "죽마에서 떨어지며")
                if p.hp <= 0:
                    self._down(p, "죽마")
                return
