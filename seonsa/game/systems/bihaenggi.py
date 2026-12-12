"""경비행기 (사백마흔여섯째 장 "경비행기").

- 발명(invent): 경비행기(행글라이더 1 + 전동기 1 + 쇠 2 + 전지 2, 돌도끼; 손물건): 행글라이더 날개를 넓혀 쇠 뼈대에 얹고
  전동기로 대나무 프로펠러를 돌린다. 출근길 창밖으로 보던 김포행 비행기, 이번엔 내가 몬다.
- 띄우기(plane_fly{x,y}): 풀밭·자갈밭 들판(B["plane.runway"]m 앞까지 트인 곳)에서만 뜬다. 한 번 날 때마다 전지 B["plane.cells"]개.
  B["plane.range"]m까지, 초속 B["plane.speed"]m (action "plane", FINISH "_finish_plane"). 나는 동안 맹수가 못 닿는다 (is_safe "sky").
  어둠·비바람엔 못 뜬다. 곁(B["plane.seat"]m)에 선 사람 하나를 태워 함께 간다 (plane_rides).
- 내릴 때: 들판이면 사뿐히. 숲·바위·물에 내리면 B["plane.crash"] 확률로 곤두박질: 체력 B["plane.hurt"]을 잃고 비행기가 부서진다 (쇠 1만 건짐).
- 기록: plane_made, plane_flights, plane_dist, plane_best, plane_crashes, plane_rides (태워 준 사람).
"""
import math

from ..config import B
from ..terrain import dist, MEADOW, GRAVEL, WATER, FOREST, ROCK, CLIFF, W, H, clamp

PLANE = "경비행기"
CELL = "전지"
OPEN = (MEADOW, GRAVEL)


class BihaenggiSystem:
    COMMANDS = {"plane_fly": ("_cmd_plane_fly", True)}

    def plane_made(self, p, name):
        if name != PLANE:
            return
        p.plane_made = getattr(p, "plane_made", 0) + 1
        if p.plane_made <= 1 and not p.bot:
            p.say("넓힌 날개를 쇠 뼈대에 얹고 전동기에 대나무 프로펠러를 달았다. 출근길 창밖으로 보던 김포행 비행기, 이번엔 내가 몬다!", "good")

    def plane_flying(self, p):
        a = p.action
        return bool(a and a.get("kind") == "plane")

    def plane_ok(self, p):
        """뜰 수 있는 들판인가 (둘레가 트였나)."""
        if self.cell(p.x, p.y) not in OPEN:
            return False
        r = B["plane.runway"]
        return all(self.cell(p.x + math.cos(k * math.pi / 4) * r, p.y + math.sin(k * math.pi / 4) * r) in OPEN for k in range(8))

    def plane_sky_ok(self):
        return self.dark <= 0.6 and self.weather not in ("storm", "rain", "snow")

    def _cmd_plane_fly(self, p, msg):
        if not p.inv.get(PLANE):
            return p.say("경비행기가 없다.")
        if p.action and p.action.get("kind") in ("plane", "glide", "balloon", "rail"):
            return
        if not self.plane_ok(p):
            return p.say("둘레가 트인 너른 풀밭이나 자갈밭에서만 뜬다.")
        if self.dark > 0.6:
            return p.say("어두워서 내릴 곳이 안 보인다.")
        if self.weather in ("storm", "rain", "snow"):
            return p.say("비바람에 날개가 흔들려 못 뜬다.")
        need = int(B["plane.cells"])
        if p.inv.get(CELL, 0) < need:
            return p.say(f"전동기를 돌릴 전지 {need}개가 있어야 한다.")
        try:
            tx, ty = float(msg.get("x")), float(msg.get("y"))
        except (TypeError, ValueError):
            return p.say("어디로 날지 정하자.")
        tx, ty = clamp(tx, 20, W - 20), clamp(ty, 20, H - 20)
        d = dist(tx, ty, p.x, p.y)
        if d < 20:
            return p.say("너무 가깝다. 걸어가자.")
        if d > B["plane.range"]:
            k = B["plane.range"] / d
            tx, ty = p.x + (tx - p.x) * k, p.y + (ty - p.y) * k
            d = B["plane.range"]
        p.take(CELL, need)
        dur = max(3.0, d / B["plane.speed"])
        mate = None
        for o in self.people.values():
            if o is not p and o.active and not o.downed and not o.action and dist(o.x, o.y, p.x, p.y) <= B["plane.seat"]:
                mate = o
                break
        self._set_action(p, "plane", dur, {"x0": p.x, "y0": p.y, "x1": tx, "y1": ty, "mate": mate.id if mate else None})
        if mate:
            self._set_action(mate, "plane", dur, {"x0": mate.x, "y0": mate.y, "x1": tx + 1.2, "y1": ty + 0.6, "mate": None, "rider": p.id})
            p.plane_rides = getattr(p, "plane_rides", 0) + 1
            if not mate.bot:
                mate.say(f"{self.label_for(mate, p)}의 경비행기 뒷자리에 올라탔다! 땅이 까마득히 멀어진다.", "good")
        self.broadcast("부르르릉- 프로펠러 소리가 하늘을 가른다.", "sound", p.x, p.y, 120)
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 날개 달린 쇳덩이를 타고 들판을 달리더니 하늘로 떠올랐다!", p.x, p.y)
        p.say(f"들판을 덜컹덜컹 내달리다 붕- 떠올랐다! {int(d)}m 너머로 날아간다." + (f" 뒷자리엔 {self.label_for(p, mate)}." if mate else ""), "good")
        return True

    def _step_bihaenggi(self, dt):
        for p in self.people.values():
            a = p.action
            if not a or a.get("kind") != "plane" or not p.active:
                continue
            p.mx = p.my = 0.0
            k = 1.0 - max(0.0, a["end"] - self.t) / max(a["dur"], 0.1)
            p.x = a["x0"] + (a["x1"] - a["x0"]) * k
            p.y = a["y0"] + (a["y1"] - a["y0"]) * k

    def _finish_plane(self, p, a):
        p.x, p.y = a["x1"], a["y1"]
        if a.get("rider") is not None:   # 뒷자리 손님은 모는 사람을 따른다
            return
        d = dist(a["x0"], a["y0"], a["x1"], a["y1"])
        p.plane_flights = getattr(p, "plane_flights", 0) + 1
        p.plane_dist = getattr(p, "plane_dist", 0.0) + d
        p.plane_best = max(getattr(p, "plane_best", 0.0), d)
        c = self.cell(p.x, p.y)
        rough = c in (FOREST, ROCK, CLIFF, WATER)
        if rough and self.rng.random() < B["plane.crash"]:
            p.plane_crashes = getattr(p, "plane_crashes", 0) + 1
            p.take(PLANE)
            p.add("쇠")
            p.hp -= B["plane.hurt"]
            p.cause = "추락"
            mate = self.people.get(a.get("mate"))
            if mate and mate.alive:
                mate.hp -= B["plane.hurt"] * 0.5
                mate.cause = "추락"
            where = {FOREST: "나무 꼭대기", ROCK: "바위", CLIFF: "벼랑", WATER: "물"}[c]
            p.say(f"쾅! {where}에 곤두박질쳤다. 날개가 부러지고 비행기는 산산조각, 쇠 하나만 건졌다. 온몸이 욱신거린다.", "danger")
            self.witness(p, lambda o: f"{self.label_for(o, p)}의 경비행기가 {where}에 곤두박질쳤다!", p.x, p.y)
            if p.hp <= 0:
                self._down(p, "추락")
            if mate and mate.hp <= 0 and not mate.downed:
                self._down(mate, "추락")
            return
        if p.plane_flights <= 1:
            p.joy = max(getattr(p, "joy", 0.0), B["plane.joy"])
        if rough:
            return p.say(f"덜컹! 거친 데 겨우 내려앉았다. 십년감수했다. {int(d)}m를 날았다.", "warn")
        p.say(f"바퀴가 풀밭에 닿자 덜컹덜컹 달리다 멈췄다. {int(d)}m를 날았다!", "good")
