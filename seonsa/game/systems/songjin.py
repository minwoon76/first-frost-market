"""송진 (이백서른다섯째 장 "송진").

- 소나무(is_pine)에서 나무를 하다 보면 봄·여름엔 B["songjin.find"] 확률로 끈적한 **송진** B["songjin.n"]덩이를 긁는다.
- 송진을 지니고 횃불을 붙이면 송진을 하나 발라 **관솔불**: 횃불이 B["songjin.torch"]배 오래 탄다 (fire._light_torch).
  송진은 비에도 잘 타서, 비 올 때 붙인 관솔불은 B["songjin.rain"]배 더 간다.
- 기록: songjin_found, songjin_torches.
"""
from ..config import B
from .solbang import is_pine

RESIN = "송진"


class SongjinSystem:
    COMMANDS = {}

    def songjin_find(self, p, r):
        """gathering 이 나무를 한 뒤 부른다."""
        if p.bot or not is_pine(r) or self.season not in ("봄", "여름") or self.rng.random() >= B["songjin.find"]:
            return False
        n = p.add(RESIN, int(B["songjin.n"]))
        if n <= 0:
            return False
        p.songjin_found = getattr(p, "songjin_found", 0) + 1
        p.out.append({"k": "got", "m": f"+송진 {n}", "item": RESIN})
        if p.songjin_found <= 2:
            p.say("소나무 껍질 틈에 노란 송진이 엉겨 있다. 손에 쩍쩍 붙는다. 횃불에 바르면 관솔불처럼 오래 탄다.", "good")
        return True

    def songjin_torch(self, p):
        """_light_torch 가 횃불을 붙인 뒤 부른다."""
        if not p.has(RESIN):
            return ""
        p.take(RESIN)
        k = B["songjin.torch"] * (B["songjin.rain"] if self.weather in ("rain", "storm") else 1.0)
        p.torch *= k
        p.songjin_torches = getattr(p, "songjin_torches", 0) + 1
        return " 송진을 발라 관솔불을 만들었다. 지글지글 송진 타는 냄새."
