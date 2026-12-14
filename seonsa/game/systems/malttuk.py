"""말뚝박기 (육백쉰셋째 장 "말뚝박기").

- 낮에 아는 이웃 둘 넘게 곁(B["mdb.gather"]m)에 있으면 이웃들이 허리를 숙여 말을 만들고, 나는 뛰어 올라탄다 (mdb_jump).
  하루 B["mdb.jumps"]번.
- 버티나 무너지나 굴림: B["mdb.base"] + 솜씨 × B["mdb.skill"] (가방이 무거우면 −B["mdb.heavy"]).
  - 버티면: "말이 버텼다!" 솜씨 +1 (B["mdb.max_skill"]까지), mdb_holds.
  - 무너지면: 와르르 다 같이 데굴데굴. 모두 웃는다. 곁 이웃 외로움 −B["mdb.ease"], 정 +1 (하루 한 번), mdb_falls.
  어느 쪽이든 기쁨 B["mdb.joy"]초, 내 외로움 −B["mdb.ease"].
- 기록: mdb_jumps, mdb_holds, mdb_falls, mdb_skill.
"""
import zlib

from ..config import B
from ..terrain import CYCLE, DAY_LEN, dist


class MalttukSystem:
    COMMANDS = {"mdb_jump": ("_cmd_mdb_jump", True)}

    def _mdb_bots(self, p):
        return [o for o in self.people.values() if o.bot and o.alive and o.active and o.id in p.known
                and dist(o.x, o.y, p.x, p.y) <= B["mdb.gather"]]

    def _mdb_left(self, p):
        if getattr(p, "mdb_day", None) != self.day_no:
            return int(B["mdb.jumps"])
        return max(0, int(B["mdb.jumps"]) - getattr(p, "mdb_n", 0))

    def mdb_chance(self, p):
        c = B["mdb.base"] + getattr(p, "mdb_skill", 0) * B["mdb.skill"]
        if sum(p.inv.values()) > B["mdb.bag"]:
            c -= B["mdb.heavy"]
        return max(0.05, min(0.95, c))

    def _cmd_mdb_jump(self, p, msg):
        if (self.t % CYCLE) >= DAY_LEN or self.dark > 0.4:
            return p.say("어두워서 말뚝박기는 위험하다. 내일 하자.") or True
        bots = self._mdb_bots(p)
        if len(bots) < 2:
            return p.say("말뚝박기는 말이 될 이웃이 둘은 있어야 한다.") or True
        if self._mdb_left(p) <= 0:
            return p.say("오늘은 실컷 뛰었다. 허리가 뻐근하다.") or True
        if getattr(p, "mdb_day", None) != self.day_no:
            p.mdb_day, p.mdb_n = self.day_no, 0
        p.mdb_n += 1
        p.mdb_jumps = getattr(p, "mdb_jumps", 0) + 1
        p.mdb_t = self.t
        p.joy = max(getattr(p, "joy", 0.0), B["mdb.joy"])
        if hasattr(self, "lonely_ease"):
            self.lonely_ease(p, B["mdb.ease"])
        roll = (zlib.crc32(f"mdb:{p.id}:{self.day_no}:{p.mdb_n}".encode()) % 1000) / 1000.0
        head = bots[0]
        if roll < self.mdb_chance(p):
            p.mdb_holds = getattr(p, "mdb_holds", 0) + 1
            p.mdb_last = 1
            if getattr(p, "mdb_skill", 0) < int(B["mdb.max_skill"]):
                p.mdb_skill = getattr(p, "mdb_skill", 0) + 1
            head.say("끄응… 버, 버텼다! 빨리 가위바위보 해!")
            p.say("다다다 달려 훌쩍! 말 등에 철퍼덕 올라탔다. 말이 끙끙대며 버틴다!", "good")
        else:
            p.mdb_falls = getattr(p, "mdb_falls", 0) + 1
            p.mdb_last = 2
            for o in bots:
                if getattr(o, "mdb_with", None) != (p.id, self.day_no):
                    o.mdb_with = (p.id, self.day_no)
                    o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
                if hasattr(self, "lonely_ease"):
                    self.lonely_ease(o, B["mdb.ease"])
            head.say("으아아 무너진다! 하하하하, 누가 이렇게 무거워!")
            p.say("훌쩍 올라타자마자 와르르! 다 같이 풀밭에 데굴데굴 굴렀다. 배꼽 빠지게 웃었다.", "good")
        if p.mdb_jumps == 1:
            self.chr_add(f"{p.name}이(가) 이웃들과 말뚝박기를 했다")
        return True

    def mdb_view(self, p):
        """[곁 이웃 수, 오늘 남은 번, 버틸 몫 %, 막 뛰었나(1 버팀·2 무너짐), 이웃 x, 이웃 y] — 둘 넘게 모였을 때만."""
        if p.bot or (self.t % CYCLE) >= DAY_LEN or self.dark > 0.4:
            return None
        bots = self._mdb_bots(p)
        if len(bots) < 2:
            return None
        just = getattr(p, "mdb_last", 0) if self.t - getattr(p, "mdb_t", -99.0) < 5.0 else 0
        return [len(bots), self._mdb_left(p), int(self.mdb_chance(p) * 100), just,
                round(bots[0].x, 1), round(bots[0].y, 1)]
