"""소금 바위 (육백열넷째 장 "소금 바위").

- 사슴은 짠 것을 좋아한다. 소금 놓기(slk_put): 바깥(지붕 밑 아님, 물 아님) 너럭바위에 소금 1을 놓아 둔다 (한 사람 한 곳).
- 해 질 녘(slk_dusk: DAY_LEN−B["slk.before"] ~ DAY_LEN+B["slk.after"])이면 B["slk.pull"]m 안 사슴이
  B["slk.n"]마리까지 소금 냄새를 맡고 걸어온다 (animals 걷기, slk_wander). 소금을 핥는 동안은 덜 놀란다
  (알아채는 거리 ×B["slk.calm"], slk_notice) — 활·창으로 잡기 좋은 때.
- 사슴 구경(_step_sogeum): 소금을 핥는 사슴 B["slk.see"]m 안에서 하루 한 번 — 기쁨, 고향 생각이 덜하다.
  처음이면 마을 이야기에 남는다.
- 해 질 녘이 지나면 사슴이 다녀간 소금은 다 핥아 먹고 없다. 안 왔으면 그대로 남는다.
- 기록: slk_puts, slk_deer(사슴이 다녀간 번), slk_watch, slk_watch_day. 놓은 소금(w.slk_salts)은 저장 안 함.
"""
from ..config import B
from ..terrain import DAY_LEN, WATER, dist

SALT = "소금"


class SogeumSystem:
    COMMANDS = {"slk_put": ("_cmd_slk_put", True)}

    def _slk(self):
        d = self.__dict__.get("slk_salts")
        if d is None:
            d = self.slk_salts = {}
        return d

    def slk_dusk(self):
        return DAY_LEN - B["slk.before"] <= self.tod <= DAY_LEN + B["slk.after"]

    def _cmd_slk_put(self, p, msg):
        if not p.has(SALT):
            return p.say("소금이 있어야 한다. 소금 흙을 토기에 졸이자.") or True
        if p.id in self._slk():
            return p.say("소금은 이미 놓아 두었다. 해 질 녘에 사슴이 오나 지켜보자.") or True
        if self.in_shelter(p.x, p.y) or self.cell(p.x, p.y) == WATER:
            return p.say("사슴이 올 만한 바깥 너럭바위에 놓자.") or True
        p.take(SALT, 1)
        self._slk()[p.id] = {"x": round(p.x, 1), "y": round(p.y + 1.0, 1), "came": 0}
        p.slk_puts = getattr(p, "slk_puts", 0) + 1
        p.say("너럭바위에 소금을 한 줌 소복이 놓았다. 해 질 녘이면 짠 냄새를 맡고 사슴이 올 거다. 멀찍이서 숨죽이고 보자.", "good")
        return True

    def _slk_target(self, a):
        to = getattr(a, "slk_to", None)
        if to is None:
            return None
        s = self._slk().get(to)
        return (s["x"], s["y"]) if s else None

    def slk_wander(self, a):
        """animals: 해 질 녘 소금 냄새 맡은 사슴이 걸어갈 곳 (없으면 None)."""
        if a.kind != "deer" or not self.slk_dusk():
            return None
        return self._slk_target(a)

    def slk_notice(self, a, p):
        if a.kind != "deer" or not self.slk_dusk():
            return 1.0
        tg = self._slk_target(a)
        return B["slk.calm"] if tg and dist(a.x, a.y, tg[0], tg[1]) <= 2.0 else 1.0

    def _step_sogeum(self, dt):
        self._slk_acc = getattr(self, "_slk_acc", 0.0) + dt
        if self._slk_acc < 2.0:
            return
        self._slk_acc = 0.0
        salts = self._slk()
        dusk = self.slk_dusk()
        if not dusk:
            if getattr(self, "_slk_was_dusk", False):   # 해 질 녘이 막 지났다
                self._slk_was_dusk = False
                for a in self.animals.values():
                    a.slk_to = None
                for pid, s in list(salts.items()):
                    if s["came"]:
                        del salts[pid]
                        o = self.people.get(pid)
                        if o and o.alive and not o.bot:
                            o.say("놓아 둔 소금은 사슴이 말끔히 핥아 먹고 갔다. 바위가 반들반들하다.")
            return
        self._slk_was_dusk = True
        if not salts:
            return
        taken = {}
        for a in self.animals.values():
            if getattr(a, "slk_to", None) in salts and a.hp > 0:
                taken[a.slk_to] = taken.get(a.slk_to, 0) + 1
        for pid, s in salts.items():
            need = int(B["slk.n"]) - taken.get(pid, 0)
            if need > 0:
                cands = sorted((dist(a.x, a.y, s["x"], s["y"]), a.id) for a in self.animals.values()
                               if a.kind == "deer" and a.hp > 0 and getattr(a, "slk_to", None) is None
                               and dist(a.x, a.y, s["x"], s["y"]) <= B["slk.pull"])
                for _, aid in cands[:need]:
                    self.animals[aid].slk_to = pid
            licking = [a for a in self.animals.values() if getattr(a, "slk_to", None) == pid and a.hp > 0
                       and dist(a.x, a.y, s["x"], s["y"]) <= 2.0]
            if not licking:
                continue
            if not s["came"]:
                s["came"] = 1
                o = self.people.get(pid)
                if o:
                    o.slk_deer = getattr(o, "slk_deer", 0) + 1
            for p in self.people.values():
                if p.bot or not p.alive or not p.present or getattr(p, "slk_watch_day", None) == self.day_no:
                    continue
                if min(dist(a.x, a.y, p.x, p.y) for a in licking) > B["slk.see"]:
                    continue
                p.slk_watch_day = self.day_no
                p.slk_watch = getattr(p, "slk_watch", 0) + 1
                p.joy = max(getattr(p, "joy", 0.0), B["slk.joy"])
                self._hyang_add(p, -B["slk.hyang"])
                p.say("노을 속에 사슴이 고개를 숙이고 소금을 핥는다. 할짝할짝... 숨을 죽이고 보았다. 출근길 지하철에선 볼 수 없던 것.", "good")
                if p.slk_watch == 1:
                    self.chr_add(f"{p.name}이(가) 해 질 녘 소금 바위에서 사슴을 보았다")

    def slk_view(self, p):
        """{s: [x,y,다녀감] 내 소금(없으면 None), dusk: 해 질 녘, can: 소금 놓을 수 있음, all: [[x,y]…] 40m 안 소금}."""
        if p.bot:
            return None
        salts = self._slk()
        mine = salts.get(p.id)
        can = 1 if p.has(SALT) and mine is None else 0
        allv = [[s["x"], s["y"]] for s in salts.values() if dist(s["x"], s["y"], p.x, p.y) <= 40]
        if not mine and not can and not allv:
            return None
        return {"s": [mine["x"], mine["y"], mine["came"]] if mine else None, "dusk": 1 if self.slk_dusk() else 0, "can": can, "all": allv}
