"""행글라이더 (삼백아흔넷째 장 "행글라이더").

- 발명(invent): 행글라이더(대나무 4 + 삼베 3 + 끈 3, 돌도끼; 손물건): 대나무 뼈대에 삼베 날개를 팽팽히 메고 끈으로 몸을 매단다.
  출근길 빌딩 옥상을 올려다보며 "날아서 가면 좋겠다" 하던 그 생각.
- 뛰어내리기(glide{x,y}): 망루 위(tower.on_tower)나 바위·벼랑 끝(B["gl.edge"]m 안)에서만 뜬다.
  B["gl.range"]m까지, 초속 B["gl.speed"]m로 미끄러져 내린다 (action "glide", FINISH "_finish_glide").
  나는 동안 호랑이가 못 닿는다 (core.is_safe "sky"). 강도 건넌다. 물에 내리면 첨벙: 체온 B["gl.splash"] 잃는다.
  비바람·어둠엔 못 뜬다.
- 기록: gl_made, gl_flights, gl_dist, gl_best, gl_river(강을 건넌 비행).
"""
import math

from ..config import B
from ..terrain import dist, WATER, ROCK, CLIFF, river_x

GLIDER = "행글라이더"


class GeullaideoSystem:
    COMMANDS = {"glide": ("_cmd_glide", True)}

    def gl_made(self, p, name):
        if name != GLIDER:
            return
        p.gl_made = getattr(p, "gl_made", 0) + 1
        if p.gl_made <= 1 and not p.bot:
            p.say("대나무 뼈대에 삼베 날개를 팽팽히 멨다. 빌딩 옥상을 올려다보며 날아서 출근하고 싶던 그 생각이 났다.", "good")

    def gl_flying(self, p):
        a = p.action
        return bool(a and a.get("kind") == "glide")

    def gl_launch_ok(self, p):
        """망루 위이거나 바위·벼랑 끝이면 뜰 수 있다."""
        if self.on_tower(p):
            return "망루"
        r = B["gl.edge"]
        for k in range(9):
            if k == 8:
                x, y = p.x, p.y
            else:
                a = k * math.pi / 4
                x, y = p.x + math.cos(a) * r, p.y + math.sin(a) * r
            if self.cell(x, y) in (ROCK, CLIFF):
                return "바위"
        return None

    def _cmd_glide(self, p, msg):
        if not p.inv.get(GLIDER):
            return p.say("행글라이더가 없다.")
        if self.gl_flying(p) or self.bal_flying(p):
            return
        where = self.gl_launch_ok(p)
        if not where:
            return p.say("높은 데서 뛰어야 뜬다. 망루 위나 바위·벼랑 끝으로 가자.")
        if self.dark > 0.6:
            return p.say("어두워서 내릴 곳이 안 보인다.")
        if self.weather in ("storm", "rain"):
            return p.say("비바람에 날개가 젖어 뜨지 않는다.")
        try:
            tx, ty = float(msg.get("x")), float(msg.get("y"))
        except (TypeError, ValueError):
            return p.say("어디로 날지 정하자.")
        d = dist(tx, ty, p.x, p.y)
        if d < 5:
            return p.say("너무 가깝다.")
        if d > B["gl.range"]:
            k = B["gl.range"] / d
            tx, ty = p.x + (tx - p.x) * k, p.y + (ty - p.y) * k
            d = B["gl.range"]
        if getattr(p, "on_tower", None) is not None:
            p.on_tower = None   # 망루에서 뛰어내린다 (tower.py)
        self._set_action(p, "glide", max(2.0, d / B["gl.speed"]), {"x0": p.x, "y0": p.y, "x1": tx, "y1": ty})
        p.say(f"{where}에서 힘껏 달려 뛰어내렸다. 삼베 날개가 바람을 머금고 붕- 떠오른다! ({int(d)}m)", "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 커다란 날개를 메고 {where}에서 뛰어내려 하늘을 미끄러진다!", p.x, p.y)
        return True

    def _step_geullaideo(self, dt):
        for p in self.people.values():
            a = p.action
            if not a or a.get("kind") != "glide" or not p.active:
                continue
            p.mx = p.my = 0.0
            k = 1.0 - max(0.0, a["end"] - self.t) / max(a["dur"], 0.1)
            p.x = a["x0"] + (a["x1"] - a["x0"]) * k
            p.y = a["y0"] + (a["y1"] - a["y0"]) * k

    def _finish_glide(self, p, a):
        p.x, p.y = a["x1"], a["y1"]
        d = dist(a["x0"], a["y0"], a["x1"], a["y1"])
        p.gl_flights = getattr(p, "gl_flights", 0) + 1
        p.gl_dist = getattr(p, "gl_dist", 0.0) + d
        p.gl_best = max(getattr(p, "gl_best", 0.0), d)
        crossed = (a["x0"] - river_x(a["y0"])) * (a["x1"] - river_x(a["y1"])) < 0
        if crossed:
            p.gl_river = getattr(p, "gl_river", 0) + 1
        if self.cell(p.x, p.y) == WATER:
            p.warmth = max(0.0, p.warmth - B["gl.splash"] * self.gmj_fall(p, "첨벙"))
            return p.say("첨벙! 물에 내려앉았다. 날개를 끌고 헤엄쳐 나오자. 으슬으슬하다.", "warn")
        if crossed:
            p.say(f"강 위를 훌쩍 날아 건너 사뿐히 내려앉았다! {int(d)}m.", "good")
        else:
            p.say(f"발이 땅에 닿자 몇 걸음 달려 멈췄다. {int(d)}m를 날았다.", "good")
        if p.gl_flights <= 1:
            p.joy = max(getattr(p, "joy", 0.0), B["gl.joy"])
