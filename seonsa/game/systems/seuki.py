"""스키 (사백스물여덟째 장 "스키").

- 스키(레시피, 장작 2 + 들기름 1 + 끈 2, 돌도끼): 장작을 길쭉하게 깎아 앞코를 불에 쬐어 휘고, 바닥에 들기름을 먹였다.
  겨울 방학 스키장에서 넘어지기만 하던 그 스키. 나뭇가지 두 대는 폴 삼아 짚는다.
- 신기·벗기(use "스키", p.ski_on_): 눈이 깊이 쌓였을 때만(snow_depth ≥ B["seolpi.deep_from"]) 신는다.
  · 깊은 눈에 빠지지 않을 뿐 아니라(seolpi 느려짐 없음) 미끄러져 걸음이 B["ski.speed"]배 빠르다 (survival._speed).
  · 눈이 녹아 얕아지거나, 돌길·물 위로 나서면 저절로 벗는다.
  · 미끄러지는 만큼 넘어진다: 1m마다 B["ski.fall"] 확률, 나무 곁(B["ski.tree"]m)이면 B["ski.tree_k"]배 (나무에 쾅).
    넘어지면 체력 B["ski.dmg"], 스키가 벗겨지고, 뼈가 부러질 수도 (bumok.bone_break B["ski.bone"]).
    탄 거리(ski_m)가 B["ski.learn"]m 쌓일수록 덜 넘어진다 (최소 25%).
- 죽마와 함께 탈 수는 없다 (스키를 신으면 죽마에서 내린다).
- 기록: ski_made, ski_m, ski_falls.
"""
from ..config import B
from ..terrain import WATER

SKI = "스키"


class SeukiSystem:
    COMMANDS = {}

    def ski_made(self, p, name):
        if name != SKI:
            return
        p.ski_made = getattr(p, "ski_made", 0) + 1
        if p.ski_made <= 1 and not p.bot:
            p.say("장작을 길쭉하게 깎아 앞코를 불에 휘고 바닥에 들기름을 먹였다. 스키다! 눈이 푹푹 쌓이면 미끄러져 내달릴 수 있다.", "good")

    def ski_snow_ok(self, p):
        return (self.snow_depth() >= B["seolpi.deep_from"] and not self.road_at(p.x, p.y)
                and self.cell(p.x, p.y) != WATER)

    def ski_on(self, p):
        return bool(getattr(p, "ski_on_", False)) and p.has(SKI)

    def ski_use(self, p):
        """items._use "스키"."""
        if self.ski_on(p):
            p.ski_on_ = False
            return p.say("스키를 벗어 어깨에 멨다.")
        if not self.ski_snow_ok(p):
            return p.say("눈이 무릎께까지 쌓여야 스키를 탈 수 있다. 맨땅·돌길·물 위에선 못 탄다.", "warn")
        if getattr(p, "stilt_on_", False):
            p.stilt_on_ = False   # 죽마 (jukma.py)
        p.ski_on_ = True
        return p.say("스키를 신고 나뭇가지 폴을 짚었다. 눈 위로 쓰윽- 미끄러진다! 나무 곁에선 조심.", "good")

    def ski_speed(self, p):
        """survival._speed."""
        return B["ski.speed"] if self.ski_on(p) else 1.0

    def ski_walked(self, p, d):
        if d <= 0 or not self.ski_on(p):
            return
        if not self.ski_snow_ok(p):
            p.ski_on_ = False
            if not p.bot:
                p.say("눈이 얕다. 스키를 벗어 어깨에 멨다.", "info")
            return
        p.ski_m = getattr(p, "ski_m", 0.0) + d
        p._ski_acc = getattr(p, "_ski_acc", 0.0) + d
        if p._ski_acc < 1.0:
            return
        steps = int(p._ski_acc)
        p._ski_acc -= steps
        skill = max(0.25, 1.0 - p.ski_m / max(1.0, B["ski.learn"]))
        tree = self.res_near(p.x, p.y, B["ski.tree"], kind="tree")
        chance = B["ski.fall"] * skill * (B["ski.tree_k"] if tree else 1.0)
        for _ in range(steps):
            if self.rng.random() < chance:
                p.ski_on_ = False
                p.hp -= B["ski.dmg"]
                p.cause = "스키"
                p.mx = p.my = 0.0
                p.stop_at = None
                p.ski_falls = getattr(p, "ski_falls", 0) + 1
                if not p.bot:
                    p.say("나무에 쾅! 눈밭에 처박혔다. 스키가 벗겨졌다." if tree else "앞코가 눈에 박혀 데굴데굴 굴렀다. 스키가 벗겨졌다.", "warn")
                self.bone_break(p, B["ski.bone"], "스키를 타다 넘어지며")
                self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 눈밭에 처박혔다.", p.x, p.y)
                return
