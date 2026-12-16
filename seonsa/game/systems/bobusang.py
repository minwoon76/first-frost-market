"""보부상 (이백쉰여섯째 장 "보부상").

- 장날(jangnal_day) 아침, 등짐을 진 보부상이 사람 사는 집 곁에 짐을 푼다 (Struct "보부상", 주인 없음).
  해가 지거나 날이 바뀌면 짐을 싸서 떠난다. 오면 곁(B["bobu.hear"]m) 사람들에게 알린다.
- 먼 데 물건을 판다 (bobu_buy{id, item}): SELL 표 값 × B["bobu.sell_k"] 조가비. 한 번 올 때 물건마다 B["bobu.stock"]개.
- 이 고장 특산물을 산다 (bobu_sell{id, item}): BUY 목록 물건을 값(items.json value) × B["bobu.buy_k"] 조가비에.
  보부상 전대(struct inv "전대", 처음 B["bobu.purse"])가 바닥나면 더 못 산다.
- 처음 거래하는 사람에겐 먼 데 소문 하나를 들려준다 (다음 장날까지 남은 날).
- 기록: bobu_rumor_day, bobu_seen(보부상 온 날 곁에 있던 번), bobu_bought(산 개수), bobu_sold(판 개수), bobu_earned(판 값).
"""
import math

from ..config import B, ITEMS
from ..terrain import CLIFF, WATER, dist, in_wreck
from .village import struct_role

PEDDLER = "보부상"
MONEY = "조가비"
SELL = {"소금": 26, "쇠": 24, "한지": 6, "목화씨": 4, "배추씨": 4, "참외씨": 3, "고구마": 5, "고추씨": 4, "송아지": 70, "당나귀": 45}
BUY = ("곶감", "꿀", "황모붓", "족제비 털", "모시", "모시옷", "삼베", "산삼", "청동 거울", "약과", "고약", "녹각", "별똥돌", "황태", "지네", "송이", "수세미", "백로 깃털", "거머리")
RUMORS = ("저 너머 골짜기 마을엔 올겨울 눈이 처마까지 쌓였다더군.", "산 넘어 장터에선 소금 한 되에 조가비 서른 개를 부르더이다.",
          "호랑이가 요즘 물가 쪽으로 자주 내려온다니 밤길 조심하시오.", "남쪽 마을은 올봄 모내기를 일찍 끝냈다지.",
          "고갯마루 서낭당에 돌 하나 얹고 왔더니 다리가 가볍구려.", "황모붓은 서울 양반들이 금값으로 쳐준다오.")


class BobusangSystem:
    COMMANDS = {"bobu_buy": ("_cmd_bobu_buy", True), "bobu_sell": ("_cmd_bobu_sell", True)}

    def bobu_here(self):
        return next((s for s in self.structs.values() if s.kind == PEDDLER), None)

    def _step_bobusang(self, dt):
        acc = getattr(self, "_bobu_acc", 0.0) + dt
        if acc < 5.0:
            self._bobu_acc = acc
            return
        self._bobu_acc = 0.0
        s = self.bobu_here()
        if s and (s.inv.get("날") != self.day_no or self.dark >= 0.5):
            del self.structs[s.id]
            self.structs_changed = True
            for p in self.people.values():
                if p.active and not p.bot and dist(p.x, p.y, s.x, s.y) <= B["bobu.hear"]:
                    p.out.append({"k": "info", "m": "보부상이 짐을 둘러메고 고갯길로 떠났다. 다음 장날에 또 오겠지."})
            return
        if s or getattr(self, "_bobu_day", None) == self.day_no or not self.jangnal_day():
            return
        if not any(q.active and not q.bot for q in self.people.values()):   # 볼 사람이 들어오면 온다
            return
        homes = [h for h in self.structs.values() if struct_role(h.kind) == "shelter" and h.owner is not None
                 and (o := self.people.get(h.owner)) and o.alive and not o.bot]
        if not homes:
            return
        self._bobu_day = self.day_no
        h = max(homes, key=lambda h: (sum(1 for q in self.people.values() if q.active and dist(q.x, q.y, h.x, h.y) <= 40), -h.id))
        for k in range(8):
            a = k * math.pi / 4 + 0.6
            x, y = h.x + math.cos(a) * 6.0, h.y + math.sin(a) * 6.0
            if self.cell(x, y) not in (WATER, CLIFF) and not in_wreck(x, y) and not any(dist(o.x, o.y, x, y) < 2.5 for o in self.structs.values()) \
                    and not self.yaksu_spots(x, y, 4.0):   # 약수터 (yaksu.py) 위는 비킨다
                break
        else:
            return
        s = self._new_struct(PEDDLER, x, y)
        s.inv["날"] = self.day_no
        s.inv["전대"] = int(B["bobu.purse"])
        for it in SELL:
            s.inv[it] = 1 if it in ("송아지", "당나귀") else int(B["bobu.stock"])   # 송아지는 한 마리 (cow.py)
        self.structs_changed = True
        for p in self.people.values():
            if p.active and not p.bot and dist(p.x, p.y, s.x, s.y) <= B["bobu.hear"]:
                p.bobu_seen = getattr(p, "bobu_seen", 0) + 1
                p.say("장날이다! 등짐을 진 보부상이 마을 어귀에 짐을 풀었다. 소금·쇠·씨앗을 팔고, 이 고장 물건을 사 간다.", "good")

    def _new_struct(self, kind, x, y):
        from ..entities import Struct
        s = Struct(self.nid(), kind, x, y, None)
        self.structs[s.id] = s
        return s

    def bobu_view(self, p):
        """view 가 부른다: 곁 보부상의 파는 값·사는 값."""
        s = self.bobu_here()
        if not s or not p:
            return None
        return {"id": s.id, "sell": {it: [self.bobu_price(it), s.inv.get(it, 0)] for it in SELL},
                "buy": {it: self.jpn_offer(p, self.bobu_offer(it)) for it in BUY if p.has(it)}, "purse": s.inv.get("전대", 0)}

    def bobu_price(self, item):
        return max(1, int(round(SELL[item] * B["bobu.sell_k"])))

    def bobu_offer(self, item):
        return max(1, int((ITEMS.get(item) or {}).get("value", 1) * B["bobu.buy_k"]))

    def _bobu_near(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != PEDDLER or dist(s.x, s.y, p.x, p.y) > B["bobu.reach"]:
            p.say("보부상 곁에서 흥정한다.")
            return None
        return s

    def _bobu_rumor(self, p, s):
        if getattr(p, "bobu_rumor_day", None) == self.day_no:
            return ""
        p.bobu_rumor_day = self.day_no
        every = max(1, int(B["jangnal.every"]))
        return f" 보부상이 귀띔한다. \"{self.rng.choice(RUMORS)} 다음 장은 {every}날 뒤요.\""

    def _cmd_bobu_buy(self, p, msg):
        s = self._bobu_near(p, msg)
        if not s:
            return
        it = msg.get("item")
        if it not in SELL or s.inv.get(it, 0) <= 0:
            return p.say("보부상 짐에 그 물건은 없다.")
        price = self.bobu_price(it)
        if p.inv.get(MONEY, 0) < price:
            return p.say(f"{it}은(는) 조가비 {price}개다. 모자란다.")
        if p.add(it, 1) <= 0:
            return p.say("가방이 꽉 찼다.")
        p.take(MONEY, price)
        s.inv[it] -= 1
        s.inv["전대"] = s.inv.get("전대", 0) + price
        self.structs_changed = True
        p.bobu_bought = getattr(p, "bobu_bought", 0) + 1
        if it == "당나귀":   # 당나귀 (dangnagwi.py)
            self.dnk_bought(p)
        if it == "송아지":   # 소 (cow.py)
            p.cow_bought = getattr(p, "cow_bought", 0) + 1
            p.cow_calf_meals = 0
            p.cow_fed_day = self.day_no - 1
        p.say(f"보부상에게 {it}을(를) 조가비 {price}개에 샀다.{self._bobu_rumor(p, s)}", "good")

    def _cmd_bobu_sell(self, p, msg):
        s = self._bobu_near(p, msg)
        if not s:
            return
        it = msg.get("item")
        if it not in BUY or not p.has(it):
            return p.say("보부상이 그건 안 산다.")
        base = self.bobu_offer(it)
        offer = self.jpn_offer(p, base)   # 주판 (jupan.py)
        if s.inv.get("전대", 0) < offer:
            return p.say("보부상 전대가 바닥났다. 다음 장날에 팔자.")
        p.take(it)
        p.add(MONEY, offer)
        s.inv["전대"] -= offer
        self.structs_changed = True
        p.bobu_sold = getattr(p, "bobu_sold", 0) + 1
        p.bobu_earned = getattr(p, "bobu_earned", 0) + offer
        self.jpn_sold(p, base, offer)
        p.say(f"보부상에게 {it}을(를) 조가비 {offer}개에 팔았다. \"이 고장 {it} 참 좋소.\"{self._bobu_rumor(p, s)}", "good")
