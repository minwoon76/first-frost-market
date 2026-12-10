"""약과 (이백스물일곱째 장 "약과").

- 약과(레시피, 가루 2 + 꿀 1 + 들기름 1, 토기·불): 꿀 반죽을 들기름에 지져 꿀에 재운 과자. 한 번에 3개.
  상하지 않고, 먹으면(food "yakgwa") 달콤해 기쁨 B["yg.joy"].
- 약과를 건네면 마음이 통한다: 받은 사람과 서로 이름을 알게 되고(known), 둘 다 기쁘다.
  AI 주민은 도움받은 것으로 B["yg.bot"]만큼 기억한다. 처음 보는 사람에게 건네면 기록 yg_new.
- 기록: yg_made(지진 수), yg_gifts(건넨 수), yg_new(처음 본 사람에게 건넨 수), yg_got(받은 수), yg_eaten.
"""
from ..config import B

YG = "약과"


class YakgwaSystem:
    COMMANDS = {}

    def yg_made(self, p, name):
        """_finish_craft 에서 만든 뒤 부른다."""
        if name != YG:
            return
        p.yg_made = getattr(p, "yg_made", 0) + 1
        if p.yg_made <= 1:
            p.say("꿀 반죽을 들기름에 노릇노릇 지져 꿀에 재웠다. 약과다! 오래 둬도 안 상한다. 이웃에게 하나 건네 보자.", "good")

    def yg_eat(self, p):
        p.yg_eaten = getattr(p, "yg_eaten", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["yg.joy"])

    def yg_gift(self, p, o, item):
        """_give 가 부른다."""
        if item != YG:
            return
        new = p.id not in o.known or o.id not in p.known
        p.yg_gifts = getattr(p, "yg_gifts", 0) + 1
        o.yg_got = getattr(o, "yg_got", 0) + 1
        o.known.add(p.id)
        p.known.add(o.id)
        p.joy = max(getattr(p, "joy", 0.0), B["yg.joy"] * 0.5)
        o.joy = max(getattr(o, "joy", 0.0), B["yg.joy"])
        if new:
            p.yg_new = getattr(p, "yg_new", 0) + 1
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["yg.bot"])
        o.say(f"{p.name}이(가) 꿀 바른 약과를 건넸다. 달콤한 마음이 전해진다." + (" 서로 이름을 나눴다." if new else ""), "good")
        p.say(f"{o.name}에게 약과를 건넸다. 환하게 웃는다." + (" 서로 이름을 나눴다." if new else ""), "good")
