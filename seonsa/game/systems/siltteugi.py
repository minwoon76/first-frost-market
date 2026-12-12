"""실뜨기 (사백아흔넷째 장 "실뜨기").

- 끈을 가진 사람이 아는 주민 곁(B["sil.reach"]m)에서 실뜨기를 청한다 (sil_open{id}). 한 주민과 하루 B["sil.daily"]판. 끈은 닳지 않는다.
- 주민이 손에 '날틀'을 걸어 내민다. 나는 손 쓰는 법 셋 가운데 하나로 떠 온다 (sil_take{m}).
  - 모양마다 맞는 손이 하나 있다 (날틀→쟁반→젓가락→베틀→방석→소눈→장고). 틀리면 실이 엉켜 끝난다.
  - 한 번 떠 본 모양은 손이 기억한다 (sil_known): 다음부터는 맞는 손에 ✓ 가 붙는다. 엉킨 손은 ✗ (sil_miss). 겉은 단순, 속은 외워 가는 재미.
  - 주민도 B["sil.slip"] 확률로 손가락이 미끄러진다 (주민 탓이라 다시 날틀부터, 판은 이어진다).
- B["sil.goal"]번 이어 뜨면 다 뜬 것: 기쁨 B["sil.joy"], 주민과 가까워진다 (helped). 처음 다 뜨면 조가비 B["sil.prize"].
- 기록: sil(지금 판), sil_day, sil_plays, sil_done, sil_best, sil_known(손이 기억한 모양).
"""
from ..config import B
from ..terrain import dist

SHAPES = ("날틀", "쟁반", "젓가락", "베틀", "방석", "소눈", "장고")
MOVES = ("엄지로 걸어 뜨기", "새끼손가락으로 걸어 뜨기", "가위 손으로 집어 뒤집기")
ANSWER = {"날틀": 0, "쟁반": 2, "젓가락": 1, "베틀": 2, "방석": 0, "소눈": 1, "장고": 2}


def _after(shape):
    i = SHAPES.index(shape)
    return SHAPES[(i + 1) % len(SHAPES)]


class SiltteugiSystem:
    COMMANDS = {"sil_open": ("_cmd_sil_open", True), "sil_take": ("_cmd_sil_take", True)}

    def sil_view(self, p):
        s = getattr(p, "sil", None)
        if not s:
            return None
        known = getattr(p, "sil_known", None) or []
        hint = ANSWER[s["shape"]] if s["shape"] in known else -1
        tried = list((getattr(p, "sil_miss", None) or {}).get(s["shape"], ()))
        return [s["bot"], s["bname"], s["shape"], s["n"], int(B["sil.goal"]), hint, tried]

    def sil_can(self, p):
        if getattr(p, "sil", None) or self.dark > 0.5 or not p.inv.get("끈"):
            return None
        days = getattr(p, "sil_day", None) or {}
        best, bd = None, 30.0
        for o in self.people.values():
            if not o.bot or not o.alive or not o.active or o.downed or o.id not in p.known:
                continue
            d0 = days.get(str(o.id))
            if d0 and d0[0] == self.day_no and d0[1] >= B["sil.daily"]:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d < bd:
                best, bd = o.id, d
        return best

    def _cmd_sil_open(self, p, msg):
        if getattr(p, "sil", None):
            return p.say("벌써 손에 실이 걸려 있다.")
        if not p.inv.get("끈"):
            return p.say("실뜨기 할 끈이 없다.")
        if self.dark > 0.5:
            return p.say("어두워서 손가락이 안 보인다.")
        o = self.people.get(msg.get("id"))
        if not o or not o.bot or not o.alive or dist(o.x, o.y, p.x, p.y) > B["sil.reach"]:
            return p.say("실뜨기 할 이웃이 곁에 없다.")
        days = dict(getattr(p, "sil_day", None) or {})
        d0 = days.get(str(o.id))
        n = d0[1] if d0 and d0[0] == self.day_no else 0
        if n >= B["sil.daily"]:
            return p.say(f"{o.name}: \"손가락이 얼얼해. 내일 하자.\"")
        days[str(o.id)] = [self.day_no, n + 1]
        p.sil_day = days
        p.sil = {"bot": o.id, "bname": o.name, "shape": SHAPES[0], "n": 0}
        p.sil_plays = getattr(p, "sil_plays", 0) + 1
        p.say(f"끈을 묶어 {o.name}의 두 손에 걸었다. {o.name}이(가) '날틀'을 만들어 내민다. 어떻게 떠 올까?", "info")
        return True

    def _cmd_sil_take(self, p, msg):
        s = getattr(p, "sil", None)
        if not s:
            return p.say("손에 걸린 실이 없다.")
        try:
            m = int(msg.get("m"))
        except (TypeError, ValueError):
            return p.say("손 쓰는 법을 고르자.")
        if m < 0 or m >= len(MOVES):
            return p.say("그런 손은 없다.")
        shape = s["shape"]
        if m != ANSWER[shape]:
            miss = dict(getattr(p, "sil_miss", None) or {})
            miss[shape] = sorted(set(miss.get(shape, [])) | {m})
            p.sil_miss = miss
            return self._sil_end(p, False, f"{MOVES[m]}… 실이 엉켜 버렸다! '{shape}'에서 끊겼다.")
        known = list(getattr(p, "sil_known", None) or [])
        if shape not in known:
            known.append(shape)
            p.sil_known = known
        s["n"] += 1
        p.sil_best = max(getattr(p, "sil_best", 0), s["n"])
        nxt = _after(shape)
        if s["n"] >= B["sil.goal"]:
            s["shape"] = nxt
            return self._sil_end(p, True, f"'{nxt}'까지 떴다!")
        if self.rng.random() < B["sil.slip"]:
            s["shape"] = SHAPES[0]
            p.say(f"'{nxt}'을(를) 떠 넘겼는데 {s['bname']}의 손가락이 미끄러졌다. \"아이고, 날틀부터 다시!\"", "info")
            return True
        s["shape"] = nxt
        p.say(f"'{nxt}'(이)가 됐다. {s['bname']}이(가) 받아 떠서 다시 내민다. ({s['n']}/{int(B['sil.goal'])})", "info")
        return True

    def _sil_end(self, p, ok, line):
        s = p.sil
        p.sil = None
        o = self.people.get(s["bot"])
        if o and o.bot and isinstance(getattr(o.bot, "helped", None), dict):
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        if ok:
            first = not getattr(p, "sil_done", 0)
            p.sil_done = getattr(p, "sil_done", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["sil.joy"])
            extra = ""
            n = int(B["sil.prize"])
            if first and n > 0:
                p.inv["조가비"] = p.inv.get("조가비", 0) + n
                extra = f" (처음 다 떴다, 조가비 {n})"
            p.say(f"{line} {s['bname']}와(과) 손뼉을 마주쳤다.{extra}", "good")
            self.broadcast(f"{p.name}와(과) {s['bname']}이(가) 실뜨기를 끝까지 떴다.", "info", p.x, p.y, 12)
        else:
            p.say(f"{line} {s['bname']}: \"하하, 다시 풀자.\"", "info")
        return True

    def _step_siltteugi(self, dt):
        self._sil_acc = getattr(self, "_sil_acc", 0.0) + dt
        if self._sil_acc < 2.0:
            return
        self._sil_acc = 0.0
        for p in self.people.values():
            s = getattr(p, "sil", None)
            if not s:
                continue
            o = self.people.get(s["bot"])
            if not p.alive or not o or not o.alive or dist(o.x, o.y, p.x, p.y) > B["sil.reach"] + 3 or not p.inv.get("끈"):
                p.sil = None
                if p.alive:
                    p.say("실이 손에서 풀려 버렸다.", "info")
