"""고수레 (이백서른두째 장 "고수레").

- 들일하다 밥을 먹기 전, 첫술을 떼어 "고수레!" 하고 밭에 던진다 (명령 gosure{밭·논 id}, 하루 한 번).
  내 밭·논 곁(B["gosure.reach"]m)에서, 먹을 것(밥·떡·죽·열매 따위) 하나를 쓴다.
- 들짐승·날짐승과 나눈 셈이라 그 밭은 다음 새벽 까마귀가 씨를 쪼지 않는다 (kkamagwi.py gosure_fed).
  마음이 넉넉해져 기쁨 B["gosure.joy"].
- 기록: gosure_count, gosure_saved(고수레 덕에 까마귀가 지나간 밭 수).
"""
from ..config import B
from ..terrain import dist

FOODS = ("떡", "쌀밥", "보리밥", "콩조밥", "조 죽", "열매", "도토리묵", "쑥떡", "약과", "개암")


class GosureSystem:
    COMMANDS = {"gosure": ("_cmd_gosure", True)}

    def gosure_fed(self, s):
        """kkamagwi 새벽 쪼기에서: 어제(또는 오늘 새벽 전) 고수레한 밭인가."""
        d = getattr(self, "_gosure", {}).get(s.id)
        return d is not None and self.day_no - d <= 1

    def _cmd_gosure(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind not in ("밭", "논") or dist(s.x, s.y, p.x, p.y) > B["gosure.reach"]:
            return p.say("밭이나 논 곁에서 한다.")
        if not self.may_use(p, s):
            return p.say("남의 밭이다.")
        if getattr(p, "gosure_day", None) == self.day_no:
            return p.say("오늘 고수레는 이미 했다.")
        food = next((k for k in FOODS if p.has(k)), None)
        if not food:
            return p.say("떼어 던질 먹을 것이 없다. 밥이나 떡, 열매 하나면 된다.")
        p.take(food)
        p.gosure_day = self.day_no
        p.gosure_count = getattr(p, "gosure_count", 0) + 1
        if not hasattr(self, "_gosure"):
            self._gosure = {}
        self._gosure[s.id] = self.day_no
        p.joy = max(getattr(p, "joy", 0.0), B["gosure.joy"])
        p.say(f"{food} 한 술을 떼어 \"고수레!\" 하고 밭에 던졌다. 날짐승 들짐승과 나눠 먹으니 내일 새벽엔 씨를 덜 쪼겠지.", "good")

    def gosure_saved(self, s, o):
        if o:
            o.gosure_saved = getattr(o, "gosure_saved", 0) + 1
