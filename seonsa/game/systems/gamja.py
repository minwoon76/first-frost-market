"""감자 (이백열째 장 "감자").

- 봄·가을 풀을 베다 보면 B["gamja.find"] 확률로 땅속 덩이줄기 **들감자** B["gamja.n"]알을 캔다.
- 감자는 알이 그대로 씨다 (farming CROPS "감자"): 봄·가을에만 밭에 묻는다. 빨리 자라고 (×1/B["gamja.time_mult"]),
  캐면 묻은 알의 B["gamja.yield"]배가 주렁주렁 나온다 (땅심 B["gamja.soil"] 깎임). 감자는 썩지 않아 겨울 양식이 된다.
- 날감자(food "gamja"): 아리고 비려 B["gamja.raw_ill"] 확률로 배탈.
- 구운 감자(레시피, 감자 2, 불, 2알): 모닥불 재에 묻어 굽는다. 포슬포슬 든든하고 몸이 데워진다.
- 기록: gamja_found, gamja_harvests, gamja_raw, gamja_roasted.
"""
from ..config import B

TUBER = "감자"


class GamjaSystem:
    COMMANDS = {}

    def gamja_find(self, p, r):
        if p.bot or r.kind != "grass" or self.season not in ("봄", "가을") or self.rng.random() >= B["gamja.find"]:
            return False
        n = int(B["gamja.n"])
        if p.add(TUBER, n) <= 0:
            return False
        p.gamja_found = getattr(p, "gamja_found", 0) + 1
        p.out.append({"k": "got", "m": f"+감자 {n}", "item": TUBER})
        if p.gamja_found <= 2:
            p.say("풀뿌리를 당기니 동글동글한 덩이가 딸려 나왔다. 들감자다! 밭에 묻으면 주렁주렁 불어난다. 날로 먹으면 아리다.", "good")
        return True

    def gamja_eat(self, p, roasted):
        """items._eat food "gamja" (1 날것, 2 구운 것)."""
        if roasted:
            p.gamja_roasted = getattr(p, "gamja_roasted", 0) + 1
            return
        p.gamja_raw = getattr(p, "gamja_raw", 0) + 1
        if not getattr(p, "ill", "") and self.rng.random() < B["gamja.raw_ill"]:
            self.fall_ill(p, "배탈")
            p.say("날감자를 씹었더니 혀가 아리고 속이 뒤틀린다. 재에 묻어 구워 먹을 걸.", "warn")
