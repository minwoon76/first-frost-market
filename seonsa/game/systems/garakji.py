"""쌍가락지 (사백쉰둘째 장 "쌍가락지").

- 구리 1, 돌 1을 불에 녹여 두 개를 한 짝으로 두드린다 → 쌍가락지.
- 짝(spouse) 곁(B["ring.reach"]m)에서 쓰면(items._use) 한 짝씩 나눠 낀다 (ring_with, 둘 다 gear "ring").
- 가락지는 서로를 안다: B["ring.near"]m 넘게 떨어져 있을 때 짝이
  쓰러졌거나(downed) 체력이 B["ring.hp"] 아래거나 호랑이가 B["ring.tiger"]m 안에 있으면,
  가락지가 차갑게 조여 온다 → 짝이 있는 쪽과 거리를 안다 (ring_warns, view ringWarn=[x,y,까닭,남은 초]). 한 번 알리면 B["ring.cool"]초 쉰다.
- 짝과 B["ring.near"]m 안에서 아침을 맞으면 하루 한 번 마음이 따뜻하다 (joy, ring_morn).
- 짝이 죽으면 남은 한 짝이 쩍 갈라진다 (ring_broken). 남은 사람은 반쪽 가락지를 지닌다.
- 기록: ring_made, ring_given, ring_warns, ring_morn, ring_broken.
"""
import math

from ..config import B
from ..terrain import dist

RING = "쌍가락지"
DIRS = ["동쪽", "남동쪽", "남쪽", "남서쪽", "서쪽", "북서쪽", "북쪽", "북동쪽"]


class GarakjiSystem:
    def ring_made(self, p, name):
        if name == RING:
            p.ring_made = getattr(p, "ring_made", 0) + 1

    def ring_partner(self, p):
        o = self.people.get(getattr(p, "ring_with", None))
        return o

    def ring_use(self, p):
        """items._use: 짝 곁에서 한 짝씩 나눠 낀다."""
        if not p.has(RING):
            return
        sp = self.spouse_of(p)
        if sp is None:
            return p.say("쌍가락지는 짝과 한 짝씩 나눠 낀다. 혼례를 올린 짝이 있어야 한다.")
        if getattr(p, "ring_with", None) == sp.id:
            return p.say("벌써 짝과 나눠 낀 가락지가 손가락에 있다.")
        if dist(sp.x, sp.y, p.x, p.y) > B["ring.reach"]:
            return p.say(f"{sp.name} 곁에서 손을 잡고 끼워 준다.")
        p.take(RING)
        p.ring_with, sp.ring_with = sp.id, p.id
        p.ring_given = getattr(p, "ring_given", 0) + 1
        for o in (p, sp):
            o.joy = max(getattr(o, "joy", 0.0), B["ring.joy"])
            o.known.add((sp if o is p else p).id)
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) {self.label_for(o, sp)}의 손가락에 가락지를 끼워 주었다.", p.x, p.y)
        p.say(f"{sp.name}의 손가락에 가락지 한 짝을, 내 손가락에 한 짝을. 멀리 떨어져도 서로를 느낀다는 쌍가락지다.", "legend")
        if sp.active and not sp.bot:
            sp.say(f"{p.name}이(가) 손가락에 가락지를 끼워 주었다. 한 쌍이 된 반지가 따뜻하다.", "legend")
        return True

    def _ring_danger(self, o):
        if o.downed:
            return "쓰러졌다"
        if o.hp < B["ring.hp"]:
            return "크게 다쳤다"
        for tg in self.tigers.values():
            if dist(tg.x, tg.y, o.x, o.y) <= B["ring.tiger"]:
                return "호랑이가 곁에 있다"
        return None

    def ring_warn_view(self, p):
        w = getattr(p, "_ring_warn", None)
        if not w or self.t - w[3] > 60:
            return None
        o = self.ring_partner(p)
        if o is not None and o.alive:
            w = [o.x, o.y, w[2], w[3]]
        return [round(w[0], 1), round(w[1], 1), w[2], int(60 - (self.t - w[3]))]

    def _step_garakji(self, dt):
        self._ring_acc = getattr(self, "_ring_acc", 0.0) + dt
        if self._ring_acc < 2.0:
            return
        self._ring_acc = 0.0
        dawn = not self.was_night and self.dark < 0.5 and getattr(self, "_ring_day", None) != self.day_no
        if dawn:
            self._ring_day = self.day_no
        for p in self.people.values():
            pid = getattr(p, "ring_with", None)
            if pid is None or not p.alive:
                continue
            o = self.people.get(pid)
            if o is None or not o.alive:
                p.ring_with = None
                p.ring_broken = getattr(p, "ring_broken", 0) + 1
                if not p.bot:
                    p.say("손가락의 가락지가 쩍, 갈라졌다. 한 짝이 떠났다... 반쪽 가락지를 오래 만지작거린다.", "danger")
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if dawn and d <= B["ring.near"] and p.present and not p.bot:
                p.joy = max(getattr(p, "joy", 0.0), B["ring.joy"] * 0.5)
                p.ring_morn = getattr(p, "ring_morn", 0) + 1
            if p.bot or not p.present or d <= B["ring.near"]:
                continue
            why = self._ring_danger(o) if o.present else None
            if not why or self.t < getattr(p, "_ring_cool", 0.0):
                continue
            p._ring_cool = self.t + B["ring.cool"]
            p._ring_warn = [o.x, o.y, why, self.t]
            p.ring_warns = getattr(p, "ring_warns", 0) + 1
            k = int(round(math.atan2(o.y - p.y, o.x - p.x) / (math.pi / 4))) % 8
            p.say(f"가락지가 얼음처럼 차갑게 조여 온다. {o.name}이(가) {why}! {DIRS[k]} {int(round(d / 10.0) * 10)}m 쯤이다.", "danger")
