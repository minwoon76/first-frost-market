"""염소 (사백스물다섯째 장 "염소").

- 봄·여름 바위에서 돌을 주울 때 B["goat.find"] 확률로 어미 잃은 **새끼 염소**가 매에- 하고 따라온다.
- **염소 우리**(Struct "염소 우리", place "goatpen": 나뭇가지 6 + 끈 2 + 돌 2, 돌도끼)에 넣고(goat_put{id}),
  꼴(마른풀·솔잎·나물·열매·고사리)을 넣어 두면(goat_feed{id}, B["goat.feed_cap"]까지) 날이 밝을 때마다
  꼴을 먹은 염소 한 마리에 **우유** 하나씩 (짐 "우유", B["goat.milk_cap"]까지). 짐: "염소" 수, "꼴", "우유".
- 염소가 둘 넘고 꼴이 넉넉하면 날마다 B["goat.breed"] 확률로 새끼를 친다 (B["goat.cap"]마리까지).
- 젖 짜기(goat_milk{id}): 우리 곁에서 우유를 가방에 담는다.
- 우유는 따뜻하게 데워 마시면 배·기쁨이 차고, 우유 2 + 소금 1로 오래 두는 **치즈**를 만든다.
- 기록: goat_found, goat_put_n, goat_milked, goat_born.
"""
from ..config import B

PEN = "염소 우리"
KID = "새끼 염소"
FODDER = ("마른풀", "솔잎", "나물", "열매", "고사리")


class YeomsoSystem:
    COMMANDS = {
        "goat_put": ("_cmd_goat_put", True),
        "goat_feed": ("_cmd_goat_feed", True),
        "goat_milk": ("_cmd_goat_milk", True),
    }

    def goat_find(self, p, r):
        """gathering: 바위에서 돌을 주울 때."""
        if r.kind != "stone" or self.season not in ("봄", "여름") or self.rng.random() >= B["goat.find"]:
            return
        if p.add(KID, 1) > 0:
            p.goat_found = getattr(p, "goat_found", 0) + 1
            p.out.append({"k": "got", "m": f"+{KID}", "item": KID})
            if not p.bot:
                p.say("바위 틈에서 매에- 하고 새끼 염소 한 마리가 따라온다. 어미를 잃었나 보다. 우리를 쳐 주고 꼴을 먹이면 젖을 얻는다.", "good")

    def goat_built(self, p, name):
        if name == PEN and not p.bot and getattr(p, "goat_put_n", 0) == 0:
            p.say("나뭇가지로 울을 엮고 돌로 밑을 눌렀다. 한쪽엔 꼴 구유. 염소 우리다.", "good")

    def _goat_pen(self, p, msg):
        s = self._struct_near(p, msg.get("id"), B["goat.reach"])
        if not s or s.kind != PEN:
            p.say("염소 우리 곁에서 한다.")
            return None
        return s

    def _cmd_goat_put(self, p, msg):
        s = self._goat_pen(p, msg)
        if not s:
            return False
        if not p.has(KID):
            return p.say("넣을 새끼 염소가 없다. 봄·여름 바위에서 돌을 줍다 보면 만난다.")
        if s.inv.get("염소", 0) >= B["goat.cap"]:
            return p.say("우리가 꽉 찼다.")
        p.take(KID)
        s.inv["염소"] = s.inv.get("염소", 0) + 1
        self.structs_changed = True
        p.goat_put_n = getattr(p, "goat_put_n", 0) + 1
        return p.say("새끼 염소를 우리에 넣었다. 매에- 구유 냄새를 맡는다. 꼴을 넣어 주자.", "good")

    def _cmd_goat_feed(self, p, msg):
        s = self._goat_pen(p, msg)
        if not s:
            return False
        room = int(B["goat.feed_cap"] - s.inv.get("꼴", 0))
        if room <= 0:
            return p.say("구유에 꼴이 가득하다.")
        put = 0
        for k in FODDER:
            while put < room and p.inv.get(k, 0) > 0:
                p.take(k)
                put += 1
        if not put:
            return p.say("넣을 꼴이 없다. 마른풀·솔잎·나물·열매·고사리.")
        s.inv["꼴"] = s.inv.get("꼴", 0) + put
        self.structs_changed = True
        return p.say(f"구유에 꼴 {put}줌을 넣었다. 염소가 우물우물 씹는다. 날이 밝으면 젖이 돈다.", "good")

    def _cmd_goat_milk(self, p, msg):
        s = self._goat_pen(p, msg)
        if not s:
            return False
        n = int(s.inv.get("우유", 0))
        if n <= 0:
            return p.say("아직 짤 젖이 없다. 꼴을 먹은 염소는 날이 밝으면 젖이 돈다.")
        got = p.add("우유", n)
        if not got:
            return p.say("더 들 수 없다.")
        s.inv["우유"] = n - got
        if s.inv["우유"] <= 0:
            s.inv.pop("우유", None)
        self.structs_changed = True
        p.goat_milked = getattr(p, "goat_milked", 0) + got
        return p.say(f"쪼그려 앉아 쭉쭉 젖을 짰다. 우유 {got}통! 따뜻하게 데워 마시거나 소금을 넣어 치즈를 만들자.", "good")

    def _step_yeomso(self, dt):
        day = self.day_no
        if getattr(self, "_goat_day", None) == day:
            return
        first = getattr(self, "_goat_day", None) is None
        self._goat_day = day
        if first:
            return
        for s in self.structs.values():
            if s.kind != PEN:
                continue
            goats = int(s.inv.get("염소", 0))
            fod = int(s.inv.get("꼴", 0))
            if goats <= 0:
                continue
            fed = min(goats, fod)
            if fed:
                s.inv["꼴"] = fod - fed
                if s.inv["꼴"] <= 0:
                    s.inv.pop("꼴", None)
                s.inv["우유"] = min(B["goat.milk_cap"], s.inv.get("우유", 0) + fed)
            if goats >= 2 and fed >= goats and goats < B["goat.cap"] and self.rng.random() < B["goat.breed"]:
                s.inv["염소"] = goats + 1
                o = self.people.get(s.owner)
                if o is not None:
                    o.goat_born = getattr(o, "goat_born", 0) + 1
                    if not o.bot and o.present:
                        o.say("염소 우리에서 새끼가 태어났다! 비틀비틀 일어나 매에- 운다.", "good")
            self.structs_changed = True
