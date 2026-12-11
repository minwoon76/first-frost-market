"""열기구 (삼백여든한째 장 "열기구").

- 발명(invent): 열기구(삼베 8 + 밧줄 2 + 소쿠리 1 + 쇠 1, 돌도끼; Struct "열기구", place "balloon"):
  삼베를 이어 큰 주머니를 짓고, 쇠 화로를 단 소쿠리를 밧줄로 매단다. 출근길 창밖 광고 속 그 열기구.
- 띄우기(balloon_fly{id, x, y}, 열기구 곁 3m, 낮에만): 장작 B["bal.wood"] (또는 석탄 B["bal.coal"])을 화로에 넣고
  (x, y)까지 B["bal.speed"]m/s로 날아간다 (멀어야 B["bal.range"]m, 물·벼랑 위엔 못 내린다, 비바람엔 못 띄운다).
  나는 동안은 땅에서 높이 떠 있어 호랑이도 못 닿는다 (is_safe "sky"). 열기구는 내린 곳에 그대로 앉는다.
- 높이 떠서 내려다보면 B["bal.look"]m 안의 호랑이가 어디 있는지 이웃 모두에게 외쳐 알린다 (한 번 날 때 한 번).
- 기록: bal_built, bal_flights, bal_dist, bal_best, bal_warns.
"""
import math

from ..config import B
from ..terrain import dist, WATER, CLIFF

BAL = "열기구"


class YeolgiSystem:
    COMMANDS = {"balloon_fly": ("_cmd_balloon_fly", True)}

    def bal_built(self, p, name):
        if name != BAL:
            return
        p.bal_built = getattr(p, "bal_built", 0) + 1
        if p.bal_built <= 1 and not p.bot:
            p.say("삼베 주머니를 꿰매 잇고 쇠 화로를 단 소쿠리를 밧줄로 매달았다. 출근길 창밖 광고 속 그 열기구다.", "good")

    def bal_flying(self, p):
        a = p.action
        return bool(a and a.get("kind") == "balloon")

    def _cmd_balloon_fly(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != BAL or dist(s.x, s.y, p.x, p.y) > 3.0:
            return p.say("열기구 곁에서 띄운다.")
        if s.owner != p.id and not self.may_use(p, s):
            return p.say("남의 열기구다.")
        if self.bal_flying(p):
            return
        if self.dark > 0.5:
            return p.say("어두워서 내릴 곳이 안 보인다. 날이 밝으면 띄우자.")
        if self.weather in ("storm", "rain"):
            return p.say("비바람에 주머니가 젖어 뜨지 않는다. 날이 개면 띄우자.")
        try:
            tx, ty = float(msg.get("x")), float(msg.get("y"))
        except (TypeError, ValueError):
            return p.say("어디로 갈지 정하자.")
        d = dist(tx, ty, s.x, s.y)
        if d > B["bal.range"]:
            k = B["bal.range"] / d
            tx, ty = s.x + (tx - s.x) * k, s.y + (ty - s.y) * k
            d = B["bal.range"]
        if d < 20:
            return p.say("너무 가깝다. 걸어가자.")
        if self.cell(tx, ty) in (WATER, CLIFF):
            return p.say("그곳은 물이나 벼랑이라 내릴 수 없다. 마른 땅을 고르자.")
        nw, nc = int(B["bal.wood"]), int(B["bal.coal"])
        if p.inv.get("석탄", 0) >= nc:
            p.take("석탄", nc)
            fuel = f"석탄 {nc}"
        elif p.inv.get("장작", 0) >= nw:
            p.take("장작", nw)
            fuel = f"장작 {nw}"
        else:
            return p.say(f"화로에 넣을 장작 {nw}개(또는 석탄 {nc}개)가 있어야 뜬다.")
        s.inv["날음"] = 1
        self.structs_changed = True
        self._set_action(p, "balloon", max(4.0, d / B["bal.speed"]), {"id": s.id, "x0": s.x, "y0": s.y, "x1": tx, "y1": ty, "warned": 0})
        p.say(f"화로에 {fuel}을(를) 넣자 주머니가 부풀었다. 두둥실- 땅이 멀어진다. ({int(d)}m)", "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 커다란 주머니를 타고 하늘로 떠올랐다!", p.x, p.y)
        return True

    def _step_yeolgi(self, dt):
        if int(self.t) % 5 == 0:
            self.bal_orphans()
        for p in self.people.values():
            a = p.action
            if not a or a.get("kind") != "balloon" or not p.active:
                continue
            p.mx = p.my = 0.0
            k = 1.0 - max(0.0, a["end"] - self.t) / max(a["dur"], 0.1)
            p.x = a["x0"] + (a["x1"] - a["x0"]) * k
            p.y = a["y0"] + (a["y1"] - a["y0"]) * k
            if not a.get("warned") and k > 0.3:
                a["warned"] = 1
                self._bal_look(p)

    def _bal_look(self, p):
        seen = [tg for tg in self.tigers.values() if tg.state not in ("trapped",) and dist(tg.x, tg.y, p.x, p.y) < B["bal.look"]]
        if not seen:
            return p.say("하늘에서 내려다보니 숲도 강도 한눈에 들어온다. 호랑이는 보이지 않는다.", "info")
        tg = min(seen, key=lambda t: dist(t.x, t.y, p.x, p.y))
        ang = math.degrees(math.atan2(tg.y - p.y, tg.x - p.x)) % 360
        way = ["동", "남동", "남", "남서", "서", "북서", "북", "북동"][int((ang + 22.5) // 45) % 8]
        p.bal_warns = getattr(p, "bal_warns", 0) + 1
        p.say(f"저 아래 {way}쪽 숲에 호랑이가 어슬렁거린다! 큰 소리로 외쳐 알렸다.", "warn")
        for o in self.people.values():
            if o is not p and o.active and not o.bot and dist(o.x, o.y, p.x, p.y) < B["bal.look"] * 1.5:
                o.out.append({"k": "warn", "m": f"하늘에서 {self.label_for(o, p)}의 외침: \"{way}쪽에 호랑이다!\""})

    def _finish_balloon(self, p, a):
        s = self.structs.get(a.get("id"))
        p.x, p.y = a["x1"], a["y1"]
        if s:
            s.x, s.y = round(a["x1"] + 1.8, 2), round(a["y1"] + 0.6, 2)
            s.inv.pop("날음", None)
            self.structs_changed = True
        d = dist(a["x0"], a["y0"], a["x1"], a["y1"])
        p.bal_flights = getattr(p, "bal_flights", 0) + 1
        p.bal_dist = getattr(p, "bal_dist", 0.0) + d
        p.bal_best = max(getattr(p, "bal_best", 0.0), d)
        p.say(f"화로 불을 줄이자 소쿠리가 사뿐히 내려앉았다. {int(d)}m를 하늘로 건넜다.", "good")
        if p.bal_flights <= 1:
            p.joy = max(getattr(p, "joy", 0.0), B["bal.joy"])

    def bal_orphans(self):
        """하늘에서 일이 끊겼으면 (죽음·다른 일) 열기구를 그 사람 곁에 내려놓는다."""
        for s in self.structs.values():
            if s.kind != BAL or not s.inv.get("날음"):
                continue
            o = self.people.get(s.owner)
            if o and o.active and self.bal_flying(o) and o.action.get("id") == s.id:
                continue
            if o:
                s.x, s.y = round(o.x + 1.8, 2), round(o.y + 0.6, 2)
            s.inv.pop("날음", None)
            self.structs_changed = True
