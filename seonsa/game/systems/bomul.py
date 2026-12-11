"""보물찾기 (사백마흔다섯째 장 "보물찾기").

- **보물쪽지**(레시피: 한지 1 + 숯 1): 쓰면(items._use) 지금 선 자리에 조가비 B["bmul.shells"]개를 묻고
  "OO네 흙집에서 동쪽으로 약 12걸음" 같은 쪽지를 남긴다 (w.treasures{id: {x, y, owner, shells, lm, ang, d, t}}).
  쪽지는 B["bmul.hear"]m 안 사람들에게 알려진다. 소풍날 선생님이 숨기던 그 보물쪽지.
- 마을 주민도 B["bmul.bot_chance"] 확률로 아침마다 마을 곁에 보물을 숨긴다 (조가비는 마을이 낸다).
- 찾기(bmul_dig): 묻힌 자리 B["bmul.r"]m 안에서 판다. 조가비와 기쁨(B["bmul.joy"]초)을 얻고,
  숨긴 사람도 기뻐하며 서로 이름을 안다. 제가 숨긴 보물은 못 판다. B["bmul.days"]일이 지나도록 못 찾으면 숨긴 이에게 돌아간다.
- view: bmulHints [[id, 쪽지, 기준x, 기준y, 각도, 걸음], ...] (B["bmul.hear"]m 안), bmulHere (파낼 수 있는 보물 id).
- 기록: bmul_hid, bmul_found, bmul_got (찾은 조가비), bmul_found_mine (내 보물을 남이 찾음).
"""
import math

from ..config import B
from ..terrain import dist, CYCLE, WATER, CLIFF
from .village import struct_role

NOTE = "보물쪽지"
SHELL = "조가비"
DIRS = ("동", "남동", "남", "남서", "서", "북서", "북", "북동")


class BomulSystem:
    COMMANDS = {"bmul_dig": ("_cmd_bmul_dig", True)}

    def _tr(self):
        t = getattr(self, "treasures", None)
        if t is None:
            t = self.treasures = {}
        return t

    def _bmul_landmark(self, x, y):
        best, bd = None, 60.0
        for s in self.structs.values():
            if struct_role(s.kind) != "shelter":
                continue
            d = dist(s.x, s.y, x, y)
            if 3.0 < d < bd:
                o = self.people.get(s.owner)
                best, bd = (s.x, s.y, f"{o.name}네 {s.kind}" if o else s.kind), d
        if best:
            return best
        for r in self.res.values():
            if r.kind in ("tree", "stone"):
                d = dist(r.x, r.y, x, y)
                if 3.0 < d < bd:
                    best, bd = (r.x, r.y, "큰 나무" if r.kind == "tree" else "너럭바위"), d
        return best or (x, y, "이 자리")

    def _bmul_hide(self, owner, x, y, shells, bot=False):
        lx, ly, lm = self._bmul_landmark(x, y)
        ang = math.atan2(y - ly, x - lx)
        d = dist(lx, ly, x, y)
        tid = self.nid()
        self._tr()[str(tid)] = {"x": round(x, 1), "y": round(y, 1), "owner": owner.id, "shells": int(shells), "lm": lm,
                                "lx": round(lx, 1), "ly": round(ly, 1), "ang": round(ang, 2), "d": round(d), "t": self.t, "bot": bot}
        return self._bmul_text(self._tr()[str(tid)], owner)

    def _bmul_text(self, tr, owner=None):
        k = int(round((tr["ang"] % math.tau) / (math.tau / 8))) % 8
        who = owner.name if owner else "누군가"
        steps = max(1, int(round(tr["d"] / 0.75)))
        return f"{who}의 보물쪽지: '{tr['lm']}에서 {DIRS[k]}쪽으로 약 {steps}걸음'"

    def bmul_use(self, p):
        """items._use: 보물쪽지."""
        if not p.has(NOTE) or p.downed:
            return
        n = int(B["bmul.shells"])
        if p.inv.get(SHELL, 0) < n:
            return p.say(f"보물로 묻을 조가비 {n}개가 있어야 한다.")
        p.take(NOTE)
        p.take(SHELL, n)
        text = self._bmul_hide(p, p.x, p.y, n)
        p.bmul_hid = getattr(p, "bmul_hid", 0) + 1
        for o in self.people.values():
            if o is not p and o.active and not o.bot and dist(o.x, o.y, p.x, p.y) < B["bmul.hear"]:
                o.say(f"보물찾기다! {text}", "good")
        return p.say(f"조가비 {n}개를 땅에 묻고 쪽지를 썼다. {text}. 누가 먼저 찾을까?", "good")

    def bmul_hints(self, p):
        out = []
        for tid, tr in self._tr().items():
            if tr["owner"] == p.id or dist(tr["x"], tr["y"], p.x, p.y) > B["bmul.hear"]:
                continue
            out.append([int(tid), self._bmul_text(tr, self.people.get(tr["owner"])), tr["lx"], tr["ly"], tr["ang"], tr["d"]])
        return out

    def bmul_here(self, p):
        for tid, tr in self._tr().items():
            if tr["owner"] != p.id and dist(tr["x"], tr["y"], p.x, p.y) <= B["bmul.r"]:
                return int(tid)
        return None

    def _cmd_bmul_dig(self, p, msg):
        tid = self.bmul_here(p)
        if tid is None:
            return p.say("여기엔 묻힌 게 없다. 쪽지를 다시 읽어 보자.")
        tr = self._tr().pop(str(tid))
        got = tr["shells"]
        p.inv[SHELL] = p.inv.get(SHELL, 0) + got
        p.bmul_found = getattr(p, "bmul_found", 0) + 1
        p.bmul_got = getattr(p, "bmul_got", 0) + got
        p.joy = max(getattr(p, "joy", 0.0), B["bmul.joy"])
        o = self.people.get(tr["owner"])
        if o:
            o.known.add(p.id)
            p.known.add(o.id)
            o.joy = max(getattr(o, "joy", 0.0), B["bmul.joy"] * 0.5)
            o.bmul_found_mine = getattr(o, "bmul_found_mine", 0) + 1
            if not o.bot:
                o.say(f"{self.label_for(o, p)}이(가) 내가 숨긴 보물을 찾아냈다! 소풍날 같다.", "good")
        self.witness(p, lambda q: f"{self.label_for(q, p)}이(가) 보물을 찾았다!", p.x, p.y)
        return p.say(f"찾았다! 흙 속에서 조가비 {got}개가 나왔다. 소풍날 보물쪽지 찾던 그 기분이다!", "good")

    def _step_bomul(self, dt):
        self._bmul_acc = getattr(self, "_bmul_acc", 0.0) + dt
        if self._bmul_acc < 5.0:
            return
        self._bmul_acc = 0.0
        tr = self._tr()
        for tid, t in list(tr.items()):
            if self.t - t["t"] > B["bmul.days"] * CYCLE:
                tr.pop(tid)
                o = self.people.get(t["owner"])
                if o and not o.bot and o.alive:
                    o.inv[SHELL] = o.inv.get(SHELL, 0) + t["shells"]
                    o.say(f"아무도 못 찾은 보물을 도로 파 왔다 (조가비 {t['shells']}개).", "info")
        if self.dark > 0.3 or getattr(self, "_bmul_day", -1) == self.day_no:
            return
        humans = [p for p in self.people.values() if not p.bot and p.active and not p.downed]
        if not humans:
            return   # 사람이 들어오면 그때 (하루 한 번)
        h = self.rng.choice(humans)
        bots = [b for b in self.people.values() if b.bot and b.active and not b.downed and b.bot.role != "thief" and dist(b.x, b.y, h.x, h.y) < B["bmul.hear"]]
        if not bots:
            return
        self._bmul_day = self.day_no
        if self.rng.random() >= B["bmul.bot_chance"] or any(t.get("bot") for t in tr.values()):
            return
        b = self.rng.choice(bots)
        ang = self.rng.random() * math.tau
        r = self.rng.uniform(10, 30)
        x, y = b.x + math.cos(ang) * r, b.y + math.sin(ang) * r
        if self.cell(x, y) in (WATER, CLIFF):
            return
        text = self._bmul_hide(b, x, y, B["bmul.shells"], bot=True)
        for p in humans:
            if dist(p.x, p.y, b.x, b.y) < B["bmul.hear"]:
                p.say(f"{self.label_for(p, b)}이(가) 보물찾기를 냈다! {text}", "good")
