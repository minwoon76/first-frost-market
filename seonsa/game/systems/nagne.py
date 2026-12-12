"""나그네 (사백일흔셋째 장 "나그네").

- 해 질 녘(사람이 접속해 있을 때 하루 한 번, B["ng.chance"]) 봇짐 진 나그네가 집 있는 사람을 찾아온다.
  "날이 저무는데 하룻밤 묵어 갈 수 있겠소?" (state ask, B["ng.wait"]초 기다림).
- 재워 주기(ng_host): 곁 B["ng.reach"]m에서 집(내 shelter)이 있는 사람이 맞아들이면 나그네가 따라온다 (follow, B["ng.speed"]m/초).
  내 집 안에 들면 묵는다 (stay). 그때 가방에 먹을 것(food)이 있으면 한 끼를 나눠 먹는다 (ng_meals, 기쁨).
- 아침이 밝으면 나그네가 길을 떠나며 고마움을 남긴다: 조가비 B["ng.pay"], 먼 고장 물건 하나(소금·호박씨·곶감·엿·약과·구리돌),
  밥을 나눴으면 B["ng.rare"] 확률로 산삼 한 뿌리. 그리고 떠돌며 들은 이야기 한 자락.
- 아무도 재워 주지 않으면 나그네는 어둠 속으로 걸어간다.
- 출근길 지하철에서 모르는 사람과 눈도 안 마주치던 사람이, 여기선 낯선 이에게 문을 연다.
- 나그네는 세계에 저장된다 (w.nagne {x, y, state, to, host, at, meal}).
- 기록: ng_hosted, ng_meals.
"""
import math

from ..config import B, ITEMS
from ..terrain import DAY_LEN, W, H, dist
from .village import struct_role, home_of

GIFTS = ("소금", "호박씨", "곶감", "엿", "약과", "구리돌")
STORIES = (
    "저 아랫녘엔 겨울에도 얼지 않는 샘이 있다더이다.",
    "북서쪽 깊은 숲엔 범이 산다오. 해 지면 그쪽으론 발도 들이지 마시오.",
    "산 너머 마을은 올해 메뚜기 떼에 농사를 다 버렸답디다. 곡식을 아껴 두시오.",
    "강물이 불어나기 전엔 개구리가 유난히 운다오.",
    "세상 어디를 가도 사람 사는 건 다 비슷합디다. 불 하나, 밥 한 그릇, 말동무 하나.",
    "나도 한때는 날마다 같은 길로 일하러 가던 사람이었소. 어느 날 그 길이 끊겼지요.",
)


class NagneSystem:
    COMMANDS = {"ng_host": ("_cmd_ng_host", True)}

    def _ng(self):
        return getattr(self, "nagne", None)

    def ng_home(self, p):
        """p가 가진 집 (shelter, 가장 좋은 것)."""
        best = None
        for s in self.structs.values():
            if s.owner == p.id and struct_role(s.kind) == "shelter":
                if not best or home_of(s.kind)["tier"] > home_of(best.kind)["tier"]:
                    best = s
        return best

    def ng_spawn(self, p):
        a = self.rng.random() * math.tau
        r = B["ng.far"]
        x = min(W - 20, max(20, p.x + math.cos(a) * r))
        y = min(H - 20, max(20, p.y + math.sin(a) * r))
        self.nagne = {"x": x, "y": y, "state": "come", "to": p.id, "host": None, "at": self.t, "meal": 0}
        return self.nagne

    def ng_view(self, p):
        n = self._ng()
        if not n or dist(n["x"], n["y"], p.x, p.y) > B["ng.see"]:
            return None
        mine = 1 if (n["host"] == p.id or (n["state"] in ("come", "ask") and n["to"] == p.id)) else 0
        return [round(n["x"], 1), round(n["y"], 1), n["state"], mine]

    def ng_wx(self):
        n = self._ng()
        return [round(n["x"], 1), round(n["y"], 1), n["state"]] if n else None

    def _cmd_ng_host(self, p, msg):
        n = self._ng()
        if not n or n["state"] not in ("come", "ask") or dist(n["x"], n["y"], p.x, p.y) > B["ng.reach"]:
            return p.say("재워 줄 나그네가 곁에 없다.")
        if not self.ng_home(p):
            return p.say("재워 줄 집이 없다. 지붕 있는 집을 먼저 짓자.")
        n["state"], n["host"], n["at"] = "follow", p.id, self.t
        p.say("\"누추하지만 들어오시오.\" 나그네가 삿갓을 벗고 고개를 깊이 숙인다. 집으로 모시자.", "good")
        return True

    def _ng_move(self, n, tx, ty, speed, step, stop=1.2):
        d = dist(n["x"], n["y"], tx, ty)
        if d > stop:
            k = min(1.0, speed * step / d) if d < 40 else 1.0
            n["x"] += (tx - n["x"]) * k
            n["y"] += (ty - n["y"]) * k
        return d

    def _ng_leave(self, n, why=None):
        n["state"], n["at"] = "leave", self.t
        n.pop("night", None)
        if why:
            for o in self.people.values():
                if not o.bot and o.active and dist(o.x, o.y, n["x"], n["y"]) <= B["ng.see"]:
                    o.say(why, "info")

    def _ng_morning(self, n, host):
        pay = int(B["ng.pay"]) * (2 if n["meal"] else 1)
        host.add("조가비", pay)
        gift = GIFTS[int(self.rng.random() * len(GIFTS)) % len(GIFTS)]
        host.add(gift, 1)
        rare = n["meal"] and self.rng.random() < B["ng.rare"]
        if rare:
            host.add("산삼", 1)
        host.joy = max(getattr(host, "joy", 0.0), B["ng.joy"])
        host.ng_hosted = getattr(host, "ng_hosted", 0) + 1
        story = STORIES[int(self.rng.random() * len(STORIES)) % len(STORIES)]
        host.say(f"아침, 나그네가 봇짐을 메며 말한다. \"신세 많이 졌소. {story}\" 조가비 {pay}개와 {gift}"
                 + (", 그리고 깊은 산에서 캤다는 산삼 한 뿌리" if rare else "") + "를 두고 길을 떠났다.", "good")
        self._ng_leave(n)

    def _step_nagne(self, dt):
        self._ng_acc = getattr(self, "_ng_acc", 0.0) + dt
        if self._ng_acc < 0.5:
            return
        step, self._ng_acc = self._ng_acc, 0.0
        n = self._ng()
        if not n:
            tod = self.tod
            if not (DAY_LEN * B["ng.dusk"] <= tod < DAY_LEN) or getattr(self, "_ng_day", -1) == self.day_no:
                return
            cands = [o for o in self.people.values() if not o.bot and o.active and self.ng_home(o)]
            if not cands:
                return
            self._ng_day = self.day_no
            if self.rng.random() < B["ng.chance"]:
                self.ng_spawn(cands[int(self.rng.random() * len(cands)) % len(cands)])
            return
        st = n["state"]
        if st == "leave":
            host = self.people.get(n["host"] or n["to"])
            ax, ay = (host.x, host.y) if host else (W / 2, H / 2)
            a = math.atan2(n["y"] - ay, n["x"] - ax)
            n["x"] += math.cos(a) * B["ng.speed"] * step
            n["y"] += math.sin(a) * B["ng.speed"] * step
            if self.t - n["at"] > 60:
                self.nagne = None
            return
        if st in ("come", "ask"):
            to = self.people.get(n["to"])
            if not to or not to.alive or (not to.present and self.t - n["at"] > B["ng.wait"]):
                self._ng_leave(n)
                return
            if not to.present:
                return
            if st == "come":
                if self._ng_move(n, to.x, to.y, B["ng.speed"], step, 2.5) <= 3.0:
                    n["state"], n["at"] = "ask", self.t
                    to.say("봇짐을 진 나그네가 다가와 삿갓을 들어 올린다. \"날이 저무는데, 하룻밤 묵어 갈 수 있겠소?\"", "warn")
                elif self.t - n["at"] > B["ng.wait"] * 2:
                    self._ng_leave(n)
                return
            if self.t - n["at"] > B["ng.wait"]:
                self._ng_leave(n, "나그네는 고개를 꾸벅하고 어둠 속으로 걸어갔다. 오늘 밤은 어느 나무 밑에서 자려나.")
            return
        host = self.people.get(n["host"])
        if not host or not host.alive:
            self._ng_leave(n)
            return
        home = self.ng_home(host)
        if not home:
            self._ng_leave(n, "집이 없어진 걸 보고 나그네가 다른 데를 찾아 떠났다.")
            return
        if st == "follow":
            if not host.present:
                return
            self._ng_move(n, host.x, host.y, B["ng.speed"], step)
            hr = home_of(home.kind)["radius"]
            if dist(n["x"], n["y"], home.x, home.y) <= hr and dist(host.x, host.y, home.x, home.y) <= hr:
                n["state"], n["at"] = "stay", self.t
                food = next((k for k, c in host.inv.items() if c > 0 and (ITEMS.get(k) or {}).get("food") and k != "초코바"), None)
                if food:
                    host.take(food)
                    n["meal"] = 1
                    host.ng_meals = getattr(host, "ng_meals", 0) + 1
                    host.joy = max(getattr(host, "joy", 0.0), B["ng.joy"])
                    host.say(f"나그네와 {food}을(를) 나눠 먹으며 먼 고장 이야기를 들었다. 오랜만에 사람 사는 맛이 난다.", "good")
                else:
                    host.say("나그네가 집 한쪽에 봇짐을 풀고 눕는다. 나눠 먹을 것이 있었으면 좋았을 텐데.", "info")
            return
        if st == "stay":
            n["x"] += (home.x + 0.8 - n["x"]) * min(1.0, step)
            n["y"] += (home.y + 0.4 - n["y"]) * min(1.0, step)
            if self.is_night:
                n["night"] = 1
            elif n.get("night") and self.dark < 0.2:
                self._ng_morning(n, host)
