"""노래자랑 (사백예순둘째 장 "노래자랑").

- **마이크**(레시피: 구리 1, 나뭇가지 1, 끈 1): 구리 판을 동그랗게 말아 나뭇가지 손잡이에 끈으로 감은 장난감 마이크.
  일요일 낮 텔레비전의 그 "전국 노래자랑". 딩동댕!
- 마이크를 쓰면(items._use) 곁(B["sing.r"]m)에 나 말고 B["sing.min"]명 이상 있을 때 **노래자랑**을 연다 (w.sing_shows, 하루 한 번).
  B["sing.secs"]초 동안 곁 사람은 노래를 부른다(sing_sing): 사람은 "노래 부르기"를 눌러야 무대에 오르고, 주민은 저절로 오른다.
  · 점수 = 흥(0~B["sing.luck"]) + 노래 솜씨(sing_skill) × B["sing.skill"] (+ 사람이 고른 노래 B["sing.heart"]).
  · 끝나면 "딩동댕~"(1등)·"땡!" 을 알리고, 1등은 상(조가비 B["sing.prize"])과 큰 기쁨, 모두 기쁘고 서로 이름을 안다.
  · 부른 사람은 노래 솜씨가 하나 는다 (B["sing.skill_max"]까지).
- 기록: sing_made, sing_hosted, sing_sung, sing_wins.
"""
from ..config import B
from ..terrain import dist

MIC = "마이크"
SONGS = ("남행열차", "아파트", "고향역", "만남", "내 나이가 어때서", "붉은 노을", "사랑의 배터리", "옥경이", "나는 문제없어", "걱정 말아요 그대")


class NoraejarangSystem:
    COMMANDS = {"sing_sing": ("_cmd_sing_sing", True)}

    def sing_made(self, p, name):
        if name != MIC:
            return
        p.sing_made = getattr(p, "sing_made", 0) + 1
        if p.sing_made <= 1 and not p.bot:
            p.say("구리 판을 동그랗게 말아 나뭇가지 손잡이에 끈으로 감았다. 아, 아, 마이크 시험 중. 일요일 낮의 그 노래자랑!", "good")

    def _sing_shows(self):
        s = getattr(self, "sing_shows", None)
        if s is None:
            s = self.sing_shows = {}
        return s

    def sing_show_near(self, p):
        for k, v in self._sing_shows().items():
            if self.t < v["until"] and dist(v["x"], v["y"], p.x, p.y) <= B["sing.r"]:
                return v
        return None

    def sing_view(self, viewer):
        v = self.sing_show_near(viewer)
        if not v:
            return None
        return [int(v["host"]), round(v["x"], 1), round(v["y"], 1), int(v["until"] - self.t), viewer.id in v["sang"]]

    def sing_open(self, p):
        """items._use: 마이크로 노래자랑을 연다."""
        if not p.has(MIC) or p.downed:
            return
        if self.sing_show_near(p):
            return p.say("벌써 노래자랑이 한창이다. 노래를 부르자!")
        if getattr(p, "_sing_day", None) == self.day_no:
            return p.say("노래자랑은 하루 한 번. 내일 또 열자.")
        crowd = [o for o in self.people.values() if o is not p and o.active and not o.downed and dist(o.x, o.y, p.x, p.y) <= B["sing.r"]]
        if len(crowd) < B["sing.min"]:
            return p.say(f"노래 부르고 들어 줄 사람이 곁에 {int(B['sing.min'])}명은 있어야 한다.")
        p._sing_day = self.day_no
        p.sing_hosted = getattr(p, "sing_hosted", 0) + 1
        self._sing_seq = getattr(self, "_sing_seq", 0) + 1
        show = {"host": p.id, "x": p.x, "y": p.y, "until": self.t + B["sing.secs"], "sang": {}, "crowd": [o.id for o in crowd] + [p.id]}
        for o in crowd:
            if o.bot:
                show["sang"][o.id] = SONGS[int(self.rng.random() * len(SONGS)) % len(SONGS)]
                o.bot.chat_maybe("sing", 20)
            else:
                o.say(f"{p.name}이(가) 마이크를 들었다! \"전국~ 노래자랑!\" 노래를 부르자 (노래 부르기).", "good")
        self._sing_shows()[str(self._sing_seq)] = show
        self.broadcast("\"전국~ 노래자랑!\" 딩동댕동~ 어디선가 노래자랑이 열렸다.", "sound", p.x, p.y, 40, snd="bell")
        return p.say(f"\"전국~ 노래자랑!\" 마이크를 들고 외쳤다. {int(B['sing.secs'])}초 안에 노래를 부르자 (노래 부르기).", "good")

    def _cmd_sing_sing(self, p, msg):
        v = self.sing_show_near(p)
        if not v:
            return p.say("노래자랑이 열려야 무대에 오른다.")
        if p.id in v["sang"]:
            return p.say("벌써 한 곡 불렀다. 박수 치며 듣자.")
        song = SONGS[int(self.rng.random() * len(SONGS)) % len(SONGS)]
        v["sang"][p.id] = song
        if p.id not in v["crowd"]:
            v["crowd"].append(p.id)
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 무대에 올라 '{song}'을(를) 부른다.", p.x, p.y)
        return p.say(f"무대에 올라 '{song}'을(를) 목청껏 불렀다! 손뼉이 쏟아진다.", "good")

    def _step_noraejarang(self, dt):
        shows = getattr(self, "sing_shows", None)
        if not shows:
            return
        for k in list(shows):
            v = shows[k]
            if self.t < v["until"]:
                continue
            del shows[k]
            self._sing_close(v)

    def _sing_close(self, v):
        crowd = [self.people.get(i) for i in v["crowd"]]
        crowd = [o for o in crowd if o is not None and o.alive]
        singers = [o for o in crowd if o.id in v["sang"]]
        for o in crowd:
            o.joy = max(getattr(o, "joy", 0.0), B["sing.joy"])
            for q in crowd:
                if q is not o:
                    o.known.add(q.id)
        if not singers:
            for o in crowd:
                if not o.bot:
                    o.say("아무도 무대에 오르지 않아 노래자랑이 싱겁게 끝났다.", "info")
            return
        scores = []
        for o in singers:
            skill = (getattr(o.bot, "sing_skill", 2.0) if o.bot else getattr(o, "sing_skill", 0.0))
            sc = self.rng.random() * B["sing.luck"] + skill * B["sing.skill"] + (0 if o.bot else B["sing.heart"])
            scores.append((sc, o))
            if o.bot:
                o.bot.sing_skill = min(B["sing.skill_max"], skill + 1.0)
            else:
                o.sing_sung = getattr(o, "sing_sung", 0) + 1
                o.sing_skill = min(B["sing.skill_max"], skill + 1.0)
        scores.sort(key=lambda s: -s[0])
        win = scores[0][1]
        if not win.bot:
            win.sing_wins = getattr(win, "sing_wins", 0) + 1
            win.add("조가비", int(B["sing.prize"]))
            win.joy = max(getattr(win, "joy", 0.0), B["sing.joy"] * 2)
        song = v["sang"].get(win.id, "")
        for o in crowd:
            if o.bot:
                continue
            if o is win:
                o.say(f"딩동댕동~♪ '{song}'(으)로 1등! 상으로 조가비 {int(B['sing.prize'])}개. 오늘의 가수왕이다!", "good")
            elif o.id in v["sang"]:
                o.say(f"땡! ...그래도 손뼉은 받았다. 1등은 {win.name}의 '{song}'.", "info")
            else:
                o.say(f"노래자랑이 끝났다. 1등은 {win.name}의 '{song}'. 딩동댕~", "good")

    def sing_notes(self):
        """wx: 무대에 오른 사람 (음표 그림)."""
        out = []
        for v in (getattr(self, "sing_shows", None) or {}).values():
            for pid in v["sang"]:
                o = self.people.get(pid)
                if o and o.alive and o.present:
                    out.append([o.id, round(o.x, 1), round(o.y, 1)])
        return out
