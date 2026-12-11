"""얼음 지치기 (삼백스물한째 장 "얼음 지치기").

- 뼈 스케이트(뼈 2 + 끈 2): 짐승 정강이뼈를 납작하게 갈아 신 밑에 동여맨다. 옛사람들도 이렇게 얼음을 지쳤다.
- 겨울 언 강(다리 위 빼고) 위에서 가방에 있으면 걸음이 B["sk.speed"]배 빨라진다 (개썰매를 탈 땐 썰매가 먼저).
- 처음엔 서툴러 1m마다 B["sk.slip"] 확률로 꽈당 넘어진다 (체력 B["sk.dmg"], 걸음이 멈춘다).
  지친 거리만큼 익어 B["sk.learn"]m를 지치면 넘어질 확률이 B["sk.floor"]배까지 준다.
- 기록: sk_made, sk_walk(언 강을 지친 m), sk_falls.
"""
from ..config import B
from ..terrain import WATER

SKATE = "뼈 스케이트"


class EolgeumSystem:
    COMMANDS = {}

    def sk_made(self, p, name):
        if name != SKATE:
            return
        p.sk_made = getattr(p, "sk_made", 0) + 1
        if p.sk_made <= 1 and not p.bot:
            p.say("정강이뼈를 납작하게 갈아 신 밑에 끈으로 동여맸다. 뼈 스케이트다! 언 강에서 미끄러져 보자.", "good")

    def sk_on(self, p):
        return (self.season == "겨울" and p.inv.get(SKATE) and not getattr(p, "sled_on", False)
                and self.cell(p.x, p.y) == WATER and not self.on_bridge(p.x, p.y))

    def sk_speed(self, p):
        return B["sk.speed"] if self.sk_on(p) else 1.0

    def sk_slip_chance(self, p):
        learn = min(1.0, getattr(p, "sk_walk", 0.0) / max(1.0, B["sk.learn"]))
        return B["sk.slip"] * (1.0 - (1.0 - B["sk.floor"]) * learn)

    def sk_walked(self, p, d):
        """survival: 걸은 거리 d m 뒤에 부른다."""
        if d <= 0 or not self.sk_on(p):
            return
        first = getattr(p, "sk_walk", 0.0) <= 0
        p.sk_walk = getattr(p, "sk_walk", 0.0) + d
        if first and not p.bot:
            p.say("쓱- 쓱- 얼음 위를 지친다. 걷는 것보다 훨씬 빠르다! 넘어지지 않게 무릎을 굽히자.", "good")
        if self.rng.random() < self.sk_slip_chance(p) * d:
            p.hp -= B["sk.dmg"]
            p.cause = "꽈당"
            p.sk_falls = getattr(p, "sk_falls", 0) + 1
            p.mx = p.my = 0.0
            p.stop_at = None
            if not p.bot:
                p.say("꽈당! 얼음 위에 엉덩방아를 찧었다. 아이고... 자꾸 지치다 보면 늘겠지.", "warn")
