"""대숲에 외치기 (팔백넷째 장 "임금님 귀는 당나귀 귀").

- 대숲(daenamu.is_daesup 나무) 곁(B["igw.reach"]m)에서 속에 묻어 둔 말을 크게 외친다 (igw_shout{id, i}, 하루 한 번).
  LINES 가운데 하나를 고른다 — 지하철 타던 직장인의 속마음.
  · 속이 후련하다: 기쁨이 B["igw.joy"]까지 오르고, 고향 생각(p.hyang)이 B["igw.hyang"] 가신다 (gohyang._hyang_cure),
    고단함도 B["igw.rest"] 풀린다 (몸살 _mom_set).
- 그런데 대숲은 말을 담아 둔다 ("임금님 귀는 당나귀 귀"): 세계 igw_echo {나무 id: [말, 외친 사람 id, 이름, 날]}.
  그 뒤로 바람 부는 날(맑음·흐림이 아닌 날이나 B["igw.wind"] 확률로) 다른 사람이 그 대숲 곁(B["igw.r"]m)을 지나면
  사각사각 그 말이 들린다 (10초마다, 사람마다 메아리 하나에 한 번): 들은 이는 피식 웃고(기쁨 B["igw.laugh"]),
  외친 이에게는 "누가 대숲에서 내 말을 들었다!" (얼굴이 화끈). 메아리는 B["igw.days"]일 뒤 사라진다.
- 기록: igw_shouts, igw_day, igw_heard(들은 메아리 수), igw_overheard(내 말이 들킨 수), igw_heard_keys.
"""
from ..config import B
from ..terrain import dist
from .daenamu import is_daesup

LINES = (
    "부장님 잔소리 이제 안 들어도 된다!",
    "월요일 아침 지하철, 다시는 안 탄다!",
    "보고서… 사실 아직 안 썼어요!",
    "나 사실 여기가 더 좋아!",
    "엄마, 나 잘 지내고 있어!",
    "호랑이 무서워 죽겠다!",
)


class DaesupsoriSystem:
    COMMANDS = {"igw_shout": ("_cmd_igw_shout", True)}

    def _igw_echo(self):
        e = getattr(self, "igw_echo", None)
        if not isinstance(e, dict):
            e = self.igw_echo = {}
        return e

    def _igw_tree(self, p, rid):
        r = self.res.get(rid)
        if not r or not is_daesup(r) or dist(p.x, p.y, r.x, r.y) > B["igw.reach"]:
            return None
        return r

    def _cmd_igw_shout(self, p, msg):
        r = self._igw_tree(p, msg.get("id"))
        if not r:
            return p.say("대숲 곁에서 외쳐야 대나무가 말을 감춰 준다.") or True
        if getattr(p, "igw_day", None) == self.day_no:
            return p.say("오늘은 실컷 외쳤다. 목이 칼칼하다.") or True
        try:
            i = int(msg.get("i", 0)) % len(LINES)
        except (TypeError, ValueError):
            i = 0
        line = LINES[i]
        p.igw_day = self.day_no
        p.igw_shouts = getattr(p, "igw_shouts", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["igw.joy"])
        if getattr(p, "hyang", 0.0) > 0:
            self._hyang_cure(p, B["igw.hyang"])   # 고향 생각 (gohyang.py)
        self._mom_set(p, self.fatigue_of(p) - B["igw.rest"])   # 몸살 (gwaro.py)
        self._igw_echo()[str(r.id)] = [line, p.id, p.name, self.day_no]
        p.say(f"대숲에 대고 목청껏 외쳤다. \"{line}\" …사각사각, 댓잎이 말을 삼킨다. 속이 뻥 뚫린다!", "good")
        return True

    def _step_daesupsori(self, dt):
        acc = getattr(self, "_igw_acc", 0.0) + dt
        if acc < 10.0:
            self._igw_acc = acc
            return
        self._igw_acc = 0.0
        echo = self._igw_echo()
        if not echo:
            return
        for k in [k for k, v in echo.items() if self.day_no - v[3] > int(B["igw.days"])]:
            del echo[k]
        windy = self.weather not in ("clear", "cloudy") or self.rng.random() < B["igw.wind"]
        if not windy:
            return
        for k, (line, sid, sname, day) in echo.items():
            r = self.res.get(int(k)) if str(k).isdigit() else None
            if not r:
                continue
            for o in self.people.values():
                if o.bot or not o.alive or not o.active or o.id == sid or dist(o.x, o.y, r.x, r.y) > B["igw.r"]:
                    continue
                key = f"{k}:{day}"
                heard = getattr(o, "igw_heard_keys", None)
                if not isinstance(heard, list):
                    heard = o.igw_heard_keys = []
                if key in heard:
                    continue
                heard.append(key)
                del heard[:-20]
                o.igw_heard = getattr(o, "igw_heard", 0) + 1
                o.joy = min(100.0, getattr(o, "joy", 0.0) + B["igw.laugh"])
                o.say(f"바람이 불자 대숲이 사각사각 수군거린다. \"…{line}\" 어디서 많이 듣던 목소리인데? 피식 웃음이 난다.", "info")
                s = self.people.get(sid)
                if s:
                    s.igw_overheard = getattr(s, "igw_overheard", 0) + 1
                    if s.active and not s.bot:
                        s.out.append({"k": "info", "m": f"{self.label_for(s, o)}이(가) 대숲 곁을 지나다 내가 외친 말을 들은 모양이다! 얼굴이 화끈. 대나무는 입이 싸다."})

    def igw_view(self, p):
        return [1 if getattr(p, "igw_day", None) == self.day_no else 0, getattr(p, "igw_shouts", 0)]
