"""맹꽁이 (육백서른셋째 장 "맹꽁이").

- 여름밤(어둠 ≥ B["mkg.dark"]) 비가 오거나 장마일 때, 물가(강 B["mkg.river"]m·논·연못·둠벙 B["mkg.pond"]m 안)에선 맹꽁이가 운다.
  한 패가 "맹" 하면 다른 패가 "꽁" — 박자(B["mkg.beat"]초)마다 번갈아 (짝수 박 맹, 홀수 박 꽁).
- 따라 울기(mkg_call{s}): 지금 박자에 맞는 소리("맹"/"꽁")를 내면 이어 맞힌 수(mkg_streak)가 는다. 틀리거나 박을 놓치면 처음부터.
  한 박에 한 번만 센다. B["mkg.need"]번 이어 맞히면 맹꽁이들이 대답한다 (밤마다 한 번, mkg_duets):
  기쁨 B["mkg.joy"]초, 외로움 −B["mkg.ease"]. 곁(B["mkg.r"]m) 아는 이웃은 웃으며 정 +1.
- 맹꽁이 우는 소리가 나면 큰비가 온다던 옛말: 처음 들은 사람에게 알려 준다 (mkg_heard).
- 기록: mkg_heard, mkg_duets, mkg_best.
"""
from ..config import B
from ..terrain import dist, river_x, river_w

PONDS = ("논", "연못", "둠벙")
SOUNDS = ("맹", "꽁")


class MaengkkongSystem:
    COMMANDS = {"mkg_call": ("_cmd_mkg_call", True)}

    def mkg_wet(self):
        jang = self.jangma_on() if hasattr(self, "jangma_on") else False
        return self.season == "여름" and self.dark >= B["mkg.dark"] and (self.weather in ("rain", "storm") or jang)

    def mkg_near_water(self, p):
        if abs(p.x - river_x(p.y)) < river_w(p.y) / 2 + B["mkg.river"]:
            return True
        return any(s.kind in PONDS and dist(s.x, s.y, p.x, p.y) <= B["mkg.pond"] for s in self.structs.values())

    def mkg_on(self, p):
        return self.mkg_wet() and self.mkg_near_water(p)

    def _mkg_beat(self):
        return int(self.t / max(0.2, B["mkg.beat"]))

    def mkg_expect(self):
        return SOUNDS[self._mkg_beat() % 2]

    def _cmd_mkg_call(self, p, msg):
        if not self.mkg_on(p):
            return p.say("맹꽁이는 비 오는 여름밤 물가에서 운다.") or True
        s = msg.get("s")
        if s not in SOUNDS:
            return True
        beat = self._mkg_beat()
        last = getattr(p, "mkg_beat", None)
        if last == beat:
            return True
        streak = getattr(p, "mkg_streak", 0) if last is not None and beat - last <= 2 else 0
        p.mkg_beat = beat
        if s != SOUNDS[beat % 2]:
            p.mkg_streak = 0
            return p.say(f"\"{s}!\" ...박자가 엇갈렸다. 맹꽁이들이 뚝 그친다. 다시 귀 기울여 보자.", "info") or True
        p.mkg_streak = streak + 1
        p.mkg_best = max(getattr(p, "mkg_best", 0), p.mkg_streak)
        if p.mkg_streak >= B["mkg.need"] and getattr(p, "mkg_night", None) != self.day_no:
            p.mkg_night = self.day_no
            p.mkg_duets = getattr(p, "mkg_duets", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["mkg.joy"])
            if hasattr(self, "lonely_ease"):
                self.lonely_ease(p, B["mkg.ease"])
            p.say("맹! 꽁! 맹! 꽁! 내가 한 패가 되니 맹꽁이들이 신이 나서 더 크게 대답한다. 빗속에서 혼자 킥킥 웃었다.", "good")
            if p.mkg_duets == 1:
                self.chr_add(f"{p.name}이(가) 빗속에서 맹꽁이와 맹꽁맹꽁 주고받았다")
            for o in self.people.values():
                if o is p or not o.bot or not o.alive or not o.active or o.id not in p.known:
                    continue
                if dist(o.x, o.y, p.x, p.y) <= B["mkg.r"]:
                    o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
                    o.say("푸하하, 맹꽁이랑 대화를 하네! 꽁!")
                    break
        return True

    def _step_maengkkong(self, dt):
        self._mkg_acc = getattr(self, "_mkg_acc", 0.0) + dt
        if self._mkg_acc < 5.0:
            return
        self._mkg_acc = 0.0
        if not self.mkg_wet():
            return
        for p in self.people.values():
            if p.bot or not p.alive or not p.active or getattr(p, "mkg_heard", 0) or not self.mkg_near_water(p):
                continue
            p.mkg_heard = 1
            p.say("빗소리 사이로 \"맹~ 꽁~ 맹~ 꽁~\" 물가에서 맹꽁이가 운다. 맹꽁이가 울면 큰비가 온다던데. 박자 맞춰 따라 해 볼까?", "info")

    def mkg_view(self, p):
        """[지금 소리, 박 안 남은 몫(0~1), 이어 맞힌 수, 필요 수, 오늘 했나] — 맹꽁이 우는 곳에서만."""
        if p.bot or not self.mkg_on(p):
            return None
        bl = max(0.2, B["mkg.beat"])
        left = 1.0 - (self.t / bl - self._mkg_beat())
        last = getattr(p, "mkg_beat", None)
        streak = getattr(p, "mkg_streak", 0) if last is not None and self._mkg_beat() - last <= 2 else 0
        return [self.mkg_expect(), round(left, 2), streak, int(B["mkg.need"]), 1 if getattr(p, "mkg_night", None) == self.day_no else 0]
