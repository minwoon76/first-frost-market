"""엽총 (사백마흔둘째 장 "엽총").

- **엽총**(레시피, 화약을 안 뒤: 쇠 2 + 장작 1 + 끈 1, 불 곁): 쇠 대롱에 나무 개머리를 단 화승 엽총.
  **탄약**(화약 1 + 쇠 1 → B["gun.yield"]개)을 한 알씩 재어 쏜다. 시골 장터 포수 아저씨가 메던 그 총.
- 쏘기(items._use "엽총"): 탄약 하나. 한 번 쏘면 B["gun.reload"]초 동안 다시 잰다 (gun_t).
  B["gun.range"]m 안에서 가장 가까운 것을 노린다 — 호랑이 > 나를 노린 산적 > 짐승.
  · 호랑이: B["gun.hit"] 확률로 맞아 체력 B["gun.dmg"]이 깎이고(호랑이 체력 tiger.hp) 쓰러지지 않으면 B["gun.flee"]초 달아난다.
    빗나가도 총소리에 놀라 그 절반 동안 달아난다.
  · 산적: 총부리를 들이대면 줄행랑 (gun_bandits).
  · 짐승: 맞으면 체력 B["gun.dmg_animal"] (사슴·토끼는 한 방).
- 비·폭우 속에선 화약이 눅어 B["gun.wet"] 확률로 "칙-" 불발한다 (탄약은 날아간다, gun_misfires).
- 총소리는 B["gun.loud"]m 밖까지 울리고, 그 안 짐승은 모두 놀라 흩어진다: 사냥엔 한 방뿐이다.
  곁(B["gun.startle"]m) 이웃은 깜짝 놀라 귀를 막는다.
- 기록: gun_made, gun_shots, gun_hits, gun_tigers (쫓거나 잡은 호랑이), gun_kills (쓰러뜨린 호랑이), gun_misfires, gun_bandits.
"""
import math

from ..config import B
from ..terrain import dist

GUN = "엽총"
AMMO = "탄약"


class YeopchongSystem:
    COMMANDS = {}

    def gun_made(self, p, name):
        if name == GUN:
            p.gun_made = getattr(p, "gun_made", 0) + 1
            if p.gun_made <= 1 and not p.bot:
                p.say("달군 쇠를 대롱으로 말아 두들기고 나무 개머리를 끈으로 동였다. 장터 포수 아저씨가 메던 그 엽총이다. 탄약을 재야 쏜다.", "good")
        elif name == AMMO and not p.bot and getattr(p, "gun_ammo_made", 0) == 0:
            p.gun_ammo_made = 1
            p.say("화약을 종이에 싸 쇠 알갱이와 함께 다졌다. 한 알 한 알이 귀하다.", "good")

    def gun_wait(self, p):
        """다시 쏠 수 있을 때까지 남은 초 (view gunWait)."""
        return max(0.0, getattr(p, "gun_t", 0.0) - self.t)

    def _gun_pick(self, p):
        r = B["gun.range"]
        best, bd = None, r
        for tg in self.tigers.values():
            d = dist(tg.x, tg.y, p.x, p.y)
            if d < bd:
                best, bd = ("tiger", tg), d
        if best:
            return best
        a = self._bdt().get(p.id) if hasattr(self, "_bdt") else None
        if a and dist(a["x"], a["y"], p.x, p.y) < r:
            return ("bandit", a)
        for an in self.animals.values():
            d = dist(an.x, an.y, p.x, p.y)
            if d < bd:
                best, bd = ("animal", an), d
        return best

    def _gun_bang(self, p):
        self.broadcast("탕-!! 총소리가 골짜기를 쩌렁쩌렁 울린다.", "sound", p.x, p.y, B["gun.loud"], snd="thunder")
        for a in self.animals.values():
            if dist(a.x, a.y, p.x, p.y) < B["gun.loud"]:
                a.flee_until = self.t + 6.0
                a.flee_dir = math.atan2(a.y - p.y, a.x - p.x) + self.rng.uniform(-0.4, 0.4)
        for o in self.people.values():
            if o is not p and o.active and not o.bot and dist(o.x, o.y, p.x, p.y) < B["gun.startle"]:
                o.say(f"탕! {self.label_for(o, p)}이(가) 곁에서 총을 쏘았다. 귀가 멍하다.", "warn")

    def gun_fire(self, p):
        """items._use: 엽총 쏘기."""
        if not p.has(GUN):
            return
        if not p.has(AMMO):
            return p.say("탄약이 없다. 화약 1, 쇠 1로 탄약을 재자.")
        if p.action or p.downed:
            return
        w = self.gun_wait(p)
        if w > 0:
            return p.say(f"아직 탄약을 재는 중이다 ({math.ceil(w)}초).")
        tgt = self._gun_pick(p)
        p.take(AMMO)
        p.gun_t = self.t + B["gun.reload"]
        p.gun_shots = getattr(p, "gun_shots", 0) + 1
        if self.weather in ("rain", "storm") and not self.in_shelter(p.x, p.y) and self.rng.random() < B["gun.wet"]:
            p.gun_misfires = getattr(p, "gun_misfires", 0) + 1
            return p.say("칙- 피식… 빗물에 화약이 눅어 불발이다! 탄약 하나만 날렸다.", "warn")
        self._gun_bang(p)
        if tgt is None:
            return p.say("탕-! 허공에 한 방. 화약 냄새가 코를 찌르고, 둘레 짐승이 모두 흩어졌다.", "warn")
        kind, t = tgt
        if kind == "tiger":
            hit = self.rng.random() < B["gun.hit"]
            p.gun_tigers = getattr(p, "gun_tigers", 0) + 1
            if hit:
                p.gun_hits = getattr(p, "gun_hits", 0) + 1
                t.hp -= B["gun.dmg"]
                if t.hp <= 0 and t.id in self.tigers:
                    p.gun_kills = getattr(p, "gun_kills", 0) + 1
                    p.say("탕-!! 총알이 박히자 호랑이가 휘청이다 쿵 쓰러졌다!", "good")
                    self._kill_tiger(p, t)
                    return True
                self._tiger_flee(t, p, B["gun.flee"])
                return p.say("탕-!! 맞았다! 호랑이가 피를 흘리며 어흥 울부짖고 산으로 달아난다.", "good")
            self._tiger_flee(t, p, B["gun.flee"] * 0.5)
            return p.say("탕-! 빗나갔다. 그래도 총소리에 놀란 호랑이가 꽁무니를 뺀다. 어서 탄약을 재자!", "warn")
        if kind == "bandit":
            self._bdt_end(p)
            p.gun_bandits = getattr(p, "gun_bandits", 0) + 1
            self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 총을 쏘아 산적을 쫓아냈다.", p.x, p.y)
            return p.say("탕-! 하늘에 한 방 쏘고 총부리를 겨누자 산적이 \"사, 살려 줘!\" 하고 몽둥이를 버리고 줄행랑친다.", "good")
        if self.rng.random() < B["gun.hit"]:
            p.gun_hits = getattr(p, "gun_hits", 0) + 1
            t.flee_until = 0.0
            self._hit_animal(p, t, B["gun.dmg_animal"])
            return True
        return p.say("탕-! 빗나갔다. 짐승이 놀라 달아난다.", "warn")
