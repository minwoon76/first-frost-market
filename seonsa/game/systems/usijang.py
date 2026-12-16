"""우시장 (칠백아흔다섯째 장 "우시장").

- 장날 보부상은 소 거간도 한다. 다 자란 소를 보부상 곁에서 팔 수 있다 (usj_sell{id}).
  · 값 = B["usj.base"] + 살찐 만큼(어른 소가 된 뒤 여물 먹은 번 × B["usj.per"], 쇠죽은 두 번 친다, B["usj.cap"]번까지).
    잘 먹여 살찌운 소일수록 값을 쳐준다 ("소 팔아 자식 공부시킨다").
  · 송아지는 아직 어려 값을 못 받는다.
  · 정든 소를 보내면 마음이 허전하다 (기쁨 B["usj.sad"]로). 코뚜레·워낭도 소와 함께 간다.
- 기록: usj_fat(살찐 번), usj_sold, usj_earned.
"""
from ..config import B

OX, MONEY = "소", "조가비"


class UsijangSystem:
    COMMANDS = {"usj_sell": ("_cmd_usj_sell", True)}

    def usj_fed(self, p, mash):
        """cow_feed: 어른 소가 먹을 때마다 살이 오른다."""
        p.usj_fat = getattr(p, "usj_fat", 0) + (2 if mash else 1)

    def usj_price(self, p):
        return int(B["usj.base"] + min(getattr(p, "usj_fat", 0), int(B["usj.cap"])) * B["usj.per"])

    def _cmd_usj_sell(self, p, msg):
        s = self._bobu_near(p, msg)
        if not s:
            return
        if not p.inv.get(OX):
            if p.inv.get("송아지"):
                return p.say("보부상이 송아지를 훑어보더니 고개를 젓는다. \"아직 어려서 값을 못 쳐주오. 키워서 오시오.\"")
            return p.say("팔 소가 없다.")
        price = self.usj_price(p)
        p.take(OX)
        p.add(MONEY, price)
        fat = getattr(p, "usj_fat", 0)
        p.usj_fat = 0
        p.ktr_fit = None
        p.wnn_hung = None
        p.usj_sold = getattr(p, "usj_sold", 0) + 1
        p.usj_earned = getattr(p, "usj_earned", 0) + price
        p.joy = min(getattr(p, "joy", 0.0), B["usj.sad"])
        self.barn_mark(p)
        self.structs_changed = True
        fatline = "살이 통통 올라 보부상이 엉덩이를 두드리며 값을 후하게 쳐준다." if fat >= int(B["usj.cap"]) // 2 else "보부상이 갈비뼈를 만져 보고는 값을 깎는다. 더 먹여 살찌울걸."
        p.say(f"정든 소를 보부상에게 넘겼다. {fatline} 조가비 {price}개. 음매— 고삐에 끌려가며 자꾸 뒤돌아본다. 마음 한쪽이 휑하다.", "info")
        self.chr_add(f"{p.name}이(가) 장날에 키운 소를 조가비 {price}개에 팔았다")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 보부상에게 소를 넘긴다. 소가 자꾸 뒤돌아본다.", p.x, p.y)
        return True

    def usj_view(self, p):
        if not p.inv.get(OX):
            return None
        return [getattr(p, "usj_fat", 0), self.usj_price(p), int(B["usj.cap"])]
