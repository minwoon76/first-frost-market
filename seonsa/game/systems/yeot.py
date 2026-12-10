"""엿치기 (백아홉째 장 "엿과 엿치기").

- 볍씨를 불려 싹을 틔워 말린 **엿기름**(볍씨 2), 쌀 2와 엿기름 1을 토기에 고아 **조청** 2,
  조청 1을 잡아 늘여 굳힌 **엿** 3가락. 조청·엿은 상하지 않는 단것이다.
- 엿 두 가락을 들고 이웃 곁(B["yeot.reach"]m)에서 엿치기(yeotchigi{id}): 둘이 한 가락씩 뚝 부러뜨려
  단면 구멍이 큰 쪽이 이긴다. 진 쪽이 엿값을 내는 놀이라 이기면 두 가락을 다 먹고(기쁨 B["yeot.joy"]),
  지면 이웃이 둘 다 먹는다(고마움 B["yeot.trust"]). 부러뜨리는 손맛이 늘면(yeot_skill, 최대 5) 구멍이 조금 커진다.
- 한 사람과 B["yeot.rest"]초에 한 판.
- 기록: yeot_made, yeot_plays, yeot_wins, yeot_best(가장 큰 구멍 개수).
"""
from ..config import B


class YeotSystem:
    COMMANDS = {
        "yeotchigi": ("_cmd_yeotchigi", True),
    }

    def yeot_holes(self, skill=0):
        return self.rng.randint(0, 6) + (1 if self.rng.random() < skill * B["yeot.skill"] else 0)

    def _cmd_yeotchigi(self, p, msg):
        if p.inv.get("엿", 0) < 2:
            return p.say("엿치기는 엿 두 가락이 있어야 한다. 하나는 이웃 몫.")
        o = self._person_near(p, msg.get("id"), B["yeot.reach"])
        if not o or o.downed or not o.alive:
            return p.say("같이 엿을 부러뜨릴 사람이 곁에 없다.")
        if o.bot and o.bot.role == "thief":
            return p.say("저 사람은 엿만 들고 달아날 것 같다.")
        rest = (getattr(p, "yeot_rest", None) or {})
        if self.t < rest.get(str(o.id), 0):
            return p.say("방금 한 판 했다. 입 안의 엿부터 녹이자.")
        p.take("엿", 2)
        skill = min(5, getattr(p, "yeot_skill", 0))
        mine, theirs = self.yeot_holes(skill), self.yeot_holes()
        while mine == theirs:
            mine, theirs = self.yeot_holes(skill), self.yeot_holes()
        p.yeot_rest = {k: v for k, v in rest.items() if v > self.t}
        p.yeot_rest[str(o.id)] = self.t + B["yeot.rest"]
        p.yeot_plays = getattr(p, "yeot_plays", 0) + 1
        p.yeot_skill = min(5, skill + 1)
        p.yeot_best = max(getattr(p, "yeot_best", 0), mine)
        who = self.label_for(p, o)
        if mine > theirs:
            p.yeot_wins = getattr(p, "yeot_wins", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["yeot.joy"])
            p.hunger = min(100.0, p.hunger + B["yeot.food"] * 2)
            if o.bot:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
                o.bot.line("yeot_lose")
            return p.say(f"뚝! 내 엿 구멍 {mine}개, {who}의 엿 구멍 {theirs}개. 이겼다! 두 가락을 다 녹여 먹었다.", "good")
        o.hunger = min(100.0, o.hunger + B["yeot.food"] * 2)
        o.joy = max(getattr(o, "joy", 0.0), B["yeot.joy"])
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + B["yeot.trust"]
            o.bot.line("yeot_win")
        else:
            o.out.append({"k": "good", "m": f"{self.label_for(o, p)}과(와) 엿치기를 해서 이겼다! 엿 두 가락이 내 차지."})
        return p.say(f"뚝! 내 엿 구멍 {mine}개, {who}의 엿 구멍 {theirs}개. 졌다... {who}이(가) 두 가락을 다 먹는다.", "info")

    def yeot_made_note(self, p, name, n):
        if name in ("엿", "조청"):
            p.yeot_made = getattr(p, "yeot_made", 0) + n
