"""화물칸 (사백둘째 장 "화물칸").

- 정거장(gicha.py)에서 짐을 부친다(cargo_send{id, to, item, n}): 이어진 다른 정거장 승강장에 짐이 내려진다
  (그 정거장 짐 inv "화물:<물건>" = 개수). 사람은 안 타도 된다.
  땔감: 타는 값의 절반 (석탄 B["rail.coal_m"]×2 m에 하나, 장작 B["rail.wood_m"]×2 m에 하나). 한 번에 B["cargo.max"]개까지.
- 짐 찾기(cargo_take{id, item}): 그 정거장 곁(B["rail.board"]m)에서 누구든 내려진 짐을 가져갈 수 있다.
  부친 사람 이름이 승강장 판에 적힌다 (짐 inv "보낸이:<물건>" = 사람 id). 남이 가져가면 부친 이에게 알린다 (도둑질은 아니지만 소문은 난다).
- 기록: cargo_sent(부친 개수), cargo_got(찾은 개수), cargo_fuel.
"""
import math

from ..config import B, ITEMS
from ..terrain import dist

STATION = "정거장"
TAG = "화물:"
FROM = "보낸이:"


class HwamulSystem:
    COMMANDS = {"cargo_send": ("_cmd_cargo_send", True), "cargo_take": ("_cmd_cargo_take", True)}

    def cargo_cost(self, d):
        return math.ceil(d / (B["rail.coal_m"] * 2)), math.ceil(d / (B["rail.wood_m"] * 2))

    def _cmd_cargo_send(self, p, msg):
        s = self.structs.get(msg.get("id"))
        to = self.structs.get(msg.get("to"))
        item = msg.get("item")
        if not s or s.kind != STATION or dist(s.x, s.y, p.x, p.y) > B["rail.board"]:
            return p.say("정거장 곁에서 부친다.")
        if not to or to.kind != STATION or to is s or dist(to.x, to.y, s.x, s.y) > B["rail.max"]:
            return p.say("거기까진 철길이 없다.")
        if not item or item not in ITEMS:
            return p.say("무엇을 부칠까.")
        try:
            n = max(1, min(int(msg.get("n", 1) or 1), int(B["cargo.max"])))
        except (TypeError, ValueError):
            n = 1
        have = int(p.inv.get(item, 0))
        d = dist(to.x, to.y, s.x, s.y)
        coal, wood = self.cargo_cost(d)
        if have < 1:
            return p.say(f"{item}이(가) 없다.")
        n = min(n, have)
        if (p.inv.get("석탄", 0) - (n if item == "석탄" else 0)) >= coal:
            p.take("석탄", coal)
            fuel = f"석탄 {coal}"
        elif (p.inv.get("장작", 0) - (n if item == "장작" else 0)) >= wood:
            p.take("장작", wood)
            fuel = f"장작 {wood}"
        else:
            return p.say(f"화실에 넣을 땔감이 모자란다. 석탄 {coal} 또는 장작 {wood} (부칠 짐 말고).")
        p.take(item, n)
        key = TAG + item
        to.inv[key] = int(to.inv.get(key, 0)) + n
        to.inv[FROM + item] = p.id
        self.structs_changed = True
        p.cargo_sent = getattr(p, "cargo_sent", 0) + n
        p.cargo_fuel = getattr(p, "cargo_fuel", 0) + 1
        self.broadcast("", "sound", s.x, s.y, 100, snd="steam")
        p.say(f"화물칸에 {item} {n}을(를) 싣고 화실에 {fuel}을(를) 넣었다. 뿌우- 빈 기차가 짐만 싣고 떠난다.", "good")
        for o in self.people.values():
            if o is not p and o.active and not o.bot and dist(o.x, o.y, to.x, to.y) <= 30:
                o.out.append({"k": "info", "m": f"덜컹덜컹 기차가 들어와 승강장에 {item} {n}을(를) 내려놓았다. 보낸이: {self.label_for(o, p)}.", "x": to.x, "y": to.y})
        return True

    def _cmd_cargo_take(self, p, msg):
        s = self.structs.get(msg.get("id"))
        item = msg.get("item")
        if not s or s.kind != STATION or dist(s.x, s.y, p.x, p.y) > B["rail.board"]:
            return p.say("정거장 곁에서 찾는다.")
        key = TAG + str(item)
        have = int(s.inv.get(key, 0))
        if have <= 0:
            return p.say("승강장에 그런 짐이 없다.")
        got = p.add(item, have)
        if got <= 0:
            return p.say("가방이 꽉 찼다.")
        left = have - got
        sender = s.inv.get(FROM + item)
        if left > 0:
            s.inv[key] = left
        else:
            s.inv.pop(key, None)
            s.inv.pop(FROM + item, None)
        self.structs_changed = True
        p.cargo_got = getattr(p, "cargo_got", 0) + got
        p.say(f"승강장에서 {item} {got}을(를) 찾았다." + (f" (아직 {left} 남았다)" if left else ""), "good")
        o = self.people.get(sender) if sender is not None else None
        if o is not None and o is not p and o.alive:
            o.out.append({"k": "info", "m": f"부친 {item} {got}을(를) {self.label_for(o, p)}이(가) 정거장에서 찾아갔다."})
        return True

    def cargo_view(self, s):
        """정거장 짐 [[물건, 개수, 보낸이 id], ...]"""
        return [[k[len(TAG):], int(v), s.inv.get(FROM + k[len(TAG):])] for k, v in s.inv.items() if k.startswith(TAG)]
