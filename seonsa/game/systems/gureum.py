"""구름 구경 (오백여든한째 장 "구름 구경").

- 맑거나 구름 낀 낮(어둠 < 0.3, 눈·비 아님), 지붕 밑이 아닌 데서 하늘을 올려다보면 뭉게구름이 하나 떠 있다
  (화면 위쪽에 그 구름이 흘러간다). 오늘의 구름 모양은 날마다 정해진다 (crc32, 세계 난수 안 씀).
- 구름 구경 (cld_look{shape}, 하루 한 번): 셋 가운데 무엇으로 보이는지 고른다.
  · 곁(B["cld.r"]m)의 아는 주민도 함께 올려다본다. 주민은 B["cld.see"] 확률로 진짜 모양을 보고, 아니면 제 성격대로 본다
    (겁 많은 이는 토끼, 지킴이는 양, 탐험가는 용, 좀도둑은 고래…).
  · 같은 걸 본 주민마다 정 +B["cld.bond"]. 다르게 본 주민과는 "아니야, 저건…" 하고 티격태격 웃는다.
    누구랑이든 함께 보면 외로움 -B["cld.chat"].
  · 혼자 보면 향수 -B["cld.hyang"] (출근길엔 하늘 볼 일이 없었다), 기쁨 B["cld.joy"]초.
- 기록: cld_day, cld_looks, cld_agree.
"""
import zlib

from ..config import B
from ..core import CYCLE
from ..terrain import dist

SHAPES = ("토끼", "고래", "양", "거북이", "용", "지하철")
ROLE_SEE = {"timid": "토끼", "keeper": "양", "explorer": "용", "thief": "고래"}


class GureumSystem:
    COMMANDS = {"cld_look": ("_cmd_cld_look", True)}

    def cld_shape(self):
        return zlib.crc32(f"cld:{self.day_no}".encode()) % len(SHAPES)

    def cld_opts(self):
        """오늘 고를 셋 (진짜 하나 + 엉뚱한 둘), 날마다 순서가 바뀐다."""
        s = self.cld_shape()
        rest = [i for i in range(len(SHAPES)) if i != s]
        h = zlib.crc32(f"clo:{self.day_no}".encode())
        a = rest[h % len(rest)]
        rest.remove(a)
        b = rest[(h >> 8) % len(rest)]
        opts = [s, a, b]
        k = (h >> 16) % 3
        return opts[k:] + opts[:k]

    def cld_sky(self):
        return self.dark < 0.3 and self.weather not in ("rain", "storm", "snow")

    def cld_can(self, p):
        return (not p.bot and self.cld_sky() and not self.in_shelter(p.x, p.y)
                and getattr(p, "cld_day", None) != self.day_no)

    def _cld_bot_sees(self, o):
        if zlib.crc32(f"cls:{o.id}:{self.day_no}".encode()) % 1000 < B["cld.see"] * 1000:
            return SHAPES[self.cld_shape()]
        return ROLE_SEE.get(getattr(o.bot, "role", ""), "양")

    def _cmd_cld_look(self, p, msg):
        if not self.cld_sky():
            return p.say("하늘이 어둡거나 궂어서 구름 모양이 안 보인다.") or True
        if self.in_shelter(p.x, p.y):
            return p.say("지붕 밑에선 하늘이 안 보인다. 밖으로 나가자.") or True
        if getattr(p, "cld_day", None) == self.day_no:
            return p.say("오늘 구름은 벌써 실컷 봤다. 구름도 흘러가 버렸다.") or True
        shape = msg.get("shape")
        if shape not in SHAPES:
            return p.say("무엇으로 보이는지 골라 보자.") or True
        p.cld_day = self.day_no
        p.cld_looks = getattr(p, "cld_looks", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["cld.joy"])
        mates = [o for o in self.people.values() if o is not p and o.alive and o.active and o.bot and o.id in p.known
                 and dist(o.x, o.y, p.x, p.y) <= B["cld.r"]]
        if not mates:
            if hasattr(self, "_hyang_add"):
                self._hyang_add(p, -B["cld.hyang"])
            tail = " 저 구름은 꼭 출근길 2호선 같다. 여기선 아무도 밀지 않는다." if shape == "지하철" else ""
            p.say(f"풀밭에 벌렁 누워 하늘을 봤다. 뭉게구름이 {shape}처럼 생겼다.{tail} 회사 다닐 땐 하늘 볼 틈도 없었는데.", "good")
            return True
        self.lonely_ease(p, B["cld.chat"])
        same, diff = [], []
        for o in mates:
            seen = self._cld_bot_sees(o)
            if seen == shape:
                same.append(o)
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["cld.bond"])
            else:
                diff.append((o, seen))
        lines = [f"나란히 누워 하늘을 봤다. \"저 구름, {shape} 같지 않아?\""]
        if same:
            p.cld_agree = getattr(p, "cld_agree", 0) + 1
            lines.append(f"{', '.join(o.name for o in same[:3])}: \"맞아, 딱 {shape}이네!\" 마음이 척 통했다.")
        for o, seen in diff[:2]:
            lines.append(f"{o.name}: \"아니야, 저건 누가 봐도 {seen}지!\"")
        if diff:
            lines.append("티격태격하다 다들 웃음이 터졌다.")
        p.say(" ".join(lines), "good")
        return True

    def cld_view(self, p):
        """[오늘 모양 번호, 고를 셋 번호, 곁 주민 수] 볼 수 있을 때만."""
        if not self.cld_can(p):
            return None
        n = sum(1 for o in self.people.values() if o is not p and o.alive and o.active and o.bot and o.id in p.known
                and dist(o.x, o.y, p.x, p.y) <= B["cld.r"])
        return [self.cld_shape(), self.cld_opts(), n]
