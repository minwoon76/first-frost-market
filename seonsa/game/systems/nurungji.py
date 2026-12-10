"""누룽지와 숭늉 (이백두째 장 "누룽지와 숭늉").

- 쌀밥·보리밥을 지으면 솥 바닥이 눌어 B["nurung.chance"] 확률로 **누룽지**가 하나 더 나온다.
  가마솥 곁(sot_near)에서 지으면 늘 눋는다.
- 누룽지(food): 바삭한 주전부리. 가볍고 오래 가서 먼 길 품에 넣고 다니기 좋다.
- **숭늉**(레시피: 누룽지 1, 토기, 불 → 2): 구수한 숭늉을 마시면 속이 따뜻해지고(warmth),
  배탈(sickness ill "배탈")이 B["nurung.cure"] 확률로 낫는다. 밥 먹고 마시면 기운 B["nurung.stamina"].
- 기록: nurung_got, sungnyung_drunk, sungnyung_cured.
"""
from ..config import B

CRUST = "누룽지"
DRINK = "숭늉"


class NurungjiSystem:
    COMMANDS = {}

    def nurung_made(self, p, name):
        """_finish_craft 에서 만든 뒤 부른다."""
        if name not in ("쌀밥", "보리밥"):
            return
        if not self.sot_near(p) and self.rng.random() >= B["nurung.chance"]:
            return
        if p.add(CRUST, 1) <= 0:
            return
        p.nurung_got = getattr(p, "nurung_got", 0) + 1
        p.out.append({"k": "got", "m": "+누룽지", "item": CRUST})
        if p.nurung_got <= 2:
            p.say("솥 바닥에 밥이 노릇하게 눌었다. 누룽지다! 그냥 씹어도 고소하고, 물 붓고 끓이면 숭늉이 된다.", "good")

    def sungnyung_drink(self, p):
        p.sungnyung_drunk = getattr(p, "sungnyung_drunk", 0) + 1
        p.stamina = min(100.0, getattr(p, "stamina", 100.0) + B["nurung.stamina"])
        if getattr(p, "ill", "") == "배탈":
            if self.rng.random() < B["nurung.cure"]:
                p.sungnyung_cured = getattr(p, "sungnyung_cured", 0) + 1
                self.cure(p)
                p.say("구수한 숭늉 한 사발에 뒤틀리던 속이 가라앉았다.", "good")
                return
            p.say("숭늉을 마셨다. 속이 조금 편하다. 한 사발 더 마셔 보자.", "info")
