"""지신밟기 (칠백아홉째 장 "지신밟기").

- 정초(봄 1일째~B["jsb.days"]일째), 꽹과리를 치며(nongak.nong_on) 이웃집(내 것 아닌 움막·흙집 따위) 앞
  B["jsb.r"]m 안에 B["jsb.stomp"]초 머물면 그 집 땅을 밟아 준 것이다 — "지신아 지신아 눌러 누르자!"
  · 집마다 해마다 한 번 (집 짐 inv "지신" = 그해). 누가 밟아 줘도 그 집은 한 해 복을 받는다.
  · 복 받은 집 임자는 한 해 고뿔에 덜 걸린다 (sickness → jsb_guard, B["jsb.guard"]배).
  · 집 임자가 주민이면 고마워 마음(helped)이 오르고 곡식 B["jsb.gift"]됫박을 내준다. 사람이면 기쁨.
- 한 해 B["jsb.crew"]집 넘게 밟으면 이야기(연대기)에 남는다.
- 기록: jsb_houses (모두), jsb_year_n (그해), jsb_year.
"""
from ..config import B
from ..terrain import dist

KEY = "지신"


class JisinSystem:
    def jsb_season(self):
        return self.season == "봄" and self.season_day()[0] <= int(B["jsb.days"])

    def _jsb_year(self):
        return (self.day_no - 1) // 24

    def _jsb_houses(self, p, r):
        from .village import struct_role
        out = []
        for s in self.structs.values():
            if s.owner is None or s.owner == p.id or struct_role(s.kind) != "shelter":
                continue
            d = dist(s.x, s.y, p.x, p.y)
            if d <= r:
                out.append((d, s))
        out.sort(key=lambda q: q[0])
        return out

    def jsb_guard(self, p):
        """sickness 고뿔: 지신 밟은 집 임자면 덜 걸린다."""
        from .village import struct_role
        y = self._jsb_year()
        for s in self.structs.values():
            if s.owner == p.id and struct_role(s.kind) == "shelter" and s.inv.get(KEY) == y:
                return B["jsb.guard"]
        return 1.0

    def _step_jisin(self, dt):
        if not self.jsb_season():
            return
        y = self._jsb_year()
        for p in self.people.values():
            if p.bot or not p.alive or not p.present or not self.nong_on(p):
                continue
            hs = [s for d, s in self._jsb_houses(p, B["jsb.r"]) if s.inv.get(KEY) != y]
            if not hs:
                p._jsb_cur = None
                continue
            s = hs[0]
            if getattr(p, "_jsb_cur", None) != s.id:
                p._jsb_cur, p._jsb_t = s.id, 0.0
                p.say("꽹과리를 울리며 이웃집 마당에 들어섰다. \"지신아 지신아 눌러 누르자! 잡귀 잡신은 물알로 가고 만복은 이리로!\"", "info")
            p._jsb_t = getattr(p, "_jsb_t", 0.0) + dt
            if p._jsb_t < B["jsb.stomp"]:
                continue
            p._jsb_cur, p._jsb_t = None, 0.0
            self._jsb_bless(p, s, y)

    def _jsb_bless(self, p, s, y):
        s.inv[KEY] = y
        self.structs_changed = True
        p.jsb_houses = getattr(p, "jsb_houses", 0) + 1
        if getattr(p, "jsb_year", None) != y:
            p.jsb_year, p.jsb_year_n = y, 0
        p.jsb_year_n = getattr(p, "jsb_year_n", 0) + 1
        o = self.people.get(s.owner)
        who = o.name if o is not None else "이웃"
        gift = 0
        if o is not None and o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            gift = p.add("쌀", int(B["jsb.gift"])) or p.add("조", int(B["jsb.gift"]))
        elif o is not None:
            o.joy = max(getattr(o, "joy", 0.0), B["jsb.joy"])
            if getattr(o, "active", False):
                o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 꽹과리를 치며 우리 집 지신을 밟아 주었다. 올 한 해 무탈하겠다!"})
        p.joy = max(getattr(p, "joy", 0.0), B["jsb.joy"])
        nm = self.label_for(p, o) if o is not None else who
        p.say(f"쿵쿵 마당을 밟고 부엌·우물·장독대까지 돌았다. {nm}네 집 지신을 눌렀다! 올 한 해 그 집은 복을 받는다."
              + (f" 고맙다며 곡식 {gift}됫박을 내준다." if gift else ""), "good")
        self.broadcast(f"깽깽 깨갱깽! {p.name}이(가) {who}네 지신을 밟았다.", "sound", p.x, p.y, 60)
        if p.jsb_year_n == int(B["jsb.crew"]):
            self.chr_add(f"{p.name}이(가) 정초에 꽹과리를 치며 집집마다 지신을 밟았다")

    def jsb_view(self, p):
        """[[집 id, x, y, 올해 밟았나] 가까운 여섯, 지금 밟는 집 id, 밟은 몫(0~1), 올해 밟은 집 수] — 정초, 꽹과리 든 사람만."""
        if p.bot or not self.jsb_season() or not p.has("꽹과리"):
            return None
        y = self._jsb_year()
        hs = [[s.id, round(s.x, 1), round(s.y, 1), 1 if s.inv.get(KEY) == y else 0] for d, s in self._jsb_houses(p, B["jsb.show"])[:6]]
        if not hs:
            return None
        cur = getattr(p, "_jsb_cur", None) if self.nong_on(p) else None
        frac = min(1.0, getattr(p, "_jsb_t", 0.0) / max(0.1, B["jsb.stomp"])) if cur is not None else 0.0
        return [hs, cur, round(frac, 2), getattr(p, "jsb_year_n", 0) if getattr(p, "jsb_year", None) == y else 0]
