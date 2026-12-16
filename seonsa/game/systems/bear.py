"""반달곰 (쉰여덟째 장 "반달곰").

- 깊은 숲(첫 열차 칸에서 B["bear.far"] m 밖)에 반달곰(animals.json "bear")이 몇 마리 산다.
- 평소엔 느릿느릿 돌아다니며 사람을 피하지도 쫓지도 않는다. 아주 가까이(B["bear.charge_range"]) 오거나
  꿀·꿀떡을 지닌 사람이 B["bear.honey_range"] 안에 오면, 또 다치게 하면 성이 나 덮친다.
  앞발에 맞으면 B["bear.hit"] 만큼 다친다 (쿨다운 B["bear.hit_gap"]). 불빛 안으로는 오지 않는다.
- 겨울엔 굴에서 겨울잠을 잔다(a.asleep): 움직이지 않고, 건드리기 전엔 깨지 않는다.
- 체력이 B["bear.flee_hp"] 이하면 달아난다. 잡으면 곰가죽·고기·뼈 (animals._hit_animal, bear_kills).
  곰가죽 옷은 추위를 몹시 덜 탄다 (weather, B["bear.cold"]).
"""
import math

from ..config import B
from ..terrain import dist, WATER, CLIFF

HONEY = ("꿀", "꿀떡")


class BearSystem:
    COMMANDS = {}

    def _bear_step(self, a, spec, dt):
        """곰이 할 일. 곰이 직접 움직였거나 잠들어 있으면 True."""
        t = self.t
        angry = t < getattr(a, "angry_until", 0)
        a.asleep = self.season == "겨울" and not angry
        if a.asleep:
            return True
        if t < a.flee_until:
            return False
        tgt = self.people.get(getattr(a, "angry_at", None)) if angry else None
        if tgt is None or not tgt.active:
            tgt = None
            for p in self.people.values():
                if not p.active or self.fire_at(p.x, p.y) or self.torchpost_at(p.x, p.y) or self.is_safe(p):   # run34 487일째: 나무집에서 자다 곰에 죽음 → 집·울타리·열차 칸 안은 범처럼 못 덮친다
                    continue
                d = dist(p.x, p.y, a.x, a.y)
                if d < B["bear.charge_range"] or (d < B["bear.honey_range"] and t >= getattr(a, "honey_full", 0) and any(p.has(h) for h in HONEY)):
                    tgt = p
                    a.angry_at, a.angry_until = p.id, t + B["bear.angry_time"] * 0.5
                    if not p.bot:
                        p.say("크르릉! 반달곰이 이쪽을 노려본다. " + ("꿀 냄새를 맡았다!" if d >= B["bear.charge_range"] else "너무 가까이 왔다!"), "danger")
                    break
        if tgt is None or self.fire_at(tgt.x, tgt.y) or self.torchpost_at(tgt.x, tgt.y) or self.is_safe(tgt):
            return False
        d = dist(a.x, a.y, tgt.x, tgt.y)
        if d > 50:
            a.angry_at = None
            return False
        ang = math.atan2(tgt.y - a.y, tgt.x - a.x)
        if d < 1.6:
            honey = next((h for h in HONEY if tgt.has(h)), None)
            if honey and B["bear.honey_calm"] > 0 and t >= getattr(a, "honey_full", 0) and t >= getattr(a, "hit_at", 0) and a.hp > B["bear.flee_hp"] and not getattr(a, "wounded", False):
                # 재미 시험 122: r34 362일째 꿀을 지닌 채 집으로 걷다 꿀 냄새 맡은 곰에 50초 동안 일곱 번 맞아 죽음 → 곰은 먼저 꿀을 낚아채 핥으며 물러난다
                tgt.take(honey)
                tgt.bear_honey_lost = getattr(tgt, "bear_honey_lost", 0) + 1
                tgt.action = None
                tgt.out.append({"k": "alarm", "m": f"반달곰이 앞발로 {honey}을(를) 낚아챘다! 핥으며 숲으로 어슬렁어슬렁 돌아간다. (꿀을 지니면 곰이 냄새 맡고 온다)", "snd": "hit"})
                a.angry_at, a.angry_until = None, 0.0
                a.honey_full = t + B["bear.honey_calm"]
                a.hit_at = t + B["bear.hit_gap"]
                a.flee_until, a.flee_dir = t + 8, ang + math.pi
                return True
            if t >= getattr(a, "hit_at", 0):
                a.hit_at = t + B["bear.hit_gap"]
                self.beast_hit(tgt, B["bear.hit"])
                tgt.bear_hits = getattr(tgt, "bear_hits", 0) + 1
                tgt.action = None
                tgt.out.append({"k": "alarm", "m": "반달곰의 앞발에 맞았다! 피가 난다!", "snd": "hit"})
                a.flee_until, a.flee_dir = t + 1.5, ang + math.pi
                if tgt.hp <= 0:
                    tgt.cause = "반달곰"
            return True
        sp = spec["speed"] * dt
        nx, ny = a.x + math.cos(ang) * sp, a.y + math.sin(ang) * sp
        if self.cell(nx, ny) in (WATER, CLIFF):
            return False
        a.x, a.y, a.facing = nx, ny, ang
        return True

    def bear_hurt(self, p, a):
        """다친 곰: 깨어나 성낸다. 달아날 만큼 다쳤으면 달아난다. (_hit_animal 이 부른다)"""
        a.asleep = False
        a.flee_until = 0.0
        a.wounded = True   # 다친 곰은 꿀로 달랠 수 없다
        a.angry_at, a.angry_until = p.id, self.t + B["bear.angry_time"]
        if a.hp <= B["bear.flee_hp"]:
            a.flee_until = self.t + 8
            return p.say("반달곰이 피를 흘리며 숲 속으로 달아난다!", "warn")
        return p.say("반달곰이 일어서며 포효한다! 덮치러 온다! 불가로 물러서며 쏘자.", "danger")
