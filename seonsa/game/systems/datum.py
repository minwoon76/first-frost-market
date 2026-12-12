"""말다툼 (오백스물여덟째 장 "말다툼").

- 사람이 접속해 있을 때, 주민 둘이 가끔(30초마다 B["dtm.chance"]) 사소한 일로 다툰다 (w.dtm, 하나만, 저장 안 함).
  다툰 둘은 서로 등을 돌리고 툴툴댄다.
- 말리기: ① 둘에게 각각 가서 하소연을 들어 준다 (dtm_listen{id}). ② 둘 다 들었으면, 각자에게 상대 속마음을 전한다
  (dtm_tell{id}: "사실 그쪽도 미안해하더라"). 둘 다 전하면 화해: 둘 다 정 B["dtm.bond"], 기쁨, 마을 연대기에 남는다.
- B["dtm.days"]일이 지나도록 아무도 안 말리면 둘이 알아서 서먹하게 풀린다 (아무 일 없음).
- 기록: dtm_made(말려 화해시킨 번), dtm_heard.
"""
from ..config import B
from ..terrain import CYCLE, dist

REASONS = (("장작더미에서 제 몫보다 더 가져갔다", "그냥 하나 더 집은 건데 도둑 취급을 한다"),
           ("밤새 코를 골아 한숨도 못 잤다", "코 고는 걸 어쩌라고, 일부러 그러나"),
           ("빌려준 바구니를 망가뜨려 돌려줬다", "원래 낡은 바구니였다"),
           ("밭 경계를 슬쩍 넘어 심었다", "어디가 경계인지 말도 안 해 줬다"),
           ("내 말을 듣는 둥 마는 둥 한다", "말을 너무 길게 해서 그렇다"),
           ("불가 제일 따뜻한 자리를 늘 차지한다", "먼저 앉은 사람이 임자다"))


class DatumSystem:
    COMMANDS = {"dtm_listen": ("_cmd_dtm_listen", True), "dtm_tell": ("_cmd_dtm_tell", True)}

    def _dtm_bots(self):
        return [o for o in self.people.values() if o.bot and o.alive and o.active and not o.downed]

    def _step_datum(self, dt):
        self._dtm_t = getattr(self, "_dtm_t", 0.0) + dt
        if self._dtm_t < 30.0:
            return
        self._dtm_t = 0.0
        g = getattr(self, "dtm", None)
        if g:
            a, b = self.people.get(g["a"]), self.people.get(g["b"])
            if not a or not b or not a.alive or not b.alive or self.t - g["t"] > B["dtm.days"] * CYCLE:
                self.dtm = None
            return
        if self.is_night or not any(not p.bot and p.active for p in self.people.values()):
            return
        bots = self._dtm_bots()
        if len(bots) < 2 or self.rng.random() >= B["dtm.chance"]:
            return
        i = int(self.rng.random() * len(bots)) % len(bots)
        a = bots[i]
        b = bots[(i + 1 + int(self.rng.random() * (len(bots) - 1))) % len(bots)]
        if a is b:
            return
        r = int(self.rng.random() * len(REASONS)) % len(REASONS)
        self.dtm = {"a": a.id, "b": b.id, "r": r, "t": self.t, "heard": [], "told": []}
        self.broadcast(f"{a.name}와(과) {b.name}이(가) 언성을 높인다. 둘 다 씩씩대며 등을 돌렸다.", "info", a.x, a.y, 60)

    def dtm_view(self, p):
        g = getattr(self, "dtm", None)
        if not g or p.bot:
            return None
        a, b = self.people.get(g["a"]), self.people.get(g["b"])
        if not a or not b:
            return None
        nxt = None
        for o in (a, b):
            if o.id not in g["heard"]:
                nxt = [o.id, 0]
                break
        if nxt is None:
            for o in (a, b):
                if o.id not in g["told"]:
                    nxt = [o.id, 1]
                    break
        return [a.id, a.name, b.id, b.name, nxt]

    def _dtm_side(self, g, o):
        return 0 if o.id == g["a"] else 1

    def _dtm_bot(self, p, bid):
        g = getattr(self, "dtm", None)
        o = self.people.get(bid)
        if not g or not o or o.id not in (g["a"], g["b"]) or not o.alive or dist(o.x, o.y, p.x, p.y) > B["dtm.r"]:
            return None, None
        return g, o

    def _cmd_dtm_listen(self, p, msg):
        g, o = self._dtm_bot(p, msg.get("id"))
        if not g:
            return p.say("하소연을 들어 줄 이웃이 곁에 없다.")
        if o.id in g["heard"]:
            return p.say(f"{o.name}의 얘기는 이미 들었다.")
        g["heard"].append(o.id)
        p.dtm_heard = getattr(p, "dtm_heard", 0) + 1
        other = self.people.get(g["b"] if o.id == g["a"] else g["a"])
        side = self._dtm_side(g, o)
        p.known.add(o.id)
        p.say(f"{o.name}: \"글쎄 {other.name if other else '그 사람'}이(가) {REASONS[g['r']][side]}니까요!\" 한참을 쏟아내더니 조금 누그러진다.", "info")
        return True

    def _cmd_dtm_tell(self, p, msg):
        g, o = self._dtm_bot(p, msg.get("id"))
        if not g:
            return p.say("말을 전할 이웃이 곁에 없다.")
        if len(g["heard"]) < 2:
            return p.say("먼저 둘 다의 얘기를 들어 보자.")
        if o.id in g["told"]:
            return p.say(f"{o.name}에겐 이미 전했다.")
        g["told"].append(o.id)
        other = self.people.get(g["b"] if o.id == g["a"] else g["a"])
        oname = other.name if other else "그쪽"
        if len(g["told"]) < 2:
            p.say(f"\"{oname}도 사실 미안해하더라.\" {o.name}: \"…정말요? 나도 좀 심했나.\"", "info")
            return True
        self.dtm = None
        p.dtm_made = getattr(p, "dtm_made", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["dtm.joy"])
        for q in (o, other):
            if q and q.bot and isinstance(getattr(q.bot, "helped", None), dict):
                q.bot.helped[p.id] = q.bot.helped.get(p.id, 0) + int(B["dtm.bond"])
        p.say(f"\"{oname}도 사실 미안해하더라.\" {o.name}이(가) {oname}에게 쭈뼛쭈뼛 다가간다. 둘이 멋쩍게 웃으며 손을 맞잡았다. 화해다!", "good")
        self.broadcast(f"{o.name}와(과) {oname}이(가) {p.name} 덕에 화해했다.", "info", p.x, p.y, 40)
        if hasattr(self, "chr_add"):
            self.chr_add(f"{p.name}이(가) 다툰 {o.name}와(과) {oname}을(를) 화해시켰다.")
        return True
