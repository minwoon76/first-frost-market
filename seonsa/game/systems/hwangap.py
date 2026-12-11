"""환갑잔치 (이백아흔째 장 "환갑잔치").

- 죽으면 끝인 땅에서 B["hg.days"]일을 살아 낸 사람은 환갑을 맞는다 (hg_due). 온 골짜기에 알린다.
- 환갑 맞은 이는 타는 불 곁(B["hg.fire_r"]m)에서 이웃 B["hg.need"]명 넘게 모이면 잔치를 연다 (명령 hg_feast):
  가방의 먹을 것 B["hg.food"]개를 상에 내고(떡·술이면 하나가 둘 몫), 곁(B["hg.r"]m) 사람 모두 배가 B["hg.meal"] 차고 크게 기쁘다.
  주민은 축하 선물을 하나씩 건넨다. 잔치 연 이는 B["hg.flower"]초 동안 머리에 붉은 꽃 (gear "hwangap"), 장수(hg_done).
- 기록: hg_due, hg_done, hg_guest(남의 잔치에 간 수).
"""
from ..config import B, ITEMS
from ..terrain import CYCLE, dist

DOUBLE = ("떡", "꿀떡", "시루떡", "막걸리", "약과")


def _food(it):
    return bool((ITEMS.get(it) or {}).get("food")) and it not in ("생고기", "독버섯", "날고사리")


class HwangapSystem:
    COMMANDS = {"hg_feast": ("_cmd_hg_feast", True)}

    def hg_days(self, p):
        return (self.t - getattr(p, "born", self.t)) / CYCLE

    def hg_flower(self, p):
        return self.t < getattr(p, "hg_flower_until", 0.0)

    def _step_hwangap(self, dt):
        acc = getattr(self, "_hg_acc", 0.0) + dt
        if acc < 10.0:
            self._hg_acc = acc
            return
        self._hg_acc = 0.0
        for p in self.people.values():
            if p.bot or not p.alive or getattr(p, "hg_due", False) or getattr(p, "hg_done", False):
                continue
            if self.hg_days(p) >= B["hg.days"]:
                p.hg_due = True
                self.broadcast(f"{p.name}이(가) 이 땅에서 {int(B['hg.days'])}일을 살아 냈다. 환갑이다! 불가에 모여 잔치를 열자.", "legend")
                if p.present:
                    p.say(f"눈 뜬 지 {int(B['hg.days'])}일. 호랑이와 추위와 굶주림을 넘어 여기까지 왔다. 환갑잔치를 열자 (불 곁, 이웃 {int(B['hg.need'])}명, 먹을 것).", "good")

    def _cmd_hg_feast(self, p, msg):
        if not getattr(p, "hg_due", False) or getattr(p, "hg_done", False):
            return p.say("잔치를 열 까닭이 없다." if not getattr(p, "hg_done", False) else "환갑잔치는 벌써 치렀다.")
        if not any(f.lit and dist(f.x, f.y, p.x, p.y) <= B["hg.fire_r"] for f in self.fires.values()):
            return p.say("잔치는 타는 불 곁에서 연다.")
        guests = [o for o in self.people.values() if o is not p and o.alive and o.present and not o.downed
                  and dist(o.x, o.y, p.x, p.y) <= B["hg.r"]]
        if len(guests) < int(B["hg.need"]):
            return p.say(f"이웃이 {int(B['hg.need'])}명은 모여야 잔치다 (지금 {len(guests)}명).")
        need = int(B["hg.food"])
        have = sum(p.inv[k] * (2 if k in DOUBLE else 1) for k in p.inv if _food(k))
        if have < need:
            return p.say(f"상에 올릴 먹을 것이 모자라다 ({have}/{need}, 떡·술은 둘 몫).")
        left = need
        for k in sorted((k for k in list(p.inv) if _food(k)), key=lambda k: k not in DOUBLE):
            while left > 0 and p.inv.get(k, 0) > 0:
                p.take(k)
                left -= 2 if k in DOUBLE else 1
            if left <= 0:
                break
        p.hg_done = True
        p.hg_due = False
        p.hg_flower_until = self.t + B["hg.flower"]
        p.joy = max(getattr(p, "joy", 0.0), B["hg.joy"])
        gifts = []
        for o in guests:
            o.hunger = min(100.0, o.hunger + B["hg.meal"])
            o.joy = max(getattr(o, "joy", 0.0), B["hg.joy"])
            o.hg_guest = getattr(o, "hg_guest", 0) + 1
            o.known.add(p.id)
            p.known.add(o.id)
            if o.bot:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
                g = next((k for k in o.inv if o.inv[k] > 0 and k not in ("휴대폰", "라이터")), None)
                if g and p.add(g) > 0:
                    o.take(g)
                    gifts.append(f"{self.label_for(p, o)}의 {g}")
            else:
                o.out.append({"k": "good", "m": f"{self.label_for(o, p)}의 환갑잔치! 상다리가 휘게 차린 음식을 나눠 먹고 \"만수무강하소서\" 큰절을 올렸다."})
        p.hunger = min(100.0, p.hunger + B["hg.meal"])
        self.broadcast(f"{p.name}의 환갑잔치가 열렸다. 불가에서 웃음소리와 노랫가락이 흘러나온다.", "legend", p.x, p.y, 400)
        p.say(f"환갑잔치를 열었다! 이웃 {len(guests)}명이 큰절을 올리고 \"만수무강하소서\" 빈다. 머리에 붉은 꽃을 꽂았다."
              + (" 축하 선물: " + ", ".join(gifts) + "." if gifts else ""), "good")
        return True
