"""첫말 (오백일흔째 장 "첫말").

- 첫걸음마를 뗀 아기(agi.py, b["walked"])는 말을 배운다. 아기 곁에서 하루 한 번 말을 가르친다 (cmw_teach{w}).
  가르칠 말: 엄마·아빠·맘마·불·물, 개가 있으면 멍멍, 짝이 있으면 짝 이름.
  배고파 우는 아기(full < baby.cry)는 귀담아듣지 않는다.
- 가르친 말은 아기 안에 쌓인다 (b["teach"] {말: 번}). 모두 B["cmw.need"]번을 넘기면 가르칠 때마다 B["cmw.chance"] 확률로
  **첫말**이 터진다. 어떤 말일지는 많이 가르친 말일수록 잘 나온다 (짝과 함께 기르는 아기는 둘이 가르친 걸 다 센다).
- 첫말을 한 아이는 아침마다(하루 한 번) 곁 부모에게 그 말을 한다: 외로움이 B["cmw.ease"] 덜하고 기쁘다.
- 기록: cmw_taught, cmw_heard(첫말을 들은 부모), cmw_mornings.
"""
from ..config import B
from ..terrain import DAY_LEN

BASE = ("엄마", "아빠", "맘마", "불", "물")


class CheotmalSystem:
    COMMANDS = {"cmw_teach": ("_cmd_cmw_teach", True)}

    def cmw_words(self, p):
        out = list(BASE)
        if self.dog_of(p):
            out.append("멍멍")
        sp = getattr(p, "spouse_name", None) if getattr(p, "spouse", None) else None
        if sp and sp not in out:
            out.append(sp)
        return out

    def _cmw_baby(self, p):
        b = getattr(p, "baby", None)
        return b if b and b.get("walked") else None

    def cmw_can(self, p):
        b = self._cmw_baby(p)
        return bool(b and not b.get("word") and getattr(p, "cmw_day", None) != self.day_no and self.baby_near(p))

    def _cmd_cmw_teach(self, p, msg):
        b = self._cmw_baby(p)
        if not b:
            return p.say("말을 배울 아이가 없다. 첫걸음마를 떼고 나면 말을 배운다.") or True
        if b.get("word"):
            return p.say(f"{b['name']}은(는) 벌써 \"{b['word']}\" 하고 말한다.") or True
        if not self.baby_near(p):
            return p.say("아이 곁에서 가르치자.") or True
        if getattr(p, "cmw_day", None) == self.day_no:
            return p.say("오늘은 많이 가르쳤다. 아이도 지쳐 하품한다. 내일 또 하자.") or True
        w = msg.get("w")
        if w not in self.cmw_words(p):
            return p.say("그 말은 아직 어렵다.") or True
        if b["full"] < B["baby.cry"]:
            return p.say(f"{b['name']}이(가) 배고파 앙앙 운다. 먼저 먹이자.") or True
        p.cmw_day = self.day_no
        p.cmw_taught = getattr(p, "cmw_taught", 0) + 1
        t = b.get("teach")
        if not isinstance(t, dict):
            t = {}
        t[w] = t.get(w, 0) + 1
        b["teach"] = t
        total = sum(t.values())
        p.joy = max(getattr(p, "joy", 0.0), B["cmw.joy"])
        if total >= B["cmw.need"] and self.rng.random() < B["cmw.chance"]:
            words = list(t.keys())
            word = self.rng.choices(words, weights=[t[k] for k in words])[0]
            b["word"], b["wday"] = word, self.day_no
            o = self._baby_share(p, b) if hasattr(self, "_baby_share") else None
            for q in [p] + ([o] if o and getattr(o, "baby", None) is b else []):
                q.cmw_heard = 1
                q.joy = max(getattr(q, "joy", 0.0), B["cmw.joy"] * 3)
                if q.active:
                    q.say(f"{b['name']}이(가) 나를 빤히 보더니 또렷하게 말했다. \"{word}!\" 첫말이다! 가슴이 먹먹하다.", "good")
            self.chr_add(f"{p.name}네 {b['name']}이(가) 첫말 \"{word}\"을(를) 했다")
            return True
        p.say(f"\"{w}… {w}…\" 입 모양을 크게 해 보였다. {b['name']}이(가) \"으브브… {w[0]}…\" 하고 따라 한다.", "info")
        return True

    def _step_cheotmal(self, dt):
        self._cmw_acc = getattr(self, "_cmw_acc", 0.0) + dt
        if self._cmw_acc < 20.0:
            return
        self._cmw_acc = 0.0
        if self.tod >= DAY_LEN * 0.3 or self.dark >= 0.5:
            return
        for p in self.people.values():
            if p.bot or not p.alive or not p.active:
                continue
            b = getattr(p, "baby", None)
            if not b or not b.get("word") or getattr(p, "cmw_morning", None) == self.day_no or not self.baby_near(p):
                continue
            p.cmw_morning = self.day_no
            p.cmw_mornings = getattr(p, "cmw_mornings", 0) + 1
            self.lonely_ease(p, B["cmw.ease"])
            p.joy = max(getattr(p, "joy", 0.0), B["cmw.joy"])
            p.say(f"눈을 뜨자 {b['name']}이(가) 이불 위로 기어 와 \"{b['word']}!\" 하고 웃는다.", "good")

    def cmw_view(self, p):
        b = self._cmw_baby(p) if not p.bot else None
        if not b:
            return None
        t = b.get("teach") if isinstance(b.get("teach"), dict) else {}
        return [[[w, int(t.get(w, 0))] for w in self.cmw_words(p)], 1 if self.cmw_can(p) else 0, b.get("word"), b["name"]]
