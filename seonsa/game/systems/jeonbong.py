"""전봇대 (삼백마흔셋째 장 "전봇대").

- 발명(invent): 전봇대(장작 3 + 구리 2, 돌도끼; Struct "전봇대", place "pole"): 통나무 기둥 꼭대기에 가로대를 대고
  구리 줄을 건다. 출근길 골목마다 서 있던 그 전봇대.
- **전기 길(grid)**: 도는 물레 발전기에서 B["pole.span"]m 안의 전봇대는 전기가 들어오고, 그 전봇대에서 다시
  B["pole.span"]m 안의 전봇대로 이어진다 (줄줄이). 전기가 든 전봇대와 발전기의 B["dyn.wire"]m 안이면
  - 전등은 어두우면 저절로 켜지고 (baljeon), 선풍기는 전지 없이 돌고 (seonpung), 경보기는 전지 없이 밤을 지키고 (gyeongbo),
  - 전기장판은 전지를 안 쓴다 (jangpan).
- 화면: 이어진 전봇대 사이에 전깃줄이 걸린다. 짐 inv "전기" = 1이면 전기가 든 전봇대.
- 기록: pole_built.
"""
from ..config import B
from ..terrain import dist

POLE, DYN = "전봇대", "물레 발전기"


class JeonbongSystem:
    COMMANDS = {}

    def pole_built(self, p, name):
        if name != POLE:
            return
        p.pole_built = getattr(p, "pole_built", 0) + 1
        if p.pole_built <= 1 and not p.bot:
            p.say("기둥 꼭대기에 가로대를 대고 구리 줄을 걸었다. 발전기에서 전기가 이어지면 멀리 있는 전등도 켜진다.", "good")

    def grid_nodes(self):
        """전기가 든 점들: 도는 발전기 + 줄줄이 이어진 전봇대 (1초마다 새로 센다)"""
        key = (int(self.t), len(self.structs))
        cache = getattr(self, "_grid_cache", None)
        if cache and cache[0] == key:
            return cache[1]
        nodes = [s for s in self.structs.values() if s.kind in (DYN, "바람 발전기", "증기기관") and self.dyn_running(s)]
        poles = [s for s in self.structs.values() if s.kind == POLE]
        lit = set()
        frontier = list(nodes)
        span = B["pole.span"]
        while frontier:
            a = frontier.pop()
            for q in poles:
                if q.id not in lit and dist(a.x, a.y, q.x, q.y) <= span:
                    lit.add(q.id)
                    frontier.append(q)
        out = [(s.x, s.y) for s in nodes] + [(q.x, q.y) for q in poles if q.id in lit]
        for q in poles:
            on = q.id in lit
            if bool(q.inv.get("전기")) != on:
                if on:
                    q.inv["전기"] = 1
                else:
                    q.inv.pop("전기", None)
                self.structs_changed = True
        self._grid_cache = (key, out)
        return out

    def grid_near(self, x, y):
        r = B["dyn.wire"]
        return any(dist(nx, ny, x, y) <= r for nx, ny in self.grid_nodes())

    def _step_jeonbong(self, dt):
        self.grid_nodes()   # 전봇대 "전기" 표시를 1초마다 맞춘다
