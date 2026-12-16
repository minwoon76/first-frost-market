"""곶감 (아흔둘째 장 "곶감").

- 가을에 덤불(bush)에서 열매를 따다 보면 B["gam.chance"] 확률로 잘 익은 **감**도 딴다 (gathering → gam_pick).
- 감을 덕장에 걸면(rack.py RAW "감" → "곶감") 바람에 꾸덕꾸덕 말라 **곶감**이 된다. 상하지 않고 무척 달다.
- 곶감을 이웃에게 건네면 고마움이 B["gam.thanks"] 쌓인다 (gotgam_gifts).
- 기록: gam_picked, gotgam_gifts.
"""
from ..config import B


class GotgamSystem:
    def gam_pick(self, p, r):
        if r.kind != "bush" or self.season != "가을" or self.rng.random() >= B["gam.chance"] * self.ldr_gam(p):   # 사다리 (sadari.py)
            return
        if p.add("감") > 0:
            p.gam_picked = getattr(p, "gam_picked", 0) + 1
            p.out.append({"k": "got", "m": "+감", "item": "감"})
            if not p.bot and p.gam_picked <= 3:
                p.say("가지 끝에 주홍빛 감이 달려 있었다! 덕장에 걸어 말리면 곶감이 된다.", "good")

    def gotgam_gift(self, p, o, item):
        if item != "곶감":
            return
        p.gotgam_gifts = getattr(p, "gotgam_gifts", 0) + 1
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + B["gam.thanks"]
