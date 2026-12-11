"""가죽 장화 (삼백아흔아홉째 장 "장화").

- 발명(invent): 가죽 장화(가죽 3 + 들기름 1 + 끈 2, 돌도끼; 손물건, 발에 신는다 wear "boots"):
  가죽을 무릎 아래까지 오도록 통으로 꿰매고 들기름을 먹여 물이 스미지 않게 했다. 장마철 출근길 고무장화 생각.
- 지니고 있으면 발목 아래 위험이 줄어든다:
  풀숲 독사가 무는 확률(snake) × B["boot.snake"], 여름 풀숲 진드기(jindeugi) × B["boot.tick"],
  얼음판에서 미끄러질 확률(binpan) × B["boot.slip"], 비 온 뒤 진창에서 느려짐(jinchang)이 나막신처럼 없다.
- 기록: boot_made, boot_saves(뱀·진드기·빙판을 비껴간 번), boot_mud(진창을 장화로 걸은 m).
"""
from ..config import B

BOOT = "가죽 장화"


class JanghwaSystem:
    COMMANDS = {}

    def boot_made(self, p, name):
        if name != BOOT:
            return
        p.boot_made = getattr(p, "boot_made", 0) + 1
        if p.boot_made <= 1 and not p.bot:
            p.say("가죽을 무릎 아래까지 통으로 꿰매고 들기름을 먹였다. 장마철 출근길에 신던 고무장화 생각이 난다. 풀숲도 진창도 겁나지 않는다.", "good")

    def boot_on(self, p):
        return bool(p.inv.get(BOOT))

    def boot_k(self, p, what):
        """위험 확률 배율: what = snake | tick | slip"""
        if not self.boot_on(p):
            return 1.0
        return B["boot." + what]

    def boot_saved(self, p, what):
        """확률 굴림에서 장화 덕에 비껴갔을 때 (맨발이면 맞았을 것)"""
        p.boot_saves = getattr(p, "boot_saves", 0) + 1
        if not p.bot and p.boot_saves in (1, 5, 20):
            p.out.append({"k": "good", "m": {"snake": "풀숲에서 뱀이 장화 목을 콱 물었다! 두꺼운 가죽이라 이빨이 안 들어갔다.",
                                             "tick": "장화 목에 진드기가 붙어 기어오르다 떨어졌다.",
                                             "slip": "얼음판에서 발이 쭉 미끄러졌지만 장화 바닥이 버텼다."}.get(what, "장화 덕을 봤다.")})

    def boot_roll(self, p, chance, what):
        """맞으면 True. 장화가 막아 낸 몫은 기록한다."""
        r = self.rng.random()
        if r >= chance:
            return False
        if r < chance * self.boot_k(p, what):
            return True
        self.boot_saved(p, what)
        return False

    def boot_mud(self, p, d):
        if self.boot_on(p):
            p.boot_mud = getattr(p, "boot_mud", 0.0) + d
            return True
        return False
