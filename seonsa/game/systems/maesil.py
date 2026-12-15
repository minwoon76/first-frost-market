"""매실 (팔백열다섯째 장 "매실").

- 봄에 꽃 핀 늙은 매화나무(maehwa.mae_tree)에 초여름(여름 첫 B["msil.until"]일) 푸른 **매실**이 다닥다닥 열린다.
- 매실 따기(msil_pick): 나무 곁(B["msil.reach"]m), 해마다(여름부터 한 해) 한 번, 매실 B["msil.n"]개.
- 풋매실을 날로 먹으면(items food "msil_raw") 시고 떫다: B["msil.sour"] 확률로 배탈 (sickness.fall_ill "배탈").
- 매실청(레시피: 매실 3 + 꿀 1 + 토기 1 → 2병): 새콤달콤 맑은 청. 마시면(items food "msil") —
  · 체했으면 바로 내려간다 (chehada._che_end, 체해도 넘어간다: che_block 예외),
  · 배탈이 나 있으면 낫는다 (sickness.cure),
  · 여름엔 속이 시원하다: 기쁨 B["msil.joy"].
- 기록: msil_picks, msil_year, msil_sour, msil_drinks, msil_cured.
"""
from ..config import B
from ..terrain import dist

PLUM = "매실"


class MaesilSystem:
    COMMANDS = {"msil_pick": ("_cmd_msil_pick", True)}

    def _msil_year(self):
        return (self.day_no - 1) // 24

    def msil_fruit(self):
        return self.season == "여름" and self.season_day()[0] <= int(B["msil.until"])

    def _cmd_msil_pick(self, p, msg):
        _, x, y = self.mae_tree()
        if dist(x, y, p.x, p.y) > B["msil.reach"]:
            return p.say("늙은 매화나무 곁에서 딸 수 있다.") or True
        if not self.msil_fruit():
            return p.say("매실은 초여름에 열린다. 지금은 가지만 앙상하다.") or True
        yr = self._msil_year()
        if getattr(p, "msil_year", None) == yr:
            return p.say("올해 딸 만큼은 땄다. 나머지는 새들과 이웃 몫이다.") or True
        if p.add(PLUM, int(B["msil.n"])) == 0:
            return p.say("가방이 꽉 찼다.") or True
        p.msil_year = yr
        p.msil_picks = getattr(p, "msil_picks", 0) + 1
        p.say(f"늙은 매화나무에 푸른 매실이 다닥다닥! 매실 {int(B['msil.n'])}개를 땄다. 꿀에 재워 매실청을 담그자. 날로 먹으면 배탈 난다.", "good")
        return True

    def msil_raw(self, p):
        """items food "msil_raw": 풋매실."""
        if self.rng.random() < B["msil.sour"]:
            p.msil_sour = getattr(p, "msil_sour", 0) + 1
            p.say("으, 시고 떫다! 풋매실을 날로 먹었더니 배가 살살 아프다…", "warn")
            if not getattr(p, "ill", ""):
                self.fall_ill(p, "배탈")
        else:
            p.say("으, 시다! 눈이 저절로 감긴다. 날로 먹을 게 아니다.", "info")

    def msil_drink(self, p):
        """items food "msil": 매실청."""
        p.msil_drinks = getattr(p, "msil_drinks", 0) + 1
        cured = False
        if self.che_on(p):   # 체함 (chehada.py)
            self._che_end(p, "매실청을 한 모금 들이켰다. 새콤한 기운이 명치를 쓸어내리더니 꺼억— 체한 게 쑥 내려갔다.")
            cured = True
        if getattr(p, "ill", "") == "배탈":
            self.cure(p)
            cured = True
        if self.mlm_cure(p, "매실청을 한 모금 마셨다. 새콤한 기운에 울렁이던 속이 싹 가라앉는다."):   # 멀미 (meolmi.py)
            cured = True
        if cured:
            p.msil_cured = getattr(p, "msil_cured", 0) + 1
            return
        if self.season == "여름":
            p.joy = max(getattr(p, "joy", 0.0), B["msil.joy"])
            p.say("시원한 물에 매실청을 타 마셨다. 새콤달콤, 더위가 싹 가신다.", "good")
        else:
            p.say("매실청을 한 모금. 새콤달콤 속이 편하다.", "good")

    def msil_view(self, p):
        """[나무 x, y, 딸 수 있나] — 열매 철에 B["msil.show"]m 안."""
        if p.bot or not self.msil_fruit():
            return None
        _, x, y = self.mae_tree()
        if dist(x, y, p.x, p.y) > B["msil.show"]:
            return None
        return [x, y, 0 if getattr(p, "msil_year", None) == self._msil_year() else 1]
