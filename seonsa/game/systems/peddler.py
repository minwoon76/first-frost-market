"""보부상 (일흔일곱째 장 "보부상").

- 깃발을 꽂은 마을마다 **주문**이 하나씩 걸린다: 마을에 모자란 물건 몇 개 (ORDER_POOL에서, 마을·회차마다 정해진 무작위).
- 마을 깃발 곁(B["order.range"])에서 주문 채우기(order_fill{vid}): 물건을 넘기고 조가비를 받는다.
  값 = items.json value x 개수 x B["order.mult"] + B["order.tip"]. 남의 마을이면 B["order.far_mult"]배 더 쳐 주고,
  그 마을 주민들이 고마워한다 (bot.helped). 채운 뒤 B["order.refresh"]초가 지나면 새 주문이 걸린다.
- 기록: order_fills, order_pay, order_far(남의 마을 주문).
"""
import math
import random

from ..config import B, ITEMS
from ..terrain import dist

MONEY = "조가비"
ORDER_POOL = [("장작", 4), ("마른풀", 6), ("끈", 3), ("구운 고기", 2), ("토기", 1), ("숯", 3), ("육포", 2), ("약초", 2), ("소금", 1), ("조", 4), ("가죽", 2), ("나뭇가지", 8)]


class PeddlerSystem:
    COMMANDS = {
        "order_fill": ("_cmd_order_fill", True),
    }

    def village_order(self, vid):
        v = self.villages.get(vid)
        if not v:
            return None
        orders = self.__dict__.setdefault("orders", {})
        o = orders.get(vid)
        if o and o.get("filled_at") is not None and self.t - o["filled_at"] >= B["order.refresh"]:
            o = None
        if o is None:
            k = (orders.get(vid) or {}).get("round", 0) + 1
            rng = random.Random(f"{vid}-{k}-{self.day_no}")
            item, n = rng.choice(ORDER_POOL)
            val = (ITEMS.get(item) or {}).get("value", 1)
            o = orders[vid] = {"item": item, "n": n, "pay": int(math.ceil(val * n * B["order.mult"] + B["order.tip"])),
                               "round": k, "filled_at": None, "by": None}
        return o

    def orders_near(self, p, rng=600):
        out = []
        for vid, v in self.villages.items():
            if dist(v["x"], v["y"], p.x, p.y) > rng:
                continue
            o = self.village_order(vid)
            far = p.id not in v["members"]
            pay = int(math.ceil(o["pay"] * (B["order.far_mult"] if far else 1.0)))
            out.append([vid, round(v["x"], 1), round(v["y"], 1), o["item"], o["n"], pay, v["name"],
                        max(0, round(B["order.refresh"] - (self.t - o["filled_at"]))) if o["filled_at"] is not None else 0])
        return out

    def _cmd_order_fill(self, p, msg):
        vid = msg.get("id")
        v = self.villages.get(vid)
        if not v or dist(v["x"], v["y"], p.x, p.y) > B["order.range"]:
            return p.say("마을 깃발 곁에서 주문을 받을 수 있다.")
        if p.id in v["banned"]:
            return p.say("이 마을에선 나와 거래하지 않는다.")
        o = self.village_order(vid)
        if o["filled_at"] is not None:
            return p.say("이 마을 주문은 벌써 채웠다. 새 주문을 기다리자.")
        if p.inv.get(o["item"], 0) < o["n"]:
            return p.say(f"{o['item']} {o['n']}개가 있어야 주문을 채운다.")
        far = p.id not in v["members"]
        pay = int(math.ceil(o["pay"] * (B["order.far_mult"] if far else 1.0)))
        p.take(o["item"], o["n"])
        p.add(MONEY, pay)   # 조가비는 무게가 없다
        o["filled_at"], o["by"] = self.t, p.id
        p.order_fills = getattr(p, "order_fills", 0) + 1
        p.order_pay = getattr(p, "order_pay", 0) + pay
        if far:
            p.order_far = getattr(p, "order_far", 0) + 1
            for o2 in self.people.values():
                if o2.bot and getattr(o2, "village", None) == vid:
                    o2.bot.helped[p.id] = o2.bot.helped.get(p.id, 0) + 1
                    o2.known.add(p.id)
        p.out.append({"k": "got", "m": f"+{MONEY} {pay}", "item": MONEY})
        p.say(f"{v['name']}에 {o['item']} {o['n']}개를 넘기고 {MONEY} {pay}개를 받았다." + (" 먼 길 온 값까지 쳐 주었다." if far else ""), "good")
        self.witness(p, lambda w: f"{self.label_for(w, p)}이(가) {v['name']} 주문을 채웠다.", p.x, p.y)
        return True
