"""서낭당 (팔백열한째 장 "서낭당").

- **서낭당**(Struct, place "seonang": 돌 8 + 끈 1): 고갯마루나 갈림길에 돌을 쌓고 곁 나뭇가지에 끈을 맨 돌무더기.
  struct inv "돌" = 쌓인 돌 수 (처음 8, 많아야 B["snh.max"]).
- 곁(B["snh.reach"]m)에서 돌 얹고 빌기(snh_pray{id}): 하루 한 번, 가방의 돌 하나를 얹고 침을 세 번 뱉으며 먼 길 무사를 빈다.
  · B["snh.bless"]초 동안 서낭님이 돌봐 준다 (p.snh_until): 범이 냄새를 맡는 거리가 B["snh.tiger"]배로 멀게 느껴진다
    (tiger._tiger_pick 에서 거리 × snh_far — 같은 자리라도 덜 노려진다).
  · 집에서 B["snh.far"]m 넘게 떨어진 서낭당이면 "먼 길 떠나는 이의 마음" — 기쁨이 더 크다.
  · 남이 지은 서낭당에 빌면 지은 이의 snh_visits 가 는다.
- 주민도 지나가다(B["snh.bot_r"]m 안) 하루 한 번 돌을 하나씩 얹는다: 돌무더기가 날로 커진다 (_step_seonang, 20초마다).
- 기록: snh_prays, snh_day, snh_until, snh_visits, snh_built.
"""
from ..config import B, RECIPES
from ..terrain import dist

SHRINE = "서낭당"
STONE = "돌"


class SeonangSystem:
    COMMANDS = {"snh_pray": ("_cmd_snh_pray", True)}

    def snh_far(self, p):
        """tiger._tiger_pick 거리 배율: 서낭님 돌봄을 받는 동안 범이 덜 노린다."""
        return B["snh.tiger"] if getattr(p, "snh_until", 0) > self.t else 1.0

    def snh_built(self, p, name):
        if name != SHRINE:
            return
        s = min((s for s in self.structs.values() if s.kind == SHRINE and s.owner == p.id),
                key=lambda s: dist(s.x, s.y, p.x, p.y), default=None)
        if s is not None and not s.inv.get(STONE):
            s.inv[STONE] = 8
            self.structs_changed = True
        p.snh_built = getattr(p, "snh_built", 0) + 1
        p.say("돌을 원뿔처럼 쌓고 곁 나뭇가지에 끈을 맸다. 지나는 이마다 돌 하나씩 얹으면 서낭당이 자란다.", "good")

    def _snh_add(self, s):
        n = int(s.inv.get(STONE, 0) or 0)
        if n < int(B["snh.max"]):
            s.inv[STONE] = n + 1
            self.structs_changed = True

    def _cmd_snh_pray(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != SHRINE or dist(p.x, p.y, s.x, s.y) > B["snh.reach"]:
            return p.say("서낭당 곁에서 빌 수 있다.") or True
        if getattr(p, "snh_day", None) == self.day_no:
            return p.say("오늘은 벌써 돌을 얹고 빌었다. 서낭님도 한 번이면 들으신다.") or True
        if not p.has(STONE):
            return p.say("빈손으로 빌 수는 없다. 길에서 돌 하나 주워 와 얹자.") or True
        p.take(STONE, 1)
        self._snh_add(s)
        p.snh_day = self.day_no
        p.snh_prays = getattr(p, "snh_prays", 0) + 1
        p.snh_until = self.t + B["snh.bless"]
        home = next((h for h in self.structs.values() if h.owner == p.id and (RECIPES.get(h.kind) or {}).get("home")), None)
        far = home is not None and dist(home.x, home.y, s.x, s.y) > B["snh.far"]
        p.joy = max(getattr(p, "joy", 0.0), B["snh.joy"] * (1.5 if far else 1.0))
        if s.owner != p.id:
            o = self.people.get(s.owner)
            if o:
                o.snh_visits = getattr(o, "snh_visits", 0) + 1
        if far:
            p.say("먼 길 위 서낭당에 돌 하나를 얹고 퉤퉤퉤, 침을 세 번 뱉었다. \"집에 무사히 돌아가게 해 주십시오.\" 발걸음이 가볍다.", "good")
        else:
            p.say("서낭당에 돌 하나를 얹고 두 손을 모았다. 오색 끈이 바람에 나부낀다. 오늘 하루 길이 무사할 것 같다.", "good")
        return True

    def _step_seonang(self, dt):
        acc = getattr(self, "_snh_acc", 0.0) + dt
        if acc < 20.0:
            self._snh_acc = acc
            return
        self._snh_acc = 0.0
        shrines = [s for s in self.structs.values() if s.kind == SHRINE]
        if not shrines:
            return
        for o in self.people.values():
            if not o.bot or not o.alive or o.waiting_train or getattr(o, "snh_day", None) == self.day_no or o.bot.role == "thief":
                continue
            for s in shrines:
                if dist(o.x, o.y, s.x, s.y) < B["snh.bot_r"]:
                    o.snh_day = self.day_no
                    self._snh_add(s)
                    break

    def snh_view(self, p):
        return [1 if getattr(p, "snh_until", 0) > self.t else 0, getattr(p, "snh_prays", 0),
                1 if getattr(p, "snh_day", None) == self.day_no else 0, getattr(p, "snh_visits", 0)]
