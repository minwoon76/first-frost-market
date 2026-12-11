"""스라소니 (사백서른둘째 장 "스라소니").

- 겨울 숲. 어스름(어둠 ≥ B["lynx.dark"])에 혼자 나무 곁(B["lynx.tree"]m)을 지나는 사람을 스라소니가 나뭇가지 위에서 노린다
  (안전한 곳(불·집·울타리·횃불·무리·열차 칸)이 아니고, 곁 B["lynx.alone"]m 안에 다른 사람이 없을 때, 초당 B["lynx.chance"]).
- 노리면 먼저 기척이 난다: "나뭇가지 위에서 노란 눈이 번뜩인다" (view lynxWarn [x, y, 남은 초]). B["lynx.wait"]초 뒤 덮친다.
  · 그 사이 B["lynx.flee"]m 넘게 물러나거나, 횃불을 붙이거나, 불·집·무리 곁으로 가면 스라소니는 나무 위로 사라진다 (lynx_escaped).
  · 아니면 덮친다: 창·도끼(combat._weapon)를 들었으면 B["lynx.fight"] 확률로 맞서 쫓고, 그중 B["lynx.kill"] 확률로 찔러 잡는다
    (스라소니 가죽 1, lynx_killed). 맞서지 못하면 체력 B["lynx.dmg"]을 할퀴고, 가방에 생고기가 있으면 하나 물고 달아난다 (lynx_robbed).
- 스라소니 가죽: 보부상·가판에서 비싸다. 스라소니 털모자(가죽 1 + 끈 1, 뼈바늘): 머리에 쓰면 추위 × B["lynx.hat"] (weather_cold).
- 기록: lynx_seen, lynx_escaped, lynx_hurt, lynx_robbed, lynx_killed.
"""
from ..config import B
from ..terrain import dist

PELT = "스라소니 가죽"
HAT = "스라소니 털모자"


class SeurasoSystem:
    COMMANDS = {}

    def _lynx(self):
        lx = getattr(self, "lynx_ambush", None)
        if lx is None:
            lx = self.lynx_ambush = {}
        return lx

    def lynx_hat(self, p):
        return B["lynx.hat"] if p.has(HAT) else 1.0

    def lynx_alone(self, p):
        return not any(o is not p and o.alive and o.active and dist(o.x, o.y, p.x, p.y) < B["lynx.alone"] for o in self.people.values())

    def _step_seuraso(self, dt):
        self._lynx_acc = getattr(self, "_lynx_acc", 0.0) + dt
        if self._lynx_acc < 1.0:
            return
        step, self._lynx_acc = self._lynx_acc, 0.0
        amb = self._lynx()
        for pid, a in list(amb.items()):
            p = self.people.get(pid)
            if not p or not p.alive or not p.present:
                del amb[pid]
                continue
            if self.is_safe(p) or dist(p.x, p.y, a["x"], a["y"]) > B["lynx.flee"] + a["d0"]:
                del amb[pid]
                p._lynx_cd = self.t + B["lynx.rest"]
                p.lynx_escaped = getattr(p, "lynx_escaped", 0) + 1
                p.say("가지가 출렁하더니 노란 눈이 사라졌다. 스라소니가 물러났다.", "good")
                continue
            if self.t >= a["at"]:
                del amb[pid]
                p._lynx_cd = self.t + B["lynx.rest"]
                self._lynx_pounce(p)
        if self.season != "겨울" or self.dark < B["lynx.dark"]:
            return
        for p in self.people.values():
            if p.bot or not p.alive or not p.present or p.downed or p.id in amb or self.is_safe(p):
                continue
            if getattr(p, "waiting_train", False) or getattr(p, "_lynx_cd", 0.0) > self.t:
                continue
            near = self.res_near(p.x, p.y, B["lynx.tree"], kind="tree", need_amt=False)
            if not near or not self.lynx_alone(p):
                continue
            if self.rng.random() >= B["lynx.chance"] * step:
                continue
            tr = near[0][1]
            amb[p.id] = {"x": tr.x, "y": tr.y, "at": self.t + B["lynx.wait"], "d0": dist(p.x, p.y, tr.x, tr.y)}
            p.lynx_seen = getattr(p, "lynx_seen", 0) + 1
            p.say("나뭇가지 위에서 노란 눈 두 개가 번뜩인다! 스라소니다. 물러서거나 불을 들어라!", "danger")

    def _lynx_pounce(self, p):
        weapon = self._weapon(p)
        if weapon and self.rng.random() < B["lynx.fight"]:
            if self.rng.random() < B["lynx.kill"]:
                p.add(PELT, 1)
                p.lynx_killed = getattr(p, "lynx_killed", 0) + 1
                p.say(f"덮쳐 오는 스라소니를 {weapon}(으)로 받아냈다! 얼룩무늬 가죽이 탐스럽다.", "good")
                self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 스라소니를 잡았다.", p.x, p.y)
            else:
                p.lynx_escaped = getattr(p, "lynx_escaped", 0) + 1
                p.say(f"덮쳐 오는 스라소니에게 {weapon}을(를) 휘둘렀다. 스라소니가 으르렁대며 숲으로 달아났다.", "good")
            return
        p.hp -= B["lynx.dmg"]
        p.cause = "스라소니"
        p.lynx_hurt = getattr(p, "lynx_hurt", 0) + 1
        if p.inv.get("생고기"):
            p.take("생고기", 1)
            p.lynx_robbed = getattr(p, "lynx_robbed", 0) + 1
            p.say("스라소니가 덮쳐 어깨를 할퀴고, 가방의 생고기를 물고 숲으로 사라졌다!", "danger")
        else:
            p.say("스라소니가 덮쳐 어깨를 할퀴고 숲으로 사라졌다!", "danger")

    def lynx_warn(self, p):
        a = self._lynx().get(p.id)
        return [round(a["x"], 1), round(a["y"], 1), max(0, round(a["at"] - self.t, 1))] if a else None
