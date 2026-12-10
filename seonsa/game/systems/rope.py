"""포승줄 (백스물두째 장 "포승줄").

- 훔치다 들키거나(주인이 눈치채거나) 누가 보면 그 사람은 B["rope.wanted"]초 동안 **수배**된다 (wanted_until, 스냅샷 flag 2048).
  훔친 물건은 stolen_goods 에 적힌다.
- **포승줄**(밧줄 2)을 들고 수배된 사람 곁(B["rope.reach"]m)에서 묶기(rope_bind{id}): B["rope.time"]초 동안 꽁꽁 묶는다.
  - 묶인 사람은 B["rope.bound"]초 동안 꼼짝 못 하고(걸음 0, 훔치기 못 함), 훔친 물건을 묶은 사람에게 내놓는다.
  - 떠돌이 도둑(봇)은 풀려나면 골짜기 먼 곳으로 쫓겨난다. 사람이면 수배만 풀린다.
  - 곁(B["rope.fame"]m)의 이웃(봇)은 고마워한다 (helped +2).
- 기록: rope_binds, rope_returned(되찾은 물건 수), rope_caught(내가 묶인 횟수).
"""
import math

from ..config import B
from ..terrain import dist, W, H

ROPE = "포승줄"


class RopeSystem:
    COMMANDS = {
        "rope_bind": ("_cmd_rope_bind", True),
    }

    def wanted(self, p):
        return getattr(p, "wanted_until", 0.0) > self.t

    def bound(self, p):
        return getattr(p, "bound_until", 0.0) > self.t

    def rope_mark(self, thief, item, seen=True):
        """훔친 물건을 적고, 들켰으면 수배한다 (social._finish_steal)"""
        goods = list(getattr(thief, "stolen_goods", None) or [])
        goods.append(item)
        thief.stolen_goods = goods[-12:]
        if seen:
            thief.wanted_until = self.t + B["rope.wanted"]

    def rope_speed(self, p):
        return 0.0 if self.bound(p) else 1.0

    def _cmd_rope_bind(self, p, msg):
        o = self._person_near(p, msg.get("id"), B["rope.reach"])
        if not o:
            return p.say("묶을 사람 곁에 가야 한다.")
        if not self.wanted(o):
            return p.say("죄 없는 사람을 묶을 수는 없다.")
        if self.bound(o):
            return p.say("이미 꽁꽁 묶여 있다.")
        if not p.has(ROPE):
            return p.say("포승줄이 있어야 한다 (밧줄 2).")
        self._set_action(p, "ropebind", B["rope.time"], {"id": o.id})

    def _finish_ropebind(self, p, a):
        o = self._person_near(p, a.get("id"), B["rope.reach"] + 0.8)
        if not o or not self.wanted(o) or self.bound(o):
            return p.say("놓쳤다! 저만치 달아났다.")
        p.take(ROPE, 1)
        o.bound_until = self.t + B["rope.bound"]
        o.action = None
        o.mx = o.my = 0
        o.rope_caught = getattr(o, "rope_caught", 0) + 1
        back = 0
        for item in list(getattr(o, "stolen_goods", None) or []):
            if o.inv.get(item) and p.add(item, 1) > 0:
                o.take(item, 1)
                back += 1
        o.stolen_goods = []
        p.rope_binds = getattr(p, "rope_binds", 0) + 1
        p.rope_returned = getattr(p, "rope_returned", 0) + back
        for q in self.people.values():
            if q.bot and q is not o and q.present and q.bot.role != "thief" and dist(q.x, q.y, p.x, p.y) < B["rope.fame"]:
                q.bot.helped[p.id] = q.bot.helped.get(p.id, 0) + 2
        who = self.label_for(p, o)
        self.witness(p, lambda w: f"{self.label_for(w, p)}이(가) 도둑 {self.label_for(w, o)}을(를) 포승줄로 꽁꽁 묶었다!", p.x, p.y)
        if o.bot:
            o.bot.chat_maybe("rope", 0)
        else:
            o.out.append({"k": "alarm", "m": f"{self.label_for(o, p)}이(가) 나를 포승줄로 묶었다! 훔친 물건을 내놓았다. 한동안 꼼짝 못 한다."})
        return p.say(f"{who}을(를) 포승줄로 꽁꽁 묶었다!" + (f" 훔친 물건 {back}개를 되찾았다." if back else " 훔친 물건은 벌써 써 버렸나 보다."), "good")

    def _step_rope(self, dt):
        self._rope_acc = getattr(self, "_rope_acc", 0.0) + dt
        if self._rope_acc < 1.0:
            return
        self._rope_acc = 0.0
        for p in self.people.values():
            bu = getattr(p, "bound_until", 0.0)
            if not bu or bu > self.t:
                continue
            p.bound_until = 0.0
            p.wanted_until = 0.0
            if p.bot and p.bot.role == "thief":   # 떠돌이 도둑은 골짜기 먼 곳으로 쫓겨난다
                a = self.rng.random() * math.tau
                p.x = min(W - 30, max(30, p.x + math.cos(a) * B["rope.exile"]))
                p.y = min(H - 30, max(30, p.y + math.sin(a) * B["rope.exile"]))
                if self.cell(p.x, p.y) == "w":
                    p.x += 40
            elif not p.bot:
                p.say("포승줄이 풀렸다. 다시는 남의 것에 손대지 말자.", "info")
