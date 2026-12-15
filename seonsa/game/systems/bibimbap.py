"""양푼 비빔밥 (칠백여든째 장 "비빔밥").

- 고추장(레시피, 고춧가루 1 + 메주 1 + 가루 1 + 소금 1, 토기 → 3): 고춧가루에 메주 가루·곡식 가루·소금을 버무려 담근다.
- 비빔밥(레시피, 쌀밥 1 + 나물 1 + 고추장 1 → 2): 밥에 나물을 얹고 고추장 한 숟갈 넣어 쓱쓱 비빈다.
- 먹을 때(food "bibim" → bbm_eat) 곁 B["bbm.reach"]m 안에 사람이 있으면 큰 양푼에 같이 숟가락을 넣는다:
  곁 사람마다 배 B["bbm.share"], 기쁨 B["bbm.joy"]초, 나도 외로움이 B["bbm.lonely"] 가신다 (주민은 고마워한다).
  혼자 먹으면 그냥 든든한 한 끼.
- 기록: bbm_eaten, bbm_shared(같이 먹은 사람 수 합), bbm_best(한 번에 가장 많이).
"""
from ..config import B
from ..terrain import dist


class BibimbapSystem:
    COMMANDS = {}

    def bbm_mates(self, p):
        return [o for o in self.people.values() if o is not p and o.alive and getattr(o, "present", True) and not o.downed
                and (o.bot or o.active) and dist(o.x, o.y, p.x, p.y) <= B["bbm.reach"]]

    def bbm_eat(self, p):
        """items._eat food "bibim"."""
        p.bbm_eaten = getattr(p, "bbm_eaten", 0) + 1
        mates = self.bbm_mates(p)
        if not mates:
            p.say("혼자 비빔밥을 쓱쓱 비벼 한 그릇 뚝딱 비웠다. 이웃 곁에서 큰 양푼에 비비면 다 같이 나눠 먹을 텐데.", "good")
            return
        for o in mates:
            o.hunger = min(100.0, o.hunger + B["bbm.share"])
            o.joy = max(getattr(o, "joy", 0.0), B["bbm.joy"])
            if o.bot:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            else:
                self.lonely_ease(o, B["bbm.lonely"])
                if o.active:
                    o.say(f"{self.label_for(o, p)}이(가) 큰 양푼 비빔밥에 숟가락을 하나 더 꽂아 준다. 매콤 고소하다!", "good")
        self.lonely_ease(p, B["bbm.lonely"])
        p.joy = max(getattr(p, "joy", 0.0), B["bbm.joy"])
        n = len(mates)
        p.bbm_shared = getattr(p, "bbm_shared", 0) + n
        p.bbm_best = max(getattr(p, "bbm_best", 0), n)
        p.say(f"큰 양푼에 비빔밥을 쓱쓱 비벼 {n}명과 머리를 맞대고 숟가락을 부딪치며 나눠 먹었다. 한 그릇이 이렇게 푸짐할 수가!", "good")
        if n >= 3:
            self.chr_add(f"{p.name}이(가) 큰 양푼 비빔밥을 비벼 {n + 1}명이 둘러앉아 나눠 먹었다")
        self.witness(p, lambda o: f"{self.label_for(o, p)} 곁에 둘러앉아 양푼 비빔밥을 퍼 먹는다.", p.x, p.y)
