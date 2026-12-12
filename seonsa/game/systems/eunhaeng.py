"""은행나무 (이백일곱째 장 "은행나무").

- 활엽수 일곱 그루 중 하나는 은행나무다 (그림과 같은 해시: is_eunhaeng). 가을이면 잎이 샛노랗게 물들고 밑에 열매가 떨어진다.
- 가을에 은행나무에서 나무를 하면 B["eh.find"] 확률로 **은행 열매** B["eh.n"]알을 줍는다.
  겉껍질이 고약한 냄새에 옻처럼 살을 짓무르게 한다: 털장갑이 없으면 체력 B["eh.rash"]을 잃고 B["eh.stink"]초 동안 고린내가 난다
  (곁 사람 기쁨이 조금 깎이고, 기록 eh_rash).
- 씻기(eh_wash): 강가나 물가(muk_water)에서 은행 열매의 겉껍질을 벗겨 **은행** 알로 (B["eh.time"]초, FINISH "eunhaeng"). 겨울엔 강이 얼어 못 씻는다.
- 구운 은행(레시피, 은행 5, 불): 쫀득하고 고소하다. 먹으면 기운 B["eh.stamina"]에, 고뿔 기침이 B["eh.cure"] 확률로 멎는다.
  하루에 B["eh.safe"]번 넘게 먹으면 은행 독에 어지럽다 (체력 B["eh.poison"]).
- 기록: eh_found, eh_rash, eh_washed, eh_eaten, eh_cured, eh_poisoned.
"""
from ..config import B
from ..terrain import dist
from .solbang import js_hash, is_pine
from .chik import is_chik
from .daenamu import is_daesup

FRUIT = "은행 열매"
NUT = "은행"


def is_eunhaeng(r):
    return r.kind == "tree" and int(js_hash(r.id, 41) * 7) == 5 and not is_pine(r) and not is_chik(r) and not is_daesup(r)


class EunhaengSystem:
    COMMANDS = {
        "eh_wash": ("_cmd_eh_wash", True),
    }

    def eh_stinky(self, p):
        return self.t < getattr(p, "eh_stink_until", 0.0)

    def eh_find(self, p, r):
        """gathering 이 나무를 한 뒤 부른다."""
        if p.bot or not is_eunhaeng(r) or self.season != "가을" or self.rng.random() >= B["eh.find"]:
            return False
        n = int(B["eh.n"])
        if p.add(FRUIT, n) <= 0:
            return False
        p.eh_found = getattr(p, "eh_found", 0) + 1
        p.out.append({"k": "got", "m": f"+은행 열매 {n}", "item": FRUIT})
        if p.has("털장갑"):
            msg = "샛노란 은행잎 밑에서 말랑한 은행 열매를 주웠다. 고린내가 지독하지만 장갑 낀 손이라 괜찮다."
        else:
            p.hp -= B["eh.rash"]
            p.eh_rash = getattr(p, "eh_rash", 0) + 1
            p.eh_stink_until = self.t + B["eh.stink"]
            p.cause = "은행 독"
            msg = "은행 열매를 맨손으로 주웠다. 으, 구린내! 손이 벌겋게 짓물렀다. 털장갑을 끼고 줍자."
            if p.hp <= 0:
                self._down(p, "은행 독")
        if p.eh_found <= 2:
            p.say(msg + " 물가에서 겉껍질을 씻어 내면 은행 알이 나온다.", "good")
        return True

    def eh_nose(self, p):
        """곁에서 고린내가 나면 기쁨이 깎인다 (_step_eunhaeng)."""
        for q in self.people.values():
            if q is not p and q.alive and self.eh_stinky(q) and dist(q.x, q.y, p.x, p.y) <= 3:
                return q
        return None

    def _cmd_eh_wash(self, p, msg):
        if p.inv.get(FRUIT, 0) < 1:
            return p.say("씻을 은행 열매가 없다. 가을 은행나무 밑에서 줍자.")
        if not self.muk_water(p):
            return p.say("겉껍질을 벗기려면 강가나 물가로 가야 한다.")
        if self.season == "겨울":
            return p.say("물이 얼어 씻을 수 없다.")
        self._set_action(p, "eunhaeng", B["eh.time"], {})

    def _finish_eunhaeng(self, p, a):
        n = int(p.inv.get(FRUIT, 0))
        if n < 1:
            return
        p.take(FRUIT, n)
        got = p.add(NUT, n)
        p.eh_washed = getattr(p, "eh_washed", 0) + got
        p.out.append({"k": "got", "m": f"+은행 {got}", "item": NUT})
        p.say(f"물에 담가 문질러 고린 겉껍질을 벗겼다. 하얗고 단단한 은행 {got}알이 나왔다. 다섯 알이면 불에 구워 먹자.", "good")

    def eh_eat(self, p):
        """items._eat food "eunhaeng"."""
        day = self.day_no
        if getattr(p, "eh_day", None) != day:
            p.eh_day, p.eh_today = day, 0
        p.eh_today = getattr(p, "eh_today", 0) + 1
        p.eh_eaten = getattr(p, "eh_eaten", 0) + 1
        if p.eh_today > B["eh.safe"]:
            p.hp -= B["eh.poison"]
            p.eh_poisoned = getattr(p, "eh_poisoned", 0) + 1
            p.cause = "은행 독"
            p.say("은행을 너무 많이 먹었다. 머리가 핑 돌고 속이 메슥거린다. 은행은 하루에 조금만!", "danger")
            if p.hp <= 0:
                self._down(p, "은행 독")
            return
        p.stamina = min(100.0, getattr(p, "stamina", 100.0) + B["eh.stamina"])
        if getattr(p, "ill", "") == "고뿔" and self.rng.random() < B["eh.cure"]:
            p.eh_cured = getattr(p, "eh_cured", 0) + 1
            self.cure(p)
            p.say("구운 은행을 씹었다. 쫀득하고 고소하다. 콜록거리던 기침이 멎었다.", "good")

    def _step_eunhaeng(self, dt):
        self._eh_acc = getattr(self, "_eh_acc", 0.0) + dt
        if self._eh_acc < 5.0:
            return
        self._eh_acc = 0.0
        for p in self.people.values():
            if not p.alive or p.bot or not p.present:
                continue
            q = self.eh_nose(p)
            if q and getattr(p, "eh_nosed", None) != q.id:
                p.eh_nosed = q.id
                p.joy = min(getattr(p, "joy", 0.0), B["eh.nose_joy"])
                p.out.append({"k": "info", "m": f"{self.label_for(p, q)}한테서 고린내가 진동한다. 은행을 맨손으로 주웠나 보다."})
