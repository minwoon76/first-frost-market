"""산마루 (오백일흔여섯째 장 "산마루").

- 골짜기 동쪽 끝, 벼랑이 시작되는 곳에 바윗길(돌계단 오솔길)이 있다. 불 자리에서 곧장 동쪽으로 가면 닿는다
  (자리는 땅을 보고 정한다, 저장 안 함). 처음 B["smr.see"]m 안에 오면 알아본다.
- 산마루에 오르기 (smr_climb, 바윗길 곁 B["smr.r"]m, 하루 한 번): 고단함 +B["smr.cost"].
  밤에 횃불 없이는 못 오른다. 겨울엔 칼바람에 체온 -B["smr.wind"].
  꼭대기에서 골짜기가 한눈에 내려다보인다:
  · 지도에 둘레 B["smr.view"]m 가 한꺼번에 그려진다 (out {"k": "peak"} → 클라이언트 map.js).
  · 그 안에 어슬렁거리는 호랑이가 몇 마리인지, 어느 쪽인지 보인다.
  · 기쁨 B["smr.joy"]초, 외로움이 B["smr.ease"] 풀린다. 처음 오르면 마을 이야기에 남는다.
- 해돋이: 동틀 녘(해 뜬 뒤 B["smr.dawn"] 낮 비율 안, 맑은 날)에 오르면 해돋이를 본다 —
  기쁨 B["smr.sun_joy"]초, 향수가 B["smr.sun_hyang"] 풀린다. 처음 보면 마을 이야기에 남는다.
- 기록: smr_seen, smr_climbs, smr_suns, smr_day, smr_tigers(꼭대기에서 본 호랑이 수).
"""
import math

from ..config import B
from ..core import CYCLE
from ..terrain import CAMP, CLIFF, DAY_LEN, W, dist

DIRS = ["동쪽", "남동쪽", "남쪽", "남서쪽", "서쪽", "북서쪽", "북쪽", "북동쪽"]


class SanmaruSystem:
    COMMANDS = {"smr_climb": ("_cmd_smr_climb", True)}

    def smr_spot(self):
        s = getattr(self, "_smr_cache", None)
        if s:
            return s
        y = CAMP[1]
        x = CAMP[0]
        while x < W - 2 and self.cell(x + 2, y) != CLIFF:
            x += 2.0
        self._smr_cache = (round(x - 3.0, 1), round(y, 1))
        return self._smr_cache

    def _smr_near(self, p, r):
        x, y = self.smr_spot()
        return dist(x, y, p.x, p.y) <= r

    def smr_can(self, p):
        if p.bot or not self._smr_near(p, B["smr.r"]) or getattr(p, "smr_day", None) == self.day_no:
            return False
        return self.dark < 0.5 or p.torch > 0

    def smr_dawn(self):
        tod = self.t % CYCLE
        return self.weather == "clear" and self.dark < 0.5 and tod < DAY_LEN * B["smr.dawn"]

    def _cmd_smr_climb(self, p, msg):
        if not self._smr_near(p, B["smr.r"]):
            return p.say("산마루 바윗길 밑으로 가야 오른다.") or True
        if getattr(p, "smr_day", None) == self.day_no:
            return p.say("오늘은 이미 올랐다 왔다. 다리가 후들거린다.") or True
        if self.dark >= 0.5 and p.torch <= 0:
            return p.say("캄캄한 바윗길은 발을 헛디디기 딱 좋다. 횃불을 들거나 동틀 때 오르자.") or True
        p.smr_day = self.day_no
        p.smr_climbs = getattr(p, "smr_climbs", 0) + 1
        if hasattr(self, "_mom_set"):
            self._mom_set(p, getattr(p, "fatigue", 0.0) + B["smr.cost"])
        sx, sy = self.smr_spot()
        lines = ["헉헉 바윗길을 기어올라 산마루에 섰다. 골짜기가 한눈에 내려다보인다. 강이 은빛 띠처럼 굽이친다."]
        if self.season == "겨울":
            p.warmth = max(0.0, p.warmth - B["smr.wind"])
            lines.append("칼바람이 뺨을 때린다. 오래 못 있겠다.")
        tg = [t for t in self.tigers.values() if dist(t.x, t.y, sx, sy) <= B["smr.view"]]
        if tg:
            ds = sorted({DIRS[int(((math.degrees(math.atan2(t.y - sy, t.x - sx)) % 360) + 22.5) % 360 // 45)] for t in tg})
            lines.append(f"저 아래 {', '.join(ds)} 숲가에 누런 그림자가 {len(tg)}마리… 호랑이다. 그쪽은 피해 다니자.")
            p.smr_tigers = getattr(p, "smr_tigers", 0) + len(tg)
        else:
            lines.append("호랑이 그림자는 안 보인다. 오늘은 골짜기가 조용하다.")
        p.joy = max(getattr(p, "joy", 0.0), B["smr.joy"])
        self.lonely_ease(p, B["smr.ease"])
        if p.smr_climbs == 1:
            self.chr_add(f"{p.name}이(가) 산마루에 올라 골짜기를 내려다보았다")
        if self.smr_dawn():
            p.smr_suns = getattr(p, "smr_suns", 0) + 1
            p.joy = max(p.joy, B["smr.sun_joy"])
            if hasattr(self, "_hyang_add"):
                self._hyang_add(p, -B["smr.sun_hyang"])
            lines.append("산 너머로 해가 불끈 솟는다. 지하철 창밖으로 보던 해랑 똑같은 해다. 가슴이 벅차다.")
            if p.smr_suns == 1:
                self.chr_add(f"{p.name}이(가) 산마루에서 해돋이를 보았다")
        p.out.append({"k": "peak", "x": sx, "y": sy, "r": B["smr.view"], "m": "산마루", "sun": 1 if self.smr_dawn() else 0})
        p.say(" ".join(lines), "good")
        return True

    def _step_sanmaru(self, dt):
        self._smr_acc = getattr(self, "_smr_acc", 0.0) + dt
        if self._smr_acc < 5.0:
            return
        self._smr_acc = 0.0
        x, y = self.smr_spot()
        for p in self.people.values():
            if p.bot or not p.alive or not p.active or getattr(p, "smr_seen", None) or dist(x, y, p.x, p.y) > B["smr.see"]:
                continue
            p.smr_seen = self.day_no
            p.say("벼랑 밑에 돌을 계단처럼 쌓은 오솔길이 위로 나 있다. 누가 먼저 다녀갔나? 올라가면 골짜기가 다 보일 것 같다.", "info")

    def smr_view(self, p):
        """[x, y, 오를 수 있나, 해돋이 때인가, 오른 적 있나]."""
        x, y = self.smr_spot()
        if p.bot or dist(x, y, p.x, p.y) > 160:
            return None
        return [x, y, 1 if self.smr_can(p) else 0, 1 if self.smr_dawn() else 0, 1 if getattr(p, "smr_climbs", 0) else 0]
