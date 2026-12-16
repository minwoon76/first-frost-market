"""거미줄 (삼백두째 장 "거미줄").

- "거미가 줄을 치면 날이 갠다." 비 안 오는 철(겨울 빼고) 맑은 날 아침(하루 앞 B["web.dawn"])에, 이 맑음이 아직
  B["web.clear_min"]초 넘게 이어질 때면 사람 곁(B["web.near"]m) 나무·덤불 사이에 이슬 맺힌 거미줄이 걸린다 (p.web).
  개미 떼(301장)가 비를 먼저 알린다면 거미줄은 맑음을 먼저 알린다.
- 거미줄 살피기(명령 web_look, 곁 B["web.reach"]m): 오늘 얼마나 맑을지 안다 (기록 web_looks). 처음 살피면 막대에 감아
  **거미줄** 하나를 걷어 온다 (나무마다 하루 한 번).
- 거미줄은 매미채에 감는다: 가방에 거미줄이 있으면 매미 잡기가 B["web.net"]만큼 잘 되고(하나 쓴다),
  찢어질 매미채는 거미줄로 기워 다시 쓴다 (web_mends).
- 기록: web_looks, web_taken, web_nets, web_mends.
"""
from ..config import B
from ..terrain import CYCLE, dist

WEB = "거미줄"


class GeomiSystem:
    COMMANDS = {"web_look": ("_cmd_web_look", True)}

    def web_time(self):
        return (self.season != "겨울" and self.weather == "clear" and not getattr(self, "_ant_pending", False)
                and self.tod < CYCLE * B["web.dawn"] and self.weather_until - self.t >= B["web.clear_min"])

    def _step_geomi(self, dt):
        acc = getattr(self, "_web_acc", 0.0) + dt
        if acc < 3.0:
            self._web_acc = acc
            return
        self._web_acc = 0.0
        on = self.web_time()
        for p in self.people.values():
            w = getattr(p, "web", None)
            if not on:
                if w:
                    p.web = None
                continue
            if p.bot or not p.alive or not p.present:
                continue
            if w and dist(w["x"], w["y"], p.x, p.y) < B["web.near"] * 3:
                continue
            took = getattr(p, "_web_day", None)
            if not took or took.get("_d") != self.day_no:
                took = p._web_day = {"_d": self.day_no}
            best = None
            for kind in ("bush", "tree"):
                for d, r in self.res_near(p.x, p.y, B["web.near"], kind, need_amt=False):
                    if r.id not in took and (best is None or d < best[0]):
                        best = (d, r)
            if best:
                r = best[1]
                p.web = {"rid": r.id, "x": round(r.x + 0.6, 1), "y": round(r.y + 0.3, 1), "seen": False}

    def _cmd_web_look(self, p, msg):
        w = getattr(p, "web", None)
        if not w or not self.web_time():
            return p.say("거미줄이 보이지 않는다.")
        if dist(w["x"], w["y"], p.x, p.y) > B["web.reach"]:
            return p.say("더 가까이 가서 살피자.")
        p.web_looks = getattr(p, "web_looks", 0) + 1
        hrs = max(1, int((self.weather_until - self.t) / (CYCLE / 24.0)))
        took = getattr(p, "_web_day", None) or {}
        note = ""
        if not w.get("seen") and w["rid"] not in took:
            took[w["rid"]] = 1
            p._web_day = took if took.get("_d") == self.day_no else {"_d": self.day_no, w["rid"]: 1}
            if p.add(WEB, 1):
                p.web_taken = getattr(p, "web_taken", 0) + 1
                p.out.append({"k": "got", "m": f"+{WEB} 1", "item": WEB})
                note = " 막대에 살살 감아 거미줄 한 타래를 걷었다. 매미채 고리에 감으면 끈끈하다."
        w["seen"] = True
        p.say(f"이슬 맺힌 거미줄이 아침 햇살에 반짝인다. 거미가 줄을 치면 날이 갠다: 앞으로 {hrs}시간 남짓 비가 없겠다. 널 것은 널고 먼 길은 오늘 가자." + note, "good")
        return True

    def web_net(self, p):
        """maemi._finish_maemi: 매미 잡을 확률에 더할 몫 (거미줄 하나를 쓴다)."""
        if p.take(WEB, 1):
            p.web_nets = getattr(p, "web_nets", 0) + 1
            return B["web.net"]
        return 0.0

    def web_mend(self, p):
        """매미채가 찢어질 때: 거미줄이 있으면 기워 쓴다."""
        if p.take(WEB, 1):
            p.web_mends = getattr(p, "web_mends", 0) + 1
            p.say("매미채 고리가 찢어질 뻔했다. 거미줄을 감아 기웠다.", "good")
            return True
        return False
