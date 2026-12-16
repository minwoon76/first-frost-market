"""명함 (사백쉰여섯째 장 "명함").

- 한지 1, 먹 1 → 명함 5장. 이름과 하는 일(직업)을 붓으로 또박또박.
- 곁(B["card.reach"]m) 사람에게 쓰면(items._use, 가장 가까운 사람) 한 장 건넨다 ("처음 뵙겠습니다").
  받은 이는 내 이름을 알고(known), 명함첩(cards)에 꽂아 둔다. 주민은 나를 한 번 더 고마워한다.
  서로 주고받으면 둘 다 기쁘다 (card_swaps).
- 명함첩에 있는 사람은 **지도에 보인다** (B["card.range"]m 안, 살아 있고 접속해 있으면): 20km 들판에서 아는 이를 찾는다.
- 회사에서 날마다 주고받던 그 명함. 여기서도 사람을 잇는다.
- 기록: card_made, card_given, cards(받은 명함 id 목록), card_swaps.
"""
from ..config import B
from ..terrain import dist

CARD = "명함"


class MyeonghamSystem:
    def card_made(self, p, name):
        if name == CARD:
            p.card_made = getattr(p, "card_made", 0) + 1

    def _cards(self, p):
        c = getattr(p, "cards", None)
        if c is None:
            c = p.cards = []
        return c

    def card_use(self, p):
        """items._use: 곁 사람에게 명함 한 장."""
        if not p.has(CARD):
            return
        best, bd = None, B["card.reach"]
        for o in self.people.values():
            if o is p or not o.alive or not o.present or o.downed or p.id in self._cards(o):
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d <= bd:
                best, bd = o, d
        if best is None:
            return p.say("곁에 아직 내 명함을 받지 않은 사람이 없다.")
        o = best
        p.take(CARD)
        self._cards(o).append(p.id)
        o.known.add(p.id)
        p.known.add(o.id)
        p.card_given = getattr(p, "card_given", 0) + 1
        swap = o.id in self._cards(p)
        if swap:
            for q in (p, o):
                q.card_swaps = getattr(q, "card_swaps", 0) + 1
                q.joy = max(getattr(q, "joy", 0.0), B["card.joy"])
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            if o.id not in self._cards(p):   # 주민도 답례로 제 명함(이름)을 건넨다
                self._cards(p).append(o.id)
                swap = True
            o.bot.line("card")
        else:
            o.say(f"{p.name}이(가) 두 손으로 명함을 내민다. \"처음 뵙겠습니다, {p.name}입니다.\" 명함첩에 꽂아 두었다. 지도에서 찾을 수 있다.", "good")
        p.say(f"{self.label_for(p, o)}에게 두 손으로 명함을 건넸다. \"처음 뵙겠습니다.\" 회사 다닐 때 버릇이 그대로다." + (" 명함을 주고받았다." if swap else ""), "good")
        return True

    def card_view(self, p):
        out = []
        for pid in self._cards(p):
            o = self.people.get(pid)
            if o is None or not o.alive or not o.present:
                continue
            if dist(o.x, o.y, p.x, p.y) <= B["card.range"]:
                out.append([o.id, o.name, round(o.x), round(o.y)])
        return out
