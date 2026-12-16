"""황새 (육백일흔넷째 장 "황새").

- 마을에 높은 것(솟대·망루·전봇대·풍차·시계탑·등대)이 서 있으면, 봄 첫날 낮 하얀 황새 한 쌍이 날아와 그 꼭대기에
  둥지를 튼다 (w.hwn_nest = 구조물 id, 저장). 둥지 튼 구조물이 남아 있는 한 해마다 같은 둥지로 돌아온다.
  둥지가 없을 땐 가장 오래된(먼저 세운) 높은 것을 고른다.
- 황새는 봄·여름, 가을 1~3일째까지 머물고 가을 4일째 남쪽으로 떠난다 (hwn_here).
  봄엔 부리를 딱딱 부딪쳐 짝을 부르고(1), 여름엔 새끼 셋이 고개를 내민다(2), 가을엔 새끼가 날갯짓을 익힌다(3).
- 올려다보기 (hwn_look): 둥지 B["hwn.r"]m 안, 하루 한 번. 기쁨, 고향 그리움 −B["hwn.hyang"].
- "황새가 둥지 튼 해는 풍년": 황새가 머무는 해, 둥지 B["hwn.field"]m 안 밭에서 거두는 곡식이 B["hwn.yield"]배
  (farming harvest → hwn_yield).
- 기록: hwn_looks, hwn_harvests.
"""
from ..config import B
from ..terrain import CYCLE, DAY_LEN, dist

TALL = ("솟대", "망루", "전봇대", "풍차", "시계탑", "등대")


class HwangsaeSystem:
    COMMANDS = {"hwn_look": ("_cmd_hwn_look", True)}

    def hwn_here(self):
        if self.season in ("봄", "여름"):
            return True
        return self.season == "가을" and (self.day_no - 1) % 6 <= 2

    def hwn_stage(self):
        if not self.hwn_here():
            return 0
        return {"봄": 1, "여름": 2}.get(self.season, 3)

    def hwn_struct(self):
        sid = getattr(self, "hwn_nest", None)
        s = self.structs.get(sid) if sid is not None else None
        return s if s and s.kind in TALL else None

    def _step_hwangsae(self, dt):
        self._hwn_acc = getattr(self, "_hwn_acc", 0.0) + dt
        if self._hwn_acc < 5.0:
            return
        self._hwn_acc = 0.0
        if self.hwn_struct() or not self.hwn_here() or self.t % CYCLE >= DAY_LEN:
            return
        tall = sorted((s for s in self.structs.values() if s.kind in TALL), key=lambda s: s.id)
        if not tall:
            return
        s = tall[0]
        self.hwn_nest = s.id
        self.chr_add(f"하얀 황새 한 쌍이 날아와 {s.kind} 꼭대기에 둥지를 틀었다. 황새가 둥지 튼 해는 풍년이라던데")
        for p in self.people.values():
            if not p.bot and p.alive and p.active and dist(p.x, p.y, s.x, s.y) <= B["hwn.show"]:
                p.say(f"하얀 큰 새 두 마리가 너울너울 날아와 {s.kind} 꼭대기에 내려앉는다. 황새다! 나뭇가지를 물어 나른다.", "good")

    def _cmd_hwn_look(self, p, msg):
        s = self.hwn_struct()
        if not s or not self.hwn_here():
            return p.say("황새는 봄에 와서 첫가을에 떠난다. 높은 솟대나 망루가 있어야 둥지를 튼다.") or True
        if dist(s.x, s.y, p.x, p.y) > B["hwn.r"]:
            return p.say(f"{s.kind} 아래로 가서 올려다보자.") or True
        if getattr(p, "hwn_look_day", None) == self.day_no:
            return p.say("오늘은 실컷 올려다봤다. 목이 뻐근하다.") or True
        p.hwn_look_day = self.day_no
        p.hwn_looks = getattr(p, "hwn_looks", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["hwn.joy"])
        if hasattr(self, "_hyang_add"):
            self._hyang_add(p, -B["hwn.hyang"])
        st = self.hwn_stage()
        if st == 1:
            p.say("둥지 위 황새 한 쌍이 고개를 젖히고 부리를 딱딱딱딱 부딪친다. 저게 황새 노랫소리란다. 마을이 다 들린다.", "good")
        elif st == 2:
            p.say("둥지 가장자리로 잿빛 솜털 새끼 셋이 고개를 쏙쏙 내민다. 어미가 개구리를 물고 내려앉는다.", "good")
        else:
            p.say("새끼들이 둥지 위에서 큰 날개를 펼쳐 퍼덕퍼덕 날갯짓을 익힌다. 곧 남쪽으로 떠나겠지. 내년에 또 오너라.", "good")
        if p.hwn_looks == 1:
            self.chr_add(f"{p.name}이(가) {s.kind} 꼭대기 황새 둥지를 올려다보았다")
        return True

    def hwn_yield(self, p, s, n):
        """harvest 가 부른다: 황새 둥지 곁 밭."""
        ns = self.hwn_struct()
        if n <= 0 or not ns or not self.hwn_here() or dist(ns.x, ns.y, s.x, s.y) > B["hwn.field"]:
            return n, ""
        p.hwn_harvests = getattr(p, "hwn_harvests", 0) + 1
        return max(n + 1, round(n * B["hwn.yield"])), " 황새가 둥지 튼 해라 그런지 이삭이 실하다."

    def hwn_view(self, p):
        """[둥지 x, y, 모습 1~3, 곁인가, 오늘 봤나, 구조물 kind] — 황새 머무는 철, B["hwn.show"]m 안."""
        if p.bot:
            return None
        s = self.hwn_struct()
        st = self.hwn_stage()
        if not s or not st or dist(s.x, s.y, p.x, p.y) > B["hwn.show"]:
            return None
        return [s.x, s.y, st, 1 if dist(s.x, s.y, p.x, p.y) <= B["hwn.r"] else 0,
                1 if getattr(p, "hwn_look_day", None) == self.day_no else 0, s.kind]
