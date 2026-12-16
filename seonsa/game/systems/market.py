"""가판과 장사: 직업마다 파는 물건이 다른 가판을 세우고, 조가비를 받고 판다.

- 가판 주인만 물건을 올리고(stall_put) 내린다(stall_take). 판 돈(조가비)은 가판에 쌓이고 주인이 챙긴다(stall_collect).
- 누구나 가판 앞에서 조가비를 내고 산다(stall_buy). 주인이 없어도 가판은 장사를 한다.
- 무엇을 팔 수 있는지: data/jobs.json 의 stall.goods (* 는 무엇이든). 값: data/items.json 의 value x 배율.
"""
from ..config import B, ITEMS, JOBS
from .village import struct_role

MONEY = "조가비"


class MarketSystem:
    COMMANDS = {
        "stall_put": ("_cmd_stall_put", True),
        "stall_take": ("_cmd_stall_take", True),
        "stall_buy": ("_cmd_stall_buy", True),
        "stall_collect": ("_cmd_stall_collect", True),
    }

    def _stall(self, p, sid):
        s = self._struct_near(p, sid)
        return s if s and struct_role(s.kind) == "stall" else None

    def stall_goods(self, s):
        return (JOBS.get(s.job) or {}).get("stall", {}).get("goods", ["*"])

    def stall_sells(self, s, item):
        goods = self.stall_goods(s)
        return item != MONEY and ("*" in goods or item in goods)

    def stall_price(self, s, item):
        v = (ITEMS.get(item) or {}).get("value", 1) * B["market.price_mult"]
        if "*" not in self.stall_goods(s):
            v *= B["market.specialty_mult"]
        v *= self.scale_mult(s)   # 저울로 다는 가판 (jeoul.py)
        return max(1, int(v + 0.5))

    def _cmd_stall_put(self, p, msg):
        s, item = self._stall(p, msg.get("id")), msg.get("item")
        if not s or s.owner != p.id or not p.has(item):
            return
        if not self.stall_sells(s, item):
            return p.say(f"{item}은(는) 내 가판에서 팔 수 없다. 내 직업에 맞는 물건만 판다.", "warn")
        kinds = [k for k in s.inv if k != MONEY]
        if item not in kinds and len(kinds) >= B["market.slots"]:
            return p.say("가판이 꽉 찼다.")
        n = min(max(1, int(msg.get("n", 1) or 1)), p.inv.get(item, 0))
        p.take(item, n)
        s.inv[item] = s.inv.get(item, 0) + n
        self.structs_changed = True
        p.say(f"가판에 {item} {n}개를 올렸다. 하나에 조가비 {self.stall_price(s, item)}개.")

    def _cmd_stall_take(self, p, msg):
        s, item = self._stall(p, msg.get("id")), msg.get("item")
        if not s or s.owner != p.id or item == MONEY or s.inv.get(item, 0) <= 0:
            return
        n = p.add(item, s.inv[item])
        if n:
            s.inv[item] -= n
            if s.inv[item] <= 0:
                del s.inv[item]
            self.structs_changed = True

    def _cmd_stall_collect(self, p, msg):
        s = self._stall(p, msg.get("id"))
        if not s or s.owner != p.id or s.inv.get(MONEY, 0) <= 0:
            return
        n = p.add(MONEY, s.inv[MONEY])
        if n:
            s.inv[MONEY] -= n
            if s.inv[MONEY] <= 0:
                del s.inv[MONEY]
            self.structs_changed = True
            p.say(f"판 돈 조가비 {n}개를 챙겼다.", "good")

    def _cmd_stall_buy(self, p, msg):
        s, item = self._stall(p, msg.get("id")), msg.get("item")
        if not s or item == MONEY or s.inv.get(item, 0) <= 0:
            return
        price = self.stall_price(s, item)
        if p.inv.get(MONEY, 0) < price:
            return p.say(f"조가비가 모자란다. {item}은(는) 조가비 {price}개.", "warn")
        if p.count() >= p.inv_cap():
            return p.say("짐이 가득 찼다.", "warn")
        p.take(MONEY, price)
        p.add(item, 1)
        s.inv[item] -= 1
        if s.inv[item] <= 0:
            del s.inv[item]
        s.inv[MONEY] = s.inv.get(MONEY, 0) + price
        self.structs_changed = True
        if p.id != s.owner:
            self.jangnal_sold(s, item, price)
        self.scale_sold(p, s, item)   # 저울 (jeoul.py)
        if p.id != s.owner:
            self.gnp_sold(s)   # 간판 (ganpan.py)
        p.out.append({"k": "got", "m": f"+{item}", "item": item})
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) {self.gnp_name(s) or s.name or '가판'}에서 {item}을(를) 샀다.", s.x, s.y)   # 간판 이름 (ganpan.py), 이름 없는 가판은 "가판"
        owner = self.people.get(s.owner)
        if owner and owner is not p and owner.alive:
            owner.say(f"내 가판에서 {item}이(가) 팔렸다. (+조가비 {price})", "good")
        return True
