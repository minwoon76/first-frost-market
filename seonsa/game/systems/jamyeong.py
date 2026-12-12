"""자명종 (삼백여든셋째 장 "자명종").

- 발명(invent): 자명종(쇠 1 + 구리 1 + 유리 1, 돌도끼; 손에 드는 물건): 태엽 감는 쇠 종 시계.
  출근길마다 울리던 그 따르릉. 여기서는 살리려고 울린다.
- 쓰기(use "자명종"): 맞춰 둔다 / 끈다 (만들면 맞춰져 있다).
- 맞춰 둔 채 자면:
  - 곁 불의 땔감이 B["clk.fuel"]초 밑으로 사그라들고 장작더미도 비었는데 가방에 땔감이 있으면 "따르릉!" 깨운다 (하룻밤 B["clk.max"]번).
    불이 꺼져 얼어서 깨기 전에 땔감을 넣을 수 있다.
  - 동틀 녘(어둠 B["clk.dawn"] 밑) 조금 일찍 깨운다: B["clk.secs"]초 동안 부지런해 일이 B["clk.work"]배 시간에 끝난다.
- 기록: clk_made, clk_fires(불 때문에 깨운 수), clk_mornings, clk_on.
"""
from ..config import B, ITEMS

CLK = "자명종"


class JamyeongSystem:
    COMMANDS = {}

    def clk_made(self, p, name):
        if name != CLK:
            return
        p.clk_made = getattr(p, "clk_made", 0) + 1
        p.clk_on = True
        if p.clk_made <= 1 and not p.bot:
            p.say("쇠 종 두 개 사이에 망치를 달고 태엽을 감았다. 째깍째깍... 출근길마다 울리던 그 소리. 이번엔 살리려고 울린다.", "good")

    def clk_use(self, p):
        if not p.inv.get(CLK):
            return False
        p.clk_on = not getattr(p, "clk_on", False)
        p.say("자명종을 맞춰 두었다. 불이 사그라들거나 동이 트면 울린다." if p.clk_on else "자명종을 껐다.", "info")
        return True

    def _clk_ready(self, p):
        return p.inv.get(CLK) and getattr(p, "clk_on", False)

    def clk_sleep(self, p):
        """sleep 루프: 울려서 깨웠으면 True."""
        if not self._clk_ready(p):
            return False
        if self.dark < B["clk.dawn"] and getattr(p, "clk_morn_day", -1) != self.day_no:
            p.clk_morn_day = self.day_no
            p.action = None
            p.clk_until = self.t + B["clk.secs"]
            p.clk_mornings = getattr(p, "clk_mornings", 0) + 1
            p.say("따르르릉! 자명종이 동트기 전에 깨웠다. 일찍 일어난 새가... 오늘은 몸이 날래다.", "good")
            return True
        f = self.fire_at(p.x, p.y, 1.0)
        if not f or f.fuel >= B["clk.fuel"] or f.pile:
            return False
        if not any(ITEMS.get(k, {}).get("fuel") for k in p.inv):
            return False
        night = int(self.day_no)
        if getattr(p, "clk_fire_day", None) != night:
            p.clk_fire_day, p.clk_fire_n = night, 0
        if p.clk_fire_n >= B["clk.max"]:
            return False
        p.clk_fire_n += 1
        p.clk_fires = getattr(p, "clk_fires", 0) + 1
        p.action = None
        p.say("따르르릉! 자명종에 눈을 떴다. 불이 사그라든다. 땔감을 넣자!", "warn")
        return True

    def clk_work(self, p):
        """_set_action: 자명종에 일찍 깬 아침은 일이 빠르다."""
        return B["clk.work"] if getattr(p, "clk_until", 0.0) > self.t else 1.0
