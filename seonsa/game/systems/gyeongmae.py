"""경매 (팔백서른한째 장 "경매").

- 장날(jangnal_day), 곁(B["gmy.call"]m)에 주민이 둘 이상 있으면 가방의 값나가는 물건(값 B["gmy.min"] 이상)을
  경매에 부친다 (gmy_open{item}). 한 번에 한 판 (self.gmy_auction, 저장 안 함). 물건은 판이 끝날 때까지 맡긴다.
- 부르는 값은 물건 값 × B["gmy.start"] 에서 시작한다. B["gmy.tick"]초마다 곁 주민 하나가 제 속셈(값 × 0.8~1.6) 안에서
  조가비 1~2개를 더 부른다 ("조가비 열둘!"). 사람도 부를 수 있다 (gmy_bid: 하나 더).
- 새 값이 나오면 판이 B["gmy.more"]초 늘어난다. B["gmy.secs"]초가 지나고 더 부르는 이가 없으면 "낙찰!":
  가장 높이 부른 이가 조가비를 내고 물건을 가져간다. 아무도 안 부르면 물건은 돌아온다.
- 기록: gmy_opened, gmy_sold, gmy_best(가장 비싸게 판 값), gmy_won(사람이 낙찰받은 번).
"""
import random

from ..config import B, ITEMS
from ..terrain import dist

MONEY = "조가비"
KEEP = ("라이터", "초코바", "망태기", "지도")   # 다시 못 구하거나 늘 지니는 것은 저절로 고르지 않는다


class GyeongmaeSystem:
    COMMANDS = {"gmy_open": ("_cmd_gmy_open", True), "gmy_bid": ("_cmd_gmy_bid", True)}

    def _gmy_rng(self):
        r = getattr(self, "_gmy_r", None)
        if r is None:
            r = self._gmy_r = random.Random(19)
        return r

    def _gmy_value(self, item):
        return (ITEMS.get(item) or {}).get("value", 0)

    def _gmy_bots(self, x, y):
        return [o for o in self.people.values() if o.bot and o.alive and not o.waiting_train and dist(o.x, o.y, x, y) <= B["gmy.call"]]

    def gmy_can_open(self, p):
        a = getattr(self, "gmy_auction", None)
        return self.jangnal_day() and not a and len(self._gmy_bots(p.x, p.y)) >= 2

    def gmy_best_item(self, p):
        cands = [(self._gmy_value(k), k) for k, n in p.inv.items()
                 if n > 0 and k != MONEY and k not in KEEP and not (ITEMS.get(k) or {}).get("wear") and self._gmy_value(k) >= B["gmy.min"]]
        return max(cands)[1] if cands else None

    def _gmy_hear(self, a, m, kind="info"):
        for o in self.people.values():
            if not o.bot and o.active and dist(o.x, o.y, a["x"], a["y"]) <= 40:
                o.out.append({"k": kind, "m": m})

    def _cmd_gmy_open(self, p, msg):
        if not self.jangnal_day():
            return p.say("경매는 장날에 연다.") or True
        if getattr(self, "gmy_auction", None):
            return p.say("벌써 경매가 열려 있다.") or True
        item = msg.get("item") or self.gmy_best_item(p)
        if not item or not p.inv.get(item) or item == MONEY or item == "라이터":
            return p.say("경매에 부칠 물건이 없다.") or True
        v = self._gmy_value(item)
        if v < B["gmy.min"]:
            return p.say(f"{item}은(는) 경매에 부칠 만큼 값나가지 않는다.") or True
        bots = self._gmy_bots(p.x, p.y)
        if len(bots) < 2:
            return p.say("곁에 사람이 모여야 경매가 된다. 주민 둘 이상 있는 데서 열자.") or True
        p.take(item)
        rng = self._gmy_rng()
        price = max(1, int(round(v * B["gmy.start"])))
        self.gmy_auction = {"seller": p.id, "item": item, "x": p.x, "y": p.y, "price": price, "top": None,
                            "end": self.t + B["gmy.secs"], "tick": self.t, "ceil": {o.id: v * rng.uniform(0.8, 1.6) for o in bots}}
        p.gmy_opened = getattr(p, "gmy_opened", 0) + 1
        p.say(f"\"자, {item} 하나! 조가비 {price}부터!\" 경매를 열었다. 주민들이 우르르 모여든다.", "good")
        for o in bots:
            if getattr(o.bot, "listen_to", None) in (None, p.id):
                o.bot.listen_to = p.id
        p.gather_until = max(getattr(p, "gather_until", 0) or 0, self.gmy_auction["end"])
        p.gather_at = (p.x, p.y)
        return True

    def _cmd_gmy_bid(self, p, msg):
        a = getattr(self, "gmy_auction", None)
        if not a or dist(a["x"], a["y"], p.x, p.y) > B["gmy.call"]:
            return p.say("곁에 열린 경매가 없다.") or True
        if a["seller"] == p.id:
            return p.say("내가 부친 물건엔 값을 부를 수 없다.") or True
        if a["top"] == p.id:
            return p.say("지금 내가 제일 높이 불렀다.") or True
        nxt = a["price"] + (1 if a["top"] is not None else 0)
        if p.inv.get(MONEY, 0) < nxt:
            return p.say(f"조가비가 모자란다 (조가비 {nxt}).") or True
        self._gmy_raise(a, p, nxt)
        return True

    def _gmy_raise(self, a, o, price):
        a["price"], a["top"] = price, o.id
        a["end"] = max(a["end"], self.t + B["gmy.more"])
        s = self.people.get(a["seller"])
        if s:
            s.gather_until = max(getattr(s, "gather_until", 0) or 0, a["end"])
        nm = o.name
        self._gmy_hear(a, f"{nm}: \"조가비 {price}!\"")
        if not o.bot:
            o.say(f"\"조가비 {price}!\" 손을 번쩍 들었다.", "info")

    def _step_gyeongmae(self, dt):
        a = getattr(self, "gmy_auction", None)
        if not a:
            return
        seller = self.people.get(a["seller"])
        if self.t >= a["end"] or not seller or not seller.alive:
            self.gmy_auction = None
            self._gmy_close(a, seller)
            return
        if self.t - a["tick"] < B["gmy.tick"]:
            return
        a["tick"] = self.t
        rng = self._gmy_rng()
        bots = [o for o in self._gmy_bots(a["x"], a["y"]) if o.id != a["top"]]
        rng.shuffle(bots)
        for o in bots:
            nxt = a["price"] + (rng.choice((1, 1, 2)) if a["top"] is not None else 0)
            ceil = a["ceil"].get(o.id)
            if ceil is None:
                ceil = a["ceil"][o.id] = self._gmy_value(a["item"]) * rng.uniform(0.8, 1.6)
            if nxt <= ceil and o.inv.get(MONEY, 0) >= nxt:
                self._gmy_raise(a, o, nxt)
                break

    def _gmy_close(self, a, seller):
        item, price = a["item"], a["price"]
        top = self.people.get(a["top"]) if a["top"] is not None else None
        if top and top.alive and top.inv.get(MONEY, 0) >= price and top.add(item, 1) > 0:
            top.take(MONEY, price)
            if seller:
                seller.add(MONEY, price)
                seller.gmy_sold = getattr(seller, "gmy_sold", 0) + 1
                seller.gmy_best = max(getattr(seller, "gmy_best", 0), price)
                seller.say(f"\"낙찰!\" {item}이(가) {top.name}에게 조가비 {price}에 팔렸다! 땅땅!", "good")
            if not top.bot:
                top.gmy_won = getattr(top, "gmy_won", 0) + 1
                top.say(f"낙찰! {item}을(를) 조가비 {price}에 샀다.", "good")
            self._gmy_hear(a, f"땅! 땅! {item}, 조가비 {price}에 낙찰!", "good")
            return
        if seller:
            seller.add(item, 1)
            seller.say(f"아무도 값을 안 부른다. {item}을(를) 도로 챙겼다.", "info")

    def gmy_view(self, p):
        """[물건, 값, 높이 부른 이 이름, 남은 초, 내가 부쳤나, 내가 꼭대기인가] 또는 [None, 열 수 있나, 부칠 물건]."""
        if p is None:
            return None
        a = getattr(self, "gmy_auction", None)
        if a and dist(a["x"], a["y"], p.x, p.y) <= 40:
            top = self.people.get(a["top"]) if a["top"] is not None else None
            return [a["item"], a["price"], top.name if top else None, max(0, int(a["end"] - self.t)), 1 if a["seller"] == p.id else 0,
                    1 if a["top"] == p.id else 0, round(a["x"], 1), round(a["y"], 1)]
        if not a and self.jangnal_day():
            item = self.gmy_best_item(p)
            if item and len(self._gmy_bots(p.x, p.y)) >= 2:
                return [None, 1, item]
        return None
