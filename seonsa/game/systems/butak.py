"""부탁판 (사백일흔두째 장 "부탁판").

- **부탁판**(Struct, place "board": 장작 3 + 끈 1 + 마른풀 2, 돌도끼): 마을 어귀에 세우는 나무 판. 부탁 쪽지를 붙이고 들어준다.
  회사 게시판엔 공지만 붙었지만, 여기 판엔 서로의 부탁이 붙는다.
- 주민 쪽지: 날마다 아침(사람이 접속해 있을 때 하루 한 번) 판마다 주민이 B["bt.max"]장까지 쪽지를 붙인다.
  "장작 4 구해요 → 조가비 3" 처럼 흔한 물건 몇 개와 사례(조가비, 물건 값 × B["bt.pay"], 적어도 1)를 적는다.
- 들어주기(bt_fill{id}): 판 B["bt.reach"]m 안에서 쪽지의 물건을 다 내면 사례 조가비를 받고, 부탁한 주민이 고마워한다
  (helped, 서로 known, 기쁨 B["bt.joy"]초). 쪽지는 떼어진다.
- 내 쪽지(bt_post{id 판, want, n, give}): 사례 조가비를 판에 맡기고 쪽지를 붙인다. 다른 사람이 들어주면 물건은 내 가방으로
  (가방이 차면 판 곁에 짐으로) 오고 맡긴 조가비는 들어준 사람에게 간다. 주민도 흔한 물건이면 B["bt.bot_fill"] 확률(1분마다)로 들어준다.
- 쪽지는 B["bt.days"]일 지나면 떨어진다 (내 쪽지면 맡긴 조가비가 돌아온다).
- 기록: bt_built, bt_done(들어준 쪽지), bt_posted, bt_got(내 쪽지가 풀린 수), bt_earned(받은 조가비).
"""
import math

from ..config import B, ITEMS
from ..terrain import CYCLE, dist

BOARD = "부탁판"
WANTS = ("장작", "마른풀", "열매", "돌", "끈", "물고기", "도토리", "버섯", "나뭇가지", "진흙", "조")


class ButakSystem:
    COMMANDS = {"bt_fill": ("_cmd_bt_fill", True), "bt_post": ("_cmd_bt_post", True)}

    def _bt(self):
        if getattr(self, "bt_reqs", None) is None:
            self.bt_reqs = []
        return self.bt_reqs

    def bt_built(self, p, name):
        if name != BOARD:
            return
        p.bt_built = getattr(p, "bt_built", 0) + 1
        if p.bt_built <= 1 and not p.bot:
            p.say("마을 어귀에 부탁판을 세웠다. 아침마다 이웃들이 쪽지를 붙일 것이다. 들어주면 사례를 받는다.", "good")

    def _bt_board(self, p, sid=None):
        s = self.structs.get(sid) if sid is not None else None
        if s is None:
            cands = [s for s in self.structs.values() if s.kind == BOARD]
            s = min(cands, key=lambda s: dist(s.x, s.y, p.x, p.y)) if cands else None
        if not s or s.kind != BOARD or dist(s.x, s.y, p.x, p.y) > B["bt.reach"]:
            return None
        return s

    def bt_price(self, want, n):
        v = (ITEMS.get(want) or {}).get("value") or 1
        return max(1, int(round(v * n * B["bt.pay"])))

    def _bt_post_bot(self, s, bot):
        want = WANTS[int(self.rng.random() * len(WANTS)) % len(WANTS)]
        n = 2 + int(self.rng.random() * 4)
        r = {"id": self.nid(), "board": s.id, "by": bot.id, "name": bot.name, "want": want, "n": n,
             "give": self.bt_price(want, n), "until": self.t + B["bt.days"] * CYCLE, "human": False}
        self._bt().append(r)
        return r

    def bt_open(self, board_id):
        return [r for r in self._bt() if r["board"] == board_id and r["until"] > self.t]

    def _cmd_bt_fill(self, p, msg):
        r = next((r for r in self._bt() if r["id"] == msg.get("id")), None)
        if not r or r["until"] <= self.t:
            return p.say("그 쪽지는 이미 떼어졌다.")
        s = self._bt_board(p, r["board"])
        if not s:
            return p.say("부탁판 앞에 가서 들어주자.")
        if r["by"] == p.id:
            return p.say("내가 붙인 쪽지다.")
        if not p.has(r["want"], r["n"]):
            return p.say(f"{r['want']} {r['n']}개가 있어야 들어줄 수 있다.")
        p.take(r["want"], r["n"])
        self.bt_reqs = [q for q in self._bt() if q is not r]
        p.add("조가비", r["give"])
        p.bt_done = getattr(p, "bt_done", 0) + 1
        p.bt_earned = getattr(p, "bt_earned", 0) + r["give"]
        p.joy = max(getattr(p, "joy", 0.0), B["bt.joy"])
        o = self.people.get(r["by"])
        if o:
            self._bt_deliver(o, r, s)
            p.known.add(o.id)
            o.known.add(p.id)
            if o.bot:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        p.say(f"{r['name']}의 부탁을 들어주었다 ({r['want']} {r['n']}). 사례로 조가비 {r['give']}개를 받았다." + ("" if o and not o.bot else " \"고마워요, 덕분에 살았어요!\""), "good")
        return True

    def _bt_deliver(self, o, r, s):
        if o.bot:
            return
        got = o.add(r["want"], r["n"])
        if got < r["n"]:
            from ..entities import Grave
            g = Grave.bundle(self.nid(), s.x + 0.8, s.y + 0.6, {r["want"]: r["n"] - got})
            self.graves[g.id] = g
            self.graves_changed = True
        o.bt_got = getattr(o, "bt_got", 0) + 1
        o.joy = max(getattr(o, "joy", 0.0), B["bt.joy"])
        o.say(f"부탁판에 붙인 쪽지를 누가 들어주었다! {r['want']} {r['n']}개가 들어왔다." + (" (가방이 차서 판 곁에 두었다)" if got < r["n"] else ""), "good")

    def _cmd_bt_post(self, p, msg):
        s = self._bt_board(p, msg.get("id"))
        if not s:
            return p.say("부탁판 앞에서 쪽지를 붙이자.")
        want = str(msg.get("want", ""))
        if want not in ITEMS or want == "조가비":
            return p.say("무엇이 필요한지 적어야 한다.")
        n = max(1, min(20, int(msg.get("n", 1) or 1)))
        give = max(1, min(100, int(msg.get("give", 0) or self.bt_price(want, n))))
        if sum(1 for r in self._bt() if r["by"] == p.id and r["until"] > self.t) >= B["bt.max"]:
            return p.say("붙인 쪽지가 너무 많다. 풀리길 기다리자.")
        if not p.take("조가비", give):
            return p.say(f"사례로 맡길 조가비 {give}개가 없다.")
        self._bt().append({"id": self.nid(), "board": s.id, "by": p.id, "name": p.name, "want": want, "n": n,
                           "give": give, "until": self.t + B["bt.days"] * CYCLE, "human": True})
        p.bt_posted = getattr(p, "bt_posted", 0) + 1
        p.say(f"부탁판에 쪽지를 붙였다: \"{want} {n}개 구해요. 사례 조가비 {give}.\"", "info")
        return True

    def bt_view(self, p):
        """판 B["bt.see"]m 안이면 그 판의 쪽지: [id, 이름, 물건, 수, 사례, 내 것, 들어줄 수 있나]."""
        cands = [s for s in self.structs.values() if s.kind == BOARD and dist(s.x, s.y, p.x, p.y) <= B["bt.see"]]
        if not cands:
            return None
        s = min(cands, key=lambda s: dist(s.x, s.y, p.x, p.y))
        return [s.id, [[r["id"], r["name"], r["want"], r["n"], r["give"], 1 if r["by"] == p.id else 0,
                        1 if r["by"] != p.id and p.has(r["want"], r["n"]) else 0] for r in self.bt_open(s.id)]]

    def bt_wx(self):
        """판마다 붙은 쪽지 수 (그림)."""
        return [[sid, n] for sid, n in self._bt_counts().items()]

    def _bt_counts(self):
        out = {}
        for r in self._bt():
            if r["until"] > self.t:
                out[r["board"]] = out.get(r["board"], 0) + 1
        return out

    def _step_butak(self, dt):
        self._bt_acc = getattr(self, "_bt_acc", 0.0) + dt
        if self._bt_acc < 60.0:
            return
        self._bt_acc = 0.0
        reqs = self._bt()
        boards = {s.id: s for s in self.structs.values() if s.kind == BOARD}
        # 떨어진 쪽지 (판이 없어졌거나 날이 지났다)
        keep = []
        for r in reqs:
            if r["until"] > self.t and r["board"] in boards:
                keep.append(r)
                continue
            o = self.people.get(r["by"])
            if r["human"] and o:
                o.add("조가비", r["give"])
                if o.alive and o.present:
                    o.say(f"부탁판의 내 쪽지({r['want']} {r['n']})가 아무도 못 들어준 채 떨어졌다. 맡긴 조가비를 돌려받았다.", "info")
        self.bt_reqs = reqs = keep
        if not boards:
            return
        humans = any(o.alive and o.present and not o.bot for o in self.people.values())
        bots = [o for o in self.people.values() if o.bot and o.alive]
        if not humans or not bots:
            return
        # 아침에 주민 쪽지 (하루 한 번)
        if self.tod < CYCLE * 0.3 and getattr(self, "_bt_day", None) != self.day_no:
            self._bt_day = self.day_no
            cnt = self._bt_counts()
            for s in boards.values():
                for _ in range(int(B["bt.max"]) - cnt.get(s.id, 0)):
                    self._bt_post_bot(s, bots[int(self.rng.random() * len(bots)) % len(bots)])
        # 주민이 사람 쪽지를 들어준다
        for r in list(reqs):
            if r["human"] and r["want"] in WANTS and self.rng.random() < B["bt.bot_fill"]:
                o = self.people.get(r["by"])
                bot = bots[int(self.rng.random() * len(bots)) % len(bots)]
                self.bt_reqs = [q for q in self.bt_reqs if q is not r]
                if o:
                    self._bt_deliver(o, r, boards[r["board"]])
                    o.known.add(bot.id)
                    if o.alive and o.present:
                        o.say(f"{bot.name}이(가) 쪽지를 보고 들어주었다.", "info")
