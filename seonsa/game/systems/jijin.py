"""지진 (백스물일곱째 장 "지진").

- B["jijin.from_day"]일째부터 하루에 B["jijin.daily"] 꼴로 땅이 흔들린다 (_step_jijin, 세계 저장 안 함).
- 흔들리기 B["jijin.warn"]초 전 땅이 우르르 울린다 (모두에게 알림, wx.quake = 1). 집 밖 너른 데로 나가면 산다.
- **지동의**(청동 항아리, place "jidong"): 땅속 떨림을 먼저 느껴 구슬이 떨어진다. 지동의 B["jijin.scope_range"]m 안 사람은
  B["jijin.scope_warn"]초 먼저 안다.
- 흔들릴 때 (B["jijin.shake"]초, wx.quake = 2):
  - 집 안(in_shelter)에 있던 사람은 B["jijin.hurt"] 다친다 (흙벽·서까래가 쏟아진다). 밖에 있던 사람은 무사하다 (jijin_safe).
  - 집 지붕(inv "지붕")이 B["jijin.roof"]만큼 상하고, 창고 토기가 B["jijin.pot"] 꼴로 깨진다.
- 기록: jijin_seen, jijin_safe, jijin_hurt, jidong_warned.
"""
import math

from ..config import B
from ..terrain import CYCLE, dist
from .village import struct_role

JIDONG = "지동의"


class JijinSystem:
    COMMANDS = {}

    def init_jijin(self):
        self.quake_at = getattr(self, "quake_at", None)   # 저장에서 불러온 땅울림
        self.quake_end = 0.0
        self._quake_warned = set()
        self._quake_general = False

    def quake_state(self):
        if self.quake_at is not None and self.t < self.quake_at:
            return 1 if self._quake_general else 0
        if self.t < self.quake_end:
            return 2
        return 0

    def quake_start(self, secs=None):
        self.quake_at = self.t + (B["jijin.warn"] if secs is None else secs)
        self._quake_warned = set()
        self._quake_general = False

    def _step_jijin(self, dt):
        if self.quake_at is None:
            if self.day_no >= B["jijin.from_day"] and self.rng.random() < dt / CYCLE * B["jijin.daily"]:
                self.quake_start(B["jijin.scope_warn"] + 1)
            return
        left = self.quake_at - self.t
        if left > 0:
            scopes = [s for s in self.structs.values() if s.kind == JIDONG]
            for p in self.people.values():
                if not p.alive or not p.present or p.id in self._quake_warned:
                    continue
                if left <= B["jijin.scope_warn"] and any(dist(s.x, s.y, p.x, p.y) <= B["jijin.scope_range"] for s in scopes):
                    self._quake_warned.add(p.id)
                    p.jidong_warned = getattr(p, "jidong_warned", 0) + 1
                    if not p.bot:
                        p.say("땡그랑! 지동의 용 입에서 구슬이 떨어졌다. 곧 땅이 흔들린다! 집에서 나와 너른 데로!", "danger")
                elif left <= B["jijin.warn"]:
                    self._quake_warned.add(p.id)
                    if not p.bot:
                        p.say("우르르르... 땅 밑에서 울음소리가 난다! 짐승들이 달아난다. 집 밖 너른 데로!", "danger")
            if left <= B["jijin.warn"]:
                self._quake_general = True
            return
        # 흔들린다
        self.quake_at = None
        self.quake_end = self.t + B["jijin.shake"]
        for s in self.structs.values():
            role = struct_role(s.kind)
            if role == "shelter":
                s.inv["지붕"] = round(max(0.0, s.inv.get("지붕", 100.0) - B["jijin.roof"] * self.neowa_hit(s)), 1)
            elif s.kind == "창고" and s.inv.get("토기", 0) > 0:
                n = math.ceil(s.inv["토기"] * B["jijin.pot"])
                s.inv["토기"] -= n
                if s.inv["토기"] <= 0:
                    del s.inv["토기"]
        self.structs_changed = True
        for p in self.people.values():
            if not p.alive or not p.present:
                continue
            p.jijin_seen = getattr(p, "jijin_seen", 0) + 1
            if self.in_shelter(p.x, p.y):
                p.hp -= B["jijin.hurt"] * self.helm_hit(p, "서까래")   # 안전모 (anjeonmo.py)
                p.cause = "지진"
                p.jijin_hurt = getattr(p, "jijin_hurt", 0) + 1
                p.say("쿠르릉! 집이 휘청이며 흙벽과 서까래가 쏟아졌다! 다음엔 밖으로 뛰쳐나가자.", "danger")
                if p.hp <= 0:
                    self._down(p, "지진")
            else:
                p.jijin_safe = getattr(p, "jijin_safe", 0) + 1
                if not p.bot:
                    p.say("땅이 크게 출렁였다! 너른 데 엎드려 있어 다친 데는 없다. 집은 괜찮을까...", "good")
