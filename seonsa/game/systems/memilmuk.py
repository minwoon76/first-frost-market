"""메밀묵 사려 (팔백셋째 장 "메밀묵 사려").

- 겨울밤(어둠 ≥ 0.5) 메밀묵을 들고 "메밀묵 사려~ 찹쌀떡~" 하고 외친다 (mmk_call, B["mmk.gap"]초에 한 번).
  · B["mmk.r"]m 안 주민 가운데 오늘 밤 아직 안 산 이가 B["mmk.buy"] 확률로 하나씩 산다:
    조가비 B["mmk.price"]를 받고, 출출하던 주민은 배가 차고 고마워한다 (helped +1).
  · 배고픈 주민(배 < 60)은 꼭 산다. 가진 메밀묵이 다 팔리면 그만.
  · 둘레 사람(봇 아닌)에게도 외침이 들린다 — 긴 겨울밤의 소리.
- 기록: mmk_calls, mmk_sold, mmk_earned, mmk_night(그 밤 산 주민 id 목록은 세계 mmk_bought).
"""
from ..config import B
from ..terrain import dist

MUK = "메밀묵"


class MemilmukSystem:
    COMMANDS = {"mmk_call": ("_cmd_mmk_call", True)}

    def mmk_on(self):
        return self.season == "겨울" and self.dark >= 0.5

    def _mmk_bought(self):
        b = getattr(self, "mmk_bought", None)
        night = self.day_no if self.tod >= 1800 else self.day_no - 1
        if not isinstance(b, dict) or b.get("night") != night:
            b = self.mmk_bought = {"night": night, "ids": []}
        return b

    def _cmd_mmk_call(self, p, msg):
        if not self.mmk_on():
            return p.say("메밀묵 사려 소리는 긴 겨울밤에 외쳐야 제맛이다.") or True
        if not p.inv.get(MUK):
            return p.say("팔 메밀묵이 없다. 메밀가루를 쑤어 묵부터 만들자.") or True
        if self.t - getattr(p, "mmk_last", -1e9) < B["mmk.gap"]:
            return p.say("방금 외쳤다. 골목을 조금 더 걸어 보자.") or True
        p.mmk_last = self.t
        p.mmk_calls = getattr(p, "mmk_calls", 0) + 1
        b = self._mmk_bought()
        sold, who = 0, []
        for o in sorted(self.people.values(), key=lambda o: dist(o.x, o.y, p.x, p.y)):
            if not p.inv.get(MUK):
                break
            if not o.bot or not o.alive or o.id in b["ids"] or dist(o.x, o.y, p.x, p.y) > B["mmk.r"]:
                continue
            if o.hunger >= 60 and self.rng.random() >= B["mmk.buy"]:
                continue
            b["ids"].append(o.id)
            p.take(MUK, 1)
            p.add("조가비", int(B["mmk.price"]))
            o.hunger = min(100.0, o.hunger + B["mmk.fill"])
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            sold += 1
            who.append(o.name)
        p.mmk_sold = getattr(p, "mmk_sold", 0) + sold
        p.mmk_earned = getattr(p, "mmk_earned", 0) + sold * int(B["mmk.price"])
        for o in self.people.values():
            if o is not p and not o.bot and o.active and dist(o.x, o.y, p.x, p.y) <= B["mmk.hear"]:
                o.out.append({"k": "info", "m": f"어둠 속에서 길게 외치는 소리. \"메밀묵 사려~ 찹쌀떡~\" ({p.name})"})
        if sold:
            p.say(f"\"메밀묵 사려~ 찹쌀떡~\" 창호 문이 드르륵 열린다. {', '.join(who[:3])}{' 들' if len(who) > 1 else ''}이(가) 메밀묵을 사 갔다. 조가비 {sold * int(B['mmk.price'])}개. 긴 겨울밤 출출하던 참이란다.", "good")
        else:
            p.say("\"메밀묵 사려~ 찹쌀떡~\" …골목이 조용하다. 다들 잠들었나, 사는 이가 없다. 다른 집 쪽으로 가 보자.", "info")
        return True

    def mmk_view(self, p):
        if not self.mmk_on() or not p.inv.get(MUK):
            return None
        return [p.inv.get(MUK, 0), max(0, int(B["mmk.gap"] - (self.t - getattr(p, "mmk_last", -1e9)))), getattr(p, "mmk_sold", 0), getattr(p, "mmk_calls", 0)]
