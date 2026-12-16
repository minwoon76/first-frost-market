"""평상 (사백마흔한째 장 "평상").

- **평상**(Struct, place "bench": 장작 6 + 끈 2, 돌도끼): 마당에 놓는 넓은 나무 마루. 시골 할머니 댁 여름밤의 그 평상.
- 곁(B["pys.r"]m)에 앉아 있으면 여름엔 더위(p.heat)가 초마다 B["pys.cool"]씩 더 식는다 (pys_secs).
- 해 질 녘·밤(어둠 ≥ B["pys.dusk"])에 둘 이상이 평상에 모이면 B["pys.chat"]초마다 이야기꽃이 핀다:
  모두 기쁘고(joy B["pys.joy"]초) 서로 이름을 안다 (pys_chats). 여름이면 곁 주민도 B["pys.call"]m 안에서 모여든다.
- 여름밤 평상에서 자면 집 안처럼 덜 덥고 시원하게 잔다 (heat 0, pys_nights).
- 기록: pys_built, pys_secs, pys_chats, pys_nights.
"""
from ..config import B
from ..terrain import dist

BENCH = "평상"


class PyeongsangSystem:
    COMMANDS = {}

    def pys_built(self, p, name):
        if name != BENCH:
            return
        p.pys_built = getattr(p, "pys_built", 0) + 1
        if p.pys_built <= 1 and not p.bot:
            p.say("널찍한 평상을 마당에 놓았다. 여름밤 수박 쪼개 먹고 별 보던 할머니 댁 마당이 떠오른다.", "good")

    def pys_at(self, x, y):
        for s in self.structs.values():
            if s.kind == BENCH and dist(s.x, s.y, x, y) <= B["pys.r"]:
                return s
        return None

    def _step_pyeongsang(self, dt):
        self._pys_acc = getattr(self, "_pys_acc", 0.0) + dt
        if self._pys_acc < 1.0:
            return
        step, self._pys_acc = self._pys_acc, 0.0
        benches = [s for s in self.structs.values() if s.kind == BENCH]
        if not benches:
            return
        summer = self.season == "여름"
        dusk = self.dark >= B["pys.dusk"]
        for s in benches:
            near = [o for o in self.people.values() if o.alive and o.present and not o.downed and dist(o.x, o.y, s.x, s.y) <= B["pys.r"]]
            for o in near:
                if not o.bot:
                    o.pys_secs = getattr(o, "pys_secs", 0.0) + step
                if summer and getattr(o, "heat", 0.0) > 0:
                    o.heat = max(0.0, o.heat - B["pys.cool"] * step)
                if summer and o.action and o.action.get("kind") == "sleep" and dusk:
                    o.heat = 0.0
                    if not o.bot and getattr(o, "_pys_night", None) != self.night_index:
                        o._pys_night = self.night_index
                        o.pys_nights = getattr(o, "pys_nights", 0) + 1
            if not dusk:
                continue
            if summer and any(not o.bot for o in near):
                host = next(o for o in near if not o.bot)
                host.gather_until, host.gather_at = self.t + B["pys.chat"] * 2, (s.x, s.y)   # 평상으로 모인다 (bots.listen_maybe)
                for b in self.people.values():
                    if b.bot and b.alive and b.present and not b.downed and not b.action and b.bot.role != "thief" \
                            and dist(b.x, b.y, s.x, s.y) < B["pys.call"] and b not in near and getattr(b.bot, "listen_to", None) is None:
                        b.bot.listen_to = host.id
            if len(near) < 2:
                s._pys_chat = self.t
                continue
            if self.t - getattr(s, "_pys_chat", self.t) < B["pys.chat"]:
                continue
            s._pys_chat = self.t
            for o in near:
                o.joy = max(getattr(o, "joy", 0.0), B["pys.joy"])
                for q in near:
                    if q is not o:
                        o.known.add(q.id)
                if not o.bot:
                    o.pys_chats = getattr(o, "pys_chats", 0) + 1
                    o.say(f"평상에 둘러앉아 이야기꽃이 핀다 ({len(near)}명). " + ("모기 쫓으며 별을 센다." if summer else "도란도란 하루를 나눈다."), "good")
