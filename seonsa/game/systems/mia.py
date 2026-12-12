"""길 잃은 아이 (사백예순여덟째 장 "미아").

- 낮마다 한 번 B["mia.chance"] 확률로 주민(봇) 하나의 아이가 길을 잃는다 (w.mia, 세계에 하나).
  부모에게서 B["mia.far"]~2배 m 떨어진 들판(물·벼랑 아님)에서 운다. 놀이공원에서 손을 놓쳤던 그 아찔한 순간.
- B["mia.hear"]m 안 사람에게는 울음소리가 어느 쪽 몇 m에서 들리는지 알려 준다 (view mia).
- 곁(B["mia.reach"]m)에서 손을 잡으면(mia_take) 아이가 졸졸 따라온다 (B["mia.speed"]m/초).
- 따라오는 아이를 부모 곁(B["mia.give"]m)까지 데려다주면: 데려다준 사람은 기쁘고(joy B["mia.joy"]초) 조가비 B["mia.prize"]개,
  부모는 크게 고마워하며(helped +3) 곁 주민들도 고마워한다(helped +1). 서로 이름을 안다.
- 해가 지도록(어둠 ≥ B["mia.dusk"]) 못 찾으면 부모가 횃불을 들고 찾아 데려간다 (보상 없음).
- 기록: mia_found, mia_heard.
"""
import math

from ..config import B
from ..terrain import dist, WATER, CLIFF, W, H

DIRS = ("동", "남동", "남", "남서", "서", "북서", "북", "북동")
KIDS = ("민준", "서연", "하준", "지우", "도윤", "하은", "시우", "수아", "주원", "지안")


class MiaSystem:
    COMMANDS = {"mia_take": ("_cmd_mia_take", True)}

    def _mia(self):
        return getattr(self, "mia", None)

    def _mia_parent(self, m):
        o = self.people.get(m["parent"])
        return o if o and o.alive and o.present else None

    def mia_spawn(self, parent):
        for _ in range(20):
            a = self.rng.random() * math.tau
            d = B["mia.far"] * (1 + self.rng.random())
            x, y = parent.x + math.cos(a) * d, parent.y + math.sin(a) * d
            if 5 < x < W - 5 and 5 < y < H - 5 and self.cell(x, y) not in (WATER, CLIFF):
                name = KIDS[int(self.rng.random() * len(KIDS)) % len(KIDS)]
                self.mia = {"x": x, "y": y, "parent": parent.id, "pname": parent.name, "name": name, "state": "lost", "lead": None, "t": self.t}
                return self.mia
        return None

    def mia_view(self, p):
        m = self._mia()
        if not m:
            return None
        d = dist(m["x"], m["y"], p.x, p.y)
        if m["state"] == "follow":
            if m["lead"] != p.id:
                return None
            par = self._mia_parent(m)
            return ["follow", m["name"], m["pname"], round(par.x, 1) if par else 0, round(par.y, 1) if par else 0, int(dist(par.x, par.y, p.x, p.y)) if par else 0]
        if d > B["mia.hear"]:
            return None
        k = int(round((math.atan2(m["y"] - p.y, m["x"] - p.x) % math.tau) / (math.tau / 8))) % 8
        return ["lost", m["name"], m["pname"], round(m["x"], 1), round(m["y"], 1), int(d), DIRS[k]]

    def mia_wx(self):
        m = self._mia()
        return [round(m["x"], 1), round(m["y"], 1), 1 if m["state"] == "follow" else 0] if m else None

    def _cmd_mia_take(self, p, msg):
        m = self._mia()
        if not m or m["state"] != "lost" or dist(m["x"], m["y"], p.x, p.y) > B["mia.reach"]:
            return p.say("손잡아 줄 아이가 곁에 없다.")
        m["state"], m["lead"] = "follow", p.id
        p.say(f"우는 아이 손을 꼭 잡았다. \"{m['name']}야, 엄마 아빠 찾으러 가자.\" {m['pname']}에게 데려다주자.", "good")
        return True

    def _mia_done(self, m, lead, par):
        self.mia = None
        lead.joy = max(getattr(lead, "joy", 0.0), B["mia.joy"])
        lead.add("조가비", int(B["mia.prize"]))
        lead.known.add(par.id)
        par.known.add(lead.id)
        if par.bot:
            par.bot.helped[lead.id] = par.bot.helped.get(lead.id, 0) + 3
            par.bot.chat_maybe("mia", 0)
        for o in self.people.values():
            if o.bot and o is not par and o.alive and o.present and dist(o.x, o.y, par.x, par.y) < 15:
                o.bot.helped[lead.id] = o.bot.helped.get(lead.id, 0) + 1
        if not lead.bot:
            lead.mia_found = getattr(lead, "mia_found", 0) + 1
            lead.say(f"{m['name']}이(가) \"엄마!\" 하고 달려가 {par.name} 품에 안겼다. {par.name}이(가) 몇 번이고 고개를 숙인다. 조가비 {int(B['mia.prize'])}개를 받았다.", "good")

    def _step_mia(self, dt):
        self._mia_acc = getattr(self, "_mia_acc", 0.0) + dt
        if self._mia_acc < 0.5:
            return
        step, self._mia_acc = self._mia_acc, 0.0
        m = self._mia()
        if not m:
            if self.dark > 0.2 or getattr(self, "_mia_day", -1) == self.day_no:
                return
            if not any(not o.bot and o.active for o in self.people.values()):
                return
            self._mia_day = self.day_no
            bots = [o for o in self.people.values() if o.bot and o.alive and o.present and not o.downed and o.bot.role != "thief"]
            if bots and self.rng.random() < B["mia.chance"]:
                self.mia_spawn(bots[int(self.rng.random() * len(bots)) % len(bots)])
            return
        par = self._mia_parent(m)
        if not par:
            self.mia = None
            return
        if m["state"] == "follow":
            lead = self.people.get(m["lead"])
            if not lead or not lead.alive or not lead.present or lead.downed:
                m["state"], m["lead"] = "lost", None
                return
            d = dist(m["x"], m["y"], lead.x, lead.y)
            if d > 1.2:
                k = min(1.0, B["mia.speed"] * step / d) if d < 30 else 1.0   # 너무 멀어지면 (말·자동차) 곧장 따라붙는다
                m["x"] += (lead.x - m["x"]) * k
                m["y"] += (lead.y - m["y"]) * k
            if dist(m["x"], m["y"], par.x, par.y) <= B["mia.give"]:
                self._mia_done(m, lead, par)
            return
        for o in self.people.values():
            if not o.bot and o.active and getattr(o, "_mia_heard", None) != m["t"] and dist(o.x, o.y, m["x"], m["y"]) <= B["mia.hear"]:
                o._mia_heard = m["t"]
                o.mia_heard = getattr(o, "mia_heard", 0) + 1
                o.say(f"어디선가 아이 울음소리가 들린다. \"엄마아-!\" {m['pname']}네 {m['name']}이(가) 길을 잃었나 보다.", "warn")
        if self.dark >= B["mia.dusk"]:
            self.mia = None
            for o in self.people.values():
                if not o.bot and o.active and getattr(o, "_mia_heard", None) == m["t"]:
                    o.say(f"해가 지자 {m['pname']}이(가) 횃불을 들고 {m['name']}을(를) 찾아 데려갔다.", "info")
