"""방귀 (오백마흔여덟째 장 "방귀").

- 고구마·콩·감자·보리밥·청국장·무 같은 것(GASSY)을 먹으면 뱃속에 가스(bgw, 0~100)가 B["bgw.food"]씩 찬다.
  가만두면 초마다 B["bgw.fade"]씩 저절로 빠진다.
- B["bgw.hold"] 넘게 차면 배가 부글부글: 걸음이 B["bgw.slow"]배 (bgw_speed, survival._speed).
- 100이 되면 못 참고 "뿌우웅!" (bgw_loud): B["bgw.loud"]m 안 모두가 듣고 웃는다. 부끄럽다.
- 몰래 뀌기 (bgw_let): 곁(B["bgw.smell"]m)에 아무도 없으면 아무도 모른다 (bgw_secret).
  누가 있으면 B["bgw.notice"] / 바람 세기(wg_wind) 확률로 들킨다 (bgw_noticed, 곁 주민 깔깔).
  들킨 뒤 B["bgw.blame_secs"]초 안에 남 탓하기 (bgw_blame{id}) — "방귀 뀐 놈이 성낸다":
  B["bgw.blame"] 확률로 넘어가면(들킨 것을 지운다) 억울한 그 주민은 앙금 +1, 들통나면 모두가 알고 앙금 +1.
- 뒷간(dwitgan 장의 "뒷간") 곁에선 들킬 일이 없다.
- 기록: bgw(가스), bgw_n, bgw_secret, bgw_noticed, bgw_loud, bgw_blamed, bgw_caught.
"""
from ..config import B, ITEMS
from ..terrain import dist

GASSY = tuple(k for k in ("고구마", "군고구마", "콩", "감자", "구운 감자", "보리밥", "청국장", "무", "동치미", "보리", "팥죽") if k in ITEMS)


class BanggwiSystem:
    COMMANDS = {"bgw_let": ("_cmd_bgw_let", True), "bgw_blame": ("_cmd_bgw_blame", True)}

    def bgw_ate(self, p, item):
        if p.bot or item not in GASSY:
            return
        before = getattr(p, "bgw", 0.0)
        p.bgw = min(100.0, before + B["bgw.food"])
        if before < B["bgw.hold"] <= p.bgw:
            p.say("뱃속이 부글부글… 가스가 찬다. (사람 없는 데서 몰래 뀌자)", "info")

    def bgw_speed(self, p):
        return B["bgw.slow"] if not p.bot and getattr(p, "bgw", 0.0) >= B["bgw.hold"] else 1.0

    def _bgw_near(self, p, r):
        return [o for o in self.people.values() if o is not p and o.alive and o.active and not o.downed and dist(o.x, o.y, p.x, p.y) <= r]

    def _bgw_privy(self, p):
        return any(s.kind == "뒷간" and dist(s.x, s.y, p.x, p.y) <= 3.0 for s in self.structs.values())

    def _step_banggwi(self, dt):
        self._bgw_t = getattr(self, "_bgw_t", 0.0) + dt
        if self._bgw_t < 2.0:
            return
        step, self._bgw_t = self._bgw_t, 0.0
        for p in self.people.values():
            g = getattr(p, "bgw", 0.0)
            if p.bot or g <= 0 or not p.alive:
                continue
            if g >= 100.0 and p.active:
                self._bgw_release(p, loud=True)
                continue
            p.bgw = max(0.0, g - B["bgw.fade"] * step)

    def _bgw_release(self, p, loud=False):
        p.bgw = 0.0
        p.bgw_n = getattr(p, "bgw_n", 0) + 1
        if loud:
            p.bgw_loud = getattr(p, "bgw_loud", 0) + 1
            near = self._bgw_near(p, B["bgw.loud"])
            for o in near:
                o.joy = max(getattr(o, "joy", 0.0), 30.0)
                if not o.bot:
                    o.out.append({"k": "info", "m": f"뿌우우웅! {p.name}의 방귀 소리에 다들 배를 잡고 웃는다."})
            p.say("참다 참다… 뿌우우웅! 천둥 같은 방귀가 터졌다." + (" 다들 배를 잡고 데굴데굴 구른다. 얼굴이 홍당무다." if near else " 아무도 없어서 다행이다."), "warn" if near else "info")
            return
        near = [] if self._bgw_privy(p) else self._bgw_near(p, B["bgw.smell"])
        if not near:
            p.bgw_secret = getattr(p, "bgw_secret", 0) + 1
            p.say("뽀옹~ 아무도 없을 때 슬쩍. 속이 편안하다.", "good")
            return
        try:
            wind = max(1.0, self.wg_wind())
        except Exception:
            wind = 1.0
        if self.rng.random() >= B["bgw.notice"] / wind:
            p.bgw_secret = getattr(p, "bgw_secret", 0) + 1
            p.say("스윽… 소리 없이. 바람이 냄새를 실어 갔다. 아무도 모른다.", "good")
            return
        p.bgw_noticed = getattr(p, "bgw_noticed", 0) + 1
        p.bgw_blame_until = self.t + B["bgw.blame_secs"]
        p.bgw_blame_ids = [o.id for o in near if o.bot]
        o = near[0]
        p.say(f"{o.name}: \"으윽, 이게 무슨 냄새야! 누가 방귀 뀌었어?\" 다들 코를 쥐고 두리번거린다…", "warn")

    def _cmd_bgw_let(self, p, msg):
        if getattr(p, "bgw", 0.0) < 10.0:
            return p.say("뀔 것도 없다.") or True
        self._bgw_release(p)
        return True

    def _cmd_bgw_blame(self, p, msg):
        if self.t > getattr(p, "bgw_blame_until", 0.0):
            return p.say("이제 와서 남 탓하긴 늦었다.") or True
        o = self.people.get(msg.get("id"))
        if not o or not o.bot or o.id not in (getattr(p, "bgw_blame_ids", None) or []) or dist(o.x, o.y, p.x, p.y) > B["bgw.smell"] * 2:
            return p.say("탓할 사람이 곁에 없다.") or True
        p.bgw_blame_until = 0.0
        p.bgw_blame_ids = []
        o.bot.memory_bad[p.id] = o.bot.memory_bad.get(p.id, 0) + 1
        if self.rng.random() < B["bgw.blame"]:
            p.bgw_blamed = getattr(p, "bgw_blamed", 0) + 1
            p.bgw_noticed = max(0, getattr(p, "bgw_noticed", 0) - 1)
            p.say(f"\"{o.name}, 너지?\" 다들 {o.name}을(를) 쳐다본다. {o.name}이(가) 억울해 얼굴이 벌겋다… (넘어갔지만 {o.name}은(는) 다 안다)", "info")
        else:
            p.bgw_caught = getattr(p, "bgw_caught", 0) + 1
            for q in self._bgw_near(p, B["bgw.smell"] * 2):
                if q.bot and q is not o:
                    q.bot.memory_bad[p.id] = q.bot.memory_bad.get(p.id, 0) + 1
            p.say(f"\"{o.name}, 너지?\" — {o.name}: \"방귀 뀐 놈이 성낸다더니! 냄새가 너한테서 나잖아!\" 다들 깔깔. (앙금이 남았다)", "warn")
        return True

    def bgw_view(self, p):
        if p.bot:
            return None
        g = getattr(p, "bgw", 0.0)
        blame = []
        if self.t <= getattr(p, "bgw_blame_until", 0.0):
            for i in getattr(p, "bgw_blame_ids", None) or []:
                o = self.people.get(i)
                if o and o.alive:
                    blame.append([o.id, o.name])
        if g < B["bgw.hold"] and not blame:
            return None
        return [round(g), len(self._bgw_near(p, B["bgw.smell"])) if not self._bgw_privy(p) else 0, blame]
