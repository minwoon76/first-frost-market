"""돌나물 (칠백열다섯째 장 "돌나물").

- 물가 돌 비탈(dnm_spot): 강둑 돌 틈에 통통한 잎 돌나물이 깔린다. 봄(1~B["dnm.days"]일째)에만 연하다.
- 뜯기 (dnm_pick, 하루 한 번, B["dnm.reach"]m): "돌나물" B["dnm.n"]줌. 날로 먹어도 아삭하다.
- 옮겨 심기 (dnm_plant, 봄): 돌나물 B["dnm.cut"]줌과 돌 하나를 들고 내 집(움막·흙집 따위) 곁에서 돌 틈에 꽂는다.
  돌나물은 꺾어 꽂기만 해도 뿌리를 내린다 → 집 짐 inv "돌나물" = 심은 날.
  B["dnm.root"]일 뒤부터 봄마다 집 곁에서 하루 한 번 B["dnm.home_n"]줌을 뜯는다 (dnm_home) — 해마다 다시 돋는다.
- 돌나물 물김치 (레시피, 돌나물·소금): 먹으면 B["dnm.secs"]초 동안 속이 시원해 더위를 덜 탄다 (heat → dnm_heat, B["dnm.cool"]배).
- 기록: dnm_picks, dnm_planted, dnm_home_picks, dnm_cups.
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, MEADOW, WRECK, dist, river_w, river_x

KEY, DRINK, STONE = "돌나물", "돌나물 물김치", "돌"


class DolnamulSystem:
    COMMANDS = {"dnm_pick": ("_cmd_dnm_pick", True), "dnm_plant": ("_cmd_dnm_plant", True), "dnm_home": ("_cmd_dnm_home", True)}

    def dnm_spot(self):
        c = getattr(self, "_dnm_cache", None)
        if c is not None:
            return c
        avoid = []
        for f in ("umn_spot", "chp_spot", "gym_spot", "mdm_spot", "wcr_spot", "cnr_spot", "sbj_spot", "gjc_spot", "ekg_spot", "kwr_spot",
                  "kmj_spot", "chs_spot", "dld_spot", "omj_spot", "ckk_spot", "sso_spot", "mgw_spot", "bcj_spot", "prs_spot", "sdk_spot"):
            try:
                v = getattr(self, f)()
                avoid.append((float(v[0]), float(v[1])))
            except Exception:
                pass
        side = 1 if CAMP[0] >= river_x(CAMP[1]) else -1
        best = None
        for k in range(600):
            h = zlib.crc32(f"dnm:{k}".encode())
            y = CAMP[1] + ((h % 140) - 70)
            off = river_w(y) / 2 + 3 + (h >> 8) % 6
            x = river_x(y) + side * off
            if self.cell(x, y) != MEADOW or dist(x, y, WRECK[0], WRECK[1]) < 30 or dist(x, y, CAMP[0], CAMP[1]) < 25:
                continue
            if any(dist(x, y, ax, ay) < 15 for ax, ay in avoid):
                continue
            best = (round(x, 1), round(y, 1))
            break
        self._dnm_cache = best or (round(river_x(CAMP[1] + 40) + side * (river_w(CAMP[1] + 40) / 2 + 5), 1), round(CAMP[1] + 40, 1))
        return self._dnm_cache

    def dnm_season(self):
        return self.season == "봄" and self.season_day()[0] <= int(B["dnm.days"])

    def _dnm_home(self, p, r=None):
        from .village import struct_role
        r = B["dnm.home_r"] if r is None else r
        best = None
        for s in self.structs.values():
            if s.owner != p.id or struct_role(s.kind) != "shelter":
                continue
            d = dist(s.x, s.y, p.x, p.y)
            if d <= r and (best is None or d < best[0]):
                best = (d, s)
        return best[1] if best else None

    def _dnm_rooted(self, s):
        d = s.inv.get(KEY)
        return d is not None and self.day_no - int(d) >= int(B["dnm.root"])

    def _cmd_dnm_pick(self, p, msg):
        x, y = self.dnm_spot()
        if dist(x, y, p.x, p.y) > B["dnm.reach"]:
            return p.say("물가 돌 비탈로 가자.") or True
        if not self.dnm_season():
            return p.say("돌나물이 억세졌다. 이른 봄에 연할 때 뜯어야 한다.") or True
        if getattr(p, "dnm_day", None) == self.day_no:
            return p.say("오늘 뜯을 만큼은 다 뜯었다. 내일 또 돋는다.") or True
        p.dnm_day = self.day_no
        got = p.add(KEY, int(B["dnm.n"]))
        p.dnm_picks = getattr(p, "dnm_picks", 0) + 1
        msg2 = "돌 틈에 깔린 통통한 돌나물을 한 줌씩 뜯었다. 잎이 물을 머금어 아삭하다."
        if p.dnm_picks == 1:
            msg2 += " 꺾어 꽂기만 해도 산다던데, 집 곁 돌 틈에 몇 줄기 옮겨 심어 볼까?"
        p.say(msg2 if got else "가방이 꽉 찼다.", "good")
        return True

    def _cmd_dnm_plant(self, p, msg):
        s = self._dnm_home(p)
        if s is None:
            return p.say("내 집 곁으로 가자.") or True
        if s.inv.get(KEY) is not None:
            return p.say("집 곁 돌 틈엔 벌써 돌나물이 산다.") or True
        if self.season != "봄":
            return p.say("돌나물은 봄에 꽂아야 뿌리를 내린다.") or True
        if p.inv.get(KEY, 0) < int(B["dnm.cut"]) or not p.inv.get(STONE):
            return p.say(f"돌나물 {int(B['dnm.cut'])}줌과 돌 하나가 있어야 한다.") or True
        p.take(KEY, int(B["dnm.cut"]))
        p.take(STONE, 1)
        s.inv[KEY] = self.day_no
        self.structs_changed = True
        p.dnm_planted = getattr(p, "dnm_planted", 0) + 1
        p.say(f"집 곁에 돌을 하나 괴고 그 틈에 돌나물 줄기를 꾹꾹 꽂았다. {int(B['dnm.root'])}일이면 뿌리를 내리고, 봄마다 문 앞에서 뜯어 먹겠다.", "good")
        return True

    def _cmd_dnm_home(self, p, msg):
        s = self._dnm_home(p)
        if s is None or not self._dnm_rooted(s):
            return p.say("집 곁 돌나물이 아직 뿌리를 덜 내렸다.") or True
        if not self.dnm_season():
            return p.say("돌나물이 억세졌다. 이른 봄에 연할 때 뜯어야 한다.") or True
        if s.inv.get("돌나물딴날") == self.day_no:
            return p.say("오늘은 벌써 뜯었다.") or True
        s.inv["돌나물딴날"] = self.day_no
        self.structs_changed = True
        p.add(KEY, int(B["dnm.home_n"]))
        p.dnm_home_picks = getattr(p, "dnm_home_picks", 0) + 1
        p.say("문 앞 돌 틈 돌나물이 소복하다. 멀리 강가까지 안 가도 된다.", "good")
        return True

    def dnm_heat(self, p):
        """heat: 돌나물 물김치."""
        return B["dnm.cool"] if self.t < getattr(p, "dnm_cool_until", 0.0) else 1.0

    def dnm_ate(self, p, item):
        """items 먹은 뒤 훅."""
        if item == DRINK:
            p.dnm_cups = getattr(p, "dnm_cups", 0) + 1
            p.dnm_cool_until = max(getattr(p, "dnm_cool_until", 0.0), self.t) + B["dnm.secs"]

    def dnm_view(self, p):
        """[x, y (B["dnm.show"]m 안이면), 뜯을 철인가, 오늘 뜯었나, 내 집 [x, y] 또는 None, 집 돌나물 0 없음/1 뿌리 내리는 중/2 뜯을 수 있음/3 오늘 뜯음]."""
        if p.bot:
            return None
        x, y = self.dnm_spot()
        near = dist(x, y, p.x, p.y) <= B["dnm.show"]
        home = self._dnm_home(p, B["dnm.show"] * 4)
        hs = 0
        if home is not None and home.inv.get(KEY) is not None:
            hs = 1 if not self._dnm_rooted(home) else (3 if home.inv.get("돌나물딴날") == self.day_no else 2)
        if not near and not hs and not (self.season == "봄" and p.inv.get(KEY)):
            return None
        return [x if near else None, y if near else None, 1 if self.dnm_season() else 0, 1 if getattr(p, "dnm_day", None) == self.day_no else 0,
                [round(home.x, 1), round(home.y, 1)] if home is not None else None, hs]
