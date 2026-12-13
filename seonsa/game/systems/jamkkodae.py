"""잠꼬대 (오백일흔셋째 장 "잠꼬대").

- 깊은 밤(어둠 ≥ B["jkd.dark"]) 불가(불빛 + B["jkd.fire"]m)에 앉은 주민은 밤마다 B["jkd.doze"] 확률로 꾸벅꾸벅 존다
  (이름과 밤으로 정해진다, 저장 안 함). 조는 주민 머리 위에 z 가 떠오른다.
- 조는 아는 주민 곁(B["jkd.r"]m)에 살금살금 다가가 귀를 기울이면 (jkd_listen{id}, 주민마다 밤에 한 번, 밤마다 B["jkd.tries"]번)
  잠꼬대가 들린다. 무슨 말인지는 주민과 밤마다 다르다:
  · 먹고 싶은 것 "…{최애} 한 입만…" → 그 주민이 제일 좋아하는 것을 알게 된다 (chwihyang).
  · 생일 "…오늘이 며칠이지… 내 생일…" → 그 주민 생일을 알게 된다 (isaengil, 물을 필요가 없다).
  · 옛 회사 "…부장님 그 보고서는…" → 같이 떨어진 처지라 웃음이 나고 외로움이 풀린다 (B["jkd.ease"]).
  · 밤도둑이면 "…장작더미… 오늘 밤엔…" 하고 속을 드러낸다 (jkd_thief 에 적힌다).
- B["jkd.wake"] 확률로 깬다: 정이 B["jkd.trust"] 넘게 쌓였으면 웃고 넘기지만, 아니면 앙금이 하나 남는다.
- 기록: jkd_heard(들은 번), jkd_woke(깨운 번), jkd_thief(알아챈 도둑 id 들), jkd_learned(알게 된 것).
"""
import zlib

from ..config import B
from ..core import CYCLE
from ..terrain import dist


class JamkkodaeSystem:
    COMMANDS = {"jkd_listen": ("_cmd_jkd_listen", True)}

    def _jkd_night(self):
        return int(round(self.t / CYCLE))   # 한낮에 바뀐다 → 한 밤에 하나

    def jkd_dozing(self, o):
        if not o.bot or not o.alive or not o.active or self.dark < B["jkd.dark"]:
            return False
        if o.action or not self.fire_at(o.x, o.y, B["jkd.fire"]):
            return False
        h = zlib.crc32(f"jkd:{o.id}:{self._jkd_night()}".encode()) % 1000
        return h < B["jkd.doze"] * 1000

    def _jkd_heard(self, p):
        h = getattr(p, "jkd_heard_night", None)
        if not isinstance(h, dict) or h.get("n") != self._jkd_night():
            h = {"n": self._jkd_night(), "ids": []}
        return h

    def _jkd_kind(self, o):
        """그 밤 그 주민의 잠꼬대 갈래: 0 최애·1 생일·2 회사·3 도둑 속내."""
        if getattr(o.bot, "role", None) == "thief" and zlib.crc32(f"jkt:{o.id}:{self._jkd_night()}".encode()) % 2 == 0:
            return 3
        return zlib.crc32(f"jkk:{o.id}:{self._jkd_night()}".encode()) % 3

    def _cmd_jkd_listen(self, p, msg):
        o = self.people.get(msg.get("id"))
        if not o or not o.bot or o.id not in p.known or dist(o.x, o.y, p.x, p.y) > B["jkd.r"]:
            return p.say("조는 이웃 곁에 바짝 다가가야 들린다.") or True
        if not self.jkd_dozing(o):
            return p.say(f"{o.name}은(는) 눈이 말똥말똥하다. 깊은 밤 불가에서 꾸벅이는 사람이어야 잠꼬대를 한다.") or True
        h = self._jkd_heard(p)
        if o.id in h["ids"]:
            return p.say(f"{o.name}은(는) 이제 쌕쌕 숨소리뿐이다.") or True
        if len(h["ids"]) >= B["jkd.tries"]:
            return p.say("오늘 밤은 너무 오래 엿들었다. 나도 눈꺼풀이 무겁다.") or True
        h["ids"].append(o.id)
        p.jkd_heard_night = h
        if self.rng.random() < B["jkd.wake"]:
            p.jkd_woke = getattr(p, "jkd_woke", 0) + 1
            if o.bot.helped.get(p.id, 0) >= B["jkd.trust"]:
                p.say(f"{o.name}이(가) 번쩍 눈을 떴다. \"으앗, 깜짝이야! …저 이상한 소리 안 했죠?\" 둘이 킥킥 웃었다.", "info")
            else:
                o.bot.memory_bad[p.id] = o.bot.memory_bad.get(p.id, 0) + 1
                p.say(f"{o.name}이(가) 번쩍 눈을 떴다. \"남 자는 데 귀를 대고 뭐 해요!\" 뾰로통해졌다.", "warn")
            return True
        p.jkd_heard = getattr(p, "jkd_heard", 0) + 1
        k = self._jkd_kind(o)
        if k == 0 and hasattr(self, "cwi_taste"):
            best = self.cwi_taste(o.id)[2]
            self._cwi_learn(p, o.id, 2)
            p.jkd_learned = getattr(p, "jkd_learned", 0) + 1
            p.say(f"{o.name}: \"음냐… {best}… 한 입만… 쩝쩝…\" (제일 좋아하는 게 {best}인가 보다)", "good")
        elif k == 1 and hasattr(self, "nbd_day"):
            kn = self._nbd_known(p)
            left = self.nbd_left(o)
            when = "오늘" if left == 0 else ("내일" if left == 1 else f"{left}일 뒤")
            if str(o.id) not in kn:
                kn[str(o.id)] = self.nbd_day(o)
                p.nbd_known = kn
                p.jkd_learned = getattr(p, "jkd_learned", 0) + 1
            p.say(f"{o.name}: \"…오늘이 며칠이지… 내 생일… 아무도 모를 거야…\" ({o.name} 생일은 {when}이다)", "good")
        elif k == 3:
            th = list(getattr(p, "jkd_thief", None) or [])
            if o.id not in th:
                th.append(o.id)
            p.jkd_thief = th
            p.say(f"{o.name}: \"…장작더미… 다들 자면… 오늘 밤엔 꼭…\" 등골이 서늘하다. 저 사람이 밤도둑이었나?", "warn")
        else:
            self.lonely_ease(p, B["jkd.ease"])
            p.joy = max(getattr(p, "joy", 0.0), B["jkd.joy"])
            line = ("부장님… 그 보고서는 내일 아침까지…", "…지하철… 한 정거장만 더… 자야지…",
                    "…엄마… 출근하기 싫어…", "…월급날이 언제더라…")[zlib.crc32(f"jkl:{o.id}".encode()) % 4]
            p.say(f"{o.name}: \"{line}\" 웃음이 터질 뻔했다. 저 사람도 나처럼 그 열차에 탔었지.", "good")
        return True

    def jkd_view(self, p):
        """[[id, 이름, x, y, 곁에 있나]] 조는 아는 주민 (30m 안, 이 밤에 아직 안 들은 이)."""
        if p.bot or self.dark < B["jkd.dark"]:
            return None
        h = self._jkd_heard(p)
        if len(h["ids"]) >= B["jkd.tries"]:
            return None
        out = []
        for o in self.people.values():
            if o.bot and o.id in p.known and o.id not in h["ids"] and dist(o.x, o.y, p.x, p.y) <= 30 and self.jkd_dozing(o):
                out.append([o.id, o.name, round(o.x, 1), round(o.y, 1), 1 if dist(o.x, o.y, p.x, p.y) <= B["jkd.r"] else 0])
        out.sort(key=lambda r: dist(r[2], r[3], p.x, p.y))
        return out[:4] or None

    def jkd_z(self, p):
        """머리 위에 z 를 띄울 조는 주민 id (40m 안)."""
        if p.bot or self.dark < B["jkd.dark"]:
            return None
        z = [o.id for o in self.people.values() if o.bot and dist(o.x, o.y, p.x, p.y) <= 40 and self.jkd_dozing(o)]
        return z or None
