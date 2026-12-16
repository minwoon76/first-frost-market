"""수정과 (칠백여든일곱째 장 "수정과").

- 수정과(레시피, 곶감 2 + 물 토기 1, 불, 곶감을 얻고 나서): 곶감을 물에 불려 달여 식힌 달고 시원한 마실 것. 세 그릇.
- 마시기 (items._eat → sjg_ate):
  · 체했을 때도 넘어간다 (che_block 예외). 한 모금에 체한 속이 쑥 내려간다 (_che_end).
  · 마시고 나면 B["sjg.guard"]초 동안 체하지 않는다 (che_ate 막음).
  · 설날에 마시면 기쁨 B["sjg.seol_joy"].
- 대접 (sjg_serve{id}): 곁(B["sjg.reach"]m)의 이웃에게 수정과 한 그릇을 내어 준다. 받은 이는 그 자리에서 마셔
  배가 차고 체가 내리고 하루 체를 막는다. 설날 대접은 세배 손님 대접이라 둘 다 기쁘고 덜 외롭다 (lonely_ease B["sjg.lonely"]).
  주민은 고마움(helped)을 기억한다.
- 기록: sjg_drinks, sjg_served, sjg_seol, sjg_cured.
"""
from ..config import B, ITEMS
from ..terrain import dist

DRINK = "수정과"


class SujeonggwaSystem:
    COMMANDS = {"sjg_serve": ("_cmd_sjg_serve", True)}

    def sjg_guarded(self, p):
        return self.t < getattr(p, "sjg_until", 0.0)

    def _sjg_effect(self, p):
        """마신 사람에게: 체 내림·체 막기. 체를 내렸으면 True."""
        p.sjg_until = self.t + B["sjg.guard"]
        p.sjg_drinks = getattr(p, "sjg_drinks", 0) + 1
        if not p.bot and self.che_on(p):
            p.sjg_cured = getattr(p, "sjg_cured", 0) + 1
            self._che_end(p, "달고 시원한 수정과를 천천히 들이켰다. 계피 향이 확 퍼지더니… 꺼억, 막힌 속이 쑥 내려갔다!")
            return True
        return False

    def sjg_ate(self, p, item):
        """items._eat: 수정과를 마셨다."""
        if item != DRINK:
            return
        cured = self._sjg_effect(p)
        if self.is_seol():
            p.joy = max(getattr(p, "joy", 0.0), B["sjg.seol_joy"])
        if not cured:
            p.say("살얼음 동동 뜬 수정과를 한 사발 들이켰다. 곶감 단맛에 속이 편안하다. (한동안 체하지 않는다)", "good")

    def sjg_target(self, p):
        best, bd = None, B["sjg.reach"]
        for o in self.people.values():
            if o is p or not o.alive or o.downed or (not o.bot and not o.active):
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d <= bd:
                best, bd = o, d
        return best

    def _cmd_sjg_serve(self, p, msg):
        if not p.has(DRINK):
            return p.say("내어 줄 수정과가 없다. (곶감 2에 물 토기, 불에 달인다)")
        o = self.people.get(msg.get("id")) if msg.get("id") is not None else self.sjg_target(p)
        if not o or o is p or not o.alive or dist(o.x, o.y, p.x, p.y) > B["sjg.reach"]:
            return p.say("수정과를 내어 줄 이웃이 곁에 없다.")
        p.take(DRINK, 1)
        food = (ITEMS.get(DRINK) or {}).get("food") or {}
        o.hunger = min(100.0, o.hunger + food.get("hunger", 0))
        cured = self._sjg_effect(o)
        seol = self.is_seol()
        p.sjg_served = getattr(p, "sjg_served", 0) + 1
        joy = B["sjg.seol_joy"] if seol else food.get("joy", 0)
        o.joy = max(getattr(o, "joy", 0.0), joy)
        name = self.label_for(p, o)
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        else:
            self.lonely_ease(o, B["sjg.lonely"])
            if o.active and not cured:
                o.say(f"{self.label_for(o, p)}이(가) 수정과 한 사발을 내어 준다. 잣 하나 동동, 달고 시원하다.", "good")
        self.lonely_ease(p, B["sjg.lonely"])
        if seol:
            p.sjg_seol = getattr(p, "sjg_seol", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["sjg.seol_joy"])
            p.say(f"설날 세배 손님 {name}에게 수정과를 한 사발 내었다. \"새해 복 많이 받으세요!\" 곶감 단내가 방 안에 가득하다.", "good")
        else:
            p.say(f"{name}에게 시원한 수정과를 한 사발 내었다." + (" 체한 속이 내려갔단다!" if cured else " 맛있게 들이켠다."), "good")
        self.witness(p, lambda w: f"{self.label_for(w, p)}이(가) {self.label_for(w, o)}에게 수정과를 내어 준다.", p.x, p.y)
        return True

    def sjg_view(self, p):
        if not (p.inv.get(DRINK) or getattr(p, "sjg_drinks", 0) or getattr(p, "sjg_served", 0)):
            return None
        return [max(0, int(getattr(p, "sjg_until", 0.0) - self.t)), getattr(p, "sjg_served", 0), getattr(p, "sjg_seol", 0)]
