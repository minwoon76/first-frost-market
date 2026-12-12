"""제세동기 (삼백예순넷째 장 "제세동기").

- 발명(invent): 제세동기(구리 2 + 쇠 1 + 가죽 1 + 전지 1, 돌도끼; 손에 드는 물건):
  가죽 상자에 구리 판 둘, 전지를 줄줄이 이은 충전 통. 지하철 역 벽에 걸려 있던 빨간 상자 그것.
  그날 객차 안에서 그 상자가 있었다면, 하고 몇 번이나 생각했다.
- 쓰러진 사람을 일으킬 때 가방에 제세동기가 있으면 일으키는 시간이 B["aed.k"]배로 짧고,
  일어난 사람의 체력이 적어도 B["aed.hp"]이다. 한 번에 충전 하나를 쓰고, 충전이 없으면 전지 하나로 B["aed.uses"]번 채운다.
  전지도 충전도 없으면 그냥 맨손으로 일으킨다.
- 기록: aed_made, aed_saves, aed_cells.
"""
from ..config import B

AED, CELL = "제세동기", "전지"


class JesedongSystem:
    COMMANDS = {}

    def aed_made(self, p, name):
        if name != AED:
            return
        p.aed_made = getattr(p, "aed_made", 0) + 1
        p.aed_left = max(getattr(p, "aed_left", 0), int(B["aed.uses"]))   # 만들 때 넣은 전지로 가득
        if p.aed_made <= 1 and not p.bot:
            p.say("가죽 상자에 구리 판 둘을 달았다. 쓰러진 사람 가슴에 대고 쿵! 그날 객차 안에 이게 있었다면.", "good")

    def aed_ready(self, p):
        return bool(p.inv.get(AED)) and (getattr(p, "aed_left", 0) > 0 or bool(p.inv.get(CELL)))

    def aed_k(self, p):
        """social._start_revive: 일으키는 시간 배수"""
        return B["aed.k"] if self.aed_ready(p) else 1.0

    def aed_revived(self, p, o):
        """social._finish_revive: 제세동기로 일으켰다."""
        if not self.aed_ready(p):
            return
        if getattr(p, "aed_left", 0) <= 0:
            p.take(CELL)
            p.aed_left = int(B["aed.uses"])
            p.aed_cells = getattr(p, "aed_cells", 0) + 1
        p.aed_left -= 1
        o.hp = max(o.hp, B["aed.hp"])
        p.aed_saves = getattr(p, "aed_saves", 0) + 1
        self.broadcast("", "sound", p.x, p.y, 20, snd="zap")
        p.say(f"\"물러서요!\" 구리 판을 가슴에 대고... 쿵! {self.label_for(p, o)}이(가) 컥 하고 숨을 몰아쉰다. (충전 {p.aed_left}번 남음)", "good")
        o.out.append({"k": "good", "m": "가슴이 쿵 하고 울리더니 숨이 돌아왔다. 몸에 힘이 들어간다."})
