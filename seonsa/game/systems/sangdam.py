"""고민 상담 (사백아흔일곱째 장 "고민").

- 낮에 주민마다 하루 B["wr.chance"] 확률로 고민이 생긴다 (bot.wr = 고민 번호, bot.wr_day).
  함께 지하철에서 떨어진 사람들이라 고향·일·다툼·무서움 같은 고민이 있다.
- 아는 주민이 고민이 있으면 곁(B["wr.reach"]m)에서 들어 준다 (wr_listen{id}) → 고민 이야기를 듣는다 (p.wr_talk).
- 대답은 셋: 위로하기·조언하기·웃겨 주기 (wr_reply{r}). 고민마다 바라는 대답이 있다 (말 속에 실마리가 있다).
  - 맞으면 고민이 풀린다: 주민과 많이 가까워지고 (helped +B["wr.bond"]) 기쁨. 이튿날 주민이 고맙다며 선물을 들고 온다.
  - 틀려도 들어 준 것만으로 조금 가까워진다 (+1). 고민은 남는다 (다른 사람이 풀 수도).
- 한 번 풀어 본 고민은 마음이 기억한다 (wr_known): 같은 고민이면 바라는 대답에 ♥.
- 기록: wr_talk(지금 이야기), wr_heard, wr_solved, wr_known, wr_gifts.
"""
from ..config import B
from ..terrain import dist

REPLIES = ("위로하기", "조언하기", "웃겨 주기")
WORRIES = (
    ("고향", "아침에 눈뜨면 아직도 지하철 안인 것 같아. 집에 두고 온 딸이 너무 보고 싶어…", 0),
    ("밭", "내 밭 콩이 자꾸 시들어. 물을 언제 줘야 하는지, 뭘 잘못하는 건지 모르겠어.", 1),
    ("다툼", "옆집이랑 말다툼을 했어. 먼저 사과하고 싶은데 어떻게 말을 꺼내야 할지…", 1),
    ("호랑이", "밤마다 호랑이 소리가 들려서 한숨도 못 자. 너무 무서워…", 0),
    ("심심", "매일매일 똑같아. 열매 따고 장작 패고. 뭐 재미있는 일 없을까?", 2),
    ("쓸모", "회사에선 엑셀만 했는데, 여기선 내가 아무 쓸모도 없는 사람 같아.", 0),
    ("생일", "사실 오늘 내 생일인데… 아무도 모르더라. 하하, 괜찮아.", 2),
    ("불씨", "어제 내가 불씨를 꺼뜨려서 다들 추웠잖아. 미안해서 얼굴을 못 들겠어.", 0),
    ("연장", "돌도끼가 자꾸 부러져. 더 튼튼하게 만드는 법이 있을까?", 1),
    ("비", "비가 사흘째야. 기분이 축축 처져. 해가 언제 날까…", 2),
)
GIFTS = (("열매", 3), ("군밤", 2), ("조가비", 3), ("꿀", 1), ("도토리", 4))
ANSWERS = {
    0: "\"많이 힘들었겠다. 나도 그래. 우리 같이 버티자.\"",
    1: None,   # 고민마다 다르다
    2: "\"그럼 내가 지하철 성대모사 해 줄게. '이번 역은~ 선사시대~ 선사시대역입니다~'\"",
}
ADVICE = {"밭": "\"아침 일찍 물을 주고, 두엄을 섞어 봐. 땅심이 오르면 덜 시들어.\"",
          "다툼": "\"열매 한 줌 들고 가서 '어제는 미안' 한마디면 돼. 내가 같이 가 줄게.\"",
          "연장": "\"돌을 결 따라 쳐서 날을 세우고, 자루는 끈으로 단단히 감아 봐.\""}


class SangdamSystem:
    COMMANDS = {"wr_listen": ("_cmd_wr_listen", True), "wr_reply": ("_cmd_wr_reply", True)}

    def _wr_bot_worry(self, o):
        b = o.bot
        if not b or getattr(b, "wr_day", None) != self.day_no:
            return None
        return getattr(b, "wr", None)

    def wr_near(self, p):
        """고민이 있는 아는 주민 (가까운 순) [id...]"""
        if getattr(p, "wr_talk", None):
            return []
        out = []
        for o in self.people.values():
            if not o.bot or not o.alive or not o.active or o.id not in p.known:
                continue
            if self._wr_bot_worry(o) is None or p.id in (getattr(o.bot, "wr_heard_by", None) or ()):
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d <= 40:
                out.append((d, o.id))
        out.sort()
        return [i for _, i in out[:3]]

    def wr_view(self, p):
        t = getattr(p, "wr_talk", None)
        if not t:
            return None
        w = WORRIES[t["w"]]
        known = getattr(p, "wr_known", None) or []
        return [t["bot"], t["bname"], w[1], w[2] if w[0] in known else -1]

    def _cmd_wr_listen(self, p, msg):
        if getattr(p, "wr_talk", None):
            return p.say("지금 듣고 있는 이야기부터 마저 듣자.")
        o = self.people.get(msg.get("id"))
        if not o or not o.bot or not o.alive or dist(o.x, o.y, p.x, p.y) > B["wr.reach"]:
            return p.say("이야기를 들어 줄 이웃이 곁에 없다.")
        wi = self._wr_bot_worry(o)
        if wi is None:
            return p.say(f"{o.name}: \"응? 나 괜찮아. 고마워.\"")
        heard = list(getattr(o.bot, "wr_heard_by", None) or [])
        if p.id in heard:
            return p.say(f"{o.name}: \"벌써 들어 줬잖아. 고마워.\"")
        heard.append(p.id)
        o.bot.wr_heard_by = heard
        p.wr_talk = {"bot": o.id, "bname": o.name, "w": wi}
        p.wr_heard = getattr(p, "wr_heard", 0) + 1
        p.say(f"{o.name}이(가) 한숨을 쉬며 털어놓는다: \"{WORRIES[wi][1]}\"", "info")
        return True

    def _cmd_wr_reply(self, p, msg):
        t = getattr(p, "wr_talk", None)
        if not t:
            return p.say("듣고 있는 이야기가 없다.")
        try:
            r = int(msg.get("r"))
        except (TypeError, ValueError):
            return p.say("어떻게 대답할까?")
        if r < 0 or r >= len(REPLIES):
            return p.say("어떻게 대답할까?")
        p.wr_talk = None
        o = self.people.get(t["bot"])
        key, _, best = WORRIES[t["w"]]
        line = ADVICE.get(key, "\"음… 일단 푹 자고 내일 다시 생각해 보자.\"") if r == 1 else ANSWERS[r]
        helped = o.bot.helped if o and o.bot and isinstance(getattr(o.bot, "helped", None), dict) else None
        if r == best:
            p.wr_solved = getattr(p, "wr_solved", 0) + 1
            known = list(getattr(p, "wr_known", None) or [])
            if key not in known:
                known.append(key)
                p.wr_known = known
            if helped is not None:
                helped[p.id] = helped.get(p.id, 0) + int(B["wr.bond"])
            if o and o.bot:
                o.bot.wr = None
                owe = dict(getattr(o.bot, "wr_owe", None) or {})
                owe[str(p.id)] = self.day_no + 1
                o.bot.wr_owe = owe
            p.joy = max(getattr(p, "joy", 0.0), B["wr.joy"])
            if hasattr(self, "lonely_ease"):
                self.lonely_ease(p, B["wr.lonely"])
            p.say(f"{line} {t['bname']}의 얼굴이 환해졌다. \"고마워… 마음이 한결 가벼워졌어.\"", "good")
        else:
            if helped is not None:
                helped[p.id] = helped.get(p.id, 0) + 1
            p.say(f"{line} {t['bname']}: \"…그래, 들어 줘서 고마워.\" (아직 마음이 무거워 보인다)", "info")
        return True

    def _step_sangdam(self, dt):
        self._wr_acc = getattr(self, "_wr_acc", 0.0) + dt
        if self._wr_acc < 5.0:
            return
        self._wr_acc = 0.0
        if self.dark > 0.5:
            return
        humans = [p for p in self.people.values() if not p.bot and p.alive and p.present]
        if not humans:
            return   # 사람이 없을 땐 고민을 미리 써 버리지 않는다
        for o in self.people.values():
            b = o.bot
            if not b or not o.alive:
                continue
            if getattr(b, "wr_roll", None) != self.day_no:
                b.wr_roll = self.day_no
                if self.rng.random() < B["wr.chance"]:
                    b.wr = int(self.rng.random() * len(WORRIES)) % len(WORRIES)
                    b.wr_day = self.day_no
                    b.wr_heard_by = []
            owe = getattr(b, "wr_owe", None)
            if owe:
                for pid_s, due in list(owe.items()):
                    if self.day_no < due:
                        continue
                    p = self.people.get(int(pid_s))
                    if not p or not p.alive:
                        del owe[pid_s]
                        continue
                    if p.present and dist(o.x, o.y, p.x, p.y) <= 15:
                        item, n = GIFTS[int(self.rng.random() * len(GIFTS)) % len(GIFTS)]
                        p.inv[item] = p.inv.get(item, 0) + n
                        p.wr_gifts = getattr(p, "wr_gifts", 0) + 1
                        p.say(f"{o.name}이(가) 다가와 {item} {n}개를 내민다. \"어제 고마웠어. 이거 받아.\"", "good")
                        del owe[pid_s]
