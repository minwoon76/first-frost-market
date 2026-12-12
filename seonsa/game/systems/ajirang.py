"""아지랑이 (오백스물넷째 장 "아지랑이").

- 봄·여름 맑은 한낮(낮 길이의 B["agj.from"]~B["agj.to"]), 지붕 밖에 있으면 5초마다 B["agj.chance"] 확률로 하루 한 번
  먼 들판(B["agj.min"]~B["agj.max"]m)에 아지랑이가 일렁인다. 그 너머로 잠깐 빌딩 숲과 전철이 보였다 사라진다
  (고향 생각 +B["agj.hyang"]). 그 자리엔 뭔가 반짝인다 — 열차와 함께 떨어진 옛 물건.
- 해 지기 전에 그 자리(B["agj.r"]m)에 가서 뒤지면 (agj_dig) 옛 물건 하나를 줍는다 (RELICS). 라이터가 나오면 횡재.
- 기록: agj(지금 아지랑이 {x, y, day, item}, 저장), agj_day, agj_seen, agj_found.
"""
import math

from ..config import B
from ..terrain import CLIFF, DAY_LEN, H, W, WATER, dist

RELICS = (("깡통", 4), ("볼펜", 3), ("이어폰", 3), ("교통카드", 2), ("초코바", 3), ("라이터", 1), ("우산", 2), ("넥타이", 2))


class AjirangSystem:
    COMMANDS = {"agj_dig": ("_cmd_agj_dig", True)}

    def _agj_pick(self):
        tot = sum(w for _, w in RELICS)
        r = self.rng.random() * tot
        for it, w in RELICS:
            r -= w
            if r < 0:
                return it
        return RELICS[0][0]

    def _agj_time(self):
        return self.season in ("봄", "여름") and self.weather == "clear" and \
            DAY_LEN * B["agj.from"] <= self.tod <= DAY_LEN * B["agj.to"]

    def _step_ajirang(self, dt):
        self._agj_t = getattr(self, "_agj_t", 0.0) + dt
        if self._agj_t < 5.0:
            return
        self._agj_t = 0.0
        for p in self.people.values():
            g = getattr(p, "agj", None)
            if g and (g.get("day") != self.day_no or self.is_night):
                p.agj = None   # 해가 지면 사라진다
            if p.bot or not p.alive or not p.active or p.downed or getattr(p, "agj_day", None) == self.day_no:
                continue
            if not self._agj_time() or self.in_shelter(p.x, p.y) or self.rng.random() >= B["agj.chance"]:
                continue
            spot = self._agj_spot(p)
            if not spot:
                continue
            p.agj_day = self.day_no
            p.agj = {"x": spot[0], "y": spot[1], "day": self.day_no, "item": self._agj_pick()}
            p.agj_seen = getattr(p, "agj_seen", 0) + 1
            if hasattr(self, "_hyang_add"):
                self._hyang_add(p, B["agj.hyang"])
            d = dist(spot[0], spot[1], p.x, p.y)
            way = self._agj_way(p.x, p.y, spot[0], spot[1])
            p.say(f"{way}쪽 들판 위로 아지랑이가 일렁인다. 그 너머로… 빌딩 숲? 전철?! 눈을 비비자 사라졌다. "
                  f"그 자리({int(d)}m쯤)에 뭔가 반짝인다. 해 지기 전에 가 보자.", "info")

    @staticmethod
    def _agj_way(x0, y0, x1, y1):
        dx, dy = x1 - x0, y1 - y0
        if abs(dx) > abs(dy) * 2:
            return "동" if dx > 0 else "서"
        if abs(dy) > abs(dx) * 2:
            return "남" if dy > 0 else "북"
        return ("남" if dy > 0 else "북") + ("동" if dx > 0 else "서")

    def _agj_spot(self, p):
        for _ in range(12):
            a = self.rng.random() * math.pi * 2
            r = B["agj.min"] + self.rng.random() * (B["agj.max"] - B["agj.min"])
            x, y = p.x + math.cos(a) * r, p.y + math.sin(a) * r
            if 40 < x < W - 40 and 40 < y < H - 40 and self.cell(x, y) not in (WATER, CLIFF):
                return (round(x, 1), round(y, 1))
        return None

    def agj_view(self, p):
        g = getattr(p, "agj", None)
        if not g:
            return None
        return [g["x"], g["y"], int(dist(g["x"], g["y"], p.x, p.y))]

    def _cmd_agj_dig(self, p, msg):
        g = getattr(p, "agj", None)
        if not g:
            return p.say("뒤질 데가 없다.")
        if dist(g["x"], g["y"], p.x, p.y) > B["agj.r"]:
            return p.say("반짝이던 자리는 아직 멀다.")
        item = g["item"]
        p.agj = None
        if p.add(item) <= 0:
            p.agj = g
            return p.say("가방이 꽉 찼다.")
        p.agj_found = getattr(p, "agj_found", 0) + 1
        p.out.append({"k": "got", "m": f"+{item}", "item": item})
        extra = " 라이터다! 가스가 아직 남아 있다!" if item == "라이터" else ""
        p.say(f"풀숲을 헤치자 {item}이(가) 나왔다. 우리 열차에서 떨어진 걸까…{extra}", "good")
        if item == "라이터":
            p.lighter = max(getattr(p, "lighter", 0), int(B["agj.gas"]))
        return True
