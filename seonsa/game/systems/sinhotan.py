"""신호탄 (사백다섯째 장 "신호탄").

- 신호탄(레시피, 화약 1 + 한지 1 + 대나무 1 → 2, after 화약): 대통 밑에 화약을 다지고, 위에 붉은 불꽃 가루를 한지로 싸 얹는다.
  출근길 철길 공사장에서 보던 빨간 비상 신호 불꽃.
- 쏘기(use "신호탄"): 불 곁(3m)·횃불·라이터가 있어야 심지에 붙는다 (폭죽과 같다).
  피융- 하늘 높이 붉은 불덩이가 떠서 B["flr.dur"]초 동안 천천히 내려오며 탄다:
  · 그 아래 B["flr.r"]m 안 호랑이는 타는 동안 계속 눈부셔 달아난다 (B["flr.flee"]초씩 다시 놀란다).
  · B["flr.see"]m 안 사람에게 "어느 쪽 몇 m에 신호탄" 위험 알림이 뜬다 (어디서 도움을 청하는지 안다).
  · B["flr.help"]m 안 일 없는 주민(도둑·다친 이 빼고)은 밤에도 쏜 사람 곁으로 달려온다 (bots.listen_maybe ← flr_until).
- 기록: flr_made, flr_fired, flr_came(달려온 주민 수), flr_scares(쫓은 호랑이), flr_seen(남의 신호탄을 본 수).
"""
from types import SimpleNamespace

from ..config import B
from ..terrain import dist
from .tower import direction

FLARE = "신호탄"


class SinhotanSystem:
    COMMANDS = {}

    def flr_made(self, p, name):
        if name != FLARE:
            return
        p.flr_made = getattr(p, "flr_made", 0) + 1
        if p.flr_made <= 1 and not p.bot:
            p.say("대통 밑에 화약을 꾹꾹 다지고 붉은 불꽃 가루를 한지로 싸 얹었다. 철길 공사장의 빨간 비상 불꽃이 떠오른다. 위급할 때 하늘에 쏘자.", "good")

    def _flr_list(self):
        fl = getattr(self, "flares", None)
        if fl is None:
            fl = self.flares = []
        return fl

    def flare_fire(self, p):
        """items._use "신호탄"."""
        if not p.has(FLARE):
            return
        if not self._hy_can_light(p):
            return p.say("심지에 붙일 불이 없다. 불 곁이나 횃불·라이터가 있어야 쏜다.")
        p.take(FLARE)
        p.flr_fired = getattr(p, "flr_fired", 0) + 1
        dur = B["flr.dur"]
        self._flr_list().append({"x": p.x, "y": p.y, "until": self.t + dur, "by": p.id, "dur": dur})
        p.flr_until = self.t + B["flr.secs"]
        self.broadcast("", "sound", p.x, p.y, B["flr.see"] * 0.5, snd="whistle")
        scared = self._flr_scare(p.x, p.y, p)
        came = 0
        for o in self.people.values():
            if o is p or not o.alive or not o.present:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d > B["flr.see"]:
                continue
            o.flr_seen = getattr(o, "flr_seen", 0) + 1
            if not o.bot:
                o.out.append({"k": "danger", "m": f"{direction(p.x - o.x, p.y - o.y)}쪽 {int(d)}m 하늘에 붉은 신호탄이 떴다! {self.label_for(o, p)}이(가) 도움을 청한다.", "x": p.x, "y": p.y})
            elif d <= B["flr.help"] and o.active and o.bot.role != "thief" and not o.action and not o.downed:
                o.bot.listen_to = p.id
                came += 1
        p.flr_came = getattr(p, "flr_came", 0) + came
        note = f" 이웃 {came}명이 불빛을 보고 달려온다." if came else " 불빛을 본 이웃이 없다."
        if scared:
            note += " 눈부신 붉은 빛에 호랑이가 꽁무니를 뺀다!"
        p.say(f"피융-! 붉은 불덩이가 하늘 높이 솟아 천천히 내려온다.{note}", "good")
        return True

    def _flr_scare(self, x, y, p):
        n, src = 0, SimpleNamespace(x=x, y=y)
        for tg in list(self.tigers.values()):
            if tg.state != "trapped" and dist(tg.x, tg.y, x, y) <= B["flr.r"]:
                self._tiger_flee(tg, src, B["flr.flee"])
                n += 1
        if n and p is not None:
            p.flr_scares = getattr(p, "flr_scares", 0) + n
        return n

    def _step_sinhotan(self, dt):
        fl = getattr(self, "flares", None)
        if not fl:
            return
        self._flr_acc = getattr(self, "_flr_acc", 0.0) + dt
        if self._flr_acc < 2.0:
            return
        self._flr_acc = 0.0
        self.flares = [f for f in fl if f["until"] > self.t]
        for f in self.flares:
            self._flr_scare(f["x"], f["y"], self.people.get(f["by"]))

    def flr_view(self, viewer):
        out = []
        for f in getattr(self, "flares", None) or []:
            left = f["until"] - self.t
            if left > 0 and dist(f["x"], f["y"], viewer.x, viewer.y) <= B["flr.see"]:
                out.append([round(f["x"], 1), round(f["y"], 1), round(left), round(f["dur"])])
        return out
