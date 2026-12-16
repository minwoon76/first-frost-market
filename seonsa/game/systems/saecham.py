"""새참 (이백서른여덟째 장 "새참").

- 새참(레시피, 보리밥 1 + 열매 2, 한 번에 2몫): 밭일하는 사이 먹는 곁두리. 광주리에 담아 들로 내간다.
- 밭·논 곁(B["sc.field"]m)에서 일하는 이웃에게 새참을 건네면(social._give) 그 자리에서 먹는다:
  배가 B["sc.hunger"] 차고 기운이 B["sc.stamina"] 돌며 둘 다 기쁘다. AI 주민은 도움으로 B["sc.bot"]만큼 기억한다.
  건네는 이가 막걸리를 지녔으면 한 사발 따라 함께 마신다 (더 기쁨, sc_sul).
  밭과 먼 데서 건네면 그냥 먹을거리를 나눈 것이다.
- 기록: sc_made, sc_given(건넨 수), sc_field(밭에서 건넨 수), sc_got(받아 먹은 수), sc_sul, sc_eaten.
"""
from ..config import B
from ..terrain import dist

SC = "새참"


class SaechamSystem:
    COMMANDS = {}

    def sc_made(self, p, name):
        """_finish_craft 에서 만든 뒤 부른다."""
        if name != SC:
            return
        p.sc_made = getattr(p, "sc_made", 0) + 1
        if p.sc_made <= 1:
            p.say("보리밥을 주먹만 하게 뭉치고 열매를 곁들여 광주리에 담았다. 들에서 일하는 이웃에게 내가자.", "good")

    def sc_at_field(self, o):
        r = B["sc.field"]
        return any(s.kind in ("밭", "논") and abs(s.x - o.x) <= r and abs(s.y - o.y) <= r and dist(s.x, s.y, o.x, o.y) <= r
                   for s in self.structs.values())

    def sc_eat(self, p):
        p.sc_eaten = getattr(p, "sc_eaten", 0) + 1

    def sc_gift(self, p, o, item):
        """_give 가 부른다."""
        if item != SC:
            return
        p.sc_given = getattr(p, "sc_given", 0) + 1
        if not self.sc_at_field(o) or not o.has(SC):
            return
        o.take(SC)
        p.sc_field = getattr(p, "sc_field", 0) + 1
        o.sc_got = getattr(o, "sc_got", 0) + 1
        o.hunger = min(100.0, o.hunger + B["sc.hunger"])
        o.stamina = min(100.0, getattr(o, "stamina", 100.0) + B["sc.stamina"])
        joy = B["sc.joy"]
        sul = p.has("막걸리")
        if sul:
            p.take("막걸리")
            p.sc_sul = getattr(p, "sc_sul", 0) + 1
            joy *= 1.5
        p.joy = max(getattr(p, "joy", 0.0), joy * 0.7)
        o.joy = max(getattr(o, "joy", 0.0), joy)
        o.known.add(p.id)
        p.known.add(o.id)
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["sc.bot"])
        extra = " 막걸리도 한 사발 따라 함께 들이켰다." if sul else ""
        o.say(f"밭일하다 {self.label_for(o, p)}이(가) 내온 새참을 받았다. 밭둑에 앉아 꿀맛으로 먹었다. 힘이 난다!{extra}", "good")
        p.say(f"{self.label_for(p, o)}에게 새참을 내갔다. 밭둑에 앉아 맛있게 먹는다.{extra}", "good")
