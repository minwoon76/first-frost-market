"""토끼풀과 네잎클로버 (오백열다섯째 장 "토끼풀").

- 봄·여름 풀밭에서 풀을 뜯다 보면 B["tkp.find"] 확률로 하얀 꽃 핀 **토끼풀**을 꺾는다 (tkp_find, gathering).
  그중 B["tkp.lucky"] 확률로 잎이 넷 달린 **네잎클로버**를 찾는다!
- 토끼풀 둘로 **꽃반지**를 엮는다 (레시피). 아는 이웃 손가락에 끼워 주면(tkp_give{id}) 정 B["tkp.bond"], 둘 다 기쁨.
  한 이웃에게 하루 한 번.
- 네잎클로버를 쓰면(items._use) 행운이 B["tkp.luck_secs"]초 간다: 무언가 거둘 때마다 B["tkp.luck_extra"] 확률로 하나 더 (tkp_lucky).
- 기록: tkp_found, tkp_clovers, tkp_rings_given, tkp_luck_extra, tkp_luck_until, tkp_give_day{봇: 날}.
"""
from ..config import B
from ..terrain import dist

GRASS = "토끼풀"
CLOVER = "네잎클로버"
RING = "꽃반지"


class TokkipulSystem:
    COMMANDS = {"tkp_give": ("_cmd_tkp_give", True)}

    def tkp_find(self, p, r):
        if p.bot or r.kind != "grass" or self.season not in ("봄", "여름") or self.rng.random() >= B["tkp.find"]:
            return False
        lucky = self.rng.random() < B["tkp.lucky"]
        item = CLOVER if lucky else GRASS
        if p.add(item, 1) <= 0:
            return False
        p.out.append({"k": "got", "m": f"+{item}", "item": item})
        if lucky:
            p.tkp_clovers = getattr(p, "tkp_clovers", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["tkp.joy"])
            p.say("어? 잎이… 하나, 둘, 셋, 넷! 네잎클로버다! 어릴 적 책갈피에 끼워 두던 그 행운.", "good")
        else:
            p.tkp_found = getattr(p, "tkp_found", 0) + 1
            if p.tkp_found <= 2:
                p.say("하얀 방울꽃이 핀 토끼풀을 꺾었다. 둘이면 꽃반지를 엮을 수 있겠다. 혹시 네잎이 있을까?", "info")
        return True

    def tkp_use(self, p):
        if not p.inv.get(CLOVER):
            return p.say("네잎클로버가 없다.")
        p.take(CLOVER)
        p.tkp_luck_until = self.t + B["tkp.luck_secs"]
        p.say("네잎클로버를 귀 뒤에 꽂았다. 오늘은 왠지 운이 좋을 것 같다!", "good")
        return True

    def tkp_lucky(self, p, item):
        """거둔 뒤 부른다: 행운이면 하나 더."""
        if getattr(p, "tkp_luck_until", 0.0) <= self.t or self.rng.random() >= B["tkp.luck_extra"]:
            return
        if p.add(item, 1) > 0:
            p.tkp_luck_extra = getattr(p, "tkp_luck_extra", 0) + 1
            p.out.append({"k": "got", "m": f"+{item} (행운!)", "item": item})

    def tkp_give_to(self, p):
        if p.bot or not p.inv.get(RING):
            return None
        days = getattr(p, "tkp_give_day", None) or {}
        best, bd = None, B["tkp.r"] * 3
        for o in self.people.values():
            if not o.bot or not o.alive or not o.active or o.downed or o.id not in p.known or days.get(str(o.id)) == self.day_no:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d < bd:
                best, bd = o.id, d
        return best

    def _cmd_tkp_give(self, p, msg):
        o = self.people.get(msg.get("id"))
        if not p.inv.get(RING):
            return p.say("꽃반지가 없다. 토끼풀 둘로 엮자.")
        days = dict(getattr(p, "tkp_give_day", None) or {})
        if not o or not o.bot or not o.alive or o.id not in p.known or dist(o.x, o.y, p.x, p.y) > B["tkp.r"] or days.get(str(o.id)) == self.day_no:
            return p.say("꽃반지를 끼워 줄 이웃이 곁에 없다.")
        p.take(RING)
        days[str(o.id)] = self.day_no
        p.tkp_give_day = days
        p.tkp_rings_given = getattr(p, "tkp_rings_given", 0) + 1
        if isinstance(getattr(o.bot, "helped", None), dict):
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["tkp.bond"])
        p.joy = max(getattr(p, "joy", 0.0), B["tkp.joy"])
        p.say(f"{o.name}의 손가락에 꽃반지를 끼워 줬다. {o.name}: \"어머, 이게 뭐야… 어릴 때 생각나네. 고마워!\" 손을 들어 이리저리 비춰 본다.", "good")
        return True
