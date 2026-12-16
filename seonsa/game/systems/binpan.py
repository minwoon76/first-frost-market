"""빙판 (백쉰두째 장 "빙판").

- 겨울에 눈이 그치면 녹았던 눈이 얼어붙어 땅이 빙판이 된다 (ice_until, 세계 저장, B["binpan.secs"]초).
  해가 높은 낮엔 조금씩 녹아 B["binpan.day_melt"]배 빨리 사라진다.
- 빙판에서 걸으면 1m마다 B["binpan.slip"] 확률로 꽈당 미끄러진다: 체력 B["binpan.dmg"], 걸음이 멈춘다.
  집·움막 안(지붕 밑)과 길(돌길)은 괜찮다.
- **새끼 신**(짚신 1, 끈 2: 짚신에 새끼줄을 칭칭 감는다)을 가방에 두면 미끄러지지 않는다. 옛 아이젠이다.
- 기록: binpan_slips, binpan_safe(새끼 신 덕에 빙판을 걸은 m), binpan_seen.
"""
from ..config import B

SHOE = "새끼 신"


class BinpanSystem:
    COMMANDS = {}

    def init_binpan(self):
        self.ice_until = getattr(self, "ice_until", 0.0)
        self._bp_prev = getattr(self, "weather", "clear")

    def icy(self):
        return self.t < getattr(self, "ice_until", 0.0) and self.season == "겨울"

    def ice_start(self, secs=None):
        self.ice_until = self.t + (secs if secs is not None else B["binpan.secs"])
        for p in self.people.values():
            if p.alive and p.present and not p.bot:
                p.binpan_seen = getattr(p, "binpan_seen", 0) + 1
                p.say("눈이 그치고 찬바람에 땅이 꽁꽁 얼었다. 빙판이다! 미끄러지지 않게 짚신에 새끼줄을 감자.", "warn")

    def _step_binpan(self, dt):
        w = getattr(self, "weather", "clear")
        if self.season == "겨울" and self._bp_prev in ("rain", "storm") and w not in ("rain", "storm"):
            self.ice_start()
        self._bp_prev = w
        if self.icy() and self.dark < 0.3:   # 한낮 햇볕에 조금씩 녹는다
            self.ice_until -= dt * (B["binpan.day_melt"] - 1.0)

    def binpan_walked(self, p, d):
        if d <= 0 or p.bot or not self.icy() or self.in_shelter(p.x, p.y) or self.road_at(p.x, p.y):
            return
        if p.has(SHOE) or self.ytn_gritted(p):   # 연탄재 뿌린 길 (yeontan.py)
            p.binpan_safe = getattr(p, "binpan_safe", 0.0) + d
            return
        p._bp_m = getattr(p, "_bp_m", 0.0) + d
        while p._bp_m >= 1.0:
            p._bp_m -= 1.0
            if self.boot_roll(p, B["binpan.slip"], "slip"):   # 가죽 장화 (janghwa.py)
                p._bp_m = 0.0
                p.hp -= B["binpan.dmg"]
                p.cause = "빙판"
                p.mx = p.my = 0.0
                p.stop_at = None
                p.binpan_slips = getattr(p, "binpan_slips", 0) + 1
                self.bone_slip(p)   # 골절 (bumok.py)
                p.say("꽈당! 빙판에 미끄러져 엉덩방아를 찧었다. 아이고... 짚신에 새끼줄을 감으면 덜 미끄럽다.", "warn")
                self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 빙판에 꽈당 넘어졌다.", p.x, p.y)
                if p.hp <= 0:
                    self._down(p, "빙판")
                return
