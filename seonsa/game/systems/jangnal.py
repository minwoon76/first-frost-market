"""장날 (일흔아홉째 장 "장날").

- B["jangnal.every"]일마다 장이 선다 (day_no % every == 0 인 날, 해 있는 동안).
- 장날엔 주민들이 B["jangnal.shells"]개씩 조가비를 더 챙겨 나오고, 가판을 찾는 거리(B["jangnal.range"])가 넓어지고
  더 자주 들른다 (B["jangnal.rate"]배). 봇 쪽은 bots.shop_maybe 가 jangnal_day/jangnal_shop_range 를 본다.
- 가판 주인은 장날에 손님 부르기(jangnal_call{id})로 B["jangnal.call_range"] 안 주민을 제 가판으로 부른다
  (B["jangnal.call_rest"]초에 한 번).
- 장날에 팔린 물건은 주인 기록 jangnal_sales, 하루 최고 jangnal_best. 부르기는 jangnal_calls.
"""
from ..config import B
from ..terrain import dist
from .village import struct_role

MONEY = "조가비"


class JangnalSystem:
    COMMANDS = {
        "jangnal_call": ("_cmd_jangnal_call", True),
    }

    def jangnal_day(self):
        every = max(1, int(B["jangnal.every"]))
        return self.day_no % every == 0 and self.dark < 0.4

    def jangnal_next(self):
        """다음 장날까지 남은 날 (오늘이면 0)"""
        every = max(1, int(B["jangnal.every"]))
        return (-self.day_no) % every

    def jangnal_shop_range(self):
        return B["jangnal.range"] if self.jangnal_day() else 20.0

    def jangnal_sold(self, s, item, price):
        """가판에서 물건이 팔렸을 때 (market._cmd_stall_buy)"""
        if not self.jangnal_day():
            return
        owner = self.people.get(s.owner)
        if not owner:
            return
        owner.jangnal_sales = getattr(owner, "jangnal_sales", 0) + 1
        if getattr(owner, "jangnal_sale_day", -1) != self.day_no:
            owner.jangnal_sale_day, owner.jangnal_today = self.day_no, 0
        owner.jangnal_today = getattr(owner, "jangnal_today", 0) + 1
        owner.jangnal_best = max(getattr(owner, "jangnal_best", 0), owner.jangnal_today)

    def _cmd_jangnal_call(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or struct_role(s.kind) != "stall" or s.owner != p.id:
            return p.say("내 가판 앞에서 손님을 부를 수 있다.")
        if not self.jangnal_day():
            n = self.jangnal_next()
            return p.say(f"오늘은 장이 서지 않는다. 장날은 {n}일 뒤." if n else "해가 졌다. 장이 파했다.")
        if not any(i != MONEY for i in s.inv):
            return p.say("가판에 올린 물건이 없다.")
        if self.t < getattr(p, "jangnal_rest", 0):
            return p.say("목이 쉬었다. 조금 있다가 다시 부르자.")
        p.jangnal_rest = self.t + B["jangnal.call_rest"]
        p.jangnal_calls = getattr(p, "jangnal_calls", 0) + 1
        came = 0
        for o in self.people.values():
            if not (o.bot and o.active and o is not p and o.bot.role != "thief" and o.inv.get(MONEY, 0) > 0):
                continue
            if dist(o.x, o.y, s.x, s.y) > B["jangnal.call_range"]:
                continue
            o.bot.shopping = s.id
            came += 1
        self.broadcast("", "sound", s.x, s.y, B["jangnal.call_range"], snd="bell")
        p.say("\"골라 골라! 싸다 싸!\" " + (f"손님 {came}명이 가판 쪽으로 온다." if came else "아직 오는 사람이 없다."), "good" if came else "")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 가판 앞에서 손님을 부른다.", s.x, s.y)
        return True
