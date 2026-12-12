"""노을 (오백스물다섯째 장 "노을").

- 해 질 녘(낮이 저무는 B["time.fade"]초 + 그 앞 B["nol.before"]초), 지붕 밖에서 서쪽 하늘을 보면 (nol_watch) 하루 한 번 기쁨.
  비·안개면 안 보인다.
- 곁(B["nol.r"]m)에 아는 이가 있으면 함께 본다: 가장 가까운 이와 설렘이 하나 쌓인다 (nol_with{id: 번}). 주민이면 정 1.
  같은 이와 B["nol.heart"]번 보면 그 사람의 마음이 기운다: 주민이면 정 B["nol.bond"] 더 (혼례 청혼을 받아 줄 만큼),
  "볼이 노을처럼 붉다" — 청실홍실을 건넬 때다 (82장 혼례).
- 짝(spouse)과 함께 보면 기쁨이 B["nol.spouse"]배.
- 기록: nol_day, nol_count, nol_with, nol_hearts.
"""
from ..config import B
from ..terrain import DAY_LEN, FADE, dist


class NoeulSystem:
    COMMANDS = {"nol_watch": ("_cmd_nol_watch", True)}

    def nol_time(self):
        return DAY_LEN - FADE - B["nol.before"] <= self.tod < DAY_LEN

    def nol_ready(self, p):
        """0 아님 / 1 볼 수 있음 / 2 지붕 밑."""
        if p.bot or not p.alive or p.downed or not self.nol_time() or getattr(p, "nol_day", None) == self.day_no:
            return 0
        if self.weather in ("rain", "storm") or self.t < getattr(self, "fog_until", 0.0):
            return 0
        return 2 if self.in_shelter(p.x, p.y) else 1

    def _nol_mate(self, p):
        best, bd = None, B["nol.r"] + 0.01
        for o in self.people.values():
            if o is p or not o.alive or not o.active or o.downed or o.id not in p.known:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if o.id == getattr(p, "spouse", None):
                d -= 100   # 짝이 곁에 있으면 짝과
            if d < bd:
                best, bd = o, d
        return best

    def _cmd_nol_watch(self, p, msg):
        r = self.nol_ready(p)
        if r == 0:
            return p.say("노을은 해 질 녘, 맑은 날에만 볼 수 있다. (오늘은 이미 봤거나)")
        if r == 2:
            return p.say("지붕 밑이라 하늘이 안 보인다. 밖으로 나가자.")
        p.nol_day = self.day_no
        p.nol_count = getattr(p, "nol_count", 0) + 1
        sky = "구름이 분홍빛으로 물든다." if self.weather == "cloudy" else "서쪽 하늘이 붉게 타오른다. 강물도 주황빛으로 반짝인다."
        o = self._nol_mate(p)
        if not o:
            p.joy = max(getattr(p, "joy", 0.0), B["nol.joy"])
            p.say(f"{sky} 하루가 저문다. 오늘도 살아냈다.", "good")
            return True
        withs = dict(getattr(p, "nol_with", None) or {})
        n = withs.get(str(o.id), 0) + 1
        withs[str(o.id)] = n
        p.nol_with = withs
        spouse = o.id == getattr(p, "spouse", None)
        p.joy = max(getattr(p, "joy", 0.0), B["nol.joy"] * (B["nol.spouse"] if spouse else 1.0))
        if o.bot and isinstance(getattr(o.bot, "helped", None), dict):
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        elif not o.bot:
            o.joy = max(getattr(o, "joy", 0.0), B["nol.joy"])
            o.out.append({"k": "good", "m": f"{p.name}와(과) 나란히 노을을 보았다."})
        if spouse:
            p.say(f"{sky} {o.name}의 어깨에 기대어 말없이 노을을 본다. 이 사람이 있어 다행이다.", "good")
        elif n == int(B["nol.heart"]):
            p.nol_hearts = getattr(p, "nol_hearts", 0) + 1
            if o.bot and isinstance(getattr(o.bot, "helped", None), dict):
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["nol.bond"])
            p.say(f"{sky} 문득 옆을 보니 {o.name}의 볼이 노을처럼 붉다. 눈이 마주치자 서둘러 고개를 돌린다. …두근. (청실홍실을 건네 볼까?)", "good")
        else:
            p.say(f"{sky} {o.name}와(과) 나란히 서서 노을을 보았다. {o.name}: \"…예쁘다.\"", "good")
        return True
