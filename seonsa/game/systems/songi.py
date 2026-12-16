"""송이 (팔백열넷째 장 "송이").

- 소나무 가운데 몇 그루(is_songi_pine, js_hash(id, 131))는 밑동 솔가리 속에 **송이 자리**가 있다.
- 가을, 비가 온 다음 날 아침(_step_songi)이면 송이 자리마다 B["sng.chance"] 확률로 송이가 올라온다 (세계 sng_grow {나무 id: 난 날}).
  B["sng.days"]일 지나면 피어 버려 사라진다.
- 송이는 솔가리에 숨어 있어 곁(B["sng.see"]m)에 가야 보인다. 한 번 딴 자리는 내 송이 자리로 기억한다 (p.sng_spots) —
  그 뒤로는 멀리서도 안다 (view, B["sng.known"]m 안).
- 송이 따기(sng_pick{id}, B["sng.reach"]m): 송이 B["sng.n"]개. 그런데 송이 자리는 자식에게도 안 알려 준다는데…
  곁(B["sng.watch"]m)에 다른 사람이 있으면 들킨다: 그 사람도 그 자리를 알게 된다 (sng_seen_by / sng_spied).
- 송이는 날로 먹어도 향긋하고(items food sng), 불에 구우면 송이구이. 보부상이 비싸게 사 간다 (bobusang BUY).
- 기록: sng_picked, sng_spots, sng_seen_by, sng_spied.
"""
from ..config import B
from ..terrain import dist
from .solbang import is_pine, js_hash

SONGI = "송이"


def is_songi_pine(r):
    return is_pine(r) and int(js_hash(r.id, 131) * 12) == 5


class SongiSystem:
    COMMANDS = {"sng_pick": ("_cmd_sng_pick", True)}

    def _sng_pines(self):
        c = getattr(self, "_sng_pine_ids", None)
        if c is None:
            c = self._sng_pine_ids = [r.id for r in self.res.values() if is_songi_pine(r)]
        return c

    def _sng_grow(self):
        g = getattr(self, "sng_grow", None)
        if not isinstance(g, dict):
            g = self.sng_grow = {}
        return g

    def _step_songi(self, dt):
        acc = getattr(self, "_sng_acc", 0.0) + dt
        if acc < 10.0:
            self._sng_acc = acc
            return
        self._sng_acc = 0.0
        if self.weather in ("rain", "storm"):
            wets = getattr(self, "_sng_wets", None)
            if not isinstance(wets, set):
                wets = self._sng_wets = set()
            wets.add(self.day_no)
        if getattr(self, "_sng_day", None) == self.day_no:
            return
        self._sng_day = self.day_no
        g = self._sng_grow()
        for k in [k for k, d in g.items() if self.day_no - d > int(B["sng.days"])]:
            del g[k]
        wets = getattr(self, "_sng_wets", None) or set()
        for d in [d for d in wets if d < self.day_no - 3]:
            wets.discard(d)
        if self.season != "가을" or (self.day_no - 1) not in wets:   # 비 온 다음 날 아침
            return
        for rid in self._sng_pines():
            if str(rid) not in g and self.rng.random() < B["sng.chance"]:
                g[str(rid)] = self.day_no

    def _cmd_sng_pick(self, p, msg):
        rid = msg.get("id")
        r = self.res.get(rid)
        g = self._sng_grow()
        if not r or not is_songi_pine(r) or dist(p.x, p.y, r.x, r.y) > B["sng.reach"]:
            return p.say("소나무 밑동 곁에서 솔가리를 헤쳐야 송이가 보인다.") or True
        if str(rid) not in g:
            return p.say("솔가리를 헤쳐 봤지만 송이는 없다. 비 온 다음 날 다시 와 보자.") or True
        del g[str(rid)]
        if p.add(SONGI, int(B["sng.n"])) == 0:
            g[str(rid)] = self.day_no
            return p.say("가방이 꽉 찼다.") or True
        p.sng_picked = getattr(p, "sng_picked", 0) + int(B["sng.n"])
        spots = getattr(p, "sng_spots", None)
        if not isinstance(spots, list):
            spots = p.sng_spots = []
        new = rid not in spots
        if new:
            spots.append(rid)
            del spots[:-12]
        watchers = [o for o in self.people.values() if o is not p and o.alive and not o.waiting_train and dist(o.x, o.y, r.x, r.y) < B["sng.watch"]]
        for o in watchers:
            os_ = getattr(o, "sng_spots", None)
            if not isinstance(os_, list):
                os_ = o.sng_spots = []
            if rid not in os_:
                os_.append(rid)
                del os_[:-12]
                o.sng_spied = getattr(o, "sng_spied", 0) + 1
                if o.active and not o.bot:
                    o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 소나무 밑에서 송이를 캐는 걸 봤다! 저기가 송이 자리구나. 잘 기억해 두자.", "x": round(r.x, 1), "y": round(r.y, 1)})
        if watchers:
            p.sng_seen_by = getattr(p, "sng_seen_by", 0) + 1
        msg_ = f"솔가리를 살살 헤치니 갓도 안 핀 송이가 쏙! 솔향이 코를 찌른다 (송이 {int(B['sng.n'])})."
        if new:
            msg_ += " 여기가 내 송이 자리다. 자식에게도 안 알려 준다는 그 자리."
        if watchers:
            msg_ += f" …아차, {self.label_for(p, watchers[0])}이(가) 보고 있었다!"
        p.say(msg_, "good")
        return True

    def sng_ate(self, p):
        """items food "sng": 처음 먹으면 솔향에 기쁘다."""
        p.sng_eaten = getattr(p, "sng_eaten", 0) + 1
        if p.sng_eaten == 1:
            p.joy = max(getattr(p, "joy", 0.0), B["sng.joy"])
            p.say("송이를 결대로 쭉쭉 찢어 먹었다. 입안 가득 솔향… 한 뿌리에 쌀 한 말이라더니.", "good")

    def sng_view(self, p):
        """[[나무 id, x, y, 송이 났나]]: 내 송이 자리(B["sng.known"]m 안) + 곁(B["sng.see"]m)에 난 송이."""
        g = self._sng_grow()
        out, seen = [], set()
        for rid in getattr(p, "sng_spots", None) or []:
            r = self.res.get(rid)
            if r and dist(r.x, r.y, p.x, p.y) < B["sng.known"]:
                out.append([rid, round(r.x, 1), round(r.y, 1), 1 if str(rid) in g else 0])
                seen.add(rid)
        if self.season == "가을" and g:
            for k in g:
                r = self.res.get(int(k)) if k.isdigit() else None
                if r and r.id not in seen and dist(r.x, r.y, p.x, p.y) < B["sng.see"]:
                    out.append([r.id, round(r.x, 1), round(r.y, 1), 1])
        return out[:12]

    def sng_count(self, p):
        return getattr(p, "sng_picked", 0)
