"""종기 (팔백쉰째 장 "종기").

- 다친 몸(체력이 줄어든 때)이 씻지 않은 채면(lice_clean 아님) B["jgi.p"] 확률로 살갗에 종기가 솟는다 (p.jgi = [곪은 정도 0~100, 고약 붙인 끝 시각, 이웃이 봤나]).
  B["jgi.secs"]초에 걸쳐 빨갛게 부어오르며 곪는다. 씻은 몸이면 반만큼 느리게 곪는다.
  욱신거려 채집이 B["jgi.slow"]배 느리다. 다 곪았는데(100) 그냥 두면 열이 올라 체력이 조금씩 준다 (분마다 B["jgi.drain"]).
- 다스리기:
  · 고약 붙이기(jgi_salve, 고약 1): 한지에 편 까만 고약이 B["jgi.salve_secs"]초 만에 고름과 근을 쏙 빨아낸다 → 낫는다.
  · 짜기(jgi_squeeze): B["jgi.ripe"] 넘게 곪았을 때만. 씻은 손이면 아얏! 체력 -B["jgi.pain"] 하고 낫는다.
    덜 곪았거나 손이 더러우면 덧나서 더 붓고(곪은 정도 B["jgi.worse"]로) 체력도 준다.
- 곁(4m) 주민이 처음 보면 "얼굴에 웬 종기가? 고약 붙여!" 하고 한마디 한다.
- 기록: jgi_n, jgi_salved, jgi_squeezed, jgi_worse.
"""
import random

from ..config import B
from ..terrain import dist

SALVE = "고약"


class JonggiSystem:
    COMMANDS = {"jgi_salve": ("_cmd_jgi_salve", True), "jgi_squeeze": ("_cmd_jgi_squeeze", True)}

    def _jgi_rng(self):
        r = getattr(self, "_jgi_r", None)
        if r is None:
            r = self._jgi_r = random.Random(850)
        return r

    def jgi_on(self, p):
        return bool(getattr(p, "jgi", None))

    def jgi_slow(self, p):
        return B["jgi.slow"] if getattr(p, "jgi", None) else 1.0

    def _jgi_cure(self, p, how):
        p.jgi = None
        if how == "salve":
            p.jgi_salved = getattr(p, "jgi_salved", 0) + 1
            p.say("고약을 떼어 내니 노란 근이 쏙 딸려 나왔다! 욱신거림이 씻은 듯 가셨다.", "good")
        else:
            p.jgi_squeezed = getattr(p, "jgi_squeezed", 0) + 1

    def _cmd_jgi_salve(self, p, msg):
        g = getattr(p, "jgi", None)
        if not g:
            return p.say("고약 붙일 종기가 없다.") or True
        if g[1]:
            return p.say("고약이 벌써 붙어 있다. 고름을 빨아낼 때까지 기다리자.") or True
        if not p.inv.get(SALVE):
            return p.say("고약이 없다. 송진을 들기름에 녹여 졸이자.") or True
        p.take(SALVE, 1)
        g[1] = self.t + B["jgi.salve_secs"]
        p.say("한지에 까만 고약을 펴서 종기에 척 붙였다. 화끈하다. 곧 고름을 빨아낼 것이다.", "info")
        return True

    def _cmd_jgi_squeeze(self, p, msg):
        g = getattr(p, "jgi", None)
        if not g:
            return p.say("짤 종기가 없다.") or True
        clean = self.lice_clean(p)
        if g[0] < B["jgi.ripe"] or not clean:
            g[0] = max(g[0], B["jgi.worse"])
            p.hp = max(1.0, p.hp - B["jgi.pain"])
            p.jgi_worse = getattr(p, "jgi_worse", 0) + 1
            why = "아직 덜 곪았는데" if g[0] < B["jgi.ripe"] and clean else "더러운 손으로"
            p.say(f"{why} 억지로 짰더니 덧났다! 더 벌겋게 부어오른다. 고약을 붙이거나, 씻고 다 곪을 때 짜자.", "warn")
            return True
        p.hp = max(1.0, p.hp - B["jgi.pain"])
        self._jgi_cure(p, "squeeze")
        p.say("씻은 손으로 꾹— 아얏!! 누런 고름이 톡 터져 나왔다. 아프지만 시원하다.", "good")
        return True

    def _step_jonggi(self, dt):
        self._jgi_acc = getattr(self, "_jgi_acc", 0.0) + dt
        if self._jgi_acc < 2.0:
            return
        step, self._jgi_acc = self._jgi_acc, 0.0
        rng = self._jgi_rng()
        for p in self.people.values():
            if p.bot or not p.alive:
                continue
            hp0 = getattr(p, "_jgi_hp", None)
            p._jgi_hp = p.hp
            g = getattr(p, "jgi", None)
            if not g:
                if hp0 is not None and p.hp < hp0 - 2.0 and p.connected and not self.lice_clean(p) and rng.random() < B["jgi.p"]:
                    p.jgi = [0.0, 0.0, 0]
                    p.jgi_n = getattr(p, "jgi_n", 0) + 1
                    p.say("다친 데가 덧났는지 살갗이 빨갛게 부어오른다. 종기가 나려나 보다. 씻어 두고, 고약이 있으면 붙이자.", "warn")
                continue
            if g[1]:
                if self.t >= g[1]:
                    self._jgi_cure(p, "salve")
                continue
            rate = 100.0 / max(1.0, B["jgi.secs"]) * (0.5 if self.lice_clean(p) else 1.0)
            was = g[0]
            g[0] = min(100.0, g[0] + rate * step)
            if was < B["jgi.ripe"] <= g[0]:
                p.say("종기가 노랗게 곪아 올랐다. 욱신욱신. 씻은 손으로 짜거나 고약을 붙이자.", "info")
            if g[0] >= 100.0:
                p.hp = max(1.0, p.hp - B["jgi.drain"] * step / 60.0)
                p._jgi_hp = p.hp
            if not g[2]:
                for o in self.people.values():
                    if o.bot and o.alive and not o.downed and dist(o.x, o.y, p.x, p.y) <= 4.0:
                        g[2] = 1
                        p.say(f"{self.label_for(p, o)}이(가) 얼굴을 찌푸린다. \"아이고, 웬 종기여? 덧나기 전에 고약 붙여. 함부로 짜면 큰일 나!\"", "info")
                        break

    def jgi_view(self, p):
        """[곪은 정도, 다 곪았나, 고약 붙였나, 씻은 몸인가, 고약 가졌나]"""
        if p is None or p.bot:
            return None
        g = getattr(p, "jgi", None)
        if not g:
            return None
        return [int(g[0]), 1 if g[0] >= B["jgi.ripe"] else 0, 1 if g[1] else 0, 1 if self.lice_clean(p) else 0, p.inv.get(SALVE, 0)]
