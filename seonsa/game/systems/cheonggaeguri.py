"""청개구리 (육백서른아홉째 장 "청개구리").

- 봄·여름, 하늘이 낮게 깔린 흐린 때(weather "cloudy" — 비 오기 바로 앞)면 곁(B["cgr.near"]m) 나무·덤불 잎에서
  청개구리가 목청껏 운다. 옛이야기: 엄마 말을 거꾸로만 듣던 청개구리가 냇가에 묻은 엄마 무덤 떠내려갈까 봐 비 오기 전에 운다.
- 울음 듣기 (cgr_listen): 개구리 B["cgr.r"]m 안, 흐린 때마다 한 번. 비가 언제 올지 안다 (남은 초를 분으로 알려 줌).
  처음이면 연대기. 곁의 아는 이웃에게 옛이야기를 들려주면 정 +1.
- 비를 피하다 (_step_cheonggaeguri 2초): 울음을 들은 사람이 비가 쏟아질 때 지붕 밑(in_shelter)이면
  "청개구리 덕에 비를 피했다" — 기쁨 B["cgr.joy"]초, cgr_dry +1.
- 기록: cgr_heard, cgr_dry.
"""
from ..config import B
from ..terrain import dist


class CheonggaeguriSystem:
    COMMANDS = {"cgr_listen": ("_cmd_cgr_listen", True)}

    def cgr_on(self):
        return self.season in ("봄", "여름") and self.weather == "cloudy"

    def cgr_frog(self, p):
        """곁의 나무·덤불 가운데 가장 가까운 것 위 개구리 자리 (x, y) — 없으면 None."""
        best = None
        for kind in ("tree", "bush"):
            for d, r in self.res_near(p.x, p.y, B["cgr.near"], kind, need_amt=False):
                if any(dist(r.x, r.y, f.x, f.y) < 4 for f in self.fires.values()):
                    continue   # 불 곁 나무엔 안 앉는다
                if best is None or d < best[0]:
                    best = (d, r)
        if not best:
            return None
        r = best[1]
        return round(r.x + 0.4, 1), round(r.y + 0.9, 1)   # 줄기 앞 낮은 잎

    def _cgr_spell(self):
        return int(self.weather_until)

    def _cmd_cgr_listen(self, p, msg):
        if not self.cgr_on():
            return p.say("청개구리는 비 오기 전, 하늘이 낮게 깔릴 때 운다.") or True
        f = self.cgr_frog(p)
        if not f or dist(f[0], f[1], p.x, p.y) > B["cgr.r"]:
            return p.say("개굴개굴… 소리 나는 잎사귀 곁으로 가 보자.") or True
        key = self._cgr_spell()
        if getattr(p, "cgr_key", None) == key:
            return p.say("벌써 들었다. 곧 비가 온다. 지붕 밑으로 가자.") or True
        p.cgr_key = key
        p.cgr_heard = getattr(p, "cgr_heard", 0) + 1
        mins = max(1, int(round(max(0.0, self.weather_until - self.t) / 60.0)))
        p.say(f"잎사귀 위 손톱만 한 청개구리가 목을 부풀려 개굴개굴 운다. 냇가 엄마 무덤 떠내려갈까 봐… 한 {mins}분이면 비가 오겠다. 지붕 밑으로 가자.", "good")
        if p.cgr_heard == 1:
            self.chr_add(f"{p.name}이(가) 청개구리 울음을 듣고 비가 올 줄 알았다")
        for o in self.people.values():
            if o is p or not o.bot or not o.alive or not o.active or o.id not in p.known:
                continue
            if dist(o.x, o.y, p.x, p.y) <= 10:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
                o.say("청개구리 이야기? 엄마 말 거꾸로만 듣다가… 아이고, 비 오겠다. 얼른 들어가자.")
                break
        return True

    def _step_cheonggaeguri(self, dt):
        self._cgr_acc = getattr(self, "_cgr_acc", 0.0) + dt
        if self._cgr_acc < 2.0:
            return
        self._cgr_acc = 0.0
        prev = getattr(self, "_cgr_prev", None)
        if self.weather == "cloudy":
            self._cgr_last_spell = self._cgr_spell()
        self._cgr_prev = self.weather
        if prev != "cloudy" or self.weather not in ("rain", "storm"):
            return
        key = getattr(self, "_cgr_last_spell", None)
        for p in self.people.values():
            if p.bot or not p.alive or getattr(p, "cgr_key", None) != key:
                continue
            if self.in_shelter(p.x, p.y):
                p.cgr_dry = getattr(p, "cgr_dry", 0) + 1
                p.joy = max(getattr(p, "joy", 0.0), B["cgr.joy"])
                p.say("후드득 비가 쏟아진다. 청개구리 말 듣길 잘했다. 지붕 밑에서 빗소리를 듣는다.", "good")

    def cgr_view(self, p):
        """[개구리 x, y, 들었나, 비까지 남은 초(들었을 때)] — 봄·여름 흐린 때, 곁에 나무·덤불이 있을 때."""
        if p.bot or not self.cgr_on():
            return None
        f = self.cgr_frog(p)
        if not f:
            return None
        heard = getattr(p, "cgr_key", None) == self._cgr_spell()
        return [f[0], f[1], 1 if heard else 0, int(max(0.0, self.weather_until - self.t)) if heard else None]
