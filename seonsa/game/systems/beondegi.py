"""번데기 (팔백여덟째 장 "번데기").

- 고치를 삶아 명주실을 뽑으면 속에 든 **번데기**가 남는다 (recipes 명주실 returns 번데기 1).
- 번데기를 먹으면 (items food "pupa" → pupa_ate): 고소하고 단백하다. 기력이 B["pupa.stam"] 찬다.
  처음 먹을 땐 "뻔— 데기!" 학교 앞 수레 생각이 난다 (고향 생각이 B["pupa.hyang"] 가신다).
- 낚시 떡밥: 가방에 번데기가 있고 다른 미끼(매미·지렁이·굼벵이)가 없으면 붕어가 냄새를 맡고 모인다.
  입질이 B["pupa.bite"]배. 낚으면 번데기 하나를 쓴다. 언 강에선 소용없다.
- 기록: pupa_got, pupa_eaten, pupa_fish.
"""
from ..config import B

PUPA = "번데기"


class BeondegiSystem:
    COMMANDS = {}

    def pupa_made(self, p, name):
        """crafting: 명주실을 뽑으면 번데기가 남는다."""
        if name != "명주실":
            return
        p.pupa_got = getattr(p, "pupa_got", 0) + 1
        if p.pupa_got == 1:
            p.say("실을 다 감고 나니 고치 속에 쪼글쪼글한 번데기가 남았다. 고소한 냄새… 학교 앞 번데기 수레가 생각난다.", "info")

    def pupa_ate(self, p):
        p.pupa_eaten = getattr(p, "pupa_eaten", 0) + 1
        p.stamina = min(100.0, p.stamina + B["pupa.stam"])
        if p.pupa_eaten == 1:
            if getattr(p, "hyang", 0.0) > 0:
                self._hyang_add(p, -B["pupa.hyang"])   # 고향 생각 (gohyang.py)
            p.say("뻔— 데기! 한 줌 털어 넣었다. 고소하고 짭조름하다. 종이컵에 담아 이쑤시개로 찍어 먹던 그 맛이다.", "good")

    def pupa_bite(self, p):
        """fishing 입질 배율: 다른 미끼가 없을 때 번데기 떡밥."""
        if self.river_frozen or not p.has(PUPA) or self.maemi_bite(p) > 1.0 or self.jiren_bite(p) > 1.0 or self.gub_bite(p) > 1.0:
            return 1.0
        return B["pupa.bite"]

    def pupa_bait_used(self, p, used):
        if used > 1.0 and p.take(PUPA, 1):
            p.pupa_fish = getattr(p, "pupa_fish", 0) + 1
            if p.pupa_fish <= 2:
                p.say("번데기 떡밥 냄새에 붕어가 몰려왔다! 번데기 하나를 썼다.", "good")

    def pupa_view(self, p):
        return [getattr(p, "pupa_got", 0), getattr(p, "pupa_eaten", 0), getattr(p, "pupa_fish", 0)]
