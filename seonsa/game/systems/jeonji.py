"""전지 (삼백스물다섯째 장 "전지").

- 발명(invent): 전지(구리 1 + 쇠 1 + 소금 1 + 삼베 1): 구리판과 쇠판 사이에 소금물 적신 삼베를 끼워 켜켜이 쌓는다.
  과학 시간에 본 볼타 전지. 손끝이 찌릿하다.
- 쓰기(items._use "전지"): 휴대폰이 있으면 배터리를 B["jeonji.charge"]초 채운다 (많아야 B["jeonji.cap"]초). 전지는 닳아 없어진다.
  처음 켜진 화면엔 지하철 그날의 부재중 전화가 떠 있다 (한 번).
- 기록: jj2_made, jj2_charged, jj2_secs.
"""
from ..config import B

CELL, PHONE = "전지", "휴대폰"


class JeonjiSystem:
    COMMANDS = {}

    def jj2_made(self, p, name):
        if name != CELL:
            return
        p.jj2_made = getattr(p, "jj2_made", 0) + 1
        if p.jj2_made <= 1 and not p.bot:
            p.say("구리판과 쇠판 사이에 소금물 적신 삼베를 끼워 쌓았다. 혀를 대니 찌릿! 전기다. 과학 시간에 본 볼타 전지.", "good")

    def jj2_use(self, p):
        """items._use: 전지로 휴대폰을 채운다."""
        if not p.has(PHONE):
            return p.say("전기를 쓸 데가 없다. 휴대폰이 있어야 한다.")
        cap = B["jeonji.cap"]
        if p.phone_batt >= cap:
            return p.say("휴대폰 배터리가 넉넉하다.")
        p.take(CELL)
        add = min(B["jeonji.charge"], cap - p.phone_batt)
        first = getattr(p, "jj2_charged", 0) == 0
        p.phone_batt += add
        p.jj2_charged = getattr(p, "jj2_charged", 0) + 1
        p.jj2_secs = getattr(p, "jj2_secs", 0.0) + add
        if first and not p.bot:
            p.say("전선 대신 구리 끈을 단자에 대자... 화면이 깜빡 켜졌다! 부재중 전화 37통. 엄마, 팀장님, 엄마, 엄마. 손이 떨린다.", "good")
        elif not p.bot:
            p.say(f"전지를 대 휴대폰을 {int(add)}초 채웠다. 손전등을 켤 수 있다.", "good")
        return True
