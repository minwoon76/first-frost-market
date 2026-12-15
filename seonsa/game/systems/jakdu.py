"""작두 (칠백여든여섯째 장 "작두").

- 작두(레시피, 쇠 1 + 장작 1, 돌도끼, 송아지를 들이고 나서): 두꺼운 나무 받침에 쇠날을 박아 발로 꾹 밟아 짚을 써는 틀.
- 가방에 작두가 있으면 여물을 잘게 썰어 쑨다 (cow.py):
  · 여물에 드는 마른풀이 B["jdu.save"]개 덜 든다 (적어도 1).
  · 송아지는 잘게 썬 여물을 잘 먹어 한 번에 B["jdu.grow"]번 먹은 셈으로 자란다.
- 조심: 몸이 고단할 때(몸살 기운 B["jdu.tired"] 넘게) 작두질을 하면 B["jdu.cut"] 확률로 손끝을 벤다 (체력 B["jdu.hp"]).
- 기록: jdu_chops, jdu_cuts.
"""
from ..config import B

CHOPPER = "작두"


class JakduSystem:
    COMMANDS = {}

    def jdu_save(self, p, need):
        """cow_feed: 여물 마른풀 수."""
        if not p.has(CHOPPER):
            return need
        return max(1, need - int(B["jdu.save"]))

    def jdu_chop(self, p):
        """cow_feed 끝: 작두질. 송아지가 더 먹은 셈 (더할 번), 덧붙일 말."""
        if not p.has(CHOPPER):
            return 0, ""
        p.jdu_chops = getattr(p, "jdu_chops", 0) + 1
        if self.fatigue_of(p) > B["jdu.tired"] and self.rng.random() < B["jdu.cut"]:
            p.hp = max(1.0, p.hp - B["jdu.hp"])
            p.jdu_cuts = getattr(p, "jdu_cuts", 0) + 1
            return int(B["jdu.grow"]) - 1, " 아얏! 고단해 손이 굼떠 작두날에 손끝을 베었다. 지칠 땐 쉬었다 썰자."
        return int(B["jdu.grow"]) - 1, " 작두를 철컥철컥 밟아 짚을 잘게 썰었다."
