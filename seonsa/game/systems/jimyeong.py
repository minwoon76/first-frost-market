"""땅 이름 짓기 (사백여든넷째 장 "땅 이름").

- 아무도 이름 붙이지 않은 땅(곁 B["plc.gap"]m 안에 이름 없는 곳)에서 이름을 지어 부를 수 있다 (plc_name{i}).
  - 둘레 땅모양(강가·숲·바위·들)과 지은 이의 이름으로 이름감 넷을 떠올린다 (plc_suggest). 한 사람 B["plc.max"]곳까지.
  - 지은 이름은 모두의 지도와 땅 위 팻말에 남는다 (wx "places"). 죽어도 이름은 남는다.
- 처음 그 땅(B["plc.r"]m)에 들어서면 "○○에 들어섰다" — 작은 기쁨 B["plc.joy"]초.
  - 남이 지은 땅이면 지은 이에게 고마움이 쌓인다 (plc_visits). 주민도 지나가며 그 이름을 부른다.
- 번지수 대신, 우리가 부르는 이름.
- 기록: plc_named, plc_seen(목록), plc_visits.
"""
import random

from ..config import B
from ..terrain import dist

FEATURE = {
    "river": ("여울", "나루", "개울목", "물굽이"),
    "f": ("숲", "솔밭", "골", "덤불숲"),
    "r": ("바위", "너럭바위", "돌산", "바위고개"),
    "m": ("들", "벌판", "꽃들", "풀밭"),
    "g": ("언덕", "자갈밭", "고개", "비탈"),
}
ADJ = ("큰", "작은", "너른", "햇살", "바람", "새", "달빛", "구름")


class JimyeongSystem:
    COMMANDS = {"plc_name": ("_cmd_plc_name", True)}

    def _places(self):
        if not isinstance(getattr(self, "places", None), dict):
            self.places = {}
        return self.places

    def plc_near(self, x, y, r):
        best, bd = None, r
        for k, v in self._places().items():
            d = dist(v["x"], v["y"], x, y)
            if d < bd:
                best, bd = (k, v), d
        return best

    def plc_suggest(self, p):
        """그 자리 둘레 땅모양으로 이름감 넷 (자리가 같으면 늘 같다)."""
        if self.plc_near(p.x, p.y, B["plc.gap"]) or getattr(p, "plc_named", 0) >= B["plc.max"]:
            return None
        if self.near_river(p.x, p.y, 12):
            kind = "river"
        else:
            c = self.cell(p.x, p.y)
            kind = c if c in FEATURE else "m"
        rr = random.Random(int(p.x // 10) * 7919 + int(p.y // 10))
        feats = list(FEATURE[kind])
        rr.shuffle(feats)
        nm = p.name[1:] if len(p.name) == 3 and not p.name.startswith("이름") else None
        out = []
        if nm:
            out.append(f"{nm}네 {feats[0]}")
        adjs = list(ADJ)
        rr.shuffle(adjs)
        for i, a in enumerate(adjs):
            if len(out) >= 4:
                break
            out.append(f"{a}{feats[(i + 1) % len(feats)]}")
        return out[:4]

    def _cmd_plc_name(self, p, msg):
        sug = self.plc_suggest(p)
        if not sug:
            near = self.plc_near(p.x, p.y, B["plc.gap"])
            if near:
                return p.say(f"이 땅은 벌써 '{near[1]['name']}'(이)라 부른다.")
            return p.say("이름은 이만큼만 짓자. 남은 땅은 다른 이들이 지을 것이다.")
        try:
            i = int(msg.get("i", 0))
        except (TypeError, ValueError):
            i = 0
        name = sug[i % len(sug)]
        if any(v["name"] == name for v in self._places().values()):
            return p.say(f"'{name}'은(는) 벌써 다른 땅 이름이다. 다른 이름을 고르자.")
        pid = str(self.nid())
        self._places()[pid] = {"x": round(p.x, 1), "y": round(p.y, 1), "name": name, "by": p.id, "byname": p.name, "day": self.day_no}
        p.plc_named = getattr(p, "plc_named", 0) + 1
        seen = self._plc_seen(p)
        seen.append(pid)
        p.joy = max(getattr(p, "joy", 0.0), B["plc.joy"] * 2)
        self.broadcast(f"{p.name}이(가) 이 땅을 '{name}'(이)라 부르기로 했다.", "info", p.x, p.y, 60)
        p.say(f"이 땅을 '{name}'(이)라 부르기로 했다. 지도에도, 땅 위 팻말에도 남는다.", "good")
        return True

    def _plc_seen(self, p):
        if not isinstance(getattr(p, "plc_seen", None), list):
            p.plc_seen = []
        return p.plc_seen

    def plc_view(self):
        return [[k, v["x"], v["y"], v["name"]] for k, v in self._places().items()]

    def _step_jimyeong(self, dt):
        self._plc_acc = getattr(self, "_plc_acc", 0.0) + dt
        if self._plc_acc < 2.0:
            return
        self._plc_acc = 0.0
        if not self._places():
            return
        for p in self.people.values():
            if p.bot or not p.alive or not p.present:
                continue
            near = self.plc_near(p.x, p.y, B["plc.r"])
            if not near:
                continue
            k, v = near
            seen = self._plc_seen(p)
            if k in seen:
                continue
            seen.append(k)
            p.joy = max(getattr(p, "joy", 0.0), B["plc.joy"])
            by = self.people.get(v["by"])
            mine = v["by"] == p.id
            p.say(f"'{v['name']}'에 들어섰다." + ("" if mine else f" {v['byname']}이(가) 지은 이름이다."), "info")
            if by and not mine:
                by.plc_visits = getattr(by, "plc_visits", 0) + 1
                if by.active and not by.bot and dist(by.x, by.y, p.x, p.y) > 30:
                    by.out.append({"k": "good", "m": f"{p.name}이(가) 내가 이름 지은 '{v['name']}'에 들렀다."})
