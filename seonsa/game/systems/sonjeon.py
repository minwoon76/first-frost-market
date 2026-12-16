"""손전등 (삼백일흔다섯째 장 "손전등").

- 발명(invent): 손전등(유리 1 + 구리 1 + 쇠 1 + 전지 1, 돌도끼; 손에 드는 물건):
  쇠 통에 전지를 넣고 구리 선을 이어 앞에 유리를 댔다. 만들 때 넣은 전지로 B["flash.time"]초 켠다.
- 켜기·끄기(use "손전등"): 켜면 횃불처럼 밤길을 밝힌다(p.torch, p.flash_on): 호랑이·늑대가 불빛을 꺼리고,
  밤 안전("torch")도 같다. 그러나 불이 아니라서 몸을 데우지 않고, 모닥불·쥐불·화약에 불을 붙이지 못하고,
  벌을 쫓는 연기도 안 난다. 대신 물에 빠져도, 비바람에도 꺼지지 않는다.
  끄면 남은 전기가 그대로 남는다(flash_left). 다 닳으면 전지 하나를 새로 끼운다.
- 기록: flash_made, flash_ons, flash_cells, flash_secs.
"""
from ..config import B

TORCH_LIKE = "손전등"


class SonjeonSystem:
    COMMANDS = {}

    def flash_lit(self, p):
        return bool(getattr(p, "flash_on", False)) and p.torch > 0

    def flash_made(self, p, name):
        if name != TORCH_LIKE:
            return
        p.flash_made = getattr(p, "flash_made", 0) + 1
        p.flash_left = max(getattr(p, "flash_left", 0.0), B["flash.time"])
        if p.flash_made <= 1 and not p.bot:
            p.say("쇠 통에 전지를 넣고 구리 선을 이어 유리를 댔다. 딸깍- 하얀 빛줄기가 쭉 뻗는다. 비가 와도 안 꺼지는 불빛.", "good")

    def flash_use(self, p):
        if not p.inv.get(TORCH_LIKE):
            return False
        if self.flash_lit(p):
            p.flash_left = p.torch
            p.torch = 0
            p.flash_on = False
            return p.say(f"딸깍, 손전등을 껐다. 전기가 {round(p.flash_left / 60)}분쯤 남았다.")
        if p.torch > 0:
            return p.say("이미 횃불을 들고 있다. 횃불이 꺼지면 손전등을 켜자.")
        if getattr(p, "flash_left", 0.0) <= 0:
            if not p.take("전지"):
                return p.say("손전등 전지가 다 됐다. 전지를 하나 끼워야 한다.")
            p.flash_left = B["flash.time"]
            p.flash_cells = getattr(p, "flash_cells", 0) + 1
        p.torch = p.flash_left
        p.flash_left = 0.0
        p.flash_on = True
        p.flash_ons = getattr(p, "flash_ons", 0) + 1
        p.say(f"딸깍! 하얀 빛줄기가 어둠을 가른다. {round(p.torch / 60)}분은 켤 수 있다. (불빛을 짐승이 꺼린다. 몸은 데워 주지 않는다.)", "good")
        return True

    def flash_tick(self, p, dt):
        """survival: 켜 둔 동안 닳는다 (기록)."""
        if self.flash_lit(p):
            p.flash_secs = getattr(p, "flash_secs", 0.0) + dt

    def flash_out(self, p):
        """survival: p.torch 가 다 됐을 때. 손전등이면 True."""
        if not getattr(p, "flash_on", False):
            return False
        p.flash_on = False
        p.flash_left = 0.0
        p.say("손전등 불빛이 가물가물하더니 꺼졌다. 전지가 다 됐다." + (" 가방의 전지로 갈아 끼우자." if p.inv.get("전지") else ""), "warn")
        return True
