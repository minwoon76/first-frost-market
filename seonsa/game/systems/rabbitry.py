"""토끼 기르기 (서른한째 장 "토끼를 기르다").

- **올가미**(Struct "올가미", place "snare")를 풀밭(MEADOW)에 놓는다. 불에서 B["snare.fire_gap"] 넘게.
  열매 미끼(명령 snare_bait, inv "미끼")를 걸면 B["snare.range"] 안 토끼가 냄새를 맡고 다가오고,
  2m 안에 들면 산 채로 걸린다 (inv "토끼"=1, 미끼는 먹힌다). 근처에 토끼가 없으면 B["snare.lure"]/분으로
  풀숲에서 한 마리가 나와 다가온다. 걸린 토끼는 명령 snare_take 로 "산 토끼"가 되어 가방에 든다.
- **토끼 우리**(Struct "토끼 우리", place "hutch")에 산 토끼를 넣고(hutch_put) 풀·열매를 준다(hutch_feed, inv "먹이" 초).
  먹이가 있고 두 마리가 넘으면 B["hutch.breed_time"] 초마다 새끼가 하나 늘어난다 (B["hutch.cap"]까지, rabbits_born).
  먹이가 떨어진 채 B["hutch.starve"] 초가 지나면 배고픈 토끼 하나가 우리를 뚫고 달아난다.
- hutch_take: 우리 토끼 하나를 잡아 생고기·가죽·뼈를 얻는다 (사냥하지 않아도 고기가 난다).
- 기록: snare_baits, rabbits_caught, rabbits_born, hutch_takes.
"""
import math

from ..config import B, ANIMALS
from ..entities import Animal
from ..terrain import dist, MEADOW, WATER, CLIFF

SNARE, HUTCH = "올가미", "토끼 우리"
FEEDS = {"마른풀": 1.0, "열매": 1.5, "조": 2.0, "콩": 2.0}


class RabbitrySystem:
    COMMANDS = {
        "snare_bait": ("_cmd_snare_bait", True),
        "snare_take": ("_cmd_snare_take", True),
        "hutch_put": ("_cmd_hutch_put", True),
        "hutch_feed": ("_cmd_hutch_feed", True),
        "hutch_take": ("_cmd_hutch_take", True),
    }

    def init_rabbitry(self):
        self._rabbit_acc = 0.0

    def snare_check_place(self, p):
        if self.cell(p.x, p.y) != MEADOW:
            return "올가미는 토끼가 뛰노는 풀밭에 놓자."
        for f in self.fires.values():
            if dist(f.x, f.y, p.x, p.y) < B["snare.fire_gap"]:
                return f"불 곁엔 토끼가 오지 않는다. 불에서 {int(B['snare.fire_gap'])}m 넘게 떨어진 풀밭에 놓자."
        return None

    def _cmd_snare_bait(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != SNARE:
            return p.say("올가미 곁에서 미끼를 걸 수 있다.")
        if s.inv.get("토끼"):
            return p.say("올가미에 토끼가 걸려 있다! 먼저 꺼내자.")
        if s.inv.get("미끼"):
            return p.say("미끼가 이미 걸려 있다. 멀찍이 물러나 기다리자.")
        food = next((k for k in ("열매", "콩", "조") if p.has(k)), None)
        if not food:
            return p.say("미끼로 걸 열매가 없다.")
        p.take(food)
        s.inv["미끼"] = 1
        self.structs_changed = True
        p.snare_baits = getattr(p, "snare_baits", 0) + 1
        p.say(f"올가미 고리 안에 {food}을(를) 놓았다. 토끼가 냄새를 맡고 오게 멀찍이 물러나자.", "good")
        return True

    def _cmd_snare_take(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != SNARE or not s.inv.get("토끼"):
            return p.say("올가미에 걸린 토끼가 없다.")
        if p.count() >= p.inv_cap():
            return p.say("가방이 꽉 찼다.")
        s.inv.pop("토끼", None)
        self.structs_changed = True
        p.add("산 토끼")
        p.out.append({"k": "got", "m": "+산 토끼", "item": "산 토끼"})
        p.say("발버둥 치는 토끼를 올가미에서 풀어 품에 안았다. 우리에 넣어 기르자.", "good")
        return True

    def _hutch(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        return s if s and s.kind == HUTCH else None

    def _cmd_hutch_put(self, p, msg):
        s = self._hutch(p, msg)
        if not s:
            return p.say("토끼 우리 곁에서 넣을 수 있다.")
        if not p.has("산 토끼"):
            return p.say("넣을 산 토끼가 없다. 올가미로 잡자.")
        if s.inv.get("토끼", 0) >= B["hutch.cap"]:
            return p.say("우리가 꽉 찼다.")
        n = min(p.inv.get("산 토끼", 0), int(B["hutch.cap"]) - s.inv.get("토끼", 0))
        p.take("산 토끼", n)
        s.inv["토끼"] = s.inv.get("토끼", 0) + n
        self.structs_changed = True
        p.say(f"토끼를 우리에 넣었다 ({s.inv['토끼']}마리). 풀을 넉넉히 넣어 주자." + (" 둘이 넘으면 새끼를 친다." if s.inv["토끼"] >= 2 else ""), "good")
        return True

    def _cmd_hutch_feed(self, p, msg):
        s = self._hutch(p, msg)
        if not s:
            return p.say("토끼 우리 곁에서 먹이를 줄 수 있다.")
        food = next((k for k in FEEDS if p.has(k) and not (k == "조" and p.inv.get(k, 0) < 3)), None)
        if not food:
            return p.say("토끼에게 줄 풀이나 열매가 없다.")
        if s.inv.get("먹이", 0) >= B["hutch.food_cap"]:
            return p.say("먹이가 넉넉하다.")
        n = min(p.inv.get(food, 0), 3)
        p.take(food, n)
        s.inv["먹이"] = round(min(B["hutch.food_cap"], s.inv.get("먹이", 0) + n * FEEDS[food] * B["hutch.feed_secs"]), 1)
        s.inv.pop("굶음", None)
        self.structs_changed = True
        p.say(f"우리에 {food} {n}개를 넣었다. 토끼들이 오물오물 먹는다.", "good")
        return True

    def _cmd_hutch_take(self, p, msg):
        s = self._hutch(p, msg)
        if not s or s.inv.get("토끼", 0) < 1:
            return p.say("우리에 토끼가 없다.")
        if s.inv["토끼"] <= 2 and not msg.get("last"):
            return p.say("두 마리는 남겨야 새끼를 친다.")
        spec = ANIMALS["rabbit"]
        s.inv["토끼"] -= 1
        self.structs_changed = True
        for item, n in (("생고기", spec["meat"]), ("가죽", spec["hide"]), ("뼈", spec.get("bone", 0))):
            if n:
                got = p.add(item, n)
                if got:
                    p.out.append({"k": "got", "m": f"+{item} {got}", "item": item})
        p.hutch_takes = getattr(p, "hutch_takes", 0) + 1
        p.say(f"우리의 토끼 하나를 잡았다. 고기와 가죽을 얻었다. (남은 {s.inv['토끼']}마리)", "good")
        return True

    def _step_rabbitry(self, dt):
        self._rabbit_acc += dt
        if self._rabbit_acc < 1.0:
            return
        step, self._rabbit_acc = self._rabbit_acc, 0.0
        for s in list(self.structs.values()):
            if s.kind == SNARE and s.inv.get("미끼") and not s.inv.get("토끼"):
                self._snare_tick(s, step)
            elif s.kind == HUTCH and s.inv.get("토끼", 0) > 0:
                self._hutch_tick(s, step)

    def _snare_tick(self, s, step):
        near = []
        for a in list(self.animals.values()):
            if a.kind != "rabbit":
                continue
            d = dist(a.x, a.y, s.x, s.y)
            if d < 2.0:   # (짐승은 목적지 1.5m 안에 들면 멈춰 쉰다)
                del self.animals[a.id]
                s.inv.pop("미끼", None)
                s.inv["토끼"] = 1
                self.structs_changed = True
                o = self.people.get(s.owner)
                if o:
                    o.rabbits_caught = getattr(o, "rabbits_caught", 0) + 1
                    if o.active:
                        o.out.append({"k": "good", "m": "올가미에 토끼가 걸렸다! 산 채로 버둥거린다.", "x": s.x, "y": s.y})
                return
            if d < B["snare.range"]:
                near.append(a)
                if self.t >= a.flee_until:   # 미끼 냄새를 맡고 올가미로 온다
                    a.wander = (s.x, s.y)
                    a.rest_until = 0.0
        if not near and self.rng.random() < B["snare.lure"] * step / 60.0:   # 풀숲에서 한 마리 나온다
            for _ in range(12):
                ang = self.rng.random() * math.tau
                x, y = s.x + math.cos(ang) * 30, s.y + math.sin(ang) * 30
                if self.cell(x, y) in (WATER, CLIFF):
                    continue
                a = Animal(self.nid(), "rabbit", x, y)
                a.wander = (s.x, s.y)
                self.animals[a.id] = a
                break

    def _hutch_tick(self, s, step):
        n = s.inv["토끼"]
        if s.inv.get("먹이", 0) > 0:
            s.inv["먹이"] = round(max(0.0, s.inv["먹이"] - step * n), 1)
            if n >= 2 and n < B["hutch.cap"]:
                s.inv["자람"] = round(s.inv.get("자람", 0) + step, 1)
                if s.inv["자람"] >= B["hutch.breed_time"]:
                    s.inv["자람"] = 0
                    s.inv["토끼"] = n + 1
                    o = self.people.get(s.owner)
                    if o:
                        o.rabbits_born = getattr(o, "rabbits_born", 0) + 1
                        if o.active:
                            o.out.append({"k": "good", "m": f"토끼 우리에 새끼가 태어났다! ({n + 1}마리)", "x": s.x, "y": s.y})
            if s.inv["먹이"] <= 0 or int(s.inv["먹이"]) % 30 == 0:
                self.structs_changed = True
        else:
            s.inv["굶음"] = round(s.inv.get("굶음", 0) + step, 1)
            if s.inv["굶음"] >= B["hutch.starve"]:
                s.inv["굶음"] = 0
                s.inv["토끼"] = n - 1
                self.structs_changed = True
                o = self.people.get(s.owner)
                if o and o.active:
                    o.out.append({"k": "warn", "m": f"배고픈 토끼가 우리를 뚫고 달아났다! (남은 {n - 1}마리) 풀을 넣어 주자."})
