"""닭장 전등 (삼백쉰하나째 장 "닭장 전등").

- 닭장 B["clamp.range"]m 안에 켜진 전등(inv "불" > 0)이 있거나, 닭장이 발전기·전기 든 전봇대 곁(grid_near)이면
  닭장이 환하고 따뜻하다 (coop_lit):
  - 알 품기가 B["clamp.hatch"]배 빠르다 (coop._step_coop 품음).
  - 닭이 B["clamp.lay"]배 자주 낳고, 겨울에도 늦어지지 않는다 (coop._step_coop 낳기).
  양계장 백열등. 해가 짧은 겨울에 알이 끊기지 않는다.
- 기록: clamp_eggs(전등 아래 낳은 알, 닭장 임자), clamp_chicks.
"""
from ..config import B
from ..terrain import dist

LAMP = "전등"


class DakjangSystem:
    def coop_lit(self, s):
        if self.grid_near(s.x, s.y):
            return True
        r = B["clamp.range"]
        return any(o.kind == LAMP and o.inv.get("불", 0) > 0 and dist(o.x, o.y, s.x, s.y) <= r for o in self.structs.values())

    def coop_hatch_k(self, s):
        """coop._step_coop: 품음 빠르기"""
        return B["clamp.hatch"] if self.coop_lit(s) else 1.0

    def coop_lay_k(self, s, winter):
        """coop._step_coop: 낳기 빠르기 (겨울 늦어짐 포함)"""
        k = self.jdw_lay(s)   # 짚 둥우리 (jipdungui.py)
        if self.coop_lit(s):
            return B["clamp.lay"] * k
        return (0.5 if winter else 1.0) * k

    def coop_laid(self, s):
        """coop._step_coop: 알을 낳았다"""
        if self.coop_lit(s):
            o = self.people.get(s.owner)
            if o is not None:
                o.clamp_eggs = getattr(o, "clamp_eggs", 0) + 1
                if o.clamp_eggs == 1 and o.active and not o.bot:
                    o.say("전등 불빛 아래 닭이 꼬꼬댁- 알을 낳았다. 밤도 낮처럼 환하니 닭이 부지런해졌다.", "good")

    def coop_hatched(self, s, n):
        if n > 0 and self.coop_lit(s):
            o = self.people.get(s.owner)
            if o is not None:
                o.clamp_chicks = getattr(o, "clamp_chicks", 0) + n
