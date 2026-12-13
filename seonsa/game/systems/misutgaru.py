"""미숫가루 (육백서른둘째 장 "미숫가루").

- 보리와 콩을 볶아 맷돌에 갈면 미숫가루 (recipes.json, 불 곁). 상하지 않아 먼 길 품에 넣고 다닌다 (food "keep").
- 먹을 때(mso_ate): 가방에 물 토기가 있으면 한 사발 타서 시원하게 들이켠다.
  · 더위 −B["mso.drink"], B["mso.secs"]초 동안 땡볕 더위가 ×B["mso.cool"]로 덜 쌓인다 (heat.heat_k → mso_heat).
  · 꿀이 있으면 한 숟갈 타서 더 달다 (꿀 1, 기쁨 B["mso.joy"]초).
  · 마을(CAMP)에서 B["mso.far"]m 넘게 떨어진 길 위에서 마시면 기력 +B["mso.stam"] (먼 길 한 끼).
  · 물이 없으면 가루째 먹다 목이 메어 켁켁 (배만 조금 찬다).
- 곁(B["mso.r"]m) 아는 이웃에게 한 사발씩 나눠 주면(mso_share{id}, 미숫가루 1·물 토기 1) 정 +1, 하루 한 번.
- 기록: mso_drinks, mso_dry, mso_shared.
"""
from ..config import B
from ..terrain import CAMP, dist

POWDER, WATER, POT, HONEY = "미숫가루", "물 토기", "토기", "꿀"


class MisutgaruSystem:
    COMMANDS = {"mso_share": ("_cmd_mso_share", True)}

    def mso_heat(self, p):
        return B["mso.cool"] if self.t < getattr(p, "mso_cool_until", 0.0) else 1.0

    def mso_ate(self, p, item):
        if item != POWDER:
            return
        if not p.take(WATER, 1):
            p.mso_dry = getattr(p, "mso_dry", 0) + 1
            p.say("물 없이 가루째 털어 넣었더니 목이 메어 켁켁! 물 토기가 있으면 타 마실 텐데.", "warn")
            return
        p.add(POT, 1)
        p.heat = max(0.0, getattr(p, "heat", 0.0) - B["mso.drink"])
        p.mso_cool_until = self.t + B["mso.secs"]
        p.mso_drinks = getattr(p, "mso_drinks", 0) + 1
        extra = []
        if p.take(HONEY, 1):
            p.joy = max(getattr(p, "joy", 0.0), B["mso.joy"])
            extra.append("꿀 한 숟갈 타니 달달하다")
        if dist(p.x, p.y, CAMP[0], CAMP[1]) > B["mso.far"]:
            p.stamina = min(100.0, getattr(p, "stamina", 0.0) + B["mso.stam"])
            extra.append("먼 길 위라 더 꿀맛이다. 기운이 난다")
        p.say("물 토기에 미숫가루를 훌훌 타서 벌컥벌컥 들이켰다. 고소하고 시원하다!" + (" " + ". ".join(extra) + "." if extra else ""), "good")
        if p.mso_drinks == 1:
            self.chr_add(f"{p.name}이(가) 미숫가루를 시원하게 타 마셨다")

    def _cmd_mso_share(self, p, msg):
        o = self.people.get(msg.get("id"))
        if not o or not o.bot or not o.alive or o.id not in p.known or dist(o.x, o.y, p.x, p.y) > B["mso.r"]:
            return p.say("곁의 아는 이웃에게 건네자.") or True
        if not p.has(POWDER) or not p.has(WATER):
            return p.say("미숫가루와 물 토기가 있어야 한 사발 타 줄 수 있다.") or True
        if getattr(p, "mso_share_day", None) == self.day_no:
            return p.say("오늘은 벌써 한 사발 나눴다.") or True
        p.mso_share_day = self.day_no
        p.take(POWDER, 1)
        p.take(WATER, 1)
        p.add(POT, 1)
        o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        p.mso_shared = getattr(p, "mso_shared", 0) + 1
        o.say("캬, 미숫가루! 땀이 쏙 들어가네. 고마워.")
        p.say(f"{o.name}에게 미숫가루 한 사발을 타 주었다. 벌컥벌컥 들이켜고 웃는다.", "good")
        return True

    def mso_view(self, p):
        """[나눌 이웃 [id, 이름] 또는 null, 시원함 남은 초] — 미숫가루가 있거나 시원할 때."""
        if p.bot:
            return None
        cool = max(0, int(getattr(p, "mso_cool_until", 0.0) - self.t))
        if not p.has(POWDER) and not cool:
            return None
        share = None
        if p.has(POWDER) and p.has(WATER) and getattr(p, "mso_share_day", None) != self.day_no:
            for o in self.people.values():
                if o.bot and o.alive and o.id in p.known and dist(o.x, o.y, p.x, p.y) <= B["mso.r"]:
                    share = [o.id, o.name]
                    break
        return [share, cool]
