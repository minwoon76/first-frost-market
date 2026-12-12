"""심부름 (오백서른다섯째 장 "심부름").

- 아는 주민에게 심부름 거리가 있는지 묻는다 (sbr_ask{id}, 주민마다 하루 한 번). B["sbr.min"]m 넘게 떨어져 사는
  다른 주민(그 주민도 내가 아는 이)에게 보따리를 전해 달라 한다. 보따리 속은 모른다 (GOODS 중 하나).
- 받는 이 곁(B["sbr.r"]m)에서 건넨다 (sbr_give{id}): 맡긴 이가 삯 조가비 B["sbr.pay"] + 거리 100m마다 B["sbr.far"],
  그날 안에 전하면 B["sbr.quick"] 더. 두 주민 다 정 +1.
- 몰래 풀어 볼 수 있다 (sbr_peek): 속을 알게 되지만 매듭이 달라진다. 받는 이가 알아채고 정은 없고 삯은 반,
  맡긴 이에게 앙금 1 (소문 520장).
- B["sbr.days"]일 안에 못 전하면 맡긴 이가 서운해한다 (앙금 1). 보따리 하나씩만.
- 기록: sbr{from, to, item, day, peek} (저장), sbr_ask_day{봇: 날}, sbr_done, sbr_pay, sbr_peeks, sbr_late.
"""
from ..config import B
from ..terrain import dist

GOODS = ("곶감", "약과", "꿀", "말린 생선", "육포")
MONEY = "조가비"


class SimbureumSystem:
    COMMANDS = {"sbr_ask": ("_cmd_sbr_ask", True), "sbr_give": ("_cmd_sbr_give", True), "sbr_peek": ("_cmd_sbr_peek", True)}

    def _sbr_ok(self, p, o):
        return o and o.bot and o.alive and o.active and not o.downed and o.id in p.known

    def sbr_ask_to(self, p):
        """30m 안 가장 가까운, 오늘 아직 안 물어본 아는 주민 (보따리를 들고 있지 않을 때)."""
        if p.bot or getattr(p, "sbr", None):
            return None
        days = getattr(p, "sbr_ask_day", None) or {}
        best, bd = None, 30.0
        for o in self.people.values():
            if self._sbr_ok(p, o) and days.get(str(o.id)) != self.day_no:
                d = dist(o.x, o.y, p.x, p.y)
                if d < bd:
                    best, bd = o, d
        return best

    def _cmd_sbr_ask(self, p, msg):
        o = self.people.get(msg.get("id"))
        if not self._sbr_ok(p, o) or dist(o.x, o.y, p.x, p.y) > B["sbr.r"]:
            return p.say("곁에 가서 묻자.", "info") or True
        if getattr(p, "sbr", None):
            return p.say("맡은 보따리부터 전하자.", "info") or True
        days = p.__dict__.setdefault("sbr_ask_day", {})
        if days.get(str(o.id)) == self.day_no:
            return p.say(f"{o.name}: \"오늘은 됐어요.\"", "info") or True
        days[str(o.id)] = self.day_no
        far = [q for q in self.people.values() if q is not o and self._sbr_ok(p, q) and dist(q.x, q.y, o.x, o.y) >= B["sbr.min"]]
        if not far:
            return p.say(f"{o.name}: \"딱히 전할 데가 없네요. 고마워요.\"", "info") or True
        to = self.rng.choice(far)
        item = self.rng.choice(GOODS)
        p.sbr = {"from": o.id, "to": to.id, "item": item, "day": self.day_no, "peek": 0}
        d = int(dist(to.x, to.y, o.x, o.y))
        p.say(f"{o.name}: \"마침 잘 왔어요. 이 보따리 좀 {to.name}에게 전해 줄래요? ({d}m쯤) 풀어 보진 말고요.\" 단단히 묶인 보따리를 받았다.", "good")
        return True

    def _cmd_sbr_peek(self, p, msg):
        s = getattr(p, "sbr", None)
        if not s:
            return p.say("풀어 볼 보따리가 없다.", "info") or True
        if s["peek"]:
            return p.say(f"이미 풀어 봤다. {s['item']}이(가) 들었다.", "info") or True
        s["peek"] = 1
        p.sbr_peeks = getattr(p, "sbr_peeks", 0) + 1
        p.say(f"슬쩍 매듭을 풀어 보니 {s['item']}이(가) 들었다. 다시 묶었지만… 매듭 모양이 아까와 다르다.", "warn")
        return True

    def _cmd_sbr_give(self, p, msg):
        s = getattr(p, "sbr", None)
        o = self.people.get(msg.get("id"))
        if not s:
            return p.say("전할 보따리가 없다.", "info") or True
        if not o or o.id != s["to"] or dist(o.x, o.y, p.x, p.y) > B["sbr.r"]:
            return p.say("받을 사람 곁에서 건네자.", "info") or True
        src = self.people.get(s["from"])
        p.sbr = None
        o.inv[s["item"]] = o.inv.get(s["item"], 0) + 1
        d = dist(o.x, o.y, src.x, src.y) if src else B["sbr.min"]
        pay = B["sbr.pay"] + int(d / 100) * B["sbr.far"] + (B["sbr.quick"] if s["day"] == self.day_no else 0)
        who = src.name if src else "맡긴 이"
        if s["peek"]:
            pay = int(pay // 2)
            if src and src.bot:
                src.bot.memory_bad[p.id] = src.bot.memory_bad.get(p.id, 0) + 1
            line = f"{o.name}: \"응? 매듭이 왜 이래… 누가 풀어 봤네?\" 고개를 갸웃한다. {who}에게도 말이 들어가겠다."
        else:
            for q in (o, src):
                if q and q.bot:
                    q.bot.helped[p.id] = q.bot.helped.get(p.id, 0) + 1
            line = f"{o.name}: \"어머, {who}이(가) 보낸 거예요? {s['item']}이네! 고마워라.\""
        pay = int(pay)
        if pay > 0:
            p.inv[MONEY] = p.inv.get(MONEY, 0) + pay
        p.sbr_done = getattr(p, "sbr_done", 0) + 1
        p.sbr_pay = getattr(p, "sbr_pay", 0) + pay
        p.say(f"보따리를 건넸다. {line} (심부름 삯 조가비 {pay})", "good" if not s["peek"] else "warn")
        return True

    def _step_simbureum(self, dt):
        self._sbr_t = getattr(self, "_sbr_t", 0.0) + dt
        if self._sbr_t < 10.0:
            return
        self._sbr_t = 0.0
        for p in self.people.values():
            s = getattr(p, "sbr", None)
            if p.bot or not s:
                continue
            src, to = self.people.get(s["from"]), self.people.get(s["to"])
            late = self.day_no > s["day"] + B["sbr.days"]
            if not late and to and to.alive and src and src.alive:
                continue
            p.sbr = None
            if late:
                p.sbr_late = getattr(p, "sbr_late", 0) + 1
                if src and src.bot:
                    src.bot.memory_bad[p.id] = src.bot.memory_bad.get(p.id, 0) + 1
                p.say(f"{src.name if src else '맡긴 이'}의 보따리를 끝내 못 전했다. 보따리는 돌려보냈지만 서운해하겠다.", "warn")
            else:
                p.say("보따리를 받을 사람이 없어졌다. 보따리를 돌려보냈다.", "info")

    def sbr_view(self, p):
        if p.bot:
            return None
        s = getattr(p, "sbr", None)
        if s:
            src, to = self.people.get(s["from"]), self.people.get(s["to"])
            return [1, s["to"], to.name if to else "?", src.name if src else "?", int(s["day"] + B["sbr.days"] - self.day_no), s["peek"],
                    s["item"] if s["peek"] else None]
        o = self.sbr_ask_to(p)
        return [0, o.id, o.name] if o else None
