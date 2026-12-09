"""과녁 쏘기 (마흔째 장 "과녁을 쏘다").

- **과녁**(Struct "과녁", place "target"): 마른풀 짚단 과녁. B["archery.min_dist"] m 넘게 떨어져 활을 쏜다 (명령 target_shoot).
  맞으면 화살이 과녁에 꽂힌다(inv "화살", target_pull 로 거둔다). 빗나가면 과녁 뒤 땅에 떨어진다 (주워 온다).
- 맞힐 때마다 활 솜씨(p.archery)가 B["archery.per_hit"] 씩 늘어 사냥할 때 명중률이 오른다
  (animals._shoot, 최대 B["archery.max_bonus"]).
- 곁(12m)에 이웃이 있으면 한 발씩 겨룬다: 이웃도 쏘고(B["archery.bot_chance"]), 나만 맞히면 이긴다 (archery_wins).
- 기록: archery_shots, archery_hits, archery_wins.
"""
import math

from ..config import B
from ..terrain import dist

TARGET = "과녁"


class ArcherySystem:
    COMMANDS = {
        "target_shoot": ("_cmd_target_shoot", True),
        "target_pull": ("_cmd_target_pull", True),
    }

    def archery_bonus(self, p):
        return min(B["archery.max_bonus"], getattr(p, "archery", 0.0))

    def _cmd_target_shoot(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != TARGET:
            return p.say("쏠 과녁이 없다.")
        d = dist(s.x, s.y, p.x, p.y)
        if d < B["archery.min_dist"]:
            return p.say(f"너무 가깝다. 과녁에서 {int(B['archery.min_dist'])}걸음은 물러나서 쏘자.")
        if d > B["hunt.bow_range"]:
            return p.say("너무 멀다. 화살이 닿지 않는다.")
        if not p.has("활"):
            return p.say("활이 없다.")
        if not p.has("화살"):
            return p.say("화살이 없다. 과녁에 꽂힌 화살을 거두거나 새로 깎자.")
        if p.action:
            return
        p.take("화살")
        p.action = {"kind": "swing", "end": self.t + 0.8, "dur": 0.8, "x": p.x, "y": p.y}
        p.facing = math.atan2(s.y - p.y, s.x - p.x)
        self.broadcast("", "fx", p.x, p.y, 60, fx="arrow", x=p.x, y=p.y, x3=s.x, y3=s.y)
        p.archery_shots = getattr(p, "archery_shots", 0) + 1
        chance = B["archery.base"] + self.archery_bonus(p) - d / B["hunt.bow_falloff"] * 0.5
        hit = self.rng.random() < chance
        if hit:
            s.inv["화살"] = s.inv.get("화살", 0) + 1
            p.archery_hits = getattr(p, "archery_hits", 0) + 1
            p.archery = round(min(B["archery.max_bonus"], getattr(p, "archery", 0.0) + B["archery.per_hit"]), 3)
            mid = self.rng.random() < 0.3 + self.archery_bonus(p)
            msg_ = "한가운데 꽂혔다! 탁!" if mid else "과녁에 맞았다!"
        else:
            ang = p.facing
            self._drop_arrow(s.x + math.cos(ang) * self.rng.uniform(1.5, 3.5), s.y + math.sin(ang) * self.rng.uniform(1.5, 3.5))
            msg_ = "빗나갔다. 화살이 과녁 뒤에 꽂혔다."
        self.structs_changed = True
        p.archery_t = self.t
        if not any(getattr(b, "watch_archery", None) == p.id for b in getattr(self, "bots", ())):   # 활 쏘는 소리에 이웃 하나가 구경 온다
            near = [o for o in self.people.values() if o.bot and o.present and not o.downed and o.bot.role != "thief" and dist(o.x, o.y, p.x, p.y) < 80]
            if near:
                min(near, key=lambda o: dist(o.x, o.y, p.x, p.y)).bot.watch_archery = p.id
        rival = None
        for o in self.people.values():
            if o.bot and o.present and not o.downed and o is not p and dist(o.x, o.y, p.x, p.y) < 12:
                rival = o
                break
        if rival is not None:
            other = self.rng.random() < B["archery.bot_chance"]
            if hit and not other:
                p.archery_wins = getattr(p, "archery_wins", 0) + 1
                msg_ += f" {self.label_for(p, rival)}은(는) 빗나갔다. 이번 판은 내가 이겼다!"
                rival.bot.line("archery_lose")
            elif other and not hit:
                msg_ += f" {self.label_for(p, rival)}은(는) 맞혔다. 아깝다!"
                rival.bot.line("archery_win")
            else:
                msg_ += f" {self.label_for(p, rival)}도 " + ("맞혔다. 비겼다!" if other else "빗나갔다.")
        p.say(msg_ + f" (활 솜씨 +{int(round(self.archery_bonus(p) * 100))})", "good" if hit else "warn")
        return True

    def _cmd_target_pull(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != TARGET or not s.inv.get("화살"):
            return p.say("과녁에 꽂힌 화살이 없다.")
        n = 0
        while s.inv.get("화살", 0) > 0 and p.add("화살"):
            s.inv["화살"] -= 1
            n += 1
        if s.inv.get("화살", 0) <= 0:
            s.inv.pop("화살", None)
        self.structs_changed = True
        if n:
            p.out.append({"k": "got", "m": f"+화살 {n}", "item": "화살"})
        return p.say(f"과녁에서 화살 {n}개를 뽑았다." if n else "가방이 꽉 찼다.")
