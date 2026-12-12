"""사과 (오백서른둘째 장 "사과").

- 주민에게 앙금(memory_bad, 늦게 돌려준 연장·들킨 도둑질 등)이 남아 있으면, 곁(B["sgw.r"]m)에 가서 사과할 수 있다
  (sgw_say{id, item?}). 주민마다 하루 한 번.
- 받아 줄 마음(0~1): B["sgw.base"] + 지난번에 사과한 번 × B["sgw.again"] (꾸준히 찾아가면 마음이 풀린다)
  + 함께 건넨 물건 (취향, 522장): 아주 좋아하는 것 B["sgw.best"], 좋아하는 갈래 B["sgw.like"], 싫어하는 갈래 -B["sgw.like"],
  그 밖의 물건 B["sgw.any"]. 앙금이 깊을수록 (앙금-1) × B["sgw.deep"] 덜하고, 도둑 기질(thief)이면 반.
- 받아 주면 앙금이 B["sgw.cut"] 줄고 (다 풀리면 지움) 정 1, 기쁨. 처음 풀린 사이는 마을 연대기(500장)에 적힌다.
  못 받아 주면 "아직은…" 하고 돌아선다 (그래도 다음 사과는 더 잘 받아 준다).
- 물건은 사과하는 그 자리에서 건넨다: 서버가 알아낸 취향(cwi_known)으로 가방에서 가장 나은 것을 골라 귀띔한다 (sgw_gift).
- 기록: sgw_tries{봇: 번}, sgw_day{봇: 날}, sgw_forgiven, sgw_says.
"""
from ..config import B
from ..terrain import dist
from .chwihyang import CATS, cat_of


class SagwaSystem:
    COMMANDS = {"sgw_say": ("_cmd_sgw_say", True)}

    def _sgw_bad(self, p, o):
        return o.bot.memory_bad.get(p.id, 0) if o and o.bot else 0

    def sgw_to(self, p):
        """30m 안 가장 가까운, 앙금 있고 오늘 아직 사과 안 한 아는 주민."""
        if p.bot:
            return None
        days = getattr(p, "sgw_day", None) or {}
        best, bd = None, 30.0
        for o in self.people.values():
            if not o.bot or not o.alive or not o.active or o.downed or o.id not in p.known:
                continue
            if self._sgw_bad(p, o) < 1 or days.get(str(o.id)) == self.day_no:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d < bd:
                best, bd = o, d
        return best

    def _sgw_item_bonus(self, o, item):
        if not item:
            return 0.0
        like, hate, best = self.cwi_taste(o.id)
        if item == best:
            return B["sgw.best"]
        c = cat_of(item)
        if c == like:
            return B["sgw.like"]
        if c == hate:
            return -B["sgw.like"]
        return B["sgw.any"]

    def sgw_gift(self, p, o):
        """알아낸 취향으로 가방에서 가장 나은 사과 선물 (모르면 None)."""
        k = (getattr(p, "cwi_known", None) or {}).get(str(o.id))
        if not k:
            return None
        like, hate, best = self.cwi_taste(o.id)
        if k[2] and p.inv.get(best, 0) >= 1:
            return best
        if k[0]:
            for it in CATS[like]:
                if p.inv.get(it, 0) >= 1:
                    return it
        return None

    def sgw_odds(self, p, o, item=None):
        tries = (getattr(p, "sgw_tries", None) or {}).get(str(o.id), 0)
        bad = self._sgw_bad(p, o)
        v = B["sgw.base"] + tries * B["sgw.again"] + self._sgw_item_bonus(o, item) - max(0, bad - 1) * B["sgw.deep"]
        if getattr(o.bot, "role", None) == "thief":
            v *= 0.5
        return max(0.05, min(0.95, v))

    def _cmd_sgw_say(self, p, msg):
        o = self.people.get(msg.get("id"))
        if not o or not o.bot or not o.alive or dist(o.x, o.y, p.x, p.y) > B["sgw.r"]:
            return p.say("얼굴을 보고 사과해야 한다. 곁으로 가자.", "info") or True
        if self._sgw_bad(p, o) < 1:
            return p.say(f"{o.name}은(는) 당신에게 서운한 게 없다.", "info") or True
        days = p.__dict__.setdefault("sgw_day", {})
        if days.get(str(o.id)) == self.day_no:
            return p.say(f"{o.name}에게 오늘은 이미 사과했다. 조급하게 굴면 더 서운해한다. 내일 다시.", "info") or True
        item = msg.get("item") or None
        if item and p.inv.get(item, 0) < 1:
            item = None
        odds = self.sgw_odds(p, o, item)
        if item:
            p.inv[item] -= 1
            if p.inv[item] <= 0:
                del p.inv[item]
            o.inv[item] = o.inv.get(item, 0) + 1
        days[str(o.id)] = self.day_no
        p.sgw_says = getattr(p, "sgw_says", 0) + 1
        tries = p.__dict__.setdefault("sgw_tries", {})
        gift = f" {item}을(를) 내밀며" if item else ""
        if self.rng.random() < odds:
            left = o.bot.memory_bad.get(p.id, 0) - int(B["sgw.cut"])
            if left <= 0:
                o.bot.memory_bad.pop(p.id, None)
            else:
                o.bot.memory_bad[p.id] = left
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            tries.pop(str(o.id), None)
            p.sgw_forgiven = getattr(p, "sgw_forgiven", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["sgw.joy"])
            done = left <= 0
            p.say(f"{o.name}에게{gift} 고개 숙여 사과했다. {o.name}: \"…됐어요. 그렇게까지 말하니 마음이 풀리네요.\""
                  + (" 앙금이 말끔히 풀렸다." if done else " 아직 조금 서먹하다."), "good")
            if done and hasattr(self, "chr_add"):
                self.chr_add(f"{p.name}이(가) {o.name}에게 진심으로 사과했고, 둘은 다시 웃으며 지내게 되었다.")
        else:
            tries[str(o.id)] = tries.get(str(o.id), 0) + 1
            p.say(f"{o.name}에게{gift} 사과했다. {o.name}: \"…아직은 좀.\" 고개를 돌린다. (그래도 마음은 전해졌다. 내일 또 찾아가자)", "info")
        return True

    def sgw_view(self, p):
        o = self.sgw_to(p)
        if not o:
            return None
        g = self.sgw_gift(p, o)
        return [o.id, o.name, self._sgw_bad(p, o), (getattr(p, "sgw_tries", None) or {}).get(str(o.id), 0), g,
                round(self.sgw_odds(p, o, g) * 100)]
