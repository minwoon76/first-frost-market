"""종달새 (팔백스물일곱째 장 "종달새").

- 보리를 거둘 때 B["jdl.nest"] 확률로 이삭 사이에서 **종달새 둥지**(알 셋)를 찾는다 (jdl_nest, farming 보리 거두기).
  둥지는 그 밭 자리에 남는다 (p.jdl_nest = {x, y, day}).
  · 알 가져가기(jdl_take): 새알 B["jdl.eggs"]. 어미 종달새가 둥지 위를 맴돌며 운다.
  · 그대로 두기(jdl_leave): 둥지 곁에 말뚝을 박아 밟지 않게 한다. B["jdl.fledge"]일 뒤 새끼가 날아오르면
    종달새가 내 밭을 제 터로 삼는다 (p.jdl_friend).
- 봄·여름 맑은 아침(아침 B["jdl.morning"]초 안), 내 밭(B["jdl.field"]m 안)에 서 있으면 종달새가 하늘 높이 솟으며 지저귄다:
  제 터로 삼은 종달새면 날마다, 아니면 B["jdl.wild"] 확률로. 들으면 기운이 가득 차고 고단함이 B["jdl.rest"] 풀리고 기쁘다
  (하루 한 번, B["jdl.secs"]초 동안 하늘에 보인다).
- 기록: jdl_nests, jdl_took, jdl_left, jdl_friend, jdl_songs, jdl_song_day.
"""
import random

from ..config import B
from ..terrain import dist

EGG = "새알"


class JongdalsaeSystem:
    COMMANDS = {"jdl_take": ("_cmd_jdl_take", True), "jdl_leave": ("_cmd_jdl_leave", True)}

    def _jdl_rng(self):
        r = getattr(self, "_jdl_r", None)
        if r is None:
            r = self._jdl_r = random.Random(13)   # 공용 w.rng 차례를 흔들지 않게
        return r

    def jdl_nest(self, p, s):
        """farming: 보리를 거둘 때. 둥지를 찾으면 덧붙일 말을 돌려준다."""
        if p.bot or getattr(p, "jdl_nest", None) or self._jdl_rng().random() >= B["jdl.nest"]:
            return ""
        p.jdl_nest = {"x": round(s.x, 2), "y": round(s.y, 2), "day": self.day_no, "left": 0}
        p.jdl_nests = getattr(p, "jdl_nests", 0) + 1
        return " 어, 이삭 사이에 오목한 둥지! 종달새 알이 셋 있다. 가져갈까, 그대로 둘까?"

    def _jdl_at(self, p):
        n = getattr(p, "jdl_nest", None)
        if n and dist(n["x"], n["y"], p.x, p.y) <= B["jdl.reach"]:
            return n
        return None

    def _cmd_jdl_take(self, p, msg):
        n = self._jdl_at(p)
        if not n or n["left"]:
            return p.say("가져갈 둥지가 곁에 없다.") or True
        got = p.add(EGG, int(B["jdl.eggs"]))
        if got <= 0:
            return p.say("가방이 꽉 찼다.", "warn") or True
        p.jdl_nest = None
        p.jdl_took = getattr(p, "jdl_took", 0) + 1
        p.out.append({"k": "got", "m": f"+{EGG} {got}", "item": EGG})
        p.say("종달새 알을 꺼냈다. 어미 종달새가 머리 위를 빙빙 돌며 애타게 운다. 마음 한쪽이 무겁다.", "info")
        return True

    def _cmd_jdl_leave(self, p, msg):
        n = self._jdl_at(p)
        if not n or n["left"]:
            return p.say("둥지가 곁에 없다.") or True
        n["left"] = self.day_no
        p.jdl_left = getattr(p, "jdl_left", 0) + 1
        p.say("둥지 곁에 나뭇가지 말뚝을 박아 두었다. 밟지 않게. 어미가 쪼르르 돌아와 알을 품는다.", "good")
        return True

    def _jdl_my_field(self, p):
        for s in self.structs.values():
            if s.owner == p.id and s.kind in ("밭", "논") and dist(s.x, s.y, p.x, p.y) <= B["jdl.field"]:
                return s
        return None

    def _step_jongdalsae(self, dt):
        self._jdl_acc = getattr(self, "_jdl_acc", 0.0) + dt
        if self._jdl_acc < 3.0:
            return
        self._jdl_acc = 0.0
        day = self.day_no
        for p in self.people.values():
            n = getattr(p, "jdl_nest", None)
            if n and n["left"] and day - n["left"] >= B["jdl.fledge"]:
                p.jdl_nest = None
                p.jdl_friend = True
                if p.active and not p.bot:
                    p.say("보리밭 둥지의 새끼 종달새들이 포르르 날아올랐다! 이제 내 밭이 종달새 터다. 봄·여름 아침마다 노래해 줄 거다.", "good")
            elif n and not n["left"] and day - n["day"] > B["jdl.fledge"] + 2:
                p.jdl_nest = None   # 두고 간 둥지는 어미가 버린다
        if self.season not in ("봄", "여름") or self.weather != "clear" or self.dark > 0.2 or self.tod > B["jdl.morning"]:
            return
        for p in self.people.values():
            if p.bot or not p.active or not p.alive or p.waiting_train or getattr(p, "jdl_song_day", None) == day:
                continue
            if not self._jdl_my_field(p):
                continue
            p.jdl_song_day = day
            if not getattr(p, "jdl_friend", False) and self._jdl_rng().random() >= B["jdl.wild"]:
                continue
            p.jdl_song_t = self.t
            p.jdl_songs = getattr(p, "jdl_songs", 0) + 1
            p.stamina = max(p.stamina, 100.0)
            if hasattr(p, "fatigue"):
                p.fatigue = max(0.0, getattr(p, "fatigue", 0.0) - B["jdl.rest"])
            p.joy = max(getattr(p, "joy", 0.0), B["mood.joy_secs"])
            p.say("밭 위로 종달새가 하늘 높이 솟구치며 지지배배 지저귄다. 봄 아침이 환하다. 기운이 솟는다!", "good")

    def jdl_view(self, p):
        """[노래하는 남은 초, 둥지 [x, y, 두었나] 또는 None, 제 터 종달새인가] — 없으면 None."""
        if p is None:
            return None
        left = max(0, int(B["jdl.secs"] - (self.t - getattr(p, "jdl_song_t", -1e9))))
        n = getattr(p, "jdl_nest", None)
        friend = 1 if getattr(p, "jdl_friend", False) else 0
        if not left and not n and not friend:
            return None
        return [left, [n["x"], n["y"], 1 if n["left"] else 0] if n else None, friend]
