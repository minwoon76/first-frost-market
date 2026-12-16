"""해돋이 (오백열아홉째 장 "해돋이").

- 동이 트고 B["hdi.after"]초 동안은 해돋이 때다. 지붕 밖에서 동쪽 하늘을 보면 (hdi_watch) 하루 한 번:
  기쁨 B["hdi.joy"], 기운 +B["hdi.stam"], 외로움 B["hdi.lonely"] 덜기. 비·안개면 해가 안 보인다. 흐리면 반쯤.
- 강가 자갈밭(물 위로 해가 솟는다)이면 기쁨이 B["hdi.river"]배. 숲속이면 나무에 가려 B["hdi.forest"]배.
- 곁(B["hdi.r"]m)에 사람이 있으면 함께 본다: 서로 이름을 알고, 주민은 정 1, 사람은 둘 다 기쁘다.
- 계절의 첫날 아침이면 "새 계절 첫 해": 기쁨 두 배, 소원 하나.
- 기록: hdi_key(본 아침), hdi_count, hdi_with, hdi_firsts.
"""
from ..config import B
from ..terrain import CYCLE, dist, FOREST, GRAVEL


class HaedojiSystem:
    COMMANDS = {"hdi_watch": ("_cmd_hdi_watch", True)}

    def hdi_time(self):
        return self.tod < B["hdi.after"]

    def _hdi_key(self):
        return int(round(self.t / CYCLE))

    def hdi_ready(self, p):
        """해돋이 때이고 오늘 아직 안 봤으면 1 (지붕 밑이면 2: 밖으로 나가야)."""
        if p.bot or not p.alive or p.downed or not self.hdi_time() or getattr(p, "hdi_key", None) == self._hdi_key():
            return 0
        if self.weather in ("rain", "storm") or self.t < getattr(self, "fog_until", 0.0):
            return 0
        return 2 if self.in_shelter(p.x, p.y) else 1

    def _cmd_hdi_watch(self, p, msg):
        if not self.hdi_time():
            return p.say("해돋이는 동틀 녘에만 볼 수 있다.")
        if getattr(p, "hdi_key", None) == self._hdi_key():
            return p.say("오늘 해는 벌써 떴다. 내일 아침에 또.")
        if self.weather in ("rain", "storm") or self.t < getattr(self, "fog_until", 0.0):
            return p.say("비구름(안개)에 가려 해가 보이지 않는다.")
        if self.in_shelter(p.x, p.y):
            return p.say("지붕 밑이라 하늘이 안 보인다. 밖으로 나가자.")
        p.hdi_key = self._hdi_key()
        p.hdi_count = getattr(p, "hdi_count", 0) + 1
        k = 0.5 if self.weather == "cloudy" else 1.0
        c = self.cell(p.x, p.y)
        if c == GRAVEL:
            k *= B["hdi.river"]
            sight = "강물 위로 붉은 해가 쑥 솟는다. 물비늘이 금가루처럼 반짝인다."
        elif c == FOREST:
            k *= B["hdi.forest"]
            sight = "나뭇가지 사이로 햇살이 한 줄기씩 비쳐 든다."
        else:
            sight = "산등성이 위로 붉은 해가 천천히 고개를 내민다."
        if self.weather == "cloudy":
            sight = "구름 사이로 해가 어렴풋이 비친다."
        first = (self.day_no - 1) % max(1, int(B["time.season_days"])) == 0
        if first:
            k *= 2
            p.hdi_firsts = getattr(p, "hdi_firsts", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["hdi.joy"] * k)
        p.stamina = min(100.0, p.stamina + B["hdi.stam"] * min(1.0, k))
        if hasattr(self, "lonely_ease"):
            self.lonely_ease(p, B["hdi.lonely"])
        mates = [o for o in self.people.values() if o is not p and o.alive and o.active and not o.downed
                 and dist(o.x, o.y, p.x, p.y) <= B["hdi.r"]]
        for o in mates:
            p.known.add(o.id)
            o.known.add(p.id)
            if o.bot and isinstance(getattr(o.bot, "helped", None), dict):
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            elif not o.bot:
                o.joy = max(getattr(o, "joy", 0.0), B["hdi.joy"] * 0.5)
                o.out.append({"k": "good", "m": f"{p.name}와(과) 나란히 서서 해돋이를 보았다."})
        if mates:
            p.hdi_with = getattr(p, "hdi_with", 0) + 1
        line = sight
        if first:
            line += f" {self.season}의 첫 해다! 두 손 모아 소원을 빌었다."
        if mates:
            names = ", ".join(o.name for o in mates[:3])
            line += f" {names}와(과) 나란히 서서 말없이 바라보았다."
            if any(o.bot for o in mates):
                bo = next(o for o in mates if o.bot)
                line += f" {bo.name}: \"…매일 뜨는 해인데, 오늘은 좀 다르네요.\""
        else:
            line += " 출근길 지하철에선 한 번도 못 보던 해다. 가슴이 탁 트인다."
        p.say(line, "good")
        return True
