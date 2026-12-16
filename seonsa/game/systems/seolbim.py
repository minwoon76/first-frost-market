"""설빔 (칠백일흔넷째 장 "설빔").

- 설빔(레시피: 삼베 2 + 쪽물 1 + 실 1, 뼈바늘): 설날 아침 갈아입는 새 옷. 소매를 오색 천으로 이어 붙인 색동저고리.
  가방에 있으면 입은 것이다 (view.gear_of → "seolbim", 다른 사람 눈에도 보인다).
- 설날(is_seol), 설빔을 입고 주민 곁(B["sbi.near"]m)을 지나면 하루 한 번 "설빔 곱게 차려입었네" 칭찬 — 기쁨 B["sbi.joy"]초 (sbi_praised).
- 설빔 입고 주민에게 세배하면 (seol._finish_sebae → sbi_sebae) 세뱃돈 조가비 B["sbi.money"]닢을 더 받는다 ("옷 곱게 입었으니").
- 기록: sbi_praised, sbi_money.
"""
from ..config import B
from ..terrain import dist

CLOTHES = "설빔"
PRAISE = ("아이고, 색동 설빔이 고와라! 새해 복 많이 받겠네.", "설빔 차려입으니 사람이 확 달라 보이네!", "소매가 무지개 같구먼. 누가 지어 줬어?")


class SeolbimSystem:
    def sbi_on(self, p):
        return p.inv.get(CLOTHES, 0) > 0

    def sbi_sebae(self, p):
        """주민에게 세배: 설빔을 입었으면 세뱃돈을 더 받는다. 더 받은 닢 수."""
        if not self.sbi_on(p):
            return 0
        got = max(0, p.add("조가비", int(B["sbi.money"])))
        p.sbi_money = getattr(p, "sbi_money", 0) + got
        return got

    def _step_seolbim(self, dt):
        self._sbi_acc = getattr(self, "_sbi_acc", 0.0) + dt
        if self._sbi_acc < 2.0:
            return
        self._sbi_acc = 0.0
        if not self.is_seol():
            return
        for p in self.people.values():
            if p.bot or not p.alive or not getattr(p, "connected", False) or not self.sbi_on(p):
                continue
            if getattr(p, "sbi_day", None) == self.day_no:
                continue
            near = [o for o in self.people.values() if o.bot and o.alive and dist(o.x, o.y, p.x, p.y) <= B["sbi.near"]]
            if not near:
                continue
            o = min(near, key=lambda q: dist(q.x, q.y, p.x, p.y))
            p.sbi_day = self.day_no
            p.sbi_praised = getattr(p, "sbi_praised", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["sbi.joy"])
            p.out.append({"k": "chat", "who": o.id, "name": self.label_for(p, o), "m": PRAISE[(p.sbi_praised + o.id) % len(PRAISE)]})
            p.say("색동 소매를 펄럭이며 설날 아침 마을을 걸으니, 회사 다닐 땐 몰랐던 명절 기분이 난다. 세배 다니면 세뱃돈도 더 받겠다.", "good")

    def sbi_view(self, p):
        """[입었나, 설까지 남은 날, 칭찬받은 번] 또는 None."""
        if p.bot:
            return None
        return [1 if self.sbi_on(p) else 0, self.ygg_days_to_seol(), getattr(p, "sbi_praised", 0)]
