"""만두와 냉면 (사백넷째 장 "만두와 냉면").

- 만두(레시피, 가루 2 + 생고기 1 + 김치 1, 시루, 불 곁, 4개): 가루 반죽을 얇게 밀어 고기와 김치 소를 싸서 시루에 찐다.
  먹으면(food "mandu") 배부르고 속이 데워진다. 곁(B["mdu.share"]m)에 사람이 있으면 한 접시를 나눠 먹는다:
  곁 사람도 따뜻하고 기쁘다 (주민은 정이 든다). 겨울엔 더 데워진다 (× B["mdu.winter"]).
- 냉면(레시피, 메밀가루 2 + 동치미 1 + 얼음덩이 1, 2그릇): 메밀 반죽을 눌러 뽑은 국수를 살얼음 동치미 국물에 만다.
  먹으면(food "naengmyeon") 더위가 B["mdu.cool"] 내려가고 기쁘다. 여름엔 더 기쁘다.
- 기록: mdu_eaten, mdu_shared, nm_eaten.
"""
from ..config import B
from ..terrain import dist


class ManduSystem:
    COMMANDS = {}

    def mandu_eat(self, p):
        winter = self.season == "겨울"
        p.warmth = min(100.0, p.warmth + B["mdu.warm"] * (B["mdu.winter"] if winter else 1.0))
        p.joy = max(getattr(p, "joy", 0.0), B["mdu.joy"])
        p.mdu_eaten = getattr(p, "mdu_eaten", 0) + 1
        mates = [o for o in self.people.values() if o is not p and o.active and not o.downed and dist(o.x, o.y, p.x, p.y) <= B["mdu.share"]]
        for o in mates[:3]:
            o.warmth = min(100.0, o.warmth + B["mdu.warm"] * 0.5)
            o.hunger = min(100.0, o.hunger + 8.0)
            o.joy = max(getattr(o, "joy", 0.0), B["mdu.joy"] * 0.7)
            if o.bot:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            else:
                o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 김이 모락모락 나는 만두 접시를 내민다. 한 입 베어 무니 육즙이 터진다!"})
        p.mdu_shared = getattr(p, "mdu_shared", 0) + len(mates[:3])
        first = p.mdu_eaten == 1
        msg = ("얇은 피 속에 고기와 김치가 꽉 찼다. 회사 앞 분식집 찐만두 그 맛이다!" if first else "뜨끈한 만두를 먹었다.") + (" 언 몸이 녹는다." if winter else "")
        if mates:
            msg += f" 곁의 {len(mates[:3])}명과 나눠 먹었다."
        p.say(msg, "good")

    def naengmyeon_eat(self, p):
        before = getattr(p, "heat", 0.0)
        p.heat = max(0.0, before - B["mdu.cool"])
        p.joy = max(getattr(p, "joy", 0.0), B["mdu.joy"] * (1.5 if self.season == "여름" else 1.0))
        p.nm_eaten = getattr(p, "nm_eaten", 0) + 1
        first = p.nm_eaten == 1
        p.say(("살얼음 낀 동치미 국물에 메밀국수를 말았다. 후루룩- 이가 시리다. 여름 점심 회사 앞 냉면집 줄이 떠오른다." if first else "시원한 냉면을 후루룩 먹었다.") + (" 달아오른 몸이 식는다." if before >= 30 else ""), "good")
