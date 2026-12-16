"""가마니 (백마흔한째 장 "가마니").

- **가마니**(마른풀 6, 끈 2)를 짚으로 촘촘히 엮는다. 창고 곁에서 깔면(gamani_lay{id}) 창고 칸이
  B["gamani.room"]개씩 늘어난다 (창고 하나에 B["gamani.max"]장까지). 깐 가마니는 칸을 먹지 않고 꺼낼 수도 없다.
- 이웃 창고에 깔아 주면 gamani_gifts (봇 고마움 B["gamani.trust"]).
- 가마니에 든 곡식(조·콩·씨앗)은 쥐가 덜 탄다: grainjar 쥐 손실 × B["gamani.mice"] (gamani_mice).
- 기록: gamani_made, gamani_laid, gamani_gifts.
"""
from ..config import B
from ..terrain import dist

ITEM = "가마니"


class GamaniSystem:
    COMMANDS = {
        "gamani_lay": ("_cmd_gamani_lay", True),
    }

    def gamani_n(self, s):
        return min(B["gamani.max"], (s.inv or {}).get(ITEM, 0)) if s and s.kind == "창고" else 0

    def store_free(self, s):
        """창고에 더 넣을 수 있는 칸"""
        used = sum(v for k, v in s.inv.items() if k != ITEM)
        return B["village.store_capacity"] + B["gamani.room"] * self.gamani_n(s) - used

    def gamani_mice(self, s):
        return B["gamani.mice"] if self.gamani_n(s) > 0 else 1.0

    def gamani_made_note(self, p, name):
        if name == ITEM:
            p.gamani_made = getattr(p, "gamani_made", 0) + 1

    def _cmd_gamani_lay(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != "창고" or dist(s.x, s.y, p.x, p.y) > B["gamani.reach"]:
            return p.say("창고 곁에서 가마니를 깐다.")
        if not p.has(ITEM):
            return p.say("깔 가마니가 없다.")
        if s.inv.get(ITEM, 0) >= B["gamani.max"]:
            return p.say("이 창고엔 가마니가 넉넉히 깔려 있다.")
        p.take(ITEM, 1)
        s.inv[ITEM] = s.inv.get(ITEM, 0) + 1
        self.structs_changed = True
        p.gamani_laid = getattr(p, "gamani_laid", 0) + 1
        o = self.people.get(s.owner)
        if o is not None and o is not p:
            p.gamani_gifts = getattr(p, "gamani_gifts", 0) + 1
            if o.bot:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + B["gamani.trust"]
            o.say(f"{self.label_for(o, p)}이(가) 내 창고에 가마니를 깔아 주었다. 곡식을 더 쟁일 수 있겠다.", "good")
        p.say(f"창고 바닥에 가마니를 깔고 벽에 쌓았다. 곡식을 {B['gamani.room']}개 더 들일 수 있다 (가마니 {s.inv[ITEM]}/{B['gamani.max']}).", "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 창고에 가마니를 깔았다.", s.x, s.y)
