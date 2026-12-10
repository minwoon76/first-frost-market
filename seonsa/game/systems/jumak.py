"""주막 (백스물셋째 장 "주막").

- **주막**(장작 8, 마른풀 6, 토기 2, 돌도끼): 길손에게 밥과 술을 파는 초가 (place "jumak").
- 주막 곁(B["jumak.reach"]m)에서 차림 올리기(jumak_stock{id}): 가방의 익힌 음식·막걸리(JUMAK_MENU)를 모두 주막 inv 에 올린다.
- 낮에 B["jumak.every"]초마다 B["jumak.guest"] 확률로 길손이 들러 한 그릇 사 먹고 조가비를 놓고 간다
  (값 = 음식 value × B["jumak.markup"], 적어도 1). 길손은 주막 B["jumak.road"]m 안에 돌길·나루터·다리가 있으면 그만큼 더 자주 든다.
- 주막 곁에서 돈 걷기(jumak_take{id}): 쌓인 조가비를 챙긴다.
- 기록: jumak_guests, jumak_earned(받은 조가비), jumak_sold(판 그릇), jumak_taken(챙긴 조가비).
"""
from ..config import B, ITEMS
from ..terrain import dist

JUMAK = "주막"
JUMAK_MENU = ("막걸리", "고기 국", "구운 고기", "구운 물고기", "떡", "쌀밥", "된장국", "콩조밥", "조 죽", "도토리묵", "두부", "김치", "가재 구이")
ROADS = ("돌길", "나루터", "다리")


class JumakSystem:
    COMMANDS = {
        "jumak_stock": ("_cmd_jumak_stock", True),
        "jumak_take": ("_cmd_jumak_take", True),
    }

    def _jumak_near(self, p, sid):
        s = self._struct_near(p, sid, B["jumak.reach"])
        if not s or s.kind != JUMAK:
            p.say("주막 곁에 서야 한다.")
            return None
        if s.owner != p.id:
            p.say("남의 주막이다. 한 그릇 사 먹고 가자.")
            return None
        return s

    def _cmd_jumak_stock(self, p, msg):
        s = self._jumak_near(p, msg.get("id"))
        if not s:
            return
        put = 0
        for item in JUMAK_MENU:
            n = p.inv.get(item, 0)
            if n:
                p.take(item, n)
                s.inv[item] = s.inv.get(item, 0) + n
                put += n
        if not put:
            return p.say("올릴 차림이 없다. 익힌 음식이나 막걸리를 가져오자.")
        self.structs_changed = True
        p.say(f"주막 상에 {put}그릇을 차려 두었다. 길손이 들르면 사 먹고 조가비를 놓고 간다.", "good")

    def _cmd_jumak_take(self, p, msg):
        s = self._jumak_near(p, msg.get("id"))
        if not s:
            return
        n = s.inv.get("조가비", 0)
        if not n:
            return p.say("아직 돈궤가 비었다.")
        got = max(0, p.add("조가비", n))
        if got:
            s.inv["조가비"] = n - got
            if not s.inv["조가비"]:
                del s.inv["조가비"]
            self.structs_changed = True
            p.jumak_taken = getattr(p, "jumak_taken", 0) + got
        p.say(f"돈궤에서 조가비 {got}개를 챙겼다.", "good")

    def jumak_traffic(self, s):
        k = 1.0
        for o in self.structs.values():
            if o.kind in ROADS and dist(o.x, o.y, s.x, s.y) < B["jumak.road"]:
                k += B["jumak.road_bonus"]
        return min(k, B["jumak.road_max"])

    def _step_jumak(self, dt):
        self._jumak_acc = getattr(self, "_jumak_acc", 0.0) + dt
        if self._jumak_acc < B["jumak.every"]:
            return
        self._jumak_acc = 0.0
        if self.dark > 0.6:
            return
        for s in list(self.structs.values()):
            if s.kind != JUMAK:
                continue
            menu = [m for m in JUMAK_MENU if s.inv.get(m)]
            if not menu or self.rng.random() >= B["jumak.guest"] * self.jumak_traffic(s):
                continue
            dish = self.rng.choice(menu)
            s.inv[dish] -= 1
            if not s.inv[dish]:
                del s.inv[dish]
            pay = max(1, int(round((ITEMS.get(dish) or {}).get("value", 2) * B["jumak.markup"])))
            s.inv["조가비"] = s.inv.get("조가비", 0) + pay
            s.inv["손님"] = s.inv.get("손님", 0) + 1
            self.structs_changed = True
            o = self.people.get(s.owner)
            if o:
                o.jumak_guests = getattr(o, "jumak_guests", 0) + 1
                o.jumak_sold = getattr(o, "jumak_sold", 0) + 1
                o.jumak_earned = getattr(o, "jumak_earned", 0) + pay
                if o.active and dist(o.x, o.y, s.x, s.y) < 60:
                    o.out.append({"k": "good", "m": f"길손이 주막에 들러 {dish}을(를) 사 먹고 조가비 {pay}개를 놓고 갔다."})
            self.broadcast("", "fx", s.x, s.y, 60, fx="jumak", x=s.x, y=s.y)
