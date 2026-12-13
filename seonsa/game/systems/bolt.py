"""벼락 (백열째 장 "벼락").

- 폭우(storm)가 오면 천둥이 운다. B["bolt.every"]초쯤마다 밖에 있는 사람 곁(B["bolt.near"]m 안) 큰 나무 하나에 벼락이 떨어진다.
  그 나무 B["bolt.splash"]m 안에 선 사람은 체력 B["bolt.dmg"]을 잃는다 (집·움막 안이면 괜찮다). 큰 나무 밑에서 비를 그으면 위험하다.
  곁에 나무가 없는 빈 들이면 벼락은 멀리 떨어진다. 폭우가 시작될 때 한 번 알려 준다.
- 벼락이 B["bolt.watch"]m 안에 떨어졌는데 다치지 않았으면 bolt_safe 가 는다 (집 안에서 지켜봤거나 나무를 피했다).
- 벼락 맞은 나무(bolt_trees, 저장됨)에서 돌날로 **벼락부적**을 깎는다(bolt_carve{rid}). 한 나무에 하나. 장작도 B["bolt.wood"] 얻는다.
  벼락부적을 지니면 발명이 B["bolt.invent"]만큼 잘 된다 (crafting invent_roll).
- 기록: bolt_hits(맞은 수), bolt_safe, bolt_charms.
"""
import math

from ..config import B
from ..terrain import dist


class BoltSystem:
    COMMANDS = {
        "bolt_carve": ("_cmd_bolt_carve", True),
    }

    def init_bolt(self):
        self.bolt_trees = getattr(self, "bolt_trees", {}) or {}
        self._bolt_acc = 0.0
        self._bolt_storm = False

    def bolt_bonus(self, p):
        return B["bolt.invent"] if p.inv.get("벼락부적") else 0.0

    def bolt_view(self, vx, vy):
        out = []
        for rid, t in self.bolt_trees.items():
            r = self.res.get(rid)
            if r is not None and (vx is None or (abs(r.x - vx) < 120 and abs(r.y - vy) < 120)):
                out.append([rid, round(r.x, 1), round(r.y, 1)])
        return out

    def _bolt_outdoor(self, p):
        return p.alive and p.present and not p.downed and not self.in_shelter(p.x, p.y)

    def _step_bolt(self, dt):
        if self.weather != "storm":
            self._bolt_storm = False
            return
        if not self._bolt_storm:
            self._bolt_storm = True
            self._bolt_acc = 0.0
            for p in self.people.values():
                if p.alive and p.present and not p.bot:
                    p.say("우르릉 쾅! 천둥이 운다. 큰 나무 밑은 벼락이 떨어진다. 집 안이나 빈 들로!", "danger")
                    if self._bolt_outdoor(p) and self.res_near(p.x, p.y, B["bolt.near"], kind="tree"):
                        self._bolt_wake(p)
        self._bolt_acc += dt
        if self._bolt_acc < B["bolt.every"]:
            return
        self._bolt_acc = 0.0
        outside = [p for p in self.people.values() if self._bolt_outdoor(p)]
        if not outside:
            return
        p = self.rng.choice(outside)
        if self.rod_catch(p):   # 피뢰침 (piroe.py)
            return
        trees = [r for _, r in self.res_near(p.x, p.y, B["bolt.near"], kind="tree")]   # 가까운 순
        if not trees:
            return
        r = trees[0] if self.rng.random() < B["bolt.nearest"] else self.rng.choice(trees)
        self.bolt_strike(r)

    def _bolt_wake(self, p):
        """밖에서 자던 사람은 천둥·곁 벼락에 깬다 (재미 시험: r34 열넷째가 불가에서 자다 나무 곁 벼락 두 번에 깨지도 못하고 죽음)."""
        if p.action and p.action.get("kind") == "sleep":
            p.action = None
            p.say("천둥소리에 화들짝 잠이 깼다!", "warn")

    def bolt_strike(self, r):
        self.bolt_trees[r.id] = self.t
        self.broadcast("", "fx", r.x, r.y, 150, fx="bolt", x=r.x, y=r.y, snd="thunder")
        # 재미 시험: 뇌우 내내 집 안에서도 30초마다 위험 알림 (300개 중 34개) → 밖에서 곁(bolt.watch)이면 위험, 아니면 한동안 한 번 가볍게 (천둥소리·번쩍임은 그대로)
        for o in self.people.values():
            if not o.alive or o.waiting_train or o.bot or dist(o.x, o.y, r.x, r.y) > 150:
                continue
            if not self.in_shelter(o.x, o.y) and dist(o.x, o.y, r.x, r.y) <= B["bolt.watch"]:
                o.out.append({"k": "danger", "m": "번쩍! 쾅! 가까운 나무에 벼락이 떨어졌다!"})
                self._bolt_wake(o)
            elif self.t - getattr(o, "_bolt_told", -1e9) >= B["bolt.tell_gap"]:
                o._bolt_told = self.t
                o.out.append({"k": "info", "m": "번쩍, 우르릉! 어딘가 나무에 벼락이 떨어졌다."})
        for o in self.people.values():
            if not o.alive or not o.present:
                continue
            d = dist(o.x, o.y, r.x, r.y)
            if d <= B["bolt.splash"] and not self.in_shelter(o.x, o.y):
                o.hp -= B["bolt.dmg"]
                o.cause = "벼락"
                o.bolt_hits = getattr(o, "bolt_hits", 0) + 1
                o.say("온몸이 찌르르... 나무를 타고 내려온 벼락을 맞았다!", "danger")
                if o.hp <= 0:
                    self._down(o, "벼락")
            elif d <= B["bolt.watch"]:
                o.bolt_safe = getattr(o, "bolt_safe", 0) + 1
                if not o.bot and o.bolt_safe <= 3:
                    o.say("벼락 맞은 나무가 시커멓게 갈라졌다. 저 나무에서 벼락부적을 깎을 수 있다.", "info")

    def _cmd_bolt_carve(self, p, msg):
        rid = msg.get("rid")
        r = self.res.get(rid) if rid is not None else None
        if r is None or rid not in self.bolt_trees:
            near = [self.res[k] for k in self.bolt_trees if k in self.res and dist(self.res[k].x, self.res[k].y, p.x, p.y) <= B["bolt.reach"]]
            r = near[0] if near else None
        if r is None or dist(r.x, r.y, p.x, p.y) > B["bolt.reach"]:
            return p.say("벼락 맞은 나무 곁에서 깎는다.")
        if not p.has("돌날") and not p.has("청동 검"):
            return p.say("나무를 깎을 돌날이 있어야 한다.")
        del self.bolt_trees[r.id]
        p.add("벼락부적", 1)
        got = max(0, p.add("장작", B["bolt.wood"]))
        p.bolt_charms = getattr(p, "bolt_charms", 0) + 1
        p.out.append({"k": "got", "m": "+벼락부적", "item": "벼락부적"})
        p.facing = math.atan2(r.y - p.y, r.x - p.x)
        return p.say(f"벼락 맞은 나무의 단단한 속을 깎아 부적을 만들었다. 지니면 액운을 막고 손끝이 트인다고 한다." + (f" 장작 {got}도 챙겼다." if got else ""), "good")
