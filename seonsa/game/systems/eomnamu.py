"""엄나무 (칠백열두째 장 "엄나무").

- 숲 가장자리 한 그루 엄나무(umn_spot): 줄기와 가지에 굵은 가시가 숭숭. 잡귀도 이 가시에 걸려 못 들어온다는 나무.
- 가지 치기 (umn_cut, 하루 한 번): 날붙이(CUTTERS)가 있어야 한다. "엄나무 가지" 하나 —
  맨손으로 잡으면 가시에 찔린다 (체력 −B["umn.prick"], 털장갑·매 장갑이면 괜찮다).
  봄(1~B["umn.spring"]일째)엔 새순 "엄나무 순" B["umn.shoots"]개도 딴다 (쌉싸름한 봄나물).
- 걸기 (umn_hang): 내 집(움막·흙집 따위) 곁에서 엄나무 가지를 문 위에 가로 건다 → 집 짐 inv "엄나무" = 그해.
  해마다 새 가지로 바꿔 건다. 건 해엔 그 집 사람이 돌림병에 덜 옮는다 (plague → umn_guard, B["umn.guard"]배).
- 기록: umn_cuts, umn_hangs, umn_saved.
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, FOREST, MEADOW, WRECK, dist, river_w, river_x

BRANCH, SHOOT, KEY = "엄나무 가지", "엄나무 순", "엄나무"
CUTTERS = ("돌도끼", "쇠도끼", "청동 낫", "돌날")
GLOVES = ("털장갑", "매 장갑")


class EomnamuSystem:
    COMMANDS = {"umn_cut": ("_cmd_umn_cut", True), "umn_hang": ("_cmd_umn_hang", True)}

    def umn_spot(self):
        c = getattr(self, "_umn_cache", None)
        if c is not None:
            return c
        avoid = []
        for f in ("chp_spot", "gym_spot", "mdm_spot", "wcr_spot", "cnr_spot", "sbj_spot", "gjc_spot", "ekg_spot", "kwr_spot", "kmj_spot",
                  "chs_spot", "dld_spot", "omj_spot", "ckk_spot", "sso_spot", "mgw_spot", "bcj_spot", "prs_spot", "sdk_spot"):
            try:
                v = getattr(self, f)()
                avoid.append((v[0], v[1]))
            except Exception:
                pass
        side = 1 if CAMP[0] >= river_x(CAMP[1]) else -1
        best = None
        for k in range(400):
            h = zlib.crc32(f"umn:{k}".encode())
            a = math.radians(h % 360)
            r = 35 + (h >> 9) % 55
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if self.cell(x, y) != MEADOW or dist(x, y, WRECK[0], WRECK[1]) < 30 or any(dist(x, y, ax, ay) < 20 for ax, ay in avoid):
                continue
            if (x - river_x(y)) * side <= river_w(y) / 2 + 5:
                continue
            if not any(self.cell(x + dx, y + dy) == FOREST for dx in (-4, 0, 4) for dy in (-4, 0, 4)):
                continue
            best = (round(x, 1), round(y, 1))
            break
        self._umn_cache = best or (round(CAMP[0] - 10, 1), round(CAMP[1] + 50, 1))
        return self._umn_cache

    def _umn_year(self):
        return (self.day_no - 1) // 24

    def _umn_home(self, p, r=None):
        from .village import struct_role
        r = B["umn.home_r"] if r is None else r
        best = None
        for s in self.structs.values():
            if s.owner != p.id or struct_role(s.kind) != "shelter":
                continue
            d = dist(s.x, s.y, p.x, p.y)
            if d <= r and (best is None or d < best[0]):
                best = (d, s)
        return best[1] if best else None

    def _cmd_umn_cut(self, p, msg):
        x, y = self.umn_spot()
        if dist(x, y, p.x, p.y) > B["umn.reach"]:
            return p.say("엄나무 곁으로 가자.") or True
        if not any(p.inv.get(c) for c in CUTTERS):
            return p.say("가시투성이 가지를 맨손으로 꺾을 순 없다. 도끼나 낫, 돌날이 있어야 한다.") or True
        if getattr(p, "umn_day", None) == self.day_no:
            return p.say("오늘은 넉넉히 쳤다. 나무도 쉬어야지.") or True
        if not p.add(BRANCH, 1):
            return p.say("가방이 꽉 찼다.") or True
        p.umn_day = self.day_no
        p.umn_cuts = getattr(p, "umn_cuts", 0) + 1
        shoots = 0
        if self.season == "봄" and self.season_day()[0] <= int(B["umn.spring"]):
            shoots = p.add(SHOOT, int(B["umn.shoots"]))
        gloved = any(p.inv.get(g) for g in GLOVES)
        if not gloved:
            p.hp = max(1.0, p.hp - B["umn.prick"])
        sh = f" 가지 끝 새순 {shoots}개도 땄다." if shoots else ""
        if p.umn_cuts == 1:
            p.say("엄나무 가지를 하나 쳐 냈다. 굵은 가시가 숭숭 — 잡귀도 이 가시에 옷자락이 걸려 못 들어온다던가. "
                  "집 문 위에 가로 걸어 두자." + sh + ("" if gloved else " 아얏, 가시에 찔렸다."), "good")
            self.chr_add(f"{p.name}이(가) 엄나무 가지를 쳐 왔다")
        else:
            p.say("엄나무 가지를 쳤다." + sh + ("" if gloved else " 또 가시에 찔렸다."), "good" if gloved else "info")
        return True

    def _cmd_umn_hang(self, p, msg):
        if not p.inv.get(BRANCH):
            return p.say("걸 엄나무 가지가 없다.") or True
        s = self._umn_home(p)
        if s is None:
            return p.say("내 집 문 앞에서 걸자.") or True
        y = self._umn_year()
        if s.inv.get(KEY) == y:
            return p.say("올해 엄나무 가지는 벌써 걸었다.") or True
        old = s.inv.get(KEY) is not None
        p.take(BRANCH)
        s.inv[KEY] = y
        self.structs_changed = True
        p.umn_hangs = getattr(p, "umn_hangs", 0) + 1
        p.say(("묵은 엄나무 가지를 내리고 " if old else "") + "새 엄나무 가지를 문 위에 가로 걸었다. 올 한 해 잡귀도 돌림병도 이 가시를 못 넘으리라.", "good")
        return True

    def umn_guard(self, p):
        """plague 옮기 확률 배율: 올해 엄나무 가지 건 집 임자."""
        from .village import struct_role
        y = self._umn_year()
        for s in self.structs.values():
            if s.owner == p.id and s.inv.get(KEY) == y and struct_role(s.kind) == "shelter":
                p.umn_saved = getattr(p, "umn_saved", 0) + 1
                return B["umn.guard"]
        return 1.0

    def umn_view(self, p):
        """[x, y (B["umn.show"]m 안이면), 오늘 쳤나, 내 집 [x, y] 또는 None, 올해 걸었나, 날붙이 있나]."""
        if p.bot:
            return None
        x, y = self.umn_spot()
        near = dist(x, y, p.x, p.y) <= B["umn.show"]
        home = self._umn_home(p, B["umn.show"] * 4)
        if not near and home is None:
            return None
        return [x if near else None, y if near else None, 1 if getattr(p, "umn_day", None) == self.day_no else 0,
                [round(home.x, 1), round(home.y, 1)] if home is not None else None,
                1 if home is not None and home.inv.get(KEY) == self._umn_year() else 0,
                1 if any(p.inv.get(c) for c in CUTTERS) else 0]
