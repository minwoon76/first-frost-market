"""속담 (오백다섯째 장 "속담").

- 아는 주민 곁(B["sok.r"]m)에서 어떤 처지에 놓이면, 주민이 그 처지에 꼭 맞는 옛 속담을 한마디 일러 준다 (처음 한 번).
  배울 때마다 쓸모 있는 귀띔도 함께 듣는다. 한 사람에게 B["sok.gap"]초에 하나씩만.
- 아는 속담에 맞는 처지가 다시 오면, 곁의 이웃에게 내가 그 속담을 한마디 할 수 있다 (sok_say). 이웃이 맞장구치며 웃는다:
  기쁨 B["sok.joy"], 정 1. 하루 B["sok.daily"]번.
- 열 가지를 다 모으면 "말속에 뼈가 있다" — 이웃들이 나를 '속담 박사'라 부른다.
- 기록: sok_known(아는 속담 번호), sok_n, sok_says, sok_day[날, 번], sok_t(마지막 배운 때, 저장 안 함).
"""
from ..config import B
from ..terrain import dist, river_x

# (속담, 처지, 귀띔)
SAYINGS = (
    ("금강산도 식후경", "hungry", "배가 고프면 아무것도 눈에 안 들어온다. 일보다 밥이 먼저다."),
    ("호랑이도 제 말 하면 온다", "tiger", "호랑이가 가까우면 혼자 있지 말고 불빛이나 이웃 곁으로."),
    ("가랑비에 옷 젖는 줄 모른다", "rain", "비는 조금씩이라도 몸을 식힌다. 지붕 밑으로 들어가자."),
    ("티끌 모아 태산", "rich", "조가비 한 닢 한 닢이 모여 큰 살림이 된다."),
    ("백지장도 맞들면 낫다", "crowd", "여럿이 함께면 일도 덜 힘들고 짐승도 덜 덤빈다."),
    ("원숭이도 나무에서 떨어진다", "hurt", "익숙한 일도 다칠 수 있다. 다쳤으면 쉬어 가자."),
    ("언 발에 오줌 누기", "cold", "잠깐 데우는 걸로는 안 된다. 제대로 불을 피우자."),
    ("낮말은 새가 듣고 밤말은 쥐가 듣는다", "night", "밤엔 소리가 멀리 간다. 곡식 독은 쥐가 노린다."),
    ("물 들어올 때 노 저어라", "river", "물때가 맞을 때 물고기를 잡아 두자."),
    ("고생 끝에 낙이 온다", "tired", "기운이 바닥이면 잠깐 쉬자. 쉬고 나면 일이 술술 풀린다."),
)


class SokdamSystem:
    COMMANDS = {"sok_say": ("_cmd_sok_say", True)}

    def _sok_fits(self, p, cond):
        if cond == "hungry":
            return p.hunger < 35
        if cond == "tiger":
            return any(dist(t.x, t.y, p.x, p.y) < 60 for t in self.tigers.values())
        if cond == "rain":
            return self.weather in ("rain", "storm")
        if cond == "rich":
            return p.inv.get("조가비", 0) >= B["sok.rich"]
        if cond == "crowd":
            return sum(1 for o in self.people.values() if o is not p and o.alive and o.active and dist(o.x, o.y, p.x, p.y) < 8) >= 2
        if cond == "hurt":
            return p.hp < 50
        if cond == "cold":
            return p.warmth < 35
        if cond == "night":
            return self.dark > 0.6
        if cond == "river":
            return abs(p.x - river_x(p.y)) < 25
        if cond == "tired":
            return getattr(p, "stamina", 100.0) < 20
        return False

    def _sok_bot(self, p):
        best, bd = None, B["sok.r"]
        for o in self.people.values():
            if not o.bot or not o.alive or not o.active or o.downed or o.id not in p.known:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d <= bd:
                best, bd = o, d
        return best

    def sok_ready(self, p):
        """지금 할 수 있는 속담 [번호, 속담, 이웃 id] 또는 None."""
        if not p.alive or not getattr(p, "sok_known", None):
            return None
        sd = getattr(p, "sok_day", None)
        if sd and sd[0] == self.day_no and sd[1] >= B["sok.daily"]:
            return None
        o = self._sok_bot(p)
        if not o:
            return None
        for i in p.sok_known:
            if 0 <= i < len(SAYINGS) and self._sok_fits(p, SAYINGS[i][1]):
                return [i, SAYINGS[i][0], o.id]
        return None

    def _step_sokdam(self, dt):
        self._sok_acc = getattr(self, "_sok_acc", 0.0) + dt
        if self._sok_acc < 3.0:
            return
        self._sok_acc = 0.0
        for p in self.people.values():
            if p.bot or not p.alive or not p.present:
                continue
            if self.t - getattr(p, "sok_t", -1e9) < B["sok.gap"]:
                continue
            known = list(getattr(p, "sok_known", None) or [])
            if len(known) >= len(SAYINGS):
                continue
            o = None
            for i, (text, cond, tip) in enumerate(SAYINGS):
                if i in known or not self._sok_fits(p, cond):
                    continue
                o = o or self._sok_bot(p)
                if not o:
                    break
                known.append(i)
                p.sok_known = known
                p.sok_n = len(known)
                p.sok_t = self.t
                p.say(f"{o.name}: \"{text}, 라는 말이 있지.\" — {tip} (속담 {len(known)}/{len(SAYINGS)})", "info")
                if len(known) == len(SAYINGS):
                    p.joy = max(getattr(p, "joy", 0.0), B["sok.joy"] * 3)
                    p.say("옛말 열 가지를 다 들었다. 말속에 뼈가 있다더니, 하나하나가 살아남는 법이었다.", "good")
                    self.broadcast(f"{p.name}이(가) 옛 속담을 다 꿰었다. 이제 마을의 속담 박사다.", "info", p.x, p.y, 30)
                break

    def _cmd_sok_say(self, p, msg):
        r = self.sok_ready(p)
        if not r:
            return p.say("지금 꼭 맞는 속담이 떠오르지 않는다.")
        i, text, oid = r
        o = self.people.get(oid)
        sd = getattr(p, "sok_day", None)
        n = sd[1] if sd and sd[0] == self.day_no else 0
        p.sok_day = [self.day_no, n + 1]
        p.sok_says = getattr(p, "sok_says", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["sok.joy"])
        if o and o.bot and isinstance(getattr(o.bot, "helped", None), dict):
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        reply = ("허허, 내가 한 말을 기억했구먼!", "맞아, 딱 그 짝이야!", "하하, 말 한번 찰지네.")[p.sok_says % 3]
        p.say(f"\"{text}!\" {o.name if o else '이웃'}: \"{reply}\" 둘이 마주 보고 웃었다.", "good")
        return True
