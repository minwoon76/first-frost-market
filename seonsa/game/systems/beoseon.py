"""버선 (이백여든여덟째 장 "버선").

- **버선**(삼베 1, 솜 1): 삼베 겉감에 솜을 두어 발을 감싸는 겨울 버선. 가방에 있으면 신은 것으로 친다.
  추위가 ×B["bs.cold"]배로 덜하고 (weather_cold), 겨울 밖에서 동상이 차오르는 빠르기도 ×B["bs.dong"]배 (dongsang).
  화면엔 신발 위로 하얀 버선목 (gear "beoseon").
- **동지헌말**: 동짓날 이웃에게 새 버선을 지어 드리면, 해가 길어지는 날 그 그림자를 밟고 오래 사시라는 뜻.
  받은 이와 둘 다 기쁘고 (B["bs.joy"]), 주민이면 크게 고마워한다 (helped +B["bs.helped"]) (bs_dongji).
- 기록: bs_made, bs_dongji.
"""
from ..config import B

BEOSEON = "버선"


class BeoseonSystem:
    COMMANDS = {}

    def bs_cold(self, p):
        return B["bs.cold"] if p.has(BEOSEON) else 1.0

    def bs_dong(self, p):
        return B["bs.dong"] if p.has(BEOSEON) else 1.0

    def bs_made_note(self, p, name):
        if name == BEOSEON:
            p.bs_made = getattr(p, "bs_made", 0) + 1

    def bs_gift(self, p, o, item):
        """social._give: 동짓날 버선 (동지헌말)."""
        if item != BEOSEON or not self.is_dongji():
            return
        p.bs_dongji = getattr(p, "bs_dongji", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["bs.joy"])
        o.joy = max(getattr(o, "joy", 0.0), B["bs.joy"])
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["bs.helped"])
        else:
            o.out.append({"k": "good", "m": f"동짓날 {self.label_for(o, p)}이(가) 새 버선을 지어 건넨다. \"해가 길어지는 날, 그림자 밟고 오래 사시라고.\" 발이 벌써 따뜻하다."})
        p.say(f"동짓날 {self.label_for(p, o)}에게 새 버선을 지어 드렸다 (동지헌말). 오래오래 건강하라는 마음을 담았다.", "good")
