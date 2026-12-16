"""다듬이질 (아흔한째 장 "다듬이").

- 집 곁 **다듬잇돌**(Struct "다듬잇돌", place "dadum")에서 **방망이**로 삼베를 두드리면(dadum{id})
  올이 촘촘하고 반들반들한 **다듬은 삼베**가 된다 (B["dadum.time"]초에 한 필).
- 밤(어둠 > 0.5)에 두드리면 똑딱똑딱 소리가 마을에 퍼진다: B["dadum.range"]m 안 이웃의 고마움이 쌓인다 (dadum_nights).
- 다듬은 삼베 3과 실로 **두루마기**를 짓는다: 입으면 추위가 B["dadum.coat_cold"]배.
- 기록: dadums, dadum_nights.
"""
from ..config import B
from ..terrain import dist

STONE = "다듬잇돌"


class DadumSystem:
    COMMANDS = {
        "dadum": ("_cmd_dadum", True),
    }

    def dadum_cold(self, p):
        return B["dadum.coat_cold"] if p.has("두루마기") else 1.0

    def _cmd_dadum(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != STONE:
            return p.say("다듬잇돌 곁에서 두드린다.")
        if not p.has("방망이"):
            return p.say("방망이가 없다. 나뭇가지를 깎아 만들자.")
        if not p.has("삼베"):
            return p.say("두드릴 삼베가 없다.")
        if self.t < getattr(p, "dadum_next", 0):
            return False
        p.dadum_next = self.t + B["dadum.time"]
        p.take("삼베")
        got = max(0, p.add("다듬은 삼베"))
        if not got:
            p.add("삼베")
            return p.say("가방이 꽉 찼다.")
        p.dadums = getattr(p, "dadums", 0) + 1
        p.out.append({"k": "got", "m": "+다듬은 삼베", "item": "다듬은 삼베"})
        night = self.dark > 0.5
        heard = 0
        if night:
            for o in self.people.values():
                if o is not p and o.active and dist(o.x, o.y, s.x, s.y) < B["dadum.range"]:
                    heard += 1
                    if o.bot:
                        o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
                    elif o.active:
                        o.out.append({"k": "info", "m": "어디선가 똑딱똑딱 다듬이 소리가 들린다. 마음이 차분해진다."})
            p.dadum_nights = getattr(p, "dadum_nights", 0) + 1
        self.broadcast("", "sound", s.x, s.y, B["dadum.range"], snd="dadum")
        p.say("똑딱똑딱, 방망이로 삼베를 두드렸다. 올이 반들반들해졌다." + (f" 밤하늘에 소리가 퍼진다 (이웃 {heard}명)." if night else ""), "good")
        return True
