"""탈춤 (예순일곱째 장 "탈춤").

- 나무를 깎아 붉은 열매물로 칠한 **탈**(recipes "탈")을 쓰고 춤판을 벌인다 (talchum).
  B["talchum.time"] 초 동안 춤추고, B["talchum.come"] m 안 주민은 하던 일을 멈추고 와서 구경한다
  (bots.listen_maybe 가 talchum_until 도 본다). 한 번 추고 나면 B["talchum.rest"] 초 쉬어야 다시 춘다.
- 춤추는 동안 B["talchum.watch"] m 안에 온 사람마다 한 번 talchum_crowd 가 늘고, 한 판 가장 많은 구경꾼이 talchum_best.
  구경한 주민(도둑 빼고)은 B["talchum.gift"] 확률로 제 가방의 먹을 것 하나를 던져 준다 (talchum_gifts).
- 춤판이 끝날 때 구경꾼이 B["talchum.big"] 명 넘으면 마을 사람 모두 기분이 좋아진다 (joy).
- 기록: talchum_plays, talchum_crowd, talchum_best, talchum_gifts.
"""
from ..config import B, ITEMS
from ..terrain import dist

MASK = "탈"


class TalchumSystem:
    COMMANDS = {
        "talchum": ("_cmd_talchum", True),
    }

    def init_talchum(self):
        self._tal_acc = 0.0

    def dancing(self, p):
        return self.t < getattr(p, "talchum_until", 0)

    def _cmd_talchum(self, p, msg):
        if not p.has(MASK):
            return p.say("탈이 있어야 춤판을 벌인다. 나무를 깎아 열매물로 칠하자.")
        if self.dancing(p):
            return p.say("지금 춤추고 있다.")
        if self.t < getattr(p, "talchum_next", 0):
            return p.say("숨이 턱까지 찼다. 조금 쉬었다가 다시 추자.")
        p.talchum_until = self.t + B["talchum.time"]
        p.talchum_next = p.talchum_until + B["talchum.rest"]
        p.talchum_seen = set()
        p.talchum_plays = getattr(p, "talchum_plays", 0) + 1
        p.say("탈을 쓰고 어깨를 들썩이며 춤판을 벌였다. 덩실덩실! 얼쑤!", "good")
        self.broadcast("", "sound", p.x, p.y, B["talchum.come"] * 2, snd="drum", seed=int(self.t) % 9973)
        deep = self.dark > 0.8
        for o in self.people.values():
            if o is p or not o.active:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if not o.bot and d < B["talchum.come"]:
                o.out.append({"k": "info", "m": f"{self.label_for(o, p)}이(가) 탈을 쓰고 춤판을 벌였다. 구경 가자!", "who": p.id})
            if o.bot and not deep and d < B["talchum.come"] and not o.action:
                o.bot.listen_to = p.id
        self.witness(p, lambda w: f"{self.label_for(w, p)}이(가) 탈을 쓰고 덩실덩실 춤을 춘다.", p.x, p.y)
        return True

    def _talchum_gift(self, p, o):
        if not o.bot or o.bot.role == "thief" or self.rng.random() >= B["talchum.gift"]:
            return
        def ok(k):
            f = (ITEMS.get(k) or {}).get("food")
            return bool(f) and not (isinstance(f, dict) and (f.get("poison") or f.get("tipsy")))
        food = next((k for k, n in o.inv.items() if n > 0 and ok(k)), None)
        if not food:
            return
        if p.add(food, 1) > 0:
            o.take(food)
            p.talchum_gifts = getattr(p, "talchum_gifts", 0) + 1
            p.out.append({"k": "got", "m": f"+{food} (구경값)", "item": food})
            p.say(f"{self.label_for(p, o)}이(가) '얼쑤!' 하며 {food}을(를) 던져 주었다.", "good")

    def _step_talchum(self, dt):
        self._tal_acc += dt
        if self._tal_acc < 1.0:
            return
        self._tal_acc = 0.0
        for p in self.people.values():
            seen = getattr(p, "talchum_seen", None)
            if seen is None:
                continue
            if not self.dancing(p) or not p.active:   # 춤판이 끝났다
                if len(seen) >= B["talchum.big"]:
                    for o in self.people.values():
                        if o.active and dist(o.x, o.y, p.x, p.y) < B["talchum.come"]:
                            o.joy = max(getattr(o, "joy", 0.0), B["yut.joy"])
                    p.say(f"춤판이 끝났다. 구경꾼 {len(seen)}명이 손뼉을 치며 웃는다. 온 동네가 흥겹다.", "good")
                elif seen:
                    p.say(f"춤판이 끝났다. 구경꾼 {len(seen)}명이 박수를 쳤다.", "info")
                p.talchum_seen = None
                continue
            for o in self.people.values():
                if o is p or not o.active or o.id in seen or o.downed:
                    continue
                if dist(o.x, o.y, p.x, p.y) < B["talchum.watch"]:
                    seen.add(o.id)
                    o.joy = max(getattr(o, "joy", 0.0), B["yut.joy"])
                    p.talchum_crowd = getattr(p, "talchum_crowd", 0) + 1
                    p.talchum_best = max(getattr(p, "talchum_best", 0), len(seen))
                    if o.bot:
                        o.bot.chat_maybe("talchum_watch", 15)
                    self._talchum_gift(p, o)
