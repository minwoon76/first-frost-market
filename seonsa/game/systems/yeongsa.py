"""영사기 (삼백쉰째 장 "마을 극장").

- 발명(invent): 영사기(유리 1 + 구리 2 + 쇠 1 + 삼베 2, 돌도끼; Struct "영사기", place "projector"):
  유리 렌즈 뒤에 전등을 켜고, 그을음으로 그린 유리판을 한 장씩 넘긴다. 앞에 삼베 막을 친다.
- 틀기(show_on{id}): 밤(dark > B["show.dark"])에만. 발전기·전봇대 곁이면 그냥, 아니면 가방 전지 하나.
  B["show.secs"]초 동안 막에 그림이 흐른다 — 출근길 지하철, 빌딩 숲, 놀이공원... 떠나온 세상.
  - 상영 동안 B["show.range"]m 안 일 없는 주민이 모여 앉는다 (bots.listen_maybe → show_until).
  - B["show.r"]m 안에서 본 사람은 기쁨(joy)이 B["show.joy"] 오른다. 한 번 상영에 한 번 센다(show_seen).
- 기록: show_count(튼 번), show_viewers(본 사람 수 합), show_seen(본 번).
"""
from ..config import B
from ..terrain import dist

PROJ, CELL = "영사기", "전지"
REELS = ["출근길 지하철 2호선", "비 오는 날 빌딩 숲", "놀이공원 회전목마", "한강 불꽃놀이", "명절 귀성길 고속도로", "동네 분식집 떡볶이"]


class YeongsaSystem:
    COMMANDS = {"show_on": ("_cmd_show_on", True)}

    def show_built(self, p, name):
        if name == PROJ:
            p.show_built = getattr(p, "show_built", 0) + 1
            if p.show_built <= 1 and not p.bot:
                p.say("삼베 막을 치고 유리 렌즈를 맞췄다. 밤이 되면 마을 사람들을 불러 그림을 틀자.", "good")

    def _cmd_show_on(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != PROJ or dist(s.x, s.y, p.x, p.y) > 3.5:
            return p.say("영사기 곁에서 튼다.")
        if s.inv.get("상영", 0) > self.t:
            return p.say("벌써 돌아가고 있다.")
        if self.dark <= B["show.dark"]:
            return p.say("밝아서 막에 그림이 안 보인다. 해가 진 뒤에 틀자.")
        if not self.grid_near(s.x, s.y):
            if not p.take(CELL):
                return p.say("전지가 있어야 영사기 전등이 켜진다 (발전기·전봇대 곁이면 그냥 켜진다).")
        ri = (getattr(p, "show_count", 0) + s.id) % len(REELS)
        reel = REELS[ri]
        end = self.t + B["show.secs"]
        s.inv["상영"] = round(end, 1)
        s.inv["필름"] = ri
        s.viewers_ = set()
        self.structs_changed = True
        p.show_count = getattr(p, "show_count", 0) + 1
        p.show_until = end
        p.listen_to_show = s.id
        came = 0
        for o in self.people.values():
            if o is p or not o.active or not o.bot or o.action or o.downed or o.bot.role == "thief":
                continue
            if dist(o.x, o.y, s.x, s.y) <= B["show.range"]:
                o.bot.listen_to = p.id
                came += 1
        self.broadcast("", "sound", s.x, s.y, B["show.range"], snd="reel")
        p.say(f"찰칵찰칵- 삼베 막에 \"{reel}\" 그림이 흐른다." + (f" 이웃 {came}명이 모여든다." if came else ""), "good")
        return True

    def _step_yeongsa(self, dt):
        self._show_acc = getattr(self, "_show_acc", 0.0) + dt
        if self._show_acc < 2.0:
            return
        self._show_acc = 0.0
        for s in self.structs.values():
            if s.kind != PROJ or not s.inv.get("상영"):
                continue
            if s.inv["상영"] <= self.t:
                s.inv.pop("상영", None)
                s.inv.pop("필름", None)
                self.structs_changed = True
                o = self.people.get(s.owner)
                n = len(getattr(s, "viewers_", ()) or ())
                if o is not None:
                    o.show_viewers = getattr(o, "show_viewers", 0) + n
                    if o.active and not o.bot:
                        o.out.append({"k": "good", "m": f"영사기가 멎었다. {n}명이 함께 봤다. 다들 한참 말이 없다.", "x": s.x, "y": s.y})
                continue
            seen = getattr(s, "viewers_", None)
            if seen is None:
                seen = s.viewers_ = set()
            for q in self.people.values():
                if not q.active or not q.alive or dist(q.x, q.y, s.x, s.y) > B["show.r"]:
                    continue
                q.joy = max(getattr(q, "joy", 0.0), B["show.joy"])
                if q.id not in seen:
                    seen.add(q.id)
                    q.show_seen = getattr(q, "show_seen", 0) + 1
                    if not q.bot and q.id != s.owner:
                        q.say(f"영사기 막에 \"{REELS[int(s.inv.get('필름', 0)) % len(REELS)]}\" 그림이 흐른다. 저기... 우리가 살던 곳이다.", "good")
