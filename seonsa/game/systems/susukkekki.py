"""수수께끼 (사백예순넷째 장 "수수께끼").

- 곁(B["rdl.r"]m) 주민에게 "수수께끼 내 주세요" 하면(rdl_ask{id}) 주민이 수수께끼를 낸다 (주민마다 하루 한 번).
  보기 셋 가운데 하나를 B["rdl.secs"]초 안에 고른다(rdl_answer{i}).
  · 맞히면: 주민이 무릎을 치며 좋아한다 (helped +1, 이름을 안다), 나도 기쁘다 (joy B["rdl.joy"]초). 맞힌 수 rdl_right.
  · 틀리면: 주민이 깔깔 웃으며 답을 알려 준다. 다음에 같은 수수께끼는 안다 (rdl_known).
  · B["rdl.wise"]개를 맞히면 "꾀돌이": 주민들이 길을 물으면 아는 체한다 (첫 번 한 번 크게 기쁘다).
- 사람끼리도 된다: 곁 사람에게 내면(rdl_ask{id} 사람) 그 사람에게 수수께끼가 간다 (낸 사람은 답을 안다).
- 기록: rdl_asked, rdl_right, rdl_wrong, rdl_wise.
"""
from ..config import B
from ..terrain import dist

RIDDLES = (
    ("세상에서 가장 빠른 새는?", ("눈 깜짝할 새", "제비", "매")),
    ("먹으면 먹을수록 늘어나는 것은?", ("나이", "그림자", "손톱")),
    ("들어갈 땐 하나, 나올 땐 둘인 것은?", ("바지", "문", "신발")),
    ("세상에서 가장 큰 코는?", ("멕시코", "코끼리 코", "주먹코")),
    ("깎으면 깎을수록 커지는 것은?", ("구멍", "연필", "손톱")),
    ("아무리 먹어도 배부르지 않은 것은?", ("욕", "물", "떡")),
    ("소가 웃으면?", ("우하하", "음메", "히히힝")),
    ("발이 넷인데 걷지 못하는 것은?", ("책상", "거북", "고양이")),
    ("입은 있어도 말을 못 하는 것은?", ("병", "물고기", "허수아비")),
    ("머리를 맞아야 일하는 것은?", ("못", "북", "종")),
    ("왕이 넘어지면?", ("킹콩", "왕꽈당", "임금님")),
    ("세상에서 가장 가난한 왕은?", ("최저임금", "임금님", "왕자")),
    ("물은 물인데 못 마시는 물은?", ("눈물", "샘물", "약수")),
    ("자기 몸을 태워 남을 밝히는 것은?", ("초", "해", "반딧불이")),
    ("가면 갈수록 멀어지는 것은?", ("어제", "산", "강")),
)


class SusukkekkiSystem:
    COMMANDS = {"rdl_ask": ("_cmd_rdl_ask", True), "rdl_answer": ("_cmd_rdl_answer", True)}

    def rdl_view(self, p):
        r = getattr(p, "riddle", None)
        if not r or self.t >= r["until"]:
            return None
        q, opts = RIDDLES[r["q"]]
        return [r["by"], q, [opts[i] for i in r["order"]], int(r["until"] - self.t)]

    def _cmd_rdl_ask(self, p, msg):
        o = self.people.get(msg.get("id"))
        if not o or o is p or not o.active or o.downed or dist(o.x, o.y, p.x, p.y) > B["rdl.r"]:
            return p.say("수수께끼를 주고받을 사람이 곁에 있어야 한다.")
        if not o.bot:   # 사람에게 낸다
            if self.rdl_view(o):
                return p.say(f"{o.name}은(는) 벌써 수수께끼를 풀고 있다.")
            return self._rdl_pose(o, p)
        if self.rdl_view(p):
            return p.say("먼저 지금 수수께끼부터 풀자.")
        asked = getattr(o.bot, "rdl_day", {})
        if asked.get(p.id) == self.day_no:
            return p.say(f"{o.name}: \"오늘은 바닥났어요. 내일 또 내 줄게요.\"")
        asked[p.id] = self.day_no
        o.bot.rdl_day = asked
        return self._rdl_pose(p, o)

    def _rdl_pose(self, p, by):
        known = set(getattr(p, "rdl_known", None) or [])
        pool = [i for i in range(len(RIDDLES)) if i not in known] or list(range(len(RIDDLES)))
        q = pool[int(self.rng.random() * len(pool)) % len(pool)]
        order = [0, 1, 2]
        for i in (2, 1):
            j = int(self.rng.random() * (i + 1)) % (i + 1)
            order[i], order[j] = order[j], order[i]
        p.riddle = {"by": by.id, "q": q, "order": order, "until": self.t + B["rdl.secs"]}
        p.rdl_asked = getattr(p, "rdl_asked", 0) + 1
        if by.bot:
            by.bot.chat_maybe("riddle", 20)
        else:
            by.say(f"{p.name}에게 수수께끼를 냈다: \"{RIDDLES[q][0]}\" (답: {RIDDLES[q][1][0]})", "info")
        return p.say(f"{by.name}: \"수수께끼 하나! {RIDDLES[q][0]}\"", "info")

    def _cmd_rdl_answer(self, p, msg):
        r = getattr(p, "riddle", None)
        if not r or self.t >= r["until"]:
            p.riddle = None
            return p.say("풀 수수께끼가 없다.")
        try:
            i = int(msg.get("i", -1))
        except (TypeError, ValueError):
            return
        if not 0 <= i < 3:
            return
        p.riddle = None
        q, opts = RIDDLES[r["q"]]
        pick = r["order"][i]
        by = self.people.get(r["by"])
        known = list(getattr(p, "rdl_known", None) or [])
        if r["q"] not in known:
            known.append(r["q"])
        p.rdl_known = known
        if pick == 0:
            p.rdl_right = getattr(p, "rdl_right", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["rdl.joy"])
            if by:
                p.known.add(by.id)
                by.known.add(p.id)
                if by.bot:
                    by.bot.helped[p.id] = by.bot.helped.get(p.id, 0) + 1
                else:
                    by.joy = max(getattr(by, "joy", 0.0), B["rdl.joy"] * 0.5)
            wise = p.rdl_right >= B["rdl.wise"] and not getattr(p, "rdl_wise", 0)
            if wise:
                p.rdl_wise = 1
                p.joy = max(p.joy, B["rdl.joy"] * 3)
            name = by.name if by else "주민"
            return p.say(f"\"{opts[0]}!\" {name}이(가) 무릎을 탁 친다. \"맞았어요!\"" + (" 이제 마을의 꾀돌이다." if wise else ""), "good")
        p.rdl_wrong = getattr(p, "rdl_wrong", 0) + 1
        name = by.name if by else "주민"
        return p.say(f"\"{opts[pick]}?\" {name}이(가) 깔깔 웃는다. \"땡! 답은 '{opts[0]}'이에요.\"", "info")
