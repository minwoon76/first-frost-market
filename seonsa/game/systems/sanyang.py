"""산양 (육백다섯째 장 "산양").

- 산마루(576장) 벼랑, 오르는 돌계단에서 B["syg.up"]m 북쪽 바위턱에 산양이 산다 (syg_spot: 턱 자리, 지켜볼 자리).
  아침(하루 앞 B["syg.morning"]) 비 오지 않는 날, crc32(날)%B["syg.every"]==0 이면 산양이 바위턱에 나와 선다 (syg_here).
- 산양 지켜보기(syg_watch, 바위턱에서 B["syg.r"]m 안, 하루 한 번): 기쁨 B["syg.joy"]초, 고향 생각 −B["syg.hyang"].
  처음이면 마을 이야기에 남는다. 너무 다가가면(B["syg.shy"]m 안) 산양이 벼랑을 펄쩍펄쩍 타고 사라진다 (그날은 끝, w.syg_gone).
- 봄엔 산양이 겨울 털을 간다: 바위턱 밑 덤불에 걸린 털을 줍는다(syg_fur, B["syg.r"]m 안, 하루 한 번, 봄):
  "산양 털" 1~2. 산양 털 4 + 끈 1 로 **털목도리**(여우 목도리처럼 목이 따뜻하다, yeou.fox_scarf).
- 기록: syg_day(지켜본 날), syg_watches, syg_fur_day, syg_furs, syg_scared.
"""
import zlib

from ..config import B
from ..terrain import CLIFF, DAY_LEN, W, dist

FUR = "산양 털"


class SanyangSystem:
    COMMANDS = {"syg_watch": ("_cmd_syg_watch", True), "syg_fur": ("_cmd_syg_fur", True)}

    def syg_spot(self):
        """(턱 x, 턱 y, 지켜볼 x, 지켜볼 y) — 산마루 벼랑 북쪽 바위턱."""
        s = getattr(self, "_syg_cache", None)
        if s:
            return s
        sx, sy = self.smr_spot()
        y = sy - B["syg.up"]
        x = sx - 40.0
        while x < W - 2 and self.cell(x + 2, y) != CLIFF:
            x += 2.0
        self._syg_cache = (round(x + 10.0, 1), round(y, 1), round(x - 8.0, 1), round(y + 4.0, 1))
        return self._syg_cache

    def _syg_d(self, p):
        x, y = self.syg_spot()[:2]
        return dist(x, y, p.x, p.y)

    def syg_here(self):
        return (self.tod < DAY_LEN * B["syg.morning"] and self.weather not in ("rain", "storm")
                and zlib.crc32(f"syg:{self.day_no}".encode()) % max(1, int(B["syg.every"])) == 0
                and getattr(self, "syg_gone", None) != self.day_no)

    def _step_sanyang(self, dt):
        self._syg_acc = getattr(self, "_syg_acc", 0.0) + dt
        if self._syg_acc < 2.0:
            return
        self._syg_acc = 0.0
        if not self.syg_here():
            return
        for p in self.people.values():
            if p.bot or not p.alive or not p.present:
                continue
            if self._syg_d(p) <= B["syg.shy"]:
                self.syg_gone = self.day_no
                p.syg_scared = getattr(p, "syg_scared", 0) + 1
                p.say("앗, 너무 다가갔다! 산양이 깎아지른 벼랑을 펄쩍펄쩍 뛰어 순식간에 사라졌다. 다음엔 멀찍이서 보자.", "warn")
                return

    def _cmd_syg_watch(self, p, msg):
        if self._syg_d(p) > B["syg.r"]:
            return p.say("산마루 벼랑 바위턱이 보이는 곳으로 가자.") or True
        if not self.syg_here():
            return p.say("바위턱이 비었다. 산양은 맑은 날 아침에만 가끔 나온다.") or True
        if getattr(p, "syg_day", None) == self.day_no:
            return p.say("오늘은 이미 산양을 봤다.") or True
        p.syg_day = self.day_no
        p.syg_watches = getattr(p, "syg_watches", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["syg.joy"])
        self._hyang_add(p, -B["syg.hyang"])
        p.say("깎아지른 바위턱에 잿빛 산양이 우뚝 서 있다. 짧은 뿔, 하얀 목. 발 디딜 데도 없어 보이는 벼랑을 아무렇지 않게 딛는다. 숨을 죽였다.", "good")
        if p.syg_watches == 1:
            self.chr_add(f"{p.name}이(가) 산마루 벼랑에서 산양을 봤다")
        return True

    def _cmd_syg_fur(self, p, msg):
        if self._syg_d(p) > B["syg.r"]:
            return p.say("산양이 사는 바위턱 밑으로 가자.") or True
        if self.season != "봄":
            return p.say("산양은 봄에 겨울 털을 간다. 봄에 와 보자.") or True
        if self.dark >= 0.5:
            return p.say("어두워서 덤불이 안 보인다.") or True
        if getattr(p, "syg_fur_day", None) == self.day_no:
            return p.say("오늘 걸린 털은 다 주웠다.") or True
        n = 1 + zlib.crc32(f"sygf:{p.id}:{self.day_no}".encode()) % 2
        got = p.add(FUR, n)
        if not got:
            return p.say("가방이 꽉 찼다.", "warn") or True
        p.syg_fur_day = self.day_no
        p.syg_furs = getattr(p, "syg_furs", 0) + got
        p.out.append({"k": "got", "m": f"+{FUR} {got}", "item": FUR})
        p.say(f"바위턱 밑 덤불마다 잿빛 털 뭉치가 걸려 있다. 산양이 겨울 털을 갈았다. 보들보들, 따뜻하다. ({FUR} {got})"
              + (" 넷이면 끈으로 엮어 털목도리를 만들겠다." if p.syg_furs <= 2 else ""), "good")
        return True

    def syg_view(self, p):
        """[턱 x, 턱 y, 있나, 곁, 오늘 봄, 봄 털 줍기 됨] — B["syg.show"]m 안."""
        if p.bot:
            return None
        d = self._syg_d(p)
        if d > B["syg.show"]:
            return None
        x, y = self.syg_spot()[:2]
        return [x, y, 1 if self.syg_here() else 0, 1 if d <= B["syg.r"] else 0,
                1 if getattr(p, "syg_day", None) == self.day_no else 0,
                1 if (self.season == "봄" and self.dark < 0.5 and getattr(p, "syg_fur_day", None) != self.day_no) else 0]
