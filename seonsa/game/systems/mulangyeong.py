"""물안경과 진주 (사백열째 장 "물안경").

- 발명(invent): 물안경(유리 1 + 가죽 1 + 끈 1; 손물건, wear "goggles"): 동그란 유리 둘을 가죽 테에 박아 끈으로 묶는다.
  여름휴가 바닷가에서 쓰던 물안경.
- 잠수(dive): 물안경을 지니고 강물 곁(다슬기 줍는 곳)에서, 얼지 않은 철(겨울 빼고)·물이 안 불었을 때·밝을 때.
  B["dive.time"]초 숨 참고 강바닥을 뒤진다 → 조가비 B["dive.shells"]개 안팎, B["dive.pearl"] 확률로 **진주**.
  물이 차서 체온 B["dive.cold"]가 깎인다 (여름엔 절반).
- 진주(value 높음): 가판에서 비싸게 팔린다. 쓰기(use "진주")는 곁(3m) 사람에게 선물: 둘 다 기쁘고, 주민이면 크게 고마워한다.
- 기록: dive_made, dive_count, dive_pearls, pearl_gifts.
"""
from ..config import B
from ..terrain import dist

GOGGLES, PEARL, SHELL = "물안경", "진주", "조가비"


class MulangyeongSystem:
    COMMANDS = {"dive": ("_cmd_dive", True)}

    def dive_made(self, p, name):
        if name != GOGGLES:
            return
        p.dive_made = getattr(p, "dive_made", 0) + 1
        if p.dive_made <= 1 and not p.bot:
            p.say("동그란 유리 둘을 가죽 테에 박고 끈을 맸다. 여름휴가 바닷가에서 쓰던 물안경이다. 강바닥이 훤히 보이겠다.", "good")

    def _cmd_dive(self, p, msg):
        if not p.has(GOGGLES):
            return p.say("물안경이 있어야 물속이 보인다.")
        if not self.muk_water(p):
            return p.say("강물 곁으로 가야 잠수한다.")
        if self.season == "겨울":
            return p.say("강이 얼었거나 물이 너무 차다. 날이 풀리면 들어가자.")
        if self.flood >= B["muk.flood"]:
            return p.say("물이 불어 흙탕물이다. 물이 빠지면 들어가자.")
        if self.dark > 0.6:
            return p.say("깜깜해서 물속이 안 보인다. 밝을 때 들어가자.")
        self._set_action(p, "dive", B["dive.time"], {})
        return True

    def _finish_dive(self, p, a):
        if not self.muk_water(p):
            return
        p.dive_count = getattr(p, "dive_count", 0) + 1
        cold = B["dive.cold"] * (0.5 if self.season == "여름" else 1.0)
        p.warmth = max(0.0, p.warmth - cold)
        n = max(0, int(round(self.rng.gauss(B["dive.shells"], 1.0))))
        got = p.add(SHELL, n) if n else 0
        pearl = self.rng.random() < B["dive.pearl"] and p.add(PEARL)
        parts = []
        if got:
            parts.append(f"조가비 {got}")
            p.out.append({"k": "got", "m": f"+{SHELL} {got}", "item": SHELL})
        if pearl:
            p.dive_pearls = getattr(p, "dive_pearls", 0) + 1
            p.out.append({"k": "got", "m": f"+{PEARL}", "item": PEARL})
            first = p.dive_pearls == 1
            return p.say(f"푸하! 강바닥 조개를 비틀어 열자 안에서 뽀얀 진주가 굴러 나왔다!{' 첫 진주다!' if first else ''} ({', '.join(parts + ['진주 1'])})", "good")
        p.say("숨을 꾹 참고 강바닥을 더듬었다." + (f" {', '.join(parts)}개를 건졌다." if parts else " 빈손이다.") + (" 조개 속에 진주가 숨어 있을지도." if p.dive_count <= 2 else ""), "good" if parts else "info")

    def pearl_give(self, p):
        """items._use "진주": 곁 사람에게 선물."""
        best, bd = None, 3.0
        for o in self.people.values():
            if o is p or not o.active:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d <= bd:
                best, bd = o, d
        if best is None:
            return p.say("진주는 곁에 있는 사람에게 건넨다. 곁에 아무도 없다.")
        if not best.add(PEARL):
            return p.say(f"{self.label_for(p, best)}의 가방이 꽉 찼다.")
        p.take(PEARL)
        p.pearl_gifts = getattr(p, "pearl_gifts", 0) + 1
        joy = B["dive.joy"]
        p.joy = max(getattr(p, "joy", 0.0), joy)
        best.joy = max(getattr(best, "joy", 0.0), joy)
        if best.bot:
            best.bot.helped[p.id] = best.bot.helped.get(p.id, 0) + int(B["dive.helped"])
        else:
            best.out.append({"k": "good", "m": f"{self.label_for(best, p)}이(가) 뽀얀 진주 한 알을 손에 쥐여 준다."})
        return p.say(f"{self.label_for(p, best)}에게 강에서 건진 진주를 건넸다. 눈이 동그래지며 활짝 웃는다.", "good")
