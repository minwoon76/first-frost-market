"""우물 치기 (이백쉰여덟째 장 "우물 치기").

- 우물은 날이 갈수록 낙엽·이끼·흙이 가라앉아 물이 흐려진다: 우물 inv "친날"(마지막으로 친 날)부터 지난 날수가 흐림.
  처음 보는 우물은 그날을 친날로 삼는다 (_step_uchigi).
- 흐림이 B["uchi.dirty"]일을 넘긴 우물에서 물을 긷거나 마시면(well_used) B["uchi.sick"] 확률로 배탈이 난다 (uchi_sick).
- 우물 곁에서 우물 치기(uchi_clean{id}, B["uchi.time"]초): 고인 물을 퍼내고 바닥 흙을 걷어 친날을 오늘로 한다.
  곁(B["uchi.r"]m)에 같이 치는 이웃이 있으면 둘 다 기쁘다(uchi_helpers). 칠석에 치면 우물고사: 기쁨 ×2 (uchi_gosa).
- 기록: uchi_cleans, uchi_helpers, uchi_gosa, uchi_sick.
"""
from ..config import B
from ..terrain import dist

WELL = "우물"
KEY = "친날"


class UchigiSystem:
    COMMANDS = {"uchi_clean": ("_cmd_uchi_clean", True)}

    def uchi_days(self, s):
        return max(0, self.day_no - int(s.inv.get(KEY, self.day_no)))

    def uchi_dirty(self, s):
        return self.uchi_days(s) >= int(B["uchi.dirty"]) * self.bdc_slow(s) * self.yal_clear(s)   # 버들치가 사는 우물 (beodeulchi.py), 용알 뜬 우물 (yongal.py)

    def _step_uchigi(self, dt):
        acc = getattr(self, "_uchi_acc", 0.0) + dt
        if acc < 5.0:
            self._uchi_acc = acc
            return
        self._uchi_acc = 0.0
        for s in self.structs.values():
            if s.kind == WELL and KEY not in s.inv:
                s.inv[KEY] = self.day_no
                self.structs_changed = True

    def uchi_sick(self, s, p):
        """흐린 우물물을 썼다: 배탈이 날 수 있다 (well.well_used)."""
        if s.kind != WELL or not self.uchi_dirty(s) or self.rng.random() >= B["uchi.sick"]:
            return
        if self.fall_ill(p, "배탈"):
            p.uchi_sick = getattr(p, "uchi_sick", 0) + 1
            p.say("물에서 흙내가 난다... 우물이 흐려졌다. 배가 살살 아프다. 우물을 쳐야겠다.", "warn")

    def _cmd_uchi_clean(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != WELL:
            return p.say("우물 곁에서 칠 수 있다.")
        if self.uchi_days(s) < 1:
            return p.say("오늘 이미 친 우물이다. 물이 맑다.")
        self._set_action(p, "uchi", B["uchi.time"], {"id": s.id})
        return True

    def _finish_uchi(self, p, a):
        s = self.structs.get(a.get("id"))
        if not s or s.kind != WELL or dist(p.x, p.y, s.x, s.y) > 4.0:
            return
        was = self.uchi_days(s)
        s.inv[KEY] = self.day_no
        self.structs_changed = True
        p.uchi_cleans = getattr(p, "uchi_cleans", 0) + 1
        gosa = self.is_chilseok()
        k = 2.0 if gosa else 1.0
        friends = [o for o in self.people.values() if o is not p and o.alive and not o.downed and dist(o.x, o.y, s.x, s.y) <= B["uchi.r"]]
        if gosa:
            p.uchi_gosa = getattr(p, "uchi_gosa", 0) + 1
        msg = "고인 물을 두레박으로 퍼내고 바닥 흙과 낙엽을 걷어 냈다. " + ("맑은 물이 새로 솟는다!" if was >= int(B["uchi.dirty"]) else "물이 한결 맑아졌다.")
        if gosa:
            msg += " 칠석날 우물고사: 우물 곁에 정화수 한 그릇 떠 놓고 물이 마르지 않기를 빌었다."
        if friends:
            msg += " 이웃과 함께 치니 금방이다."
        p.say(msg, "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 우물을 쳤다.", p.x, p.y)
        p.joy = max(getattr(p, "joy", 0.0), B["uchi.joy"] * k * (1.5 if friends else 1.0))
        for o in friends:
            o.joy = max(getattr(o, "joy", 0.0), B["uchi.joy"] * k)
        if friends:
            p.uchi_helpers = getattr(p, "uchi_helpers", 0) + len(friends)
