"""잔치 (열두째 장 "여름 잔치").

- 잔칫상(Struct kind "잔칫상", recipes.json place "feast")을 놓고 익힌 음식을 올린다 (상 짐 inv = 음식 수).
- 음식이 B["feast.min_dishes"]개 넘게, 두 가지 넘게 올라 있으면 주인이 "잔치를 알린다" (낮에만).
  잔치는 B["feast.time"] 초 동안 열린다 (상 짐의 "잔치" = 남은 초). 가까운 사람들에게 알림이 가고, 이웃(주민)이 모여든다.
- 잔칫상 곁의 손님은 음식을 하나 집어 먹는다 (한 잔치에 한 사람 한 번). 배부르고 기분이 좋아진다.
- 잔치가 끝나면: 손님이 많을수록 이름이 난다. 주인의 마을이 있으면 잔치에서 먹은 마을 없는 주민이
  B["feast.join_chance"] 확률로 그 마을에 들어온다. 함께 먹은 사람들은 서로 이름을 안다.
"""
from ..config import B, ITEMS
from ..terrain import dist

TABLE = "잔칫상"
RAW = ("생고기", "물고기", "씨앗", "콩", "조", "열매", "쌀", "볍씨", "가루", "된장")   # 날것과 씨 곡식은 잔칫상에 올리지 않는다 (열매는 잔치 음식이 아니다)


def feast_dish(item):
    return bool((ITEMS.get(item) or {}).get("food")) and item not in RAW and item != "초코바"


def table_dishes(s):
    return {k: v for k, v in s.inv.items() if k != "잔치" and v > 0}


class FeastSystem:
    COMMANDS = {
        "feast_put": ("_cmd_feast_put", True),
        "feast_call": ("_cmd_feast_call", True),
        "feast_eat": ("_cmd_feast_eat", True),
    }

    def init_feast(self):
        self._feast_acc = 0.0

    def tables(self):
        return [s for s in self.structs.values() if s.kind == TABLE]

    def feast_on(self, s):
        return s.kind == TABLE and s.inv.get("잔치", 0) > 0

    def _cmd_feast_put(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        item = msg.get("item")
        if not s or s.kind != TABLE:
            return p.say("잔칫상 곁에서 올릴 수 있다.")
        if not feast_dish(item):
            return p.say("잔칫상엔 익힌 음식을 올리자 (구운 고기, 구운 물고기, 고기 국, 조 죽, 콩조밥, 육포...).")
        n = max(1, min(int(msg.get("n") or 1), p.inv.get(item, 0)))
        if not p.take(item, n):
            return
        s.inv[item] = s.inv.get(item, 0) + n
        self.structs_changed = True
        d = table_dishes(s)
        p.say(f"잔칫상에 {item} {n}개를 올렸다. (음식 {sum(d.values())}개, {len(d)}가지)", "good")
        if s.owner != p.id:
            p.feast_brought = getattr(p, "feast_brought", 0) + 1
        return True

    def _cmd_feast_call(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != TABLE or s.owner != p.id:
            return p.say("내 잔칫상 곁에서 잔치를 알릴 수 있다.")
        if self.feast_on(s):
            return p.say("벌써 잔치가 한창이다!")
        if self.dark > 0.4:
            return p.say("밤엔 다들 불가에 모여 있다. 잔치는 해가 있을 때 열자.")
        d = table_dishes(s)
        if sum(d.values()) < B["feast.min_dishes"] or len(d) < 2:
            return p.say(f"상이 아직 허전하다. 음식 {int(B['feast.min_dishes'])}개, 두 가지 넘게 올리자 (지금 {sum(d.values())}개, {len(d)}가지).")
        s.inv["잔치"] = float(B["feast.time"])
        s.guests = set()
        self.structs_changed = True
        p.feast_calls = getattr(p, "feast_calls", 0) + 1
        p.say("\"잔치요! 다들 와서 드세요!\" 잔칫상 곁으로 사람들이 모여든다.", "good")
        self.broadcast(f"{p.name}이(가) 잔치를 연다! 잔칫상에 음식이 가득하다.", "feast", s.x, s.y, B["feast.call_range"], snd="dawn")
        for o in self.people.values():
            d = dist(o.x, o.y, s.x, s.y)
            kin = getattr(p, "village", None) is not None and getattr(o, "village", None) == p.village   # 재미 시험: 마을에서 400m 떨어진 잔칫상에 손님 0명 → 우리 마을 사람은 멀어도 소식을 듣고 온다
            if o.bot and o.alive and o.id != p.id and (d < B["feast.call_range"] or (kin and d < B["feast.village_range"])):
                o.bot.feast_at = s.id
        return True

    def _cmd_feast_eat(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or not self.feast_on(s):
            return p.say("잔치가 열린 상 곁에서 먹을 수 있다.")
        return self._feast_eat(p, s)

    def _feast_eat(self, p, s):
        guests = getattr(s, "guests", None)
        if guests is None:
            guests = s.guests = set()
        if p.id == s.owner:
            return p.say("내가 연 잔치다. 손님들이 먹게 두자.")
        if p.id in guests:
            return p.say("벌써 한 그릇 먹었다. 다른 손님 몫이다.")
        d = table_dishes(s)
        if not d:
            return p.say("상이 비었다.")
        item = max(d, key=lambda k: ((ITEMS.get(k) or {}).get("food") or {}).get("hunger", 0))
        s.inv[item] -= 1
        if s.inv[item] <= 0:
            del s.inv[item]
        guests.add(p.id)
        food = (ITEMS.get(item) or {}).get("food") or {}
        p.hunger = min(100.0, p.hunger + food.get("hunger", 20))
        p.joy = max(getattr(p, "joy", 0.0), 90.0)   # 한동안 웃는 얼굴
        self.structs_changed = True
        host = self.people.get(s.owner)
        p.say(f"잔칫상에서 {item}을(를) 얻어먹었다. 배도 마음도 든든하다.", "good")
        if host is not None:
            p.known.add(host.id)
            host.known.add(p.id)
            host.feast_guests = getattr(host, "feast_guests", 0) + 1
            if host.active:
                host.out.append({"k": "good", "m": f"{self.label_for(host, p)}이(가) 잔칫상에서 {item}을(를) 맛있게 먹는다."})
            if p.bot:
                p.bot.helped[host.id] = p.bot.helped.get(host.id, 0) + 2   # 대접받은 주민은 주인을 오래 기억한다
                p.bot.later(0.8, lambda: p.bot.chat_maybe("feast", 20))
        for gid in guests:   # 함께 먹은 사람끼리 이름을 안다
            g = self.people.get(gid)
            if g is not None and g is not p:
                g.known.add(p.id)
                p.known.add(g.id)
        return True

    def _step_feast(self, dt):
        self._feast_acc += dt
        if self._feast_acc < 1.0:
            return
        step, self._feast_acc = self._feast_acc, 0.0
        for s in self.tables():
            if not self.feast_on(s):
                continue
            s.inv["잔치"] -= step
            if s.inv["잔치"] > 0 and table_dishes(s) and self.dark < 0.5:
                continue
            del s.inv["잔치"]
            self.structs_changed = True
            self._feast_end(s)

    def _feast_end(self, s):
        guests = [self.people.get(g) for g in getattr(s, "guests", ())]
        guests = [g for g in guests if g is not None and g.alive]
        s.guests = set()
        host = self.people.get(s.owner)
        if host is None:
            return
        n = len(guests)
        if n:
            host.feasts = getattr(host, "feasts", 0) + 1
        v = self.villages.get(getattr(host, "village", None))
        joined = []
        if v:
            for g in guests:
                if g.bot and not getattr(g, "village", None) and g.id not in v["banned"] and self.rng.random() < B["feast.join_chance"]:
                    v["members"].add(g.id)
                    g.village = v["id"]
                    joined.append(g)
                    self.structs_changed = True
        if host.active:
            if not n:
                host.out.append({"k": "info", "m": "잔치가 끝났다. 아무도 오지 않았다... 사람이 많은 낮에 다시 열어 보자."})
            else:
                more = f" {', '.join(self.label_for(host, g) for g in joined)}이(가) '{v['name']}'에 살고 싶다며 들어왔다!" if joined else ""
                if not v and any(g.bot and not getattr(g, "village", None) for g in guests):
                    more = " 마을 없는 손님들이 '여기 마을이 있으면 살고 싶다'고 한다. 마을 깃발을 세워 보자."
                host.out.append({"k": "good", "m": f"잔치가 끝났다. 손님 {n}명이 배불리 먹고 웃으며 돌아갔다.{more}"})
        if n >= 3:
            self.broadcast(f"{host.name}의 잔치 이야기가 골짜기에 퍼진다.", "legend", s.x, s.y, 300)
