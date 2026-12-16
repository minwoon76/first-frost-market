"""소 앓이 (칠백아흔일곱째 장 "소 앓이").

- 아침(cow.cow_dung 앞)마다 소·송아지가 앓아누울 수 있다 (cil_morning). 잘 돌보면 거의 안 앓는다:
  · 어제 여물을 못 먹었으면 +B["cil.hungry"], 겨울에 외양간도 쇠죽도 없이 밤을 났으면 +B["cil.cold"],
    비·폭풍 밤을 외양간 없이 났으면 +B["cil.wet"] (그 합이 앓을 확률).
- 앓는 소: 코가 마르고 여물을 깨작거린다. 소똥이 안 나오고, 쟁기를 못 끌고(cow_plow), 송아지는 안 자란다,
  소달구지도 비틀비틀 (sdj 걸음 × B["cil.slow"]).
- B["cil.days"]일 넘게 못 고치면 소가 죽는다 (가방에서 사라지고, 연대기).
- 고치기 (cil_cure): 약초 B["cil.herb"]개를 달여 먹인다. 쇠죽에 타 먹이면(쇠죽 1 더) 꼭 낫고, 약초만이면 B["cil.herb_ok"] 확률로 낫는다
  (못 나아도 앓은 날을 하루 되돌린다).
- 기록: cil_sick(앓기 시작한 날), cil_cured, cil_lost.
"""
from ..config import B

OX, CALF, HERB, MASH = "소", "송아지", "약초", "쇠죽"


class SoalliSystem:
    COMMANDS = {"cil_cure": ("_cmd_cil_cure", True)}

    def cil_on(self, p):
        return getattr(p, "cil_sick", None) is not None and self.cow_of(p) > 0

    def cil_morning(self, p):
        """cow_dung 앞, 아침 한 번. 앓고 있으면 True (소똥 없음)."""
        if self.cil_on(p):
            days = self.day_no - p.cil_sick
            if days >= int(B["cil.days"]):
                k = self.cow_of(p)
                p.take(OX if k == 2 else CALF)
                p.cil_sick = None
                p.cil_lost = getattr(p, "cil_lost", 0) + 1
                p.ktr_fit = None
                p.wnn_hung = None
                p.usj_fat = 0
                p.joy = 0.0
                self.barn_mark(p)
                p.say(("송아지가" if k == 1 else "소가") + " 끝내 일어나지 못했다. 큰 눈을 끔벅이더니 조용히 숨을 거두었다… 약초를 달여 먹일걸.", "danger")
                self.chr_add(f"{p.name}의 {'송아지' if k == 1 else '소'}가 앓다가 죽었다")
                return True
            p.say(f"소가 아직 앓는다. 코가 바싹 말랐다. ({int(B['cil.days']) - days}일 안에 약초를 달여 먹이자)", "danger")
            return True
        fed = getattr(p, "cow_fed_day", None)
        chance = 0.0
        if fed != self.day_no - 1:
            chance += B["cil.hungry"]
        nobarn = self.barn_of(p) is None
        if nobarn and self.season == "겨울" and not self.sjk_warm(p, self.day_no - 1):
            chance += B["cil.cold"]
        if nobarn and self.weather in ("rain", "storm"):
            chance += B["cil.wet"]
        if chance > 0 and self.rng.random() < chance:
            p.cil_sick = self.day_no
            p.say("아침에 보니 소가 콧등이 바싹 말라 엎드려 있다. 여물에 입도 안 댄다. 앓는다! 약초를 달여 먹이자.", "danger")
            return True
        return False

    def cil_slow(self, p):
        return B["cil.slow"] if self.cil_on(p) else 1.0

    def _cmd_cil_cure(self, p, msg):
        if not self.cil_on(p):
            return p.say("소가 앓지 않는다.")
        if p.inv.get(HERB, 0) < int(B["cil.herb"]):
            return p.say(f"소에게 달여 먹일 약초 {int(B['cil.herb'])}개가 있어야 한다.")
        p.take(HERB, int(B["cil.herb"]))
        mash = p.take(MASH, 1)
        if mash or self.rng.random() < B["cil.herb_ok"]:
            p.cil_sick = None
            p.cil_cured = getattr(p, "cil_cured", 0) + 1
            p.say(("쇠죽에 약초 달인 물을 타 먹였다. " if mash else "약초를 진하게 달여 입을 벌려 흘려 넣었다. ")
                  + "한나절 지나니 소가 부스스 일어나 음매— 운다. 코가 촉촉하다. 나았다!", "good")
        else:
            p.cil_sick += 1
            p.say("약초 달인 물을 흘려 넣었다. 조금 기운을 차린 듯하지만 아직 일어서지 못한다. (쇠죽에 타 먹이면 더 잘 듣는다)", "warn")
        return True

    def cil_view(self, p):
        if not self.cil_on(p):
            return None
        return [int(B["cil.days"]) - (self.day_no - p.cil_sick), 1 if p.inv.get(HERB, 0) >= int(B["cil.herb"]) else 0]
