"""길 안내 (오백마흔다섯째 장 "길 안내").

- 낮에 곁(B["gil.r"]m)의 아는 주민이 하루 한 번쯤 길을 묻는다 (_step_gilannae 10초마다 B["gil.chance"]):
  "○○ 가려면 어느 쪽이야?" ○○ 는 내게서 B["gil.near"]~B["gil.far"]m 떨어진 이름 난 땅(땅 이름, 484장)·열차 칸·누군가의 집이나 세운 것.
- 여덟 방위 가운데 하나로 일러 준다 (gil_tell{d}: 0 동, 1 남동, 2 남, 3 남서, 4 서, 5 북서, 6 북, 7 북동). 모르면 "잘 몰라" (d=-1).
  · 참 방위와 22.5° 안: 딱 맞다. 정 +1 (멀리 B["gil.wow"]m 넘으면 +2), 기쁨.
  · 67.5° 안: 대충 맞다. 주민이 고개를 갸웃하며 간다 (아무 일 없음).
  · 그보다 틀리면: "고마워!" 하고 가지만 B["gil.late"]초 뒤 돌아와 "엉뚱한 데로 갔잖아!" 앙금 +1 (memory_bad).
  · "잘 몰라" 는 아무 일 없다 (솔직한 게 낫다).
- B["gil.wait"]초 안에 안 일러 주면 다른 이에게 묻는다.
- 기록: gil_day, gil_right, gil_wrong, gil_far(가장 먼 맞힌 길).
"""
import math

from ..config import B
from ..terrain import WRECK, dist

DIRS = ("동쪽", "남동쪽", "남쪽", "남서쪽", "서쪽", "북서쪽", "북쪽", "북동쪽")


class GilannaeSystem:
    COMMANDS = {"gil_tell": ("_cmd_gil_tell", True)}

    def _gil_targets(self, p):
        out = []
        for v in (getattr(self, "places", None) or {}).values():
            out.append((v["name"], v["x"], v["y"]))
        out.append(("열차 칸", WRECK[0], WRECK[1]))
        for s in self.structs.values():
            o = self.people.get(s.owner)
            out.append((f"{o.name}네 {s.kind}" if o else s.kind, s.x, s.y))
        return [t for t in out if B["gil.near"] <= dist(t[1], t[2], p.x, p.y) <= B["gil.far"]]

    def _step_gilannae(self, dt):
        self._gil_t = getattr(self, "_gil_t", 0.0) + dt
        if self._gil_t < 10.0:
            return
        self._gil_t = 0.0
        for p in self.people.values():
            if p.bot or not p.alive or not p.active:
                continue
            for d in list(getattr(p, "gil_due", None) or []):   # 틀린 길로 간 주민이 돌아온다
                if self.t >= d[0]:
                    p.gil_due.remove(d)
                    o = self.people.get(d[1])
                    if o and o.bot and o.alive:
                        o.bot.memory_bad[p.id] = o.bot.memory_bad.get(p.id, 0) + 1
                        p.say(f"{o.name}: \"{d[2]} 간다고 반나절을 헤맸잖아! 엉뚱한 데로 일러 주면 어떡해.\" (앙금이 남았다)", "warn")
            g = getattr(p, "gil", None)
            if g and self.t > g["until"]:
                p.gil = None
                p.say(f"{g['bname']}이(가) 대답을 못 듣고 다른 이에게 길을 물으러 갔다.", "info")
                continue
            if g or self.is_night or getattr(p, "gil_day", None) == self.day_no or self.rng.random() >= B["gil.chance"]:
                continue
            bots = [o for o in self.people.values() if o.bot and o.alive and o.active and not o.downed and o.id in p.known
                    and dist(o.x, o.y, p.x, p.y) <= B["gil.r"]]
            ts = self._gil_targets(p)
            if not bots or not ts:
                continue
            o = self.rng.choice(bots)
            t = self.rng.choice(ts)
            p.gil_day = self.day_no
            p.gil = {"bot": o.id, "bname": o.name, "name": t[0], "x": t[1], "y": t[2], "until": self.t + B["gil.wait"]}
            p.say(f"{o.name}: \"저기, {t[0]} 가려면 어느 쪽이야?\"", "info")

    def _cmd_gil_tell(self, p, msg):
        g = getattr(p, "gil", None)
        if not g:
            return p.say("아무도 길을 묻지 않았다.") or True
        p.gil = None
        o = self.people.get(g["bot"])
        try:
            d = int(msg.get("d", -1))
        except (TypeError, ValueError):
            d = -1
        if d < 0 or d > 7:
            p.say(f"\"글쎄, 잘 모르겠어.\" — {g['bname']}: \"그래, 딴 사람한테 물어볼게.\"", "info")
            return True
        far = dist(g["x"], g["y"], p.x, p.y)
        true = math.degrees(math.atan2(g["y"] - p.y, g["x"] - p.x)) % 360   # 0 = 동, 90 = 남 (y 아래로)
        off = abs((true - d * 45 + 180) % 360 - 180)
        if off <= 22.5:
            p.gil_right = getattr(p, "gil_right", 0) + 1
            p.gil_far = max(getattr(p, "gil_far", 0), int(far))
            if o and o.bot:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + (2 if far >= B["gil.wow"] else 1)
            p.joy = max(getattr(p, "joy", 0.0), B["gil.joy"])
            p.say(f"\"{DIRS[d]}으로 {int(far)}m쯤 가면 {g['name']}이야.\" — {g['bname']}: \"고마워! 덕분에 안 헤매겠다.\"", "good")
        elif off <= 67.5:
            p.say(f"\"{DIRS[d]}으로 가 봐.\" — {g['bname']}이(가) 고개를 갸웃하며 간다. (대충 그쪽이긴 하다)", "info")
        else:
            p.gil_wrong = getattr(p, "gil_wrong", 0) + 1
            due = list(getattr(p, "gil_due", None) or [])
            due.append([self.t + B["gil.late"], g["bot"], g["name"]])
            p.gil_due = due
            p.say(f"\"{DIRS[d]}으로 가 봐.\" — {g['bname']}: \"고마워!\" 하고 떠났다… 그쪽이 맞나?", "info")
        return True

    def gil_view(self, p):
        g = getattr(p, "gil", None)
        if p.bot or not g:
            return None
        return [g["bot"], g["bname"], g["name"], round(g["x"], 1), round(g["y"], 1), max(0, round(g["until"] - self.t))]
