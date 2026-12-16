"""이정표 (팔백쉰셋째 장 "이정표").

- 이정표(레시피, 장작 2 + 먹 1, 돌날, 세우기): 갈림길에 말뚝을 박고 판자 팔을 단다. 세울 때 둘레(B["ijp.far"]m 안,
  B["ijp.near"]m 넘게 떨어진) 이름 있는 곳 — 땅 이름(484장)·마을·세운 이의 집 — 가운데 가까운 B["ijp.arms"]곳을 골라
  먹으로 이름과 거리를 적어 그쪽을 가리키게 한다 (w.ijp_signs {struct id: [[이름, x, y], …]}, 세계 저장).
- 읽기(ijp_read{id}, 곁 B["ijp.reach"]m): "동쪽 ○○ 1.2km…" 처음 읽는 이정표면 적힌 땅 이름들을 지도에 들인다 (plc_seen),
  작은 기쁨 B["ijp.joy"]. 나그네가 길을 잃지 않는다.
- 남이 세운 이정표를 처음 읽으면 세운 이에게 고마움이 간다 (ijp_thanks).
- 기록: ijp_built, ijp_reads, ijp_thanks, ijp_seen(읽은 이정표 id 목록).
"""
import math

from ..config import B, RECIPES
from ..terrain import dist

SIGN = "이정표"
DIRS = ("동", "동남", "남", "남서", "서", "북서", "북", "북동")


def bearing(dx, dy):
    """y+ 가 남쪽. 8방위 이름."""
    a = math.atan2(dy, dx)
    i = int(round(a / (math.pi / 4))) % 8
    return DIRS[i] + "쪽"


class IjeongpyoSystem:
    COMMANDS = {"ijp_read": ("_cmd_ijp_read", True)}

    def _ijp(self):
        d = getattr(self, "ijp_signs", None)
        if not isinstance(d, dict):
            d = self.ijp_signs = {}
        return d

    def _ijp_targets(self, s, owner):
        out = []
        for k, v in (getattr(self, "places", None) or {}).items():
            out.append((v["name"], v["x"], v["y"], "p" + str(k)))
        for v in (getattr(self, "villages", None) or {}).values():
            if v.get("x") is not None:
                out.append((v.get("name") or "마을", v["x"], v["y"], None))
        if owner is not None:
            for h in self.structs.values():
                if h.owner == owner.id and (RECIPES.get(h.kind) or {}).get("home"):
                    out.append((f"{owner.name}네 집", h.x, h.y, None))
                    break
        res = []
        for name, x, y, key in out:
            d = dist(x, y, s.x, s.y)
            if B["ijp.near"] < d <= B["ijp.far"] and all(r[0] != name for r in res):
                res.append((d, name, x, y))
        res.sort(key=lambda q: q[0])
        return [[n, round(x, 1), round(y, 1)] for _, n, x, y in res[:int(B["ijp.arms"])]]

    def ijp_built(self, p, name):
        """crafting 이 세운 뒤 부른다."""
        if name != SIGN:
            return
        s = min((s for s in self.structs.values() if s.kind == SIGN and s.owner == p.id and str(s.id) not in self._ijp()),
                key=lambda s: dist(s.x, s.y, p.x, p.y), default=None)
        if s is None:
            return
        arms = self._ijp_targets(s, p)
        self._ijp()[str(s.id)] = arms
        p.ijp_built = getattr(p, "ijp_built", 0) + 1
        self.structs_changed = True
        if arms:
            p.say("말뚝에 판자 팔을 달고 먹으로 적었다: " + ", ".join(f"{bearing(a[1] - s.x, a[2] - s.y)} {a[0]}" for a in arms) + ". 지나는 이가 길을 잃지 않겠다.", "good")
        else:
            p.say("이정표를 세웠는데 둘레에 이름 있는 곳이 없다. 땅에 이름을 지어 주면 다음 이정표에 적을 수 있다.", "info")

    def _ijp_line(self, s, arms):
        parts = []
        for nm, x, y in arms:
            d = dist(x, y, s.x, s.y)
            ds = f"{d / 1000:.1f}km" if d >= 1000 else f"{int(round(d / 10.0) * 10)}m"
            parts.append(f"{bearing(x - s.x, y - s.y)} {nm} {ds}")
        return " · ".join(parts)

    def _cmd_ijp_read(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != SIGN or dist(s.x, s.y, p.x, p.y) > B["ijp.reach"]:
            return p.say("이정표 곁에서 읽자.") or True
        arms = self._ijp().get(str(s.id))
        if arms is None:
            arms = self._ijp()[str(s.id)] = self._ijp_targets(s, self.people.get(s.owner))
        p.ijp_reads = getattr(p, "ijp_reads", 0) + 1
        if not arms:
            return p.say("이정표 판자가 비어 있다. 둘레에 이름 있는 곳이 아직 없다.", "info") or True
        seen = list(getattr(p, "ijp_seen", None) or [])
        first = str(s.id) not in seen
        p.say("이정표를 읽는다: " + self._ijp_line(s, arms) + ".", "info")
        if not first:
            return True
        seen.append(str(s.id))
        p.ijp_seen = seen[-60:]
        p.joy = max(getattr(p, "joy", 0.0), B["ijp.joy"])
        pseen = self._plc_seen(p)
        for k, v in (getattr(self, "places", None) or {}).items():
            if k not in pseen and any(a[0] == v["name"] and abs(a[1] - v["x"]) < 1 and abs(a[2] - v["y"]) < 1 for a in arms):
                pseen.append(k)
        o = self.people.get(s.owner)
        if o and o is not p:
            o.ijp_thanks = getattr(o, "ijp_thanks", 0) + 1
            if o.active and not o.bot:
                o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 내가 세운 이정표를 보고 길을 찾았다."})
        return True

    def ijp_view(self, p):
        """[[이정표 id, [[이름, 방향 라디안, 거리 m], …], 읽었나]] — 곁 60m."""
        if p is None or p.bot:
            return None
        out = []
        seen = set(getattr(p, "ijp_seen", None) or [])
        for s in self.structs.values():
            if s.kind != SIGN or dist(s.x, s.y, p.x, p.y) > 60:
                continue
            arms = self._ijp().get(str(s.id)) or []
            out.append([s.id, [[a[0], round(math.atan2(a[2] - s.y, a[1] - s.x), 2), int(dist(a[1], a[2], s.x, s.y))] for a in arms], 1 if str(s.id) in seen else 0])
        return out or None
