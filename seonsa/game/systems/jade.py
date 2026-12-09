"""옥 귀걸이와 벗 (마흔여섯째 장 "옥 귀걸이").

- 강가 자갈밭·바위에 드문 **옥돌**(자원 "jade", core._gen_jade, JADE_ID0)을 줍는다.
- 돌 둘로 **숫돌**을 만들고, 숫돌로 옥돌 하나를 오래 갈아 **옥 귀걸이** 한 쌍(둘)을 만든다.
  가방에 있으면 귀에 건 것 (화면 gear "jade").
- 한 짝을 이웃(주민)에게 건네면 **벗**을 맺는다 (o.jade_friend = 내 id, 기록 jade_pledges).
  - 벗은 내가 몹시 배고프면(B["jade.hungry"]) 먹을 것을 들고 찾아온다 (bots.jade_maybe, 기록 jade_feeds).
  - 호랑이가 나를 노리거나 멧돼지가 성나 나를 쫓으면 벗이 달려온다. 벗이 곁(B["jade.guard_range"])에 있으면
    소리치며 막아서 짐승이 물러날 때가 있다 (jade_scares_tiger, 기록 jade_saves).
"""
from ..config import B, ITEMS
from ..terrain import dist

EARRING = "옥 귀걸이"
FOODS = ("쌀밥", "된장국", "떡", "고기 국", "콩조밥", "조 죽", "구운 고기", "구운 물고기", "육포", "말린 생선", "도토리묵", "꿀떡", "열매")


class JadeSystem:
    def init_jade(self):
        self._jade_acc = 0.0

    def jade_friends(self, p):
        return [o for o in self.people.values()
                if o is not p and o.alive and o.present and getattr(o, "jade_friend", None) == p.id]

    def jade_gift(self, p, o, item):
        if item != EARRING:
            return
        first = getattr(o, "jade_friend", None) != p.id
        o.jade_friend = p.id
        if first:
            p.jade_pledges = getattr(p, "jade_pledges", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["jade.joy"])
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 4
            o.bot.line("jade")
        if not p.bot:
            p.say(f"{self.label_for(p, o)}와(과) 옥 귀걸이를 한 짝씩 나눠 걸었다. 이제 벗이다. 어려울 때 서로 달려가자.", "good")
        self.witness(p, lambda w: f"{self.label_for(w, p)}와(과) {self.label_for(w, o)}이(가) 옥 귀걸이를 나눠 걸었다.", p.x, p.y, exclude=(o.id,))

    def jade_danger(self, p):
        """p를 노리는 짐승이 있으면 그 위치."""
        for tg in self.tigers.values():
            if tg.target == p.id and tg.state in ("stalk", "charge"):
                return tg
        for a in getattr(self, "animals", {}).values():
            if getattr(a, "angry_at", None) == p.id and self.t < getattr(a, "angry_until", 0):
                return a
        return None

    def jade_scares_tiger(self, tg, target, dt):
        """호랑이가 노리는 사람 곁에 벗이 있으면 함께 소리치고 막아서 물러나게 할 때가 있다."""
        for o in self.jade_friends(target):
            if dist(o.x, o.y, target.x, target.y) > B["jade.guard_range"]:
                continue
            if self.rng.random() >= dt * B["jade.guard_rate"]:
                return False
            self._tiger_flee(tg, target, 10)
            target.jade_saves = getattr(target, "jade_saves", 0) + 1
            target.out.append({"k": "good", "m": f"벗 {self.label_for(target, o)}이(가) 막대기를 휘두르며 소리친다! 둘이 버티자 호랑이가 물러난다."})
            self.broadcast("두 사람이 함께 호랑이를 향해 고함친다!", "info", o.x, o.y, 40)
            return True
        return False

    def _step_jade(self, dt):
        self._jade_acc += dt
        if self._jade_acc < 1.0:
            return
        self._jade_acc = 0.0
        for o in self.people.values():
            pid = getattr(o, "jade_friend", None)
            if pid is None or not o.bot or not o.alive or not o.present:
                continue
            p = self.people.get(pid)
            if not p or not p.alive or not p.present or p.waiting_train:
                o.bot.jade_help = None
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d > B["jade.call_range"]:
                continue
            danger = self.jade_danger(p)
            hungry = p.hunger < B["jade.hungry"] and self.t >= getattr(o, "jade_feed_at", -1e9) and any(o.has(f) for f in FOODS)
            if danger or hungry:
                if getattr(o.bot, "jade_help", None) is None and not p.bot:
                    p.say(f"벗 {self.label_for(p, o)}이(가) " + ("짐승 소리를 듣고 달려온다!" if danger else "먹을 것을 들고 찾아온다."), "good")
                o.bot.jade_help = (p.id, "guard" if danger else "feed")

    def jade_feed(self, o, p):
        """벗 o가 배고픈 p에게 먹을 것을 건넨다."""
        food = next((f for f in FOODS if o.has(f)), None)
        if not food:
            return False
        self._give(o, p.id, food)
        o.jade_feed_at = self.t + B["jade.feed_gap"]
        p.jade_feeds = getattr(p, "jade_feeds", 0) + 1
        return True

    @staticmethod
    def wears_jade(p):
        return bool(p.inv.get(EARRING))
