"""다래끼 (오백마흔여섯째 장 "다래끼").

- 하루 한 번(동튼 뒤 첫 _step_daraekki), 씻은 지(clean_until, 비누 장) 오래인 손으로 눈을 비비다 B["drl.base"] 확률로
  눈에 다래끼가 난다 (drl_until, 저장, B["drl.days"]일). 황사 낀 날은 B["drl.dust"]배.
- 다래끼가 나면 눈이 따끔거려 일(채집·만들기)이 B["drl.slow"]배 느리다 (drl_slow).
- 고치기:
  · 따뜻한 찜질 (drl_warm): 불 곁에서 하루 한 번, 남은 날이 B["drl.warm"]만큼 줄어든다.
  · 옛 방법 (drl_stone): 속눈썹 하나를 뽑아 돌(가방의 돌 1) 위에 얹어 길가에 둔다. B["drl.stone_days"]일 안에
    누가(주민) 그 돌을 걷어차면(곁 B["drl.kick"]m, 10초마다 B["drl.kick_odds"]) 다래끼가 그 사람에게 옮아가고 내 눈은 낫는다.
    걷어찬 주민은 며칠 눈을 비빈다 (말뿐, 해는 없다). 사람(다른 접속자)이 차면 정말로 옮는다.
- 기록: drl_n, drl_cured, drl_warms, drl_stones, drl_passed, drl_tried.
"""
from ..config import B
from ..core import CYCLE
from ..terrain import dist


class DaraekkiSystem:
    COMMANDS = {"drl_warm": ("_cmd_drl_warm", True), "drl_stone": ("_cmd_drl_stone", True)}

    def drl_on(self, p):
        return getattr(p, "drl_until", 0.0) > self.t

    def drl_slow(self, p):
        return B["drl.slow"] if self.drl_on(p) else 1.0

    def _drl_give(self, p):
        p.drl_until = self.t + B["drl.days"] * CYCLE
        p.drl_n = getattr(p, "drl_n", 0) + 1

    def _drl_cure(self, p, line):
        p.drl_until = 0.0
        p.drl_cured = getattr(p, "drl_cured", 0) + 1
        p.say(line, "good")

    def _step_daraekki(self, dt):
        self._drl_t = getattr(self, "_drl_t", 0.0) + dt
        if self._drl_t < 10.0:
            return
        self._drl_t = 0.0
        stones = getattr(self, "drl_stones", None) or []
        for s in list(stones):
            owner = self.people.get(s["by"])
            if self.t > s["until"] or not owner or not self.drl_on(owner):
                stones.remove(s)
                continue
            for o in self.people.values():
                if o is owner or not o.alive or not o.active or dist(o.x, o.y, s["x"], s["y"]) > B["drl.kick"]:
                    continue
                if self.rng.random() >= B["drl.kick_odds"]:
                    continue
                stones.remove(s)
                owner.drl_passed = getattr(owner, "drl_passed", 0) + 1
                self._drl_cure(owner, f"{o.name}이(가) 길가 돌을 툭 걷어찼다. 그러자 거짓말처럼 눈이 개운하다! (다래끼가 옮아갔다…)")
                if o.bot:
                    o.say("아얏, 웬 돌부리야… 어째 눈이 근질근질하네.", "info")
                else:
                    self._drl_give(o)
                    o.say("길가 돌을 걷어찼더니 눈이 근질근질하다… 다래끼다!", "warn")
                break
        self.drl_stones = stones
        if self.is_night:
            return
        for p in self.people.values():
            if p.bot or not p.alive or not p.active or getattr(p, "drl_day", None) == self.day_no:
                continue
            p.drl_day = self.day_no
            if self.drl_on(p) or getattr(p, "clean_until", 0.0) > self.t - B["drl.dirty"] * CYCLE:
                continue
            k = B["drl.base"] * (B["drl.dust"] if self.dusty() else 1.0)
            if self.rng.random() < k:
                self._drl_give(p)
                p.say("눈꺼풀이 퉁퉁 붓고 따끔거린다. 다래끼가 났다! 더러운 손으로 눈을 비볐나 보다. (일이 굼뜨다)", "warn")

    def _cmd_drl_warm(self, p, msg):
        if not self.drl_on(p):
            return p.say("눈은 멀쩡하다.") or True
        if not self.fire_at(p.x, p.y):
            return p.say("불 곁에서 천을 데워 눈에 대자.") or True
        if getattr(p, "drl_warm_day", None) == self.day_no:
            return p.say("찜질은 오늘 했다. 내일 또 하자.") or True
        p.drl_warm_day = self.day_no
        p.drl_warms = getattr(p, "drl_warms", 0) + 1
        p.drl_tried = getattr(p, "drl_tried", 0) + 1
        p.drl_until -= B["drl.warm"] * CYCLE
        if p.drl_until <= self.t:
            self._drl_cure(p, "따끈한 찜질에 고름이 빠지고 부기가 쏙 내렸다. 다 나았다!")
        else:
            p.say("불에 데운 천을 눈에 지그시 댔다. 아이고 시원하다… 부기가 조금 빠졌다.", "good")
        return True

    def _cmd_drl_stone(self, p, msg):
        if not self.drl_on(p):
            return p.say("눈은 멀쩡하다.") or True
        if not p.inv.get("돌"):
            return p.say("속눈썹을 얹을 돌이 하나 있어야 한다.") or True
        if any(s["by"] == p.id for s in (getattr(self, "drl_stones", None) or [])):
            return p.say("벌써 길가에 돌을 놓아 두었다. 누가 걷어차길 기다리자.") or True
        p.inv["돌"] -= 1
        if p.inv["돌"] <= 0:
            del p.inv["돌"]
        stones = getattr(self, "drl_stones", None) or []
        stones.append({"x": p.x, "y": p.y, "by": p.id, "until": self.t + B["drl.stone_days"] * CYCLE})
        self.drl_stones = stones
        p.drl_stones = getattr(p, "drl_stones", 0) + 1
        p.drl_tried = getattr(p, "drl_tried", 0) + 1
        p.say("속눈썹 하나를 뽑아 돌 위에 얹어 길가에 두었다. 누가 걷어차면 다래끼가 그리로 간다던데… (할머니 말씀)", "info")
        return True

    def drl_view(self, p):
        if p.bot or not self.drl_on(p):
            return None
        placed = any(s["by"] == p.id for s in (getattr(self, "drl_stones", None) or []))
        return [round((p.drl_until - self.t) / CYCLE, 1), 1 if self.fire_at(p.x, p.y) and getattr(p, "drl_warm_day", None) != self.day_no else 0,
                1 if p.inv.get("돌") and not placed else 0, 1 if placed else 0]
