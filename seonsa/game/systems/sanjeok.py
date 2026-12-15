"""산적 (사백서른아홉째 장 "산적").

- 조가비를 B["bdt.min"]개 넘게 지니고 집·불에서 B["bdt.far"]m 넘게 떨어진 들판을 혼자(B["bdt.alone"]m 안에 아무도 없이) 걸으면
  초당 B["bdt.chance"] 확률로 복면 쓴 산적이 덤불에서 나와 길을 막는다 ("가진 거 다 내놔!"). 밤엔 나오지 않는다.
  파출소(B["bdt.pol"]m 안)가 있는 곳엔 얼씬도 않는다. 한 번 만나면 B["bdt.rest"]초 동안은 다시 안 나온다.
- 산적은 B["bdt.speed"]m/초로 다가온다 (view bdtWarn [x, y, 남은 초]). 고를 수 있는 것:
  · 내주기(bdt_pay): 조가비의 B["bdt.toll"] 몫을 주면 순순히 사라진다 (bdt_paid).
  · 달아나기: 산적에게서 B["bdt.flee"]m 넘게 멀어지거나 불·집 같은 안전한 곳에 들면 포기한다 (bdt_fled).
  · 맞서기(bdt_fight): 창·도끼(combat._weapon)가 있어야 한다. B["bdt.win"] (+방패 B["bdt.shield"], +갑옷 B["bdt.armor"]) 확률로
    이기면 산적이 훔친 조가비 B["bdt.loot"]개를 떨구고 달아난다 (bdt_beaten). 지면 털린다.
- B["bdt.wait"]초가 지나거나 산적이 곁(1.5m)에 닿으면 털린다: 체력 B["bdt.hurt"], 조가비 B["bdt.rob"] 몫과 값진 물건 하나 (bdt_robbed).
- 기록: bdt_seen, bdt_paid, bdt_fled, bdt_beaten, bdt_robbed.
"""
import math

from ..config import B, ITEMS
from ..terrain import dist
from .village import struct_role

SHELL = "조가비"
KEEP = ("부싯돌", "라이터", "조가비", "말", "달구지", "매", "가마우지", "송아지", "소", "당나귀")


class SanjeokSystem:
    COMMANDS = {"bdt_pay": ("_cmd_bdt_pay", True), "bdt_fight": ("_cmd_bdt_fight", True)}

    def _bdt(self):
        b = getattr(self, "bandits", None)
        if b is None:
            b = self.bandits = {}
        return b

    def bdt_warn(self, p):
        a = self._bdt().get(p.id)
        return [round(a["x"], 1), round(a["y"], 1), max(0, round(a["at"] - self.t, 1))] if a else None

    def _bdt_far(self, p):
        if any(struct_role(s.kind) == "shelter" and dist(s.x, s.y, p.x, p.y) < B["bdt.far"] for s in self.structs.values()):
            return False
        if any(dist(f.x, f.y, p.x, p.y) < B["bdt.far"] for f in self.fires.values()):
            return False
        return not any(s.kind == "파출소" and dist(s.x, s.y, p.x, p.y) < B["bdt.pol"] for s in self.structs.values())

    def _bdt_end(self, p, rest=True):
        self._bdt().pop(p.id, None)
        if rest:
            p._bdt_cd = self.t + B["bdt.rest"]

    def _cmd_bdt_pay(self, p, msg):
        if p.id not in self._bdt():
            return p.say("산적이 없다.")
        have = p.inv.get(SHELL, 0)
        if have < 1:
            return p.say("내줄 조가비가 없다!")
        n = max(1, int(math.ceil(have * B["bdt.toll"])))
        p.take(SHELL, n)
        p.bdt_paid = getattr(p, "bdt_paid", 0) + 1
        self._bdt_end(p)
        p.say(f"조가비 {n}개를 던져 주었다. 산적이 \"진작 그럴 것이지!\" 하고 덤불 속으로 사라졌다.", "warn")
        return True

    def _cmd_bdt_fight(self, p, msg):
        if p.id not in self._bdt():
            return p.say("산적이 없다.")
        weapon = self._weapon(p)
        if not weapon:
            return p.say("맨손으로는 못 당한다. 창이나 도끼가 있어야 한다.")
        k = B["bdt.win"] + (B["bdt.shield"] if p.has("방패") else 0.0) + (B["bdt.armor"] if p.has("가죽 갑옷") else 0.0)
        self._bdt_end(p)
        if self.rng.random() < k:
            got = p.add(SHELL, int(B["bdt.loot"]))
            p.bdt_beaten = getattr(p, "bdt_beaten", 0) + 1
            p.say(f"{weapon}을(를) 휘두르자 산적이 비명을 지르며 달아났다! 허리춤에서 떨어진 조가비 {got}개를 주웠다.", "good")
            self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 산적을 쫓아냈다.", p.x, p.y)
        else:
            self._bdt_rob(p, f"{weapon}을(를) 휘둘렀지만 산적이 몽둥이로 먼저 내리쳤다! ")
        return True

    def _bdt_rob(self, p, head=""):
        p.hp -= B["bdt.hurt"]
        p.cause = "산적"
        have = p.inv.get(SHELL, 0)
        n = int(have * B["bdt.rob"]) if have else 0
        if n:
            p.take(SHELL, n)
        cand = [k for k in p.inv if k not in KEEP and p.inv.get(k)]
        best = max(cand, key=lambda k: (ITEMS.get(k) or {}).get("value", 0), default=None)
        if best:
            p.take(best, 1)
        p.bdt_robbed = getattr(p, "bdt_robbed", 0) + 1
        lost = ", ".join(x for x in ((f"조가비 {n}개" if n else ""), (best or "")) if x)
        p.say(head + f"산적에게 털렸다{': ' + lost if lost else ''}. 온몸이 욱신거린다.", "danger")
        if p.hp <= 0:
            self._down(p, "산적")

    def _step_sanjeok(self, dt):
        self._bdt_acc = getattr(self, "_bdt_acc", 0.0) + dt
        if self._bdt_acc < 0.5:
            return
        step, self._bdt_acc = self._bdt_acc, 0.0
        bd = self._bdt()
        for pid, a in list(bd.items()):
            p = self.people.get(pid)
            if not p or not p.alive or not p.present or p.downed:
                bd.pop(pid, None)
                continue
            d = dist(p.x, p.y, a["x"], a["y"])
            if self.is_safe(p) or d > B["bdt.flee"]:
                self._bdt_end(p)
                p.bdt_fled = getattr(p, "bdt_fled", 0) + 1
                p.say("헉헉… 산적을 따돌렸다. 덤불 너머로 욕지거리가 멀어진다.", "good")
                continue
            if d <= 1.5 or self.t >= a["at"]:
                self._bdt_end(p)
                self._bdt_rob(p, "산적이 덮쳤다! ")
                continue
            mv = min(d - 1.2, B["bdt.speed"] * step)
            a["x"] += (p.x - a["x"]) / d * mv
            a["y"] += (p.y - a["y"]) / d * mv
        if self.dark > 0.6:
            return
        for p in self.people.values():
            if p.bot or not p.alive or not p.present or p.downed or p.id in bd or getattr(p, "waiting_train", False):
                continue
            if getattr(p, "_bdt_cd", 0.0) > self.t or p.inv.get(SHELL, 0) < B["bdt.min"] or self.is_safe(p):
                continue
            if self.rng.random() >= B["bdt.chance"] * step:
                continue
            if any(o is not p and o.alive and o.active and dist(o.x, o.y, p.x, p.y) < B["bdt.alone"] for o in self.people.values()):
                continue
            if not self._bdt_far(p):
                continue
            ang = self.rng.random() * math.tau
            bd[p.id] = {"x": p.x + math.cos(ang) * B["bdt.spawn"], "y": p.y + math.sin(ang) * B["bdt.spawn"], "at": self.t + B["bdt.wait"]}
            p.bdt_seen = getattr(p, "bdt_seen", 0) + 1
            p.say("덤불이 바스락! 복면 쓴 산적이 몽둥이를 들고 길을 막는다. \"가진 거 다 내놔!\" 내주든, 달아나든, 맞서든!", "danger")
