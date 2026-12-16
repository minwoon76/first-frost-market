"""외상 (오백서른넷째 장 "외상").

- 장날 보부상(256장) 물건을 조가비가 모자라도 외상으로 살 수 있다 (oes_buy{id, item}): 제값을 장부에 달아 둔다.
  외상 한도 = B["oes.base"] + 믿음(제때 갚은 번) × B["oes.grow"] 조가비. 이미 진 외상과 합쳐 넘으면 안 된다.
- 갚을 날: 처음 외상한 날부터 B["oes.days"]일 안 (다음 장날 한두 번). 보부상 곁에서 갚는다 (oes_pay{id}, 가진 만큼).
  다 갚으면 믿음 +1 (oes_trust) → 다음엔 더 많이 외상을 준다.
- 날이 지나도 못 갚으면 외상값을 떼먹은 것: 장부에서 지워지지만 보부상은 다시는 외상을 주지 않고 (oes_cut),
  곁 B["oes.hear"]m 아는 주민들이 수군댄다 (memory_bad +1, 소문 520장). 마을 연대기에도 남는다.
- 기록: oes{owe, day} (저장), oes_trust, oes_cut, oes_paid(갚은 조가비 합).
"""
from ..config import B
from ..terrain import dist
from .bobusang import SELL, MONEY


class OesangSystem:
    COMMANDS = {"oes_buy": ("_cmd_oes_buy", True), "oes_pay": ("_cmd_oes_pay", True)}

    def oes_owe(self, p):
        o = getattr(p, "oes", None)
        return int(o["owe"]) if o else 0

    def oes_limit(self, p):
        if getattr(p, "oes_cut", 0):
            return 0
        return int(B["oes.base"] + getattr(p, "oes_trust", 0) * B["oes.grow"])

    def oes_due(self, p):
        o = getattr(p, "oes", None)
        return int(o["day"] + B["oes.days"]) if o else None

    def _cmd_oes_buy(self, p, msg):
        s = self._bobu_near(p, msg)
        if not s:
            return True
        item = msg.get("item")
        if item not in SELL or s.inv.get(item, 0) <= 0:
            return p.say("보부상 짐에 그 물건은 없다.", "info") or True
        if getattr(p, "oes_cut", 0):
            return p.say("보부상: \"외상값 떼먹은 양반한테 또 외상이라니, 어림없소!\"", "warn") or True
        price = self.bobu_price(item)
        if self.oes_owe(p) + price > self.oes_limit(p):
            return p.say(f"보부상: \"외상은 조가비 {self.oes_limit(p)}개까지요. 지난 걸 먼저 갚으시오.\"", "info") or True
        if p.add(item, 1) <= 0:
            return p.say("가방이 꽉 찼다.", "warn") or True
        s.inv[item] -= 1
        self.structs_changed = True
        o = getattr(p, "oes", None) or {"owe": 0, "day": self.day_no}
        o["owe"] = int(o["owe"]) + price
        p.oes = o
        p.bobu_bought = getattr(p, "bobu_bought", 0) + 1
        p.say(f"보부상이 장부에 '{p.name} {item} 조가비 {price}'를 적는다. \"{self.oes_due(p) - self.day_no}일 안에 꼭 갚으시오.\" (외상 {o['owe']})", "good")
        return True

    def _cmd_oes_pay(self, p, msg):
        s = self._bobu_near(p, msg)
        if not s:
            return True
        owe = self.oes_owe(p)
        if owe <= 0:
            return p.say("갚을 외상이 없다.", "info") or True
        have = int(p.inv.get(MONEY, 0))
        if have <= 0:
            return p.say("갚을 조가비가 없다.", "warn") or True
        n = min(have, owe)
        p.take(MONEY, n)
        s.inv["전대"] = s.inv.get("전대", 0) + n
        self.structs_changed = True
        p.oes_paid = getattr(p, "oes_paid", 0) + n
        if n >= owe:
            p.oes = None
            p.oes_trust = getattr(p, "oes_trust", 0) + 1
            p.say(f"외상값 조가비 {n}개를 다 갚았다. 보부상이 장부의 이름에 쭉 줄을 긋는다. \"셈이 바른 양반이오. 다음엔 더 드리리다.\"", "good")
        else:
            p.oes["owe"] = owe - n
            p.say(f"외상값 조가비 {n}개를 갚았다. 아직 {owe - n}개 남았다.", "info")
        return True

    def _step_oesang(self, dt):
        self._oes_t = getattr(self, "_oes_t", 0.0) + dt
        if self._oes_t < 10.0:
            return
        self._oes_t = 0.0
        for p in self.people.values():
            o = getattr(p, "oes", None)
            if p.bot or not o or self.day_no <= o["day"] + B["oes.days"]:
                continue
            p.oes = None
            p.oes_cut = getattr(p, "oes_cut", 0) + 1
            heard = 0
            for q in self.people.values():
                if q.bot and q.alive and q.id in p.known and dist(q.x, q.y, p.x, p.y) <= B["oes.hear"]:
                    q.bot.memory_bad[p.id] = q.bot.memory_bad.get(p.id, 0) + 1
                    heard += 1
            p.say(f"외상값 {int(o['owe'])}개를 갚을 날이 지났다. 보부상 장부에 '떼먹음'이라 적혔다."
                  + (f" 이웃 {heard}이(가) 수군댄다…" if heard else ""), "warn")
            if hasattr(self, "chr_add"):
                self.chr_add(f"{p.name}이(가) 보부상 외상값을 떼먹었다.")

    def oes_view(self, p):
        if p.bot:
            return None
        return [self.oes_owe(p), self.oes_limit(p), (self.oes_due(p) - self.day_no) if getattr(p, "oes", None) else None]
