"""초상화 (오백서른일곱째 장 "초상화").

- 한지 한 장과 숯(또는 먹) 하나로 곁(B["prt.r"]m) 아는 주민의 얼굴을 그려 준다 (prt_draw{id}, 주민마다 하루 한 번).
  붓·황모붓이 있으면 솜씨에 B["prt.brush"] 더 (황모붓은 곱절).
- 그림은 솜씨(prt_skill, 처음 B["prt.start"])에 운을 더해 셋 중 하나:
  · 서툰 그림: 주민이 깔깔 웃는다 (둘 다 기쁨, 정은 없다).
  · 그럴듯한 그림: 정 +1.
  · 꼭 닮은 그림: 정 +B["prt.best"]. 주민이 집에 걸어 둔다 (주민마다 처음이면 마을 연대기에).
  그릴 때마다 솜씨가 B["prt.learn"]만큼 는다 (남은 만큼에 비례).
- 기록: prt_skill, prt_n, prt_best_n, prt_day{봇: 날}, prt_hung[봇들].
"""
from ..config import B
from ..terrain import dist

INKS = ("먹", "숯")


class ChosangSystem:
    COMMANDS = {"prt_draw": ("_cmd_prt_draw", True)}

    def prt_skill(self, p):
        return getattr(p, "prt_skill", B["prt.start"])

    def prt_ink(self, p):
        for k in INKS:
            if p.inv.get(k, 0) >= 1:
                return k
        return None

    def prt_to(self, p):
        """종이·먹이 있으면 30m 안 가장 가까운, 오늘 아직 안 그린 아는 주민."""
        if p.bot or p.inv.get("한지", 0) < 1 or not self.prt_ink(p):
            return None
        days = getattr(p, "prt_day", None) or {}
        best, bd = None, 30.0
        for o in self.people.values():
            if o.bot and o.alive and o.active and not o.downed and o.id in p.known and days.get(str(o.id)) != self.day_no:
                d = dist(o.x, o.y, p.x, p.y)
                if d < bd:
                    best, bd = o, d
        return best

    def _cmd_prt_draw(self, p, msg):
        o = self.people.get(msg.get("id"))
        if not o or not o.bot or not o.alive or o.id not in p.known or dist(o.x, o.y, p.x, p.y) > B["prt.r"]:
            return p.say("마주 앉아야 그린다. 곁으로 가자.", "info") or True
        ink = self.prt_ink(p)
        if p.inv.get("한지", 0) < 1 or not ink:
            return p.say("한지 한 장과 숯이나 먹이 있어야 그린다.", "warn") or True
        days = p.__dict__.setdefault("prt_day", {})
        if days.get(str(o.id)) == self.day_no:
            return p.say(f"{o.name}은(는) 오늘 벌써 그렸다. 하루 종일 앉혀 둘 순 없다.", "info") or True
        days[str(o.id)] = self.day_no
        for k in ("한지", ink):
            p.inv[k] -= 1
            if p.inv[k] <= 0:
                del p.inv[k]
        sk = self.prt_skill(p)
        bonus = B["prt.brush"] * (2 if p.inv.get("황모붓") else 1 if p.inv.get("붓") else 0)
        roll = sk + bonus + (self.rng.random() - 0.5) * B["prt.luck"]
        p.prt_skill = min(0.95, sk + B["prt.learn"] * (1 - sk))
        p.prt_n = getattr(p, "prt_n", 0) + 1
        if roll >= B["prt.good"]:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["prt.best"])
            p.prt_best_n = getattr(p, "prt_best_n", 0) + 1
            hung = p.__dict__.setdefault("prt_hung", [])
            line = f"{o.name}: \"어머, 나랑 꼭 닮았네! 집에 걸어 둘래요.\" 그림을 소중히 말아 간다."
            if o.id not in hung:
                hung.append(o.id)
                if hasattr(self, "chr_add"):
                    self.chr_add(f"{p.name}이(가) 그려 준 {o.name}의 얼굴 그림이 {o.name}네 벽에 걸렸다.")
            kind = "good"
        elif roll >= B["prt.ok"]:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            line = f"{o.name}: \"오, 그럴듯한데요? 코가 좀 크긴 하지만.\" 웃으며 받아 간다."
            kind = "good"
        else:
            line = f"{o.name}: \"푸하하! 이게 나예요? 감자 같잖아요!\" 둘이 한참을 깔깔 웃었다."
            kind = "info"
        for q in (p, o):
            q.joy = max(getattr(q, "joy", 0.0), B["prt.joy"])
        p.say(f"{ink}으로 한지에 {o.name}의 얼굴을 그렸다. {line} (그림 솜씨 {round(self.prt_skill(p) * 100)})", kind)
        return True

    def prt_view(self, p):
        o = self.prt_to(p)
        return [o.id, o.name, round(self.prt_skill(p) * 100)] if o else None
