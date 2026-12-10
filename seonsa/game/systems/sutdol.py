"""숫돌 (이백마흔다섯째 장 "숫돌").

- 숫돌(레시피는 46장 옥 귀걸이 때 것, 돌 2): 거친 돌 둘을 맞대어 만든 칼 가는 돌. 가방에 넣고 다닌다.
- 날 갈기 (명령 sut_sharpen): 숫돌과 날붙이(돌도끼·구리 도끼·쇠도끼·돌날·청동 낫)를 지니고,
  강가(B["sut.reach"]m)에 있거나 물 토기가 있으면 물을 끼얹어 쓱쓱 간다.
  B["sut.secs"]초 동안 나무·돌·풀 베기가 B["sut.k"]배 시간으로 빨라진다 (gathering, sut_speed). 갈 때마다 숫돌이 B["sut.wear"] 닳는다.
- 날은 쓸수록 무뎌진다: 다시 갈 수 있는 건 무뎌진 뒤(남은 시간 B["sut.again"]초 미만).
- 기록: sut_made, sut_sharpens, sut_until, sut_wear(숫돌 닳은 양 0~1).
"""
from ..config import B

STONE = "숫돌"
BLADES = ("쇠도끼", "구리 도끼", "돌도끼", "청동 낫", "돌날")


class SutdolSystem:
    COMMANDS = {"sut_sharpen": ("_cmd_sut_sharpen", True)}

    def sut_made(self, p, name):
        if name != STONE:
            return
        p.sut_made = getattr(p, "sut_made", 0) + 1
        if p.sut_made <= 1:
            p.say("고운 돌을 평평하게 갈아 숫돌을 만들었다. 물을 끼얹어 날을 갈면 나무가 쑥쑥 베어진다.", "good")

    def sut_left(self, p):
        return max(0.0, getattr(p, "sut_until", 0.0) - self.t)

    def sut_speed(self, p, kind):
        if kind not in ("tree", "stone", "grass", "hemp") or self.sut_left(p) <= 0:
            return 1.0
        if not any(p.has(b) for b in BLADES):
            return 1.0
        return B["sut.k"]

    def _cmd_sut_sharpen(self, p, msg):
        if not p.has(STONE):
            return p.say("숫돌이 없다. 돌 둘을 맞대어 갈아 만들자.")
        blade = next((b for b in BLADES if p.has(b)), None)
        if not blade:
            return p.say("갈 날붙이가 없다.")
        if self.sut_left(p) >= B["sut.again"]:
            return p.say("날이 아직 서슬 퍼렇다. 무뎌지면 다시 갈자.")
        river = self.near_river(p.x, p.y, B["sut.reach"])
        if not river and not p.has("물 토기"):
            return p.say("숫돌에 끼얹을 물이 있어야 한다. 강가로 가거나 물 토기를 챙기자.")
        if not river:
            p.take("물 토기")
            p.add("토기", 1)
        p.sut_until = self.t + B["sut.secs"]
        p.sut_sharpens = getattr(p, "sut_sharpens", 0) + 1
        wear = getattr(p, "sut_wear", 0.0) + B["sut.wear"]
        if wear >= 1.0:
            p.take(STONE)
            wear = 0.0
            p.say(f"숫돌에 물을 끼얹고 {blade} 날을 쓱쓱 갈았다. 서슬이 섰다! 숫돌은 닳아 가운데가 움푹 꺼져 다 썼다.", "good")
        else:
            p.say(f"숫돌에 물을 끼얹고 {blade} 날을 쓱쓱 갈았다. 서슬이 퍼렇다! 한동안 나무와 풀이 쑥쑥 베어진다.", "good")
        p.sut_wear = round(wear, 3)
