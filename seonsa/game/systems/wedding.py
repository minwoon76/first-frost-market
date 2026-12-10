"""혼례 (여든둘째 장 "혼례").

- **청실홍실**(실 2, 쪽물 1, 열매물 1): 푸른 실과 붉은 실을 꼬아 맺은 끈. 지니고 마음 맞는 이웃에게 청혼한다 (wed_propose{id}).
  - 주민(봇)은 나를 B["wed.trust"]번 넘게 고마워했으면(bot.helped) 받아들인다. 도둑은 받지 않는다.
  - 사람은 청혼을 받고(wed_offer) 받아들이기(wed_accept{id})를 눌러야 한다.
- 혼례를 올리면 둘은 **짝**(spouse)이 된다: 곁(B["wed.guest_range"]) 사람이 하객으로 모여 축하한다.
  - 짝의 집·창고를 제 것처럼 쓴다 (village.may_use).
  - 짝이 곁(B["wed.near"]m)에 있으면 덜 춥다 (weather_cold x B["wed.warm"]) — 한 이불 덮는 셈.
  - 쓰러진 짝을 일으키는 시간이 B["wed.revive"]배.
  - 주민 짝은 내 마을에 들어와 함께 산다.
- 기록: spouse, spouse_name, wed_day, wed_guests, wed_offers(받은 청혼).
"""
from ..config import B
from ..terrain import dist

CORD = "청실홍실"


class WeddingSystem:
    COMMANDS = {
        "wed_propose": ("_cmd_wed_propose", True),
        "wed_accept": ("_cmd_wed_accept", True),
    }

    def spouse_of(self, p):
        o = self.people.get(getattr(p, "spouse", None))
        return o if o and o.alive else None

    def spouse_near(self, p, rng=None):
        o = self.spouse_of(p)
        return bool(o and o.active and dist(o.x, o.y, p.x, p.y) < (rng or B["wed.near"]))

    def wed_warm(self, p):
        return B["wed.warm"] * self.gireogi_warm(p) if self.spouse_near(p) else 1.0

    def wed_revive(self, p, target):
        return B["wed.revive"] if getattr(p, "spouse", None) == target.id else 1.0

    def wed_candidates(self, p, rng=80):
        """청혼할 만한 주민: [id, 고마움]"""
        out = []
        for o in self.people.values():
            if o.bot and o.active and o.bot.role != "thief" and not getattr(o, "spouse", None) and dist(o.x, o.y, p.x, p.y) < rng:
                out.append([o.id, o.bot.helped.get(p.id, 0)])
        out.sort(key=lambda e: -e[1])
        return out[:5]

    def _cmd_wed_propose(self, p, msg):
        o = self._person_near(p, msg.get("id"), 3.5)
        if not o:
            return p.say("곁에 있는 사람에게 청혼할 수 있다.")
        if getattr(p, "spouse", None) and self.spouse_of(p):
            return p.say("이미 짝이 있다.")
        if getattr(o, "spouse", None) and self.spouse_of(o):
            return p.say(f"{self.label_for(p, o)}에겐 이미 짝이 있다.")
        if not p.has(CORD):
            return p.say("청실홍실이 있어야 청혼할 수 있다. 실을 쪽물과 열매물로 물들여 꼬자.")
        if o.bot:
            trust = o.bot.helped.get(p.id, 0)
            if o.bot.role == "thief" or trust < B["wed.trust"]:
                o.bot.later(0.6, lambda: self.command(o, {"t": "chat", "m": "에구, 우린 아직 서로 잘 몰라요..."}))
                return p.say(f"{self.label_for(p, o)}이(가) 수줍게 고개를 젓는다. 더 가까워져야겠다 (고마움 {trust}/{int(B['wed.trust'])}).")
            return self._wed(p, o)
        o.wed_offer = p.id
        o.wed_offers = getattr(o, "wed_offers", 0) + 1
        o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 청실홍실을 내밀며 청혼한다! (받아들이려면 곁에서 '청혼 받아들이기')", "who": p.id})
        p.say(f"{self.label_for(p, o)}에게 청실홍실을 내밀었다. 대답을 기다리자.")
        return True

    def _cmd_wed_accept(self, p, msg):
        o = self._person_near(p, msg.get("id"), 3.5)
        if not o or getattr(p, "wed_offer", None) != o.id:
            return p.say("청혼한 사람 곁에서 받아들일 수 있다.")
        if not o.has(CORD) or (getattr(o, "spouse", None) and self.spouse_of(o)):
            p.wed_offer = None
            return p.say("청혼이 어그러졌다.")
        return self._wed(o, p)

    def _wed(self, p, o):
        p.take(CORD)
        p.spouse, o.spouse = o.id, p.id
        p.spouse_name, o.spouse_name = o.name, p.name
        p.wed_day = o.wed_day = self.day_no
        p.wed_offer = o.wed_offer = None
        self.gireogi_wedding(p, o)   # 목기러기 (gireogi.py)
        guests = [g for g in self.people.values() if g.active and g is not p and g is not o and dist(g.x, g.y, p.x, p.y) < B["wed.guest_range"]]
        p.wed_guests = o.wed_guests = len(guests)
        for g in guests:
            if g.bot:
                g.bot.helped[p.id] = g.bot.helped.get(p.id, 0) + 1
                g.heung_until = max(getattr(g, "heung_until", 0), self.t + 60)
                g.bot.later(0.5 + self.rng.random() * 2, lambda g=g: self.command(g, {"t": "chat", "m": self.rng.choice(["축하해요! 잘 살아요!", "백년해로하세요!", "아이고 좋다, 잔치다 잔치!"])}))
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 5
            v = self.villages.get(getattr(p, "village", None))
            if v:
                v["members"].add(o.id)
                o.village = v["id"]
        if p.bot:
            p.bot.helped[o.id] = p.bot.helped.get(o.id, 0) + 5
        self.broadcast(f"{p.name}과(와) {o.name}이(가) 청실홍실을 맺고 혼례를 올렸다! 하객 {len(guests)}명.", "legend", x=p.x, y=p.y)
        for a, b in ((p, o), (o, p)):
            if a.active and not a.bot:
                a.say(f"{self.label_for(a, b)}과(와) 짝이 되었다. 서로의 집을 함께 쓰고, 곁에 있으면 밤이 덜 춥다.", "good")
        return True
