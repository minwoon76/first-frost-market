"""김치찌개 (사백열넷째 장 "김치찌개").

- 김치찌개(레시피, 김치 1 + 두부 1 + 생고기 1, 토기, 불 곁): 묵은 김치에 고기와 두부를 썰어 넣고 보글보글 끓인 한 냄비.
  회사 앞 백반집 점심 메뉴 1번.
- 먹으면(food "jjigae") 한 냄비를 곁(B["kjj.share"]m) 사람들과 나눠 떠먹는다:
  나는 배와 몸이 든든하고, 곁 사람(최대 B["kjj.max"]명)도 배 B["kjj.mate_hunger"]·체온 B["kjj.mate_warm"]만큼 차오른다.
  주민이면 고마워하고, 사람이면 서로 이름을 안다(한솥밥).
- 기록: kjj_eaten, kjj_shared.
"""
from ..config import B
from ..terrain import dist


class JjigaeSystem:
    COMMANDS = {}

    def jjigae_eat(self, p):
        """items._eat: food "jjigae"."""
        p.kjj_eaten = getattr(p, "kjj_eaten", 0) + 1
        mates = [o for o in self.people.values() if o is not p and o.active and not o.downed and dist(o.x, o.y, p.x, p.y) <= B["kjj.share"]]
        mates = mates[:int(B["kjj.max"])]
        for o in mates:
            o.hunger = min(100.0, o.hunger + B["kjj.mate_hunger"])
            o.warmth = min(100.0, o.warmth + B["kjj.mate_warm"])
            o.joy = max(getattr(o, "joy", 0.0), B["kjj.joy"])
            if o.bot:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            else:
                o.known.add(p.id)
                p.known.add(o.id)
                o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 보글보글 끓는 김치찌개 냄비를 가운데 놓는다. 한 숟갈 떠먹으니 속이 확 풀린다!"})
        p.kjj_shared = getattr(p, "kjj_shared", 0) + len(mates)
        p.joy = max(getattr(p, "joy", 0.0), B["kjj.joy"])
        first = p.kjj_eaten == 1
        msg = "묵은 김치에 고기와 두부가 푹 익었다. 회사 앞 백반집 점심 그 맛이다!" if first else "얼큰한 김치찌개를 먹었다."
        if mates:
            msg += f" 곁의 {len(mates)}명과 한 냄비를 나눠 떠먹었다."
        p.say(msg, "good")
