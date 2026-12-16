"""첨성대 (백서른여섯째 장 "첨성대").

- 돌과 회반죽으로 **첨성대**를 쌓는다 (레시피, place "cheom").
- 맑은 밤(어둠 > B["cheom.dark"]) 첨성대 곁(B["cheom.reach"]m)에서 별 보기(star_gaze{id}, B["cheom.time"]초, FINISH "stargaze"):
  내일 올 재앙을 미리 읽는다. 태풍(taepung_at)·지진(quake_at)이 B["cheom.ahead"]초 안이면 알리고,
  내일이 여름이면 불볕더위, 봄이면 황사를 미리 굴려(omen_roll) 맞힌다. 비·폭우·눈 오는 밤엔 별이 안 보인다.
- 읽은 징조는 곁(B["cheom.share"]m) 사람 모두에게 전한다 (첨성대 소식). 한 사람은 하룻밤에 한 번.
- 기록: star_gazes, star_warns(징조를 맞힌 수), star_heard(소식을 들은 수).
"""
from ..config import B
from ..terrain import dist
from .weather import SEASONS

CHEOM = "첨성대"


class CheomseongSystem:
    COMMANDS = {
        "star_gaze": ("_cmd_star_gaze", True),
    }

    def omen_roll(self, kind, chance, day=None):
        """그날 징조(불볕더위·황사)를 한 번만 굴린다. 별을 보고 미리 굴려 두면 그대로 온다."""
        om = self.__dict__.setdefault("_omens", {})
        key = (kind, self.day_no if day is None else day)
        if key not in om:
            om[key] = self.rng.random() < chance
            for k in [k for k in om if k[1] < self.day_no - 1]:
                del om[k]
        return om[key]

    def _season_of(self, day):
        return SEASONS[((day - 1) // int(B["time.season_days"]) + 1) % 4]

    def _cmd_star_gaze(self, p, msg):
        s = self._struct_near(p, msg.get("id"), B["cheom.reach"])
        if not s or s.kind != CHEOM:
            return p.say("첨성대 곁에서 별을 본다.")
        if self.dark < B["cheom.dark"]:
            return p.say("아직 밝다. 별은 밤에 뜬다.")
        if self.weather in ("rain", "storm", "snow", "cloudy"):
            return p.say("구름이 잔뜩 껴서 별이 안 보인다.")
        if getattr(p, "star_night", None) == self.night_index:
            return p.say("오늘 밤 하늘은 이미 다 읽었다.")
        self._set_action(p, "stargaze", B["cheom.time"], {"id": s.id})

    def star_omens(self):
        out = []
        ahead = B["cheom.ahead"]
        if getattr(self, "taepung_at", None) is not None and self.taepung_at - self.t < ahead:
            out.append("남쪽 별들이 붉게 흔들린다. 큰 바람(태풍)이 온다! 지붕을 동여매자")
        if getattr(self, "quake_at", None) is not None and self.quake_at - self.t < ahead:
            out.append("별빛이 잘게 떨린다. 땅이 울 징조다. 집 밖 너른 데를 봐 두자")
        tomorrow = self.day_no + 1
        ts = self._season_of(tomorrow)
        if ts == "여름" and self.omen_roll("heat", B["heat.chance"], tomorrow):
            out.append("새벽 별이 유난히 붉고 흐리다. 내일은 불볕더위다. 물을 챙기자")
        if ts == "봄" and (tomorrow - 1) % int(B["time.season_days"]) + 1 <= B["ggot.days"] and self.omen_roll("ggot", B["ggot.chance"], tomorrow):
            out.append("별빛이 시리게 파랗다. 내일은 꽃샘추위다. 여린 싹에 거적을 덮자")
        if ts == "겨울" and self.omen_roll("hanpa", B["hanpa.chance"], tomorrow):
            out.append("별이 바늘처럼 쨍하다. 내일은 한파다. 장작을 넉넉히 쌓자")
        if ts == "봄" and self.omen_roll("hwangsa", B["hwangsa.chance"], tomorrow):
            out.append("서쪽 하늘이 뿌옇다. 내일은 황사다. 수건을 챙기자")
        if ts in ("봄", "가을") and self.omen_roll("fog", B["fog.chance"], tomorrow):
            out.append("별 둘레에 젖은 무리가 졌다. 내일 새벽엔 안개가 낀다. 집·불 곁을 멀리 떠나지 말자")
        return out

    def _finish_stargaze(self, p, a):
        p.star_night = self.night_index
        p.star_gazes = getattr(p, "star_gazes", 0) + 1
        omens = self.star_omens()
        if omens:
            p.star_warns = getattr(p, "star_warns", 0) + len(omens)
            text = " / ".join(omens)
        else:
            text = "하늘이 맑고 별자리가 제자리다. 내일은 무탈하겠다"
        p.say(f"첨성대에 올라 별을 읽었다. {text}.", "good" if not omens else "warn")
        for o in self.people.values():
            if o is p or not o.alive or not o.present or dist(o.x, o.y, p.x, p.y) > B["cheom.share"]:
                continue
            o.star_heard = getattr(o, "star_heard", 0) + 1
            if not o.bot:
                o.say(f"[첨성대 소식] {self.label_for(o, p)}: {text}.", "warn" if omens else "info")
