"""각설이 (팔백마흔셋째 장 "각설이").

- 장날(jangnal_day) 낮, 떠돌이 **각설이**가 장터에 나타나 사람 곁을 졸졸 따라다니며 품바타령을 부른다 (w.gsr, 저장 안 함).
  "얼씨구씨구 들어간다, 절씨구씨구 들어간다— 작년에 왔던 각설이가 죽지도 않고 또 왔네!"
- 곁(B["gsr.r"]m)에서 먹을 것 하나를 건네면(gsr_give, 값 싼 먹을거리부터) 신이 나서 장타령 한 자락을 뽑는다:
  곁(B["gsr.crowd"]m) 사람·주민 모두 기쁘다(B["gsr.joy"]초). 그리고 떠돌며 본 것을 귀띔한다 —
  "저 건너 B 쪽에 약초(벌집·버섯)가 소복하더이다" (가까운 B["gsr.tip_min"]~B["gsr.tip_max"]m 자원, p.gsr_tip).
  귀띔한 곳 곁(B["gsr.found_r"]m)에 가면 "정말 있다!" (gsr_found). 장날마다 한 사람에 한 번.
- 안 주고 B["gsr.nag"]초가 지나면 "에헤, 인심 한번 고약하네!" 한 소리 하고 다음 사람에게 간다.
- 기록: gsr_gives, gsr_found, gsr_day.
"""
import random

from ..config import B, ITEMS, RESOURCES
from ..terrain import dist

TIPS = ("herb", "hive", "mushroom")
SONGS = [
    "\"얼씨구씨구 들어간다, 절씨구씨구 들어간다! 작년에 왔던 각설이가 죽지도 않고 또 왔네!\"",
    "\"일 자나 한 장 들고나 보니 일월이 송송 해 송송, 밤중 새별이 완연하다!\"",
    "\"품바 품바 잘한다, 이 집 저 집 다 다녀도 이 장터만 한 데 없더라!\"",
]


def _dir_name(dx, dy):
    ns = "남" if dy > 0 else "북"
    ew = "동" if dx > 0 else "서"
    if abs(dx) > 2.5 * abs(dy):
        return ew + "쪽"
    if abs(dy) > 2.5 * abs(dx):
        return ns + "쪽"
    return ns + ew + "쪽"


class GakseoriSystem:
    COMMANDS = {"gsr_give": ("_cmd_gsr_give", True)}

    def _gsr_rng(self):
        r = getattr(self, "_gsr_r", None)
        if r is None:
            r = self._gsr_r = random.Random(843)
        return r

    def _gsr_humans(self):
        return [p for p in self.people.values() if not p.bot and p.alive and p.active and not getattr(p, "waiting_train", False)]

    def _gsr_pick(self, g):
        best = None
        for p in self._gsr_humans():
            if getattr(p, "gsr_day", -1) == self.day_no or p.id in g["done"]:
                continue
            d = dist(p.x, p.y, g["x"], g["y"])
            if d <= 400 and (best is None or d < best[0]):
                best = (d, p)
        return best[1] if best else None

    def _gsr_food(self, p):
        best = None
        for k, n in p.inv.items():
            f = (ITEMS.get(k) or {}).get("food")
            if n <= 0 or not f or f.get("poison") or f.get("sick_chance"):
                continue
            v = (ITEMS.get(k) or {}).get("value", 1)
            if best is None or v < best[0]:
                best = (v, k)
        return best[1] if best else None

    def _gsr_tip(self, p):
        best = None
        for r in self.res.values():
            if r.kind not in TIPS or r.amt <= 0:
                continue
            d = dist(r.x, r.y, p.x, p.y)
            if B["gsr.tip_min"] <= d <= B["gsr.tip_max"] and (best is None or d < best[0]):
                best = (d, r)
        return best[1] if best else None

    def _cmd_gsr_give(self, p, msg):
        g = getattr(self, "gsr", None)
        if not g or g["day"] != self.day_no or not self.jangnal_day():
            return p.say("각설이는 장날에 온다.") or True
        if dist(g["x"], g["y"], p.x, p.y) > B["gsr.r"]:
            return p.say("각설이 곁으로 가서 건네자.") or True
        if getattr(p, "gsr_day", -1) == self.day_no:
            return p.say("\"아이고, 오늘은 벌써 얻어먹었수. 다음 장날에 또 오리다!\"") or True
        k = self._gsr_food(p)
        if not k:
            return p.say("건넬 먹을 것이 없다.") or True
        p.take(k, 1)
        p.gsr_day = self.day_no
        p.gsr_gives = getattr(p, "gsr_gives", 0) + 1
        g["done"].append(p.id)
        g["who"] = None
        song = self._gsr_rng().choice(SONGS)
        p.joy = max(getattr(p, "joy", 0.0), B["gsr.joy"])
        for o in self.people.values():
            if o is not p and o.alive and dist(o.x, o.y, g["x"], g["y"]) <= B["gsr.crowd"]:
                o.joy = max(getattr(o, "joy", 0.0), B["gsr.joy"])
        self.broadcast(f"각설이가 {k}을(를) 받아 들고 깡통을 두드리며 덩실덩실! {song}", "sound", g["x"], g["y"], B["gsr.crowd"])
        r = self._gsr_tip(p)
        if r:
            lab = RESOURCES[r.kind].get("label", r.kind)
            p.gsr_tip = [round(r.x, 1), round(r.y, 1), lab]
            p.say(f"{k}을(를) 건네자 각설이가 한바탕 장타령을 뽑더니 귓속말을 한다: \"떠돌다 보니 저 {_dir_name(r.x - p.x, r.y - p.y)} {int(dist(r.x, r.y, p.x, p.y))}걸음쯤에 {lab}이(가) 소복하더이다. 고마운 인심에 귀띔하오!\"", "good")
        else:
            p.say(f"{k}을(를) 건네자 각설이가 한바탕 장타령을 뽑는다. \"이 댁에 복이 넝쿨째 굴러들어라!\"", "good")
        return True

    def _step_gakseori(self, dt):
        self._gsr_acc = getattr(self, "_gsr_acc", 0.0) + dt
        if self._gsr_acc < 1.0:
            return
        step, self._gsr_acc = self._gsr_acc, 0.0
        for p in self.people.values():   # 귀띔한 곳에 닿았나
            tip = getattr(p, "gsr_tip", None)
            if tip and not p.bot and p.alive and dist(tip[0], tip[1], p.x, p.y) <= B["gsr.found_r"]:
                p.gsr_tip = None
                p.gsr_found = getattr(p, "gsr_found", 0) + 1
                p.say(f"정말 {tip[2]}이(가) 있다! 각설이 귀띔이 맞았다. 떠돌이 눈이 밝기도 하지.", "good")
        g = getattr(self, "gsr", None)
        if not self.jangnal_day():
            self.gsr = None
            return
        if not g or g["day"] != self.day_no:
            hs = self._gsr_humans()
            if not hs:
                return
            h = hs[0]
            g = self.gsr = {"x": h.x - 25.0, "y": h.y + 10.0, "day": self.day_no, "done": [], "who": None, "since": self.t, "sang": 0.0}
        who = self.people.get(g["who"]) if g["who"] else None
        if who is None or not who.alive or getattr(who, "gsr_day", -1) == self.day_no:
            who = self._gsr_pick(g)
            g["who"] = who.id if who else None
            g["since"] = self.t
            if not who:
                return
        if self.t - g["since"] > B["gsr.nag"]:
            if dist(who.x, who.y, g["x"], g["y"]) <= B["gsr.r"] * 2:
                who.say("각설이가 깡통을 탁 내려놓는다. \"에헤, 이 댁 인심 한번 고약하네! 품바 품바—\" 투덜대며 다른 데로 간다.", "info")
            g["done"].append(who.id)
            g["who"] = None
            return
        d = dist(who.x, who.y, g["x"], g["y"])
        if d > 2.5:
            k = min(1.0, B["gsr.speed"] * step / d)
            g["x"] += (who.x - g["x"]) * k
            g["y"] += (who.y - g["y"]) * k
        if self.t - g["sang"] > B["gsr.sing_gap"] and d < 12.0:   # 재미 시험: 25초마다 같은 노래 → 따라다니는 4분에 10번 도배
            g["sang"] = self.t
            n = g["songs"] = g.get("songs", 0) + 1
            who.say(f"각설이가 졸졸 따라오며 깡통을 두드린다. {SONGS[0]} 먹을 걸 하나 건네 볼까?" if n == 1 else f"각설이가 깡통을 두드리며 또 한 자락. {SONGS[(n - 1) % len(SONGS)]}", "info")

    def gsr_view(self, p):
        """[x, y, 오늘 줬나, 줄 먹을거리 있나, 곁인가] 또는 None. 귀띔은 gsrT."""
        if p is None or p.bot:
            return None
        g = getattr(self, "gsr", None)
        if not g or g["day"] != self.day_no or not self.jangnal_day() or dist(g["x"], g["y"], p.x, p.y) > 300:
            return None
        return [round(g["x"], 1), round(g["y"], 1), 1 if getattr(p, "gsr_day", -1) == self.day_no else 0,
                1 if self._gsr_food(p) else 0, 1 if dist(g["x"], g["y"], p.x, p.y) <= B["gsr.r"] else 0]
