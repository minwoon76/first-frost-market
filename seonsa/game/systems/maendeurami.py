"""맨드라미 (칠백다섯째 장 "맨드라미").

- 늦여름(여름 4일째~)·가을, 마을 둘레 풀밭 한 곳(mdm_spot)에 닭 볏 같은 붉은 맨드라미가 핀다.
  꺾기 (mdm_pick, 하루 한 번) → "맨드라미꽃" B["mdm.flowers"] + "맨드라미 씨" B["mdm.seeds"].
- 심기 (mdm_plant, 씨 하나): 내 집(움막·흙집 따위) 곁(B["mdm.home_r"]m)에 뿌린다 → 집 짐 inv "맨드라미" = 심은 날.
  B["mdm.grow"]일 지나 늦여름·가을이면 집 앞이 붉게 핀다 (누구나 본다). 내 집 맨드라미도 하루 한 번 꺾는다.
- 맨드라미 화전 (레시피: 맨드라미꽃 2, 쌀 1, 기름 1, 불): 붉은 꽃잎을 붙인 가을 화전.
  가을 B["mdm.day"]째 날은 **중양절**: 그날 곁(B["mdm.reach"]m)에 이웃 B["mdm.party"]명 넘게 있을 때 부치면 가을 화전놀이 —
  모두 기쁘고 외로움이 덜어진다.
- 기록: mdm_picks, mdm_planted, mdm_parties.
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, MEADOW, WRECK, dist, river_w, river_x

FLOWER, SEED, CAKE, KEY = "맨드라미꽃", "맨드라미 씨", "맨드라미 화전", "맨드라미"


class MaendeuramiSystem:
    COMMANDS = {"mdm_pick": ("_cmd_mdm_pick", True), "mdm_plant": ("_cmd_mdm_plant", True)}

    def mdm_spot(self):
        c = getattr(self, "_mdm_cache", None)
        if c is not None:
            return c
        avoid = []
        for f in ("wcr_spot", "cnr_spot", "sbj_spot", "gjc_spot", "ekg_spot", "kwr_spot", "kmj_spot", "chs_spot"):
            try:
                v = getattr(self, f)()
                avoid.append((v[0], v[1]))
            except Exception:
                pass
        side = 1 if CAMP[0] >= river_x(CAMP[1]) else -1
        best, best_n = None, -1
        for k in range(240):
            h = zlib.crc32(f"mdm:{k}".encode())
            a = math.radians(h % 360)
            r = B["mdm.near"] + (h >> 9) % 40
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if self.cell(x, y) != MEADOW or dist(x, y, WRECK[0], WRECK[1]) < 30 or any(dist(x, y, ax, ay) < 25 for ax, ay in avoid):
                continue
            if (x - river_x(y)) * side <= river_w(y) / 2 + 5:
                continue
            n = sum(1 for dx in (-3, 0, 3) for dy in (-3, 0, 3) if self.cell(x + dx, y + dy) == MEADOW)
            if n > best_n:
                best, best_n = (round(x, 1), round(y, 1)), n
                if n == 9:
                    break
        self._mdm_cache = best or (round(CAMP[0] + B["mdm.near"], 1), round(CAMP[1] + 12, 1))
        return self._mdm_cache

    def mdm_bloom(self):
        return (self.season == "여름" and (self.day_no - 1) % 6 >= 3) or self.season == "가을"

    def mdm_is_jungyang(self):
        return self.season == "가을" and self.season_day()[0] == int(B["mdm.day"])

    def _mdm_home(self, p, r=None):
        from .village import struct_role
        r = B["mdm.home_r"] if r is None else r
        best = None
        for s in self.structs.values():
            if s.owner != p.id or struct_role(s.kind) != "shelter":
                continue
            d = dist(s.x, s.y, p.x, p.y)
            if d <= r and (best is None or d < best[0]):
                best = (d, s)
        return best[1] if best else None

    def _mdm_bed_open(self, s):
        v = s.inv.get(KEY)
        return v is not None and self.day_no - int(v) >= int(B["mdm.grow"]) and self.mdm_bloom()

    def _cmd_mdm_pick(self, p, msg):
        if not self.mdm_bloom():
            return p.say("맨드라미는 늦여름부터 가을까지 핀다.") or True
        if getattr(p, "mdm_pick_day", None) == self.day_no:
            return p.say("오늘은 넉넉히 꺾었다.") or True
        x, y = self.mdm_spot()
        home = self._mdm_home(p)
        wild = dist(x, y, p.x, p.y) <= B["mdm.r"]
        if not wild and not (home is not None and self._mdm_bed_open(home)):
            return p.say("맨드라미 곁으로 가자.") or True
        a = p.add(FLOWER, int(B["mdm.flowers"]))
        b = p.add(SEED, int(B["mdm.seeds"])) if wild else 0
        if a + b <= 0:
            return p.say("가방이 꽉 찼다.") or True
        p.mdm_pick_day = self.day_no
        p.mdm_picks = getattr(p, "mdm_picks", 0) + 1
        seed = f", 까만 씨 {b}알" if b else ""
        p.say(f"닭 볏처럼 쭈글쭈글 붉은 맨드라미꽃 {a}송이{seed}을 얻었다. 꽃잎을 화전에 붙이면 곱다.", "good")
        return True

    def _cmd_mdm_plant(self, p, msg):
        if not p.inv.get(SEED):
            return p.say("심을 맨드라미 씨가 없다.") or True
        s = self._mdm_home(p)
        if s is None:
            return p.say("내 집 곁에 심자.") or True
        if s.inv.get(KEY) is not None:
            return p.say("집 앞엔 벌써 맨드라미를 심었다.") or True
        p.take(SEED)
        s.inv[KEY] = self.day_no
        self.structs_changed = True
        p.mdm_planted = getattr(p, "mdm_planted", 0) + 1
        p.say(f"집 앞 볕 드는 데에 맨드라미 씨를 뿌리고 흙을 덮었다. {int(B['mdm.grow'])}날쯤 지나 늦여름이 오면 붉게 필 거다.", "good")
        return True

    def mdm_made(self, p, name):
        """crafting._finish_craft: 맨드라미 화전 — 중양절 가을 화전놀이."""
        if name != CAKE:
            return
        p.mdm_cakes = getattr(p, "mdm_cakes", 0) + 1
        if not self.mdm_is_jungyang():
            if p.mdm_cakes <= 2:
                p.say("쌀 반죽에 붉은 맨드라미 꽃잎을 붙여 지졌다. 가을 화전이다.", "good")
            return
        near = [o for o in self.people.values() if o is not p and o.alive and o.present and not o.downed
                and dist(o.x, o.y, p.x, p.y) <= B["mdm.reach"]]
        if len(near) < int(B["mdm.party"]):
            p.say("중양절에 맨드라미 화전을 부쳤다. 이웃이 곁에 모이면 가을 화전놀이가 될 텐데.", "info")
            return
        p.mdm_parties = getattr(p, "mdm_parties", 0) + 1
        for o in [p] + near:
            o.joy = max(getattr(o, "joy", 0.0), B["mdm.joy"])
            if hasattr(self, "lonely_ease"):
                self.lonely_ease(o, B["mdm.ease"])
            if o is not p and o.active:
                o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 부친 맨드라미 화전을 나눠 먹었다. 중양절 가을 화전놀이다!"})
        p.say(f"중양절 화전놀이! 곁의 {len(near)}명과 붉은 맨드라미 화전을 나눠 먹으며 가을을 즐겼다.", "good")
        self.broadcast(f"{p.name}네 불가에서 중양절 가을 화전놀이가 벌어졌다.", "info", x=p.x, y=p.y)

    def mdm_view(self, p):
        """[x, y, 피었나, 오늘 꺾었나, 중양절인가, 집 앞에 심었나, 내 집 [x, y] 또는 None] — 야생은 B["mdm.show"]m 안."""
        if p.bot:
            return None
        x, y = self.mdm_spot()
        home = self._mdm_home(p, B["mdm.show"])
        near = dist(x, y, p.x, p.y) <= B["mdm.show"]
        if not near and home is None:
            return None
        return [x if near else None, y if near else None, 1 if self.mdm_bloom() else 0, 1 if getattr(p, "mdm_pick_day", None) == self.day_no else 0,
                1 if self.mdm_is_jungyang() else 0, 1 if home is not None and home.inv.get(KEY) is not None else 0,
                [round(home.x, 1), round(home.y, 1)] if home is not None else None]
