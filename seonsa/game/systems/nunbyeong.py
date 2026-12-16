"""눈병 (칠백일흔일곱째 장 "눈병").

- 여름이면 눈이 시뻘게지는 눈병(아폴로 눈병)이 돌았다. 눈곱이 끼고 따끔거리고, 곁 사람에게 잘 옮는다.
- 걸리는 길:
  · 여름 흙탕물에 멱 감기 (mukgam _finish → nbg_muk): B["nbg.muk"] 확률, 강물이 흐리면(비·큰물) 두 배. 물안경을 지니면 안 걸린다.
  · 옮기: 눈병 걸린 사람 곁(B["nbg.near"]m)에 모두 B["nbg.catch"]초 넘게 붙어 있으면 옮는다 (_step_nunbyeong).
    그날 소금물로 씻은 사람은 덜 옮긴다 (곁에 있는 초가 B["nbg.washed"]배로만 쌓인다).
  · 여름 아침, 마을에 눈병 걸린 이가 없으면 B["nbg.seed"] 확률로 주민 하나가 걸려 온다 ("눈병이 돈다").
- 걸리면 B["nbg.days"]일 (p.nbg_until). 얼굴에 시뻘건 눈 (gear "nbg"), 손일이 B["nbg.slow"]배 느리다 (crafting → nbg_slow),
  밤눈이 어둡다 (view nbgEye → render 둘레 hole 좁게).
- 소금물로 눈 씻기 (nbg_wash): 소금 1 + 물 토기 1 (토기는 돌려받음), 하루 한 번 → 낫는 날이 B["nbg.wash"]일 당겨진다.
- 기록: nbg_caught, nbg_washes, nbg_gave, nbg_dodged(물안경).
"""
from ..config import B
from ..terrain import CYCLE, dist

SALT, WATER_POT, POT, GOGGLES = "소금", "물 토기", "토기", "물안경"


class NunbyeongSystem:
    COMMANDS = {"nbg_wash": ("_cmd_nbg_wash", True)}

    def nbg_sick(self, p):
        return self.t < getattr(p, "nbg_until", 0.0) and p.alive

    def nbg_slow(self, p):
        return B["nbg.slow"] if self.nbg_sick(p) else 1.0

    def _nbg_catch(self, p, src=None):
        if self.nbg_sick(p) or self.tjb_healthy(p):   # 토정비결 건강수 (tojeong.py)
            return False
        p.nbg_until = self.t + B["nbg.days"] * CYCLE
        p.nbg_near = 0.0
        p.nbg_caught = getattr(p, "nbg_caught", 0) + 1
        if src is not None:
            src.nbg_gave = getattr(src, "nbg_gave", 0) + 1
        return True

    def nbg_muk(self, p):
        """멱감기 끝: 덧붙일 글 (걸렸으면)."""
        if self.season != "여름" or self.nbg_sick(p):
            return ""
        if p.has(GOGGLES):
            p.nbg_dodged = getattr(p, "nbg_dodged", 0) + 1
            return ""
        ch = B["nbg.muk"] * (2.0 if (self.weather in ("rain", "storm") or self.flood > 0.2) else 1.0) * self.tjb_water(p)   # 토정비결 물조심
        if self.rng.random() >= ch:
            return ""
        self._nbg_catch(p)
        return "그런데 나와서 눈을 비비니 따끔따끔하다. 흐린 물이 눈에 들어갔나 보다. 눈이 시뻘게졌다… 눈병이다!"

    def _cmd_nbg_wash(self, p, msg):
        if not self.nbg_sick(p):
            return p.say("눈이 말짱하다. 씻을 것 없다.") or True
        if getattr(p, "nbg_wash_day", None) == self.day_no:
            return p.say("오늘은 벌써 소금물로 씻었다. 자꾸 비비면 덧난다.") or True
        if not (p.has(SALT) and p.has(WATER_POT)):
            return p.say("소금 한 줌과 물 토기가 있어야 소금물을 탄다.") or True
        p.take(SALT)
        p.take(WATER_POT)
        p.add(POT, 1)
        p.nbg_wash_day = self.day_no
        p.nbg_washes = getattr(p, "nbg_washes", 0) + 1
        p.nbg_until = max(self.t + 1.0, p.nbg_until - B["nbg.wash"] * CYCLE)
        if self.nbg_sick(p):
            left = (p.nbg_until - self.t) / CYCLE
            p.say(f"미지근한 소금물에 눈을 살살 헹궜다. 따끔하더니 한결 시원하다. 눈곱도 덜 낀다. ({left:.1f}일쯤 더 가겠다)", "good")
        else:
            p.say("소금물로 헹구고 나니 붉은 기가 싹 가셨다. 눈병이 나았다!", "good")
        return True

    def _step_nunbyeong(self, dt):
        if not hasattr(self, "_nbg_acc"):
            self._nbg_acc, self._nbg_seed_day = 0.0, None
        self._nbg_acc += dt
        if self._nbg_acc < 1.0:
            return
        step, self._nbg_acc = self._nbg_acc, 0.0
        people = [p for p in self.people.values() if p.alive and p.present]
        sick = [p for p in people if self.nbg_sick(p)]
        # 여름 아침 주민 하나가 걸려 온다
        if (self.season == "여름" and not self.is_night and self._nbg_seed_day != self.day_no and self.tod > B["nbg.seed_tod"]):
            self._nbg_seed_day = self.day_no
            bots = [p for p in people if p.bot]
            if not sick and bots and self.rng.random() < B["nbg.seed"]:
                b = self.rng.choice(bots)
                self._nbg_catch(b)
                for o in people:
                    if not o.bot and o.active:
                        o.out.append({"k": "info", "m": f"{self.label_for(o, b)}의 눈이 시뻘겋다. 눈병이 돈다! 곁에 오래 붙어 있으면 옮는다."})
        if not sick:
            return
        for p in people:
            if self.nbg_sick(p):
                continue
            src = None
            for s in sick:
                if dist(s.x, s.y, p.x, p.y) <= B["nbg.near"]:
                    src = s
                    break
            if src is None:
                p.nbg_near = max(0.0, getattr(p, "nbg_near", 0.0) - step * 0.5)
                continue
            if not p.bot and p.active and getattr(p, "nbg_warn_day", None) != self.day_no:
                p.nbg_warn_day = self.day_no
                p.say(f"{self.label_for(p, src)}의 눈이 시뻘겋고 눈곱이 꼈다. 눈병이다! 곁에 오래 있으면 옮는다. 조금 떨어지자.", "warn")
            k = B["nbg.washed"] if getattr(src, "nbg_wash_day", None) == self.day_no else 1.0
            p.nbg_near = getattr(p, "nbg_near", 0.0) + step * k
            if p.nbg_near >= B["nbg.catch"] and self._nbg_catch(p, src):
                if not p.bot and p.active:
                    p.say(f"{self.label_for(p, src)} 곁에 오래 붙어 있었더니 눈이 따끔따끔… 눈병이 옮았다! 소금물로 씻자.", "warn")
                if not src.bot and src.active:
                    src.out.append({"k": "info", "m": f"내 눈병이 {self.label_for(src, p)}에게 옮았다. 미안해라…"})

    def nbg_view(self, p):
        """[남은 초, 씻을 수 있나, 오늘 씻었나, 곁(8m) 눈병 걸린 사람 수] 또는 None."""
        if p.bot:
            return None
        near = sum(1 for o in self.people.values() if o is not p and o.alive and o.present and self.nbg_sick(o)
                   and dist(o.x, o.y, p.x, p.y) <= 8.0)
        if not self.nbg_sick(p) and not near:
            return None
        sick = self.nbg_sick(p)
        can = 1 if (sick and getattr(p, "nbg_wash_day", None) != self.day_no and p.has(SALT) and p.has(WATER_POT)) else 0
        return [int(max(0.0, p.nbg_until - self.t)) if sick else 0, can, 1 if getattr(p, "nbg_wash_day", None) == self.day_no else 0, near]
