"""술래잡기 (사백아흔째 장 "술래잡기").

- 낮에 아는 주민이 곁(B["tag.r"]m)에 있으면 술래잡기를 연다 (tag_open). 연 사람이 처음 술래다.
  - 곁의 주민·사람이 모두 함께 뛴다 (w.tag, 저장 안 함). B["tag.time"]초 동안.
  - 술래가 다른 이에게 B["tag.touch"]m 안으로 닿으면 "잡았다!" — 잡힌 이가 술래가 된다.
    새 술래는 B["tag.freeze"]초 동안 열을 센다 (그사이 못 잡는다).
  - 주민 술래는 가장 가까운 이를 쫓고(뛴다), 술래 아닌 주민은 술래를 피해 걷는다 (bots.tag_maybe). 사람은 뛰면 따라잡는다.
- 끝나면 가장 많이 잡은 이가 이긴다 (조가비 B["tag.prize"]). 마지막 술래는 다 같이 놀린다. 함께 뛴 이는 모두 기쁨 B["tag.joy"]초.
- 기록: tag_plays, tag_catches, tag_wins, tag_last.

그림자밟기 (오백열째 장 "그림자밟기"): 맑은 낮에 tag_open{mode: "shadow"}. 몸이 아니라 그림자를 밟아야 잡힌다
(그림자 끝 B["gsb.touch"]m 안). 그림자는 해 반대쪽으로 눕는다: 아침엔 서쪽으로 길게, 한낮엔 북쪽으로 짧게(B["gsb.min"]m),
저녁엔 동쪽으로 길게(B["gsb.max"]m). 한낮엔 그림자가 발밑에 숨어 잡기 어렵다. 기록: gsb_plays, gsb_steps.
"""
import math

from ..config import B
from ..terrain import dist, DAY_LEN


class SullaeSystem:
    COMMANDS = {"tag_open": ("_cmd_tag_open", True)}

    def _tag(self):
        t = getattr(self, "tag", None)
        return t if t and self.t < t["end"] else None

    def tag_can(self, p):
        if self._tag() or self.dark > 0.3:
            return False
        if self.t < getattr(p, "tag_rest_until", 0.0):
            return False
        return any(o.bot and o.alive and o.active and not o.downed and o.id in p.known and dist(o.x, o.y, p.x, p.y) <= B["tag.r"]
                   for o in self.people.values())

    def gsb_vec(self):
        """해 반대쪽으로 누운 그림자 (x, y). 동 +x, 남 +y."""
        f = min(1.0, max(0.0, self.tod / DAY_LEN))
        th = math.pi * f
        ln = B["gsb.min"] + (B["gsb.max"] - B["gsb.min"]) * (1 - math.sin(th))
        return -math.cos(th) * ln, -math.sin(th) * ln

    def gsb_sunny(self):
        return self.dark < 0.2 and getattr(self, "weather", "clear") == "clear" and not self.is_night

    def gsb_can(self, p):
        return self.gsb_sunny() and self.tag_can(p)

    def tag_view(self):
        t = self._tag()
        if not t:
            return None
        sv = [round(v, 1) for v in self.gsb_vec()] if t.get("shadow") else None
        return [t["it"], max(0, int(t["end"] - self.t)), max(0.0, round(t["freeze"] - self.t, 1)), t["players"], sv]

    def _cmd_tag_open(self, p, msg):
        if self._tag():
            return p.say("벌써 술래잡기가 한창이다.")
        if self.dark > 0.3:
            return p.say("어두우면 술래잡기를 못 한다.")
        near = [o for o in self.people.values() if o is not p and o.alive and o.active and not o.downed
                and dist(o.x, o.y, p.x, p.y) <= B["tag.r"] and (o.bot is None or o.id in p.known)]
        if not any(o.bot for o in near):
            return p.say("함께 뛸 이웃이 곁에 없다.")
        shadow = msg.get("mode") == "shadow"
        if shadow and not self.gsb_sunny():
            return p.say("해가 안 나서 그림자가 없다. 맑은 낮에 하자.")
        players = [p.id] + [o.id for o in near]
        self.tag = {"host": p.id, "it": p.id, "players": players, "end": self.t + B["tag.time"], "freeze": self.t + B["tag.freeze"],
                    "catches": {}, "x": p.x, "y": p.y, "shadow": shadow}
        for pid in players:
            o = self.people.get(pid)
            if o:
                o.tag_plays = getattr(o, "tag_plays", 0) + 1
                if shadow:
                    o.gsb_plays = getattr(o, "gsb_plays", 0) + 1
        p.tag_rest_until = self.t + B["tag.time"] + B["tag.rest"]
        names = ", ".join(self.people[i].name for i in players[1:4])
        self.broadcast(f"{p.name}이(가) 술래잡기를 열었다! 함께: {names}. 술래는 {p.name}. 하나, 둘, 셋...", "info", p.x, p.y, 40)
        if shadow:
            sx, sy = self.gsb_vec()
            side = ("동" if sx > 0.5 else "서" if sx < -0.5 else "") + ("쪽" if abs(sx) > 0.5 else "북쪽")
            p.say(f"그림자밟기! 내가 술래다. 몸 말고 그림자를 밟아야 한다. 지금 그림자는 {side}으로 {math.hypot(sx, sy):.0f}m. ({int(B['tag.time'])}초)", "good")
            return True
        p.say(f"내가 술래다! 셋을 세고 쫓자. ({int(B['tag.time'])}초)", "good")
        return True

    def _step_sullae(self, dt):
        t = getattr(self, "tag", None)
        if not t:
            return
        if self.t >= t["end"]:
            self._tag_end(t)
            self.tag = None
            return
        it = self.people.get(t["it"])
        if not it or not it.alive:
            self.tag = None
            return
        if self.t < t["freeze"]:
            return
        for pid in t["players"]:
            if pid == it.id:
                continue
            o = self.people.get(pid)
            if not o or not o.alive:
                continue
            if t.get("shadow"):
                sx, sy = self.gsb_vec()
                if dist(o.x + sx, o.y + sy, it.x, it.y) > B["gsb.touch"]:
                    continue
                it.gsb_steps = getattr(it, "gsb_steps", 0) + 1
            elif dist(o.x, o.y, it.x, it.y) > B["tag.touch"]:
                continue
            t["catches"][str(it.id)] = t["catches"].get(str(it.id), 0) + 1
            it.tag_catches = getattr(it, "tag_catches", 0) + 1
            t["it"] = o.id
            t["freeze"] = self.t + B["tag.freeze"]
            self.broadcast(f"\"{'그림자 밟았다!' if t.get('shadow') else '잡았다!'}\" {it.name}이(가) {o.name}을(를) 잡았다. 이제 {o.name}이(가) 술래!", "info", o.x, o.y, 40)
            break

    def _tag_end(self, t):
        cs = t["catches"]
        best = max(cs.items(), key=lambda kv: kv[1]) if cs else None
        last = self.people.get(t["it"])
        if last:
            last.tag_last = getattr(last, "tag_last", 0) + 1
        for pid in t["players"]:
            o = self.people.get(pid)
            if not o or not o.alive:
                continue
            o.joy = max(getattr(o, "joy", 0.0), B["tag.joy"])
            if hasattr(self, "lonely_ease") and not o.bot:
                self.lonely_ease(o, 10)
            if o.bot and isinstance(getattr(o.bot, "listen_to", None), int) and o.bot.listen_to == t["host"]:
                o.bot.listen_to = None
        msg = "술래잡기 끝! 다들 숨이 턱에 차도록 웃었다."
        if best:
            w = self.people.get(int(best[0]))
            if w:
                w.tag_wins = getattr(w, "tag_wins", 0) + 1
                n = int(B["tag.prize"])
                if n > 0 and not w.bot:
                    w.inv["조가비"] = w.inv.get("조가비", 0) + n
                msg += f" 가장 많이 잡은 {w.name}({best[1]}번)" + (f"이(가) 조가비 {n}개를 받는다." if n > 0 and not w.bot else "이(가) 으스댄다.")
        if last:
            msg += f" 마지막 술래 {last.name}은(는) 다 같이 놀린다. \"술래래요~\""
        self.broadcast(msg, "good", t["x"], t["y"], 60)
