"""팥빙수 (사백한째 장 "팥빙수").

- 레시피(invent): 팥빙수(얼음덩이 1 + 팥 1 + 꿀 1, 돌도끼): 얼음을 돌도끼 등으로 곱게 갈아 사발에 담고 팥과 꿀을 얹는다.
  회사 앞 카페에서 여름마다 줄 서서 사 먹던 그 맛.
- 먹으면(food "bingsu"): 더위(heat)가 B["bsu.cool"] 내려가고 한참 기쁘다 (joy B["bsu.joy"]).
  곁(B["bsu.share"]m)에 사람이 있으면 숟가락을 나눠 같이 먹는다: 곁 사람도 더위가 반만큼 식고 기쁘다 (주민은 정이 든다).
- 기록: bsu_made, bsu_eaten, bsu_shared.
"""
from ..config import B
from ..terrain import dist

BINGSU = "팥빙수"


class BingsuSystem:
    COMMANDS = {}

    def bsu_made(self, p, name):
        if name != BINGSU:
            return
        p.bsu_made = getattr(p, "bsu_made", 0) + 1
        if p.bsu_made <= 1 and not p.bot:
            p.say("얼음을 돌도끼 등으로 사각사각 곱게 갈아 사발에 소복이 담고, 팥과 꿀을 얹었다. 회사 앞 카페에서 줄 서서 사 먹던 그 팥빙수!", "good")

    def bingsu_eat(self, p):
        before = getattr(p, "heat", 0.0)
        p.heat = max(0.0, before - B["bsu.cool"])
        p.joy = max(getattr(p, "joy", 0.0), B["bsu.joy"])
        p.bsu_eaten = getattr(p, "bsu_eaten", 0) + 1
        mates = [o for o in self.people.values() if o is not p and o.active and not o.downed and dist(o.x, o.y, p.x, p.y) <= B["bsu.share"]]
        for o in mates:
            o.heat = max(0.0, getattr(o, "heat", 0.0) - B["bsu.cool"] * 0.5)
            o.joy = max(getattr(o, "joy", 0.0), B["bsu.joy"] * 0.7)
            if o.bot:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            else:
                o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 팥빙수에 숟가락을 하나 더 꽂아 내민다. 사각사각, 이가 시리다!"})
        p.bsu_shared = getattr(p, "bsu_shared", 0) + len(mates)
        msg = "사각사각 얼음에 달큰한 팥과 꿀. 머리가 띵할 만큼 시원하다!"
        if before >= 30:
            msg += " 달아오른 몸이 쑥 식는다."
        if mates:
            msg += f" 곁의 {len(mates)}명과 숟가락을 나눠 먹었다."
        p.say(msg, "good")
