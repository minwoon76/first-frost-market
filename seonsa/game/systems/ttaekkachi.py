"""때까치 (육백마흔두째 장 "때까치").

- 가을이면 때까치가 마을 곁 가시(가시 울타리, 없으면 마을에서 가장 가까운 덤불)에 메뚜기·개구리를 꿰어 둔다
  (때까치 꼬치, tkc_spot). 옛말에 꼬치를 높이 꿰는 해엔 눈이 많이 온다.
- 올해 겨울 눈 (tkc_level, 해마다 crc32): 0 적음·1 보통·2 많음. 겨울 지붕 눈 쌓임(snowload)이 ×B["tkc.snow0/1/2"].
  꼬치 높이(그림)가 그 해 눈을 미리 알려 준다.
- 꼬치 살피기 (tkc_look): 가을, 꼬치 B["tkc.r"]m 안, 해마다 한 번. 올겨울 눈을 안다 (p.tkc_year·p.tkc_know).
  곁 아는 이웃에게 알려 주면 정 +1. 처음이면 연대기.
- 기록: tkc_looks.
"""
import zlib

from ..config import B
from ..terrain import CAMP, dist
from .village import struct_role

LEVEL_TXT = ("발목 높이에 낮게", "허리 높이에", "머리 위 높이 가시 끝에")
SNOW_TXT = ("올겨울은 눈이 적겠다.", "올겨울 눈은 여느 해만큼 오겠다.", "올겨울엔 눈이 많이 오겠다! 넉가래를 미리 만들어 두자.")


class TtaekkachiSystem:
    COMMANDS = {"tkc_look": ("_cmd_tkc_look", True)}

    def _tkc_year(self):
        return (self.day_no - 1) // 24

    def tkc_level(self, year=None):
        year = self._tkc_year() if year is None else year
        return zlib.crc32(f"tkc:{year}".encode()) % 3

    def tkc_snow(self):
        """겨울 지붕 눈 쌓이는 배수 (snowload)."""
        if self.season != "겨울":
            return 1.0
        return B[f"tkc.snow{self.tkc_level()}"]

    def tkc_spot(self):
        best = None
        for s in self.structs.values():
            if s.kind == "가시 울타리" or (struct_role(s.kind) == "fence" and "가시" in s.kind):
                d = dist(s.x, s.y, CAMP[0], CAMP[1])
                if best is None or d < best[0]:
                    best = (d, s.x, s.y)
        if best:
            return round(best[1], 1), round(best[2], 1), 1
        c = getattr(self, "_tkc_bush", None)
        if c is None:
            for d, r in sorted(self.res_near(CAMP[0], CAMP[1], B["tkc.far"], "bush", need_amt=False), key=lambda t: t[0]):
                c = (round(r.x, 1), round(r.y, 1))
                break
            self._tkc_bush = c or (round(CAMP[0] + 20, 1), round(CAMP[1], 1))
            c = self._tkc_bush
        return c[0], c[1], 0

    def _cmd_tkc_look(self, p, msg):
        if self.season != "가을":
            return p.say("때까치 꼬치는 가을에 꿴다.") or True
        x, y, _ = self.tkc_spot()
        if dist(x, y, p.x, p.y) > B["tkc.r"]:
            return p.say("마을 곁 가시에 때까치 꼬치가 있다. 가까이 가 보자.") or True
        year = self._tkc_year()
        if getattr(p, "tkc_year", None) == year:
            return p.say(SNOW_TXT[getattr(p, "tkc_know", 1)]) or True
        lv = self.tkc_level(year)
        p.tkc_year, p.tkc_know = year, lv
        p.tkc_looks = getattr(p, "tkc_looks", 0) + 1
        p.say(f"끼익! 때까치가 메뚜기를 가시에 {LEVEL_TXT[lv]} 꿰어 두었다. 옛말에 꼬치가 높으면 눈이 많다던데… {SNOW_TXT[lv]}", "good")
        if p.tkc_looks == 1:
            self.chr_add(f"{p.name}이(가) 때까치 꼬치 높이로 올겨울 눈을 점쳤다")
        for o in self.people.values():
            if o is p or not o.bot or not o.alive or not o.active or o.id not in p.known:
                continue
            if dist(o.x, o.y, p.x, p.y) <= 10:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
                o.say("때까치가 그렇게 꿰었어? " + ("그럼 지붕 단단히 해 둬야겠네." if lv == 2 else "그래도 겨울 채비는 해야지."))
                break
        return True

    def tkc_view(self, p):
        """[x, y, 가시 울타리냐, 꼬치 높이 0~2, 올해 살폈나, 아는 눈 0~2|null] — 가을(살핀 해엔 겨울도) B["tkc.show"]m 안."""
        if p.bot:
            return None
        year = self._tkc_year()
        knows = getattr(p, "tkc_year", None) == year
        if self.season != "가을" and not (knows and self.season == "겨울"):
            return None
        x, y, fence = self.tkc_spot()
        if self.season == "가을" and dist(x, y, p.x, p.y) > B["tkc.show"]:
            return None
        return [x, y, fence, self.tkc_level(year), 1 if knows else 0, getattr(p, "tkc_know", None) if knows else None]
