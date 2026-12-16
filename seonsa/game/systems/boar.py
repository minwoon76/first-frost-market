"""멧돼지 (서른셋째 장 "멧돼지 사냥").

- 숲에 멧돼지(animals.json "boar")가 산다. 사슴·토끼처럼 달아나지 않는다: 가까이 오거나(B["boar.charge_range"]) 다치게 하면
  성이 나서(a.angry_at·angry_until) 들이받는다. 닿으면 B["boar.hit"] 만큼 다치고(쿨다운 B["boar.hit_gap"]) 잠깐 물러섰다 다시 온다.
  체력이 B["boar.flee_hp"] 아래면 달아난다. 불빛 안으로는 쫓아오지 않는다.
- 잡으면 animals._hit_animal 이 생고기·가죽·뼈와 엄니를 남긴다 (boar_kills). 엄니로 엄니 목걸이를 만든다.
- 멧돼지 고기를 이웃과 나누면 boar_shares (social._give).
"""
import math

from ..config import B
from ..terrain import dist, WATER, CLIFF


class BoarSystem:
    COMMANDS = {}

    def _boar_step(self, a, spec, dt):
        """멧돼지가 할 일. 돌진 중이면 True (보통 걷기·달아나기는 animals 가 한다)."""
        t = self.t
        if t < a.flee_until:
            return False
        tgt = self.people.get(getattr(a, "angry_at", None)) if t < getattr(a, "angry_until", 0) else None
        if tgt is None or not tgt.active:
            tgt = None
            for p in self.people.values():
                if p.active and dist(p.x, p.y, a.x, a.y) < B["boar.charge_range"] and not self.fire_at(p.x, p.y) and not self.torchpost_at(p.x, p.y) and not self.is_safe(p):
                    tgt = p
                    a.angry_at, a.angry_until = p.id, t + B["boar.angry_time"] * 0.5
                    if not p.bot:   # 재미 시험 30: 아무 말 없이 연달아 받혔다 → 먼저 씩씩거린다
                        p.out.append({"k": "danger", "m": "멧돼지가 씩씩거리며 앞발로 땅을 긁는다! 불가로 물러서거나 창을 들자.", "snd": "hit", "x": a.x, "y": a.y})
                    break
        if tgt is None or self.fire_at(tgt.x, tgt.y) or self.torchpost_at(tgt.x, tgt.y) or self.is_safe(tgt):   # 불빛·집 안으론 오지 않는다
            return False
        d = dist(a.x, a.y, tgt.x, tgt.y)
        if d > 40:
            a.angry_at = None
            return False
        ang = math.atan2(tgt.y - a.y, tgt.x - a.x)
        if d < 1.3:
            if t >= getattr(a, "hit_at", 0):
                a.hit_at = t + B["boar.hit_gap"]
                self.beast_hit(tgt, B["boar.hit"])
                tgt.boar_hits = getattr(tgt, "boar_hits", 0) + 1
                tgt.action = None
                tgt.out.append({"k": "alarm", "m": "멧돼지가 들이받았다! 아프다!", "snd": "hit"})
                a.flee_until, a.flee_dir = t + B["boar.back_off"], ang + math.pi   # 받고 나면 물러선다 (재미 시험 30: 1.2초라 달아날 틈 없이 다섯 번 받혔다)
                if tgt.hp <= 0:
                    tgt.cause = "멧돼지"
            return True
        nx, ny = a.x + math.cos(ang) * spec["speed"] * dt, a.y + math.sin(ang) * spec["speed"] * dt
        if self.cell(nx, ny) in (WATER, CLIFF):
            return False
        a.x, a.y, a.facing = nx, ny, ang
        return True
