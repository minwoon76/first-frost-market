"""매사냥 (백여덟째 장 "매사냥").

- 가죽으로 **매 장갑**(가죽 2, 끈 1)을 짓고, 나무 곁(B["hawk.tree"]m)에서 고기를 쥐고 매를 부른다(hawk_call).
  B["hawk.call_time"]초 동안 고기를 흔들며 기다리면 B["hawk.come"] 확률로 매가 장갑 위에 내려앉는다(고기 하나를 먹는다).
  안 오면 고기는 그대로 남고 다시 부를 수 있다. 가방에 "매"(무게 없음)가 생긴다.
- 매를 날리면(hawk_fly) B["hawk.range"]m 안 가장 가까운 토끼·꿩(누른 것이 있으면 그것)을 B["hawk.acc"] 확률로 잡아 온다.
  한 번 날면 B["hawk.rest"]초 쉰다. 잡은 짐승은 매가 발 앞에 물어다 놓는다 (고기·가죽·깃털 짐).
- 매는 B["hawk.hungry"]초마다 고기를 먹어야 난다(hawk_feed: 생고기·고기·구운 고기·뼈 아닌 것). 굶은 채 B["hawk.leave"]초가 지나면 날아가 버린다.
- 기록: hawk_tamed, hawk_flights, hawk_kills, hawk_fed(마지막 먹인 때).
"""
import math

from ..config import B
from ..terrain import dist

HAWK_FOOD = ("생고기", "고기", "구운 고기", "육포", "물고기")
HAWK_PREY = ("rabbit", "pheasant")


class HawkSystem:
    COMMANDS = {
        "hawk_call": ("_cmd_hawk_call", True),
        "hawk_fly": ("_cmd_hawk_fly", True),
        "hawk_feed": ("_cmd_hawk_feed", True),
    }

    def hawk_food(self, p):
        return next((k for k in HAWK_FOOD if p.inv.get(k)), None)

    def hawk_hungry(self, p):
        return bool(p.inv.get("매")) and self.t - getattr(p, "hawk_fed", self.t) > B["hawk.hungry"]

    def _cmd_hawk_call(self, p, msg):
        if p.inv.get("매"):
            return p.say("매는 이미 팔 위에 있다.")
        if not p.has("매 장갑"):
            return p.say("맨팔로는 매 발톱을 못 받는다. 매 장갑부터.")
        if not self.hawk_food(p):
            return p.say("매를 꾈 고기가 없다.")
        if not self.res_near(p.x, p.y, B["hawk.tree"], kind="tree"):
            return p.say("높은 나무 곁에서 불러야 매가 내려다본다.")
        self._set_action(p, "hawk", B["hawk.call_time"], {})
        return True

    def _finish_hawk(self, p, a):
        food = self.hawk_food(p)
        if not food or p.inv.get("매"):
            return False
        p.hawk_calls = getattr(p, "hawk_calls", 0) + 1
        if self.rng.random() >= B["hawk.come"] and getattr(p, "hawk_calls", 0) < B["hawk.sure"]:
            return p.say("하늘 높이 매가 맴돌다 멀어졌다. 고기를 흔들며 다시 불러 보자.", "info")
        p.take(food)
        p.inv["매"] = 1
        p.hawk_fed = self.t
        p.hawk_calls = 0
        p.hawk_tamed = getattr(p, "hawk_tamed", 0) + 1
        return p.say(f"휘익- 매가 내리꽂혀 장갑 위에 앉더니 {food}을(를) 받아먹는다. 이제 내 매다!", "good")

    def _cmd_hawk_feed(self, p, msg):
        if not p.inv.get("매"):
            return p.say("먹일 매가 없다.")
        food = self.hawk_food(p)
        if not food:
            return p.say("매에게 줄 고기가 없다.")
        p.take(food)
        p.hawk_fed = self.t
        return p.say(f"매가 {food}을(를) 찢어 먹고 깃을 고른다.", "good")

    def _cmd_hawk_fly(self, p, msg):
        if not p.inv.get("매"):
            return p.say("날릴 매가 없다.")
        if self.t < getattr(p, "hawk_ready", 0):
            return p.say("매가 아직 숨을 고른다.")
        if self.hawk_hungry(p):
            return p.say("매가 배가 고파 날지 않는다. 고기를 먹이자.", "warn")
        rng = B["hawk.range"]
        aid = msg.get("id")
        a = self.animals.get(aid) if aid is not None else None
        if a is None or a.kind not in HAWK_PREY or dist(a.x, a.y, p.x, p.y) > rng:
            a, bd = None, rng
            for o in self.animals.values():
                if o.kind in HAWK_PREY and o.hp > 0:
                    d = dist(o.x, o.y, p.x, p.y)
                    if d < bd:
                        a, bd = o, d
        if a is None:
            return p.say("매가 노릴 토끼나 꿩이 보이지 않는다.")
        p.hawk_ready = self.t + B["hawk.rest"]
        p.hawk_flights = getattr(p, "hawk_flights", 0) + 1
        p.facing = math.atan2(a.y - p.y, a.x - p.x)
        self.broadcast("", "fx", p.x, p.y, 80, fx="hawk", x=p.x, y=p.y, x3=a.x, y3=a.y)
        if self.rng.random() >= B["hawk.acc"]:
            a.flee_until = self.t + 4
            a.flee_dir = math.atan2(a.y - p.y, a.x - p.x)
            return p.say("매가 내리꽂혔지만 놓쳤다. 빈 발로 돌아온다.", "warn")
        p.hawk_kills = getattr(p, "hawk_kills", 0) + 1
        a.x, a.y = p.x + 0.8 * math.cos(p.facing), p.y + 0.8 * math.sin(p.facing)   # 매가 발 앞에 물어다 놓는다
        self._hit_animal(p, a, 99)
        return p.say("매가 먹이를 움켜쥐고 돌아왔다!", "good")

    def _step_hawk(self, dt):
        for p in self.people.values():
            if not p.inv.get("매") or not p.alive:
                continue
            if not p.present:   # 자리를 비운 동안엔 매도 배를 곯지 않는다
                p.hawk_fed = getattr(p, "hawk_fed", self.t) + dt
                continue
            starve = self.t - getattr(p, "hawk_fed", self.t)
            if starve > B["hawk.leave"]:
                p.inv.pop("매", None)
                p.say("굶주린 매가 장갑을 박차고 하늘로 날아가 버렸다...", "danger")
            elif starve > B["hawk.hungry"] and not getattr(p, "hawk_warned", False):
                p.hawk_warned = True
                p.say("매가 꺽꺽 울며 보챈다. 고기를 먹이자.", "warn")
            elif starve <= B["hawk.hungry"]:
                p.hawk_warned = False
