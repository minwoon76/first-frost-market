"""할미꽃 (육백스물여덟째 장 "할미꽃").

- 마을에서 B["hlm.near"]~B["hlm.far"]m 볕 드는 풀밭 한 곳(hlm_spot, crc32, 억새밭과 B["hlm.apart"]m 넘게 떨어진 곳)에 봄마다 할미꽃이 핀다.
  봄 B["hlm.white"]일째 전엔 자줏빛 꽃이 솜털 덮인 고개를 푹 숙이고, 그 뒤엔 하얀 깃털 씨앗이 할머니 흰머리처럼 날린다 (그림).
- 들여다보기(hlm_look): 봄, 꽃밭 B["hlm.r"]m 안, 하루 한 번. 외로움 −B["hlm.ease"] (oeroum lonely_ease).
  처음 보면 지하철 타기 전 시골 할머니 생각이 난다 (연대기). 곁의 아는 이웃은 하루 한 번 함께 이야기 (helped+1).
- 뿌리 캐기(hlm_dig): 봄, 꽃밭 안, 돌괭이, 하루 한 번 → "할미꽃 뿌리" B["hlm.root"]개. 독이 있어 먹으면 탈 난다.
  뿌리를 불에 달이면 "할미꽃 물" (recipes.json). 진딧물 낀 밭에 뿌리면(hlm_spray{id}) 진딧물이 떨어지고
  B["hlm.guard"]일 동안 안 낀다 (밭 inv "할미꽃" = 지킬 마지막 날, mudang.aphid_roll 이 본다).
- 기록: hlm_looks, hlm_roots, hlm_sprays.
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, MEADOW, dist

ROOT, BREW, GUARD = "할미꽃 뿌리", "할미꽃 물", "할미꽃"
HOES = ("돌괭이",)


class HalmiSystem:
    COMMANDS = {"hlm_look": ("_cmd_hlm_look", True), "hlm_dig": ("_cmd_hlm_dig", True), "hlm_spray": ("_cmd_hlm_spray", True)}

    def hlm_spot(self):
        c = getattr(self, "_hlm_cache", None)
        if c is not None:
            return c
        ex, ey = self.eok_spot() if hasattr(self, "eok_spot") else (-1e9, -1e9)
        best, best_n = None, -1
        for k in range(200):
            h = zlib.crc32(f"hlm:{k}".encode())
            a = math.radians(h % 360)
            r = B["hlm.near"] + (h >> 9) % max(1, int(B["hlm.far"] - B["hlm.near"]))
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if self.cell(x, y) != MEADOW or dist(x, y, ex, ey) < B["hlm.apart"]:
                continue
            n = sum(1 for dx in (-5, 0, 5) for dy in (-5, 0, 5) if self.cell(x + dx, y + dy) == MEADOW)
            if n > best_n:
                best, best_n = (round(x, 1), round(y, 1)), n
                if n == 9:
                    break
        self._hlm_cache = best or (round(CAMP[0], 1), round(CAMP[1] - B["hlm.near"], 1))
        return self._hlm_cache

    def hlm_white(self):
        return self.season == "봄" and self.season_day()[0] >= B["hlm.white"]

    def _hlm_in(self, p):
        x, y = self.hlm_spot()
        return dist(x, y, p.x, p.y) <= B["hlm.r"]

    def _cmd_hlm_look(self, p, msg):
        if self.season != "봄":
            return p.say("할미꽃은 봄에 핀다.") or True
        if not self._hlm_in(p):
            return p.say("할미꽃 핀 풀밭으로 가자.") or True
        if getattr(p, "hlm_day", None) == self.day_no:
            return p.say("오늘은 할미꽃을 실컷 봤다.") or True
        p.hlm_day = self.day_no
        p.hlm_looks = getattr(p, "hlm_looks", 0) + 1
        if hasattr(self, "lonely_ease"):
            self.lonely_ease(p, B["hlm.ease"])
        if self.hlm_white():
            p.say("할미꽃이 지고 하얀 깃털 씨앗이 바람에 하늘거린다. 꼭 할머니 흰머리 같다.", "good")
        else:
            p.say("보송보송 솜털 덮인 자줏빛 꽃이 고개를 푹 숙였다. 허리 굽은 할머니처럼.", "good")
        if p.hlm_looks == 1:
            p.say("시골 할머니 생각이 난다. 지하철 타기 전, 전화 한 통 못 드렸는데... 여기서 잘 살아야지.", "good")
            self.chr_add(f"{p.name}이(가) 할미꽃 앞에서 할머니를 떠올렸다")
        for o in self.people.values():
            if o is p or not o.bot or not o.alive or not o.active or o.id not in p.known:
                continue
            if dist(o.x, o.y, p.x, p.y) <= B["hlm.r"] + 3:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
                o.say("우리 할머니도 허리가 저렇게 굽으셨지. 보고 싶다...")
                break
        return True

    def _cmd_hlm_dig(self, p, msg):
        if self.season != "봄":
            return p.say("뿌리는 꽃 필 때 캐야 어딘지 안다. 봄에 오자.") or True
        if not self._hlm_in(p):
            return p.say("할미꽃 핀 풀밭으로 가자.") or True
        if not any(p.has(h) for h in HOES):
            return p.say("뿌리가 깊다. 돌괭이가 있어야 캔다.") or True
        if getattr(p, "hlm_dig_day", None) == self.day_no:
            return p.say("오늘은 그만 캐자. 다 캐면 내년에 꽃이 없다.") or True
        p.hlm_dig_day = self.day_no
        got = p.add(ROOT, int(B["hlm.root"]))
        p.hlm_roots = getattr(p, "hlm_roots", 0) + got
        p.say(f"굵은 할미꽃 뿌리 {got}개를 캤다. 독이 있으니 먹지 말자. 불에 달인 물은 밭 벌레를 쫓는다던데.", "good")
        return True

    def _cmd_hlm_spray(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != "밭" or dist(s.x, s.y, p.x, p.y) > B["aph.reach"]:
            return p.say("밭 곁에 서야 한다.") or True
        if not p.has(BREW):
            return p.say("할미꽃 물이 없다. 할미꽃 뿌리를 불에 달이자.") or True
        p.take(BREW, 1)
        had = bool(s.inv.pop("진딧물", None))
        s.inv[GUARD] = self.day_no + int(B["hlm.guard"])
        self.structs_changed = True
        p.hlm_sprays = getattr(p, "hlm_sprays", 0) + 1
        p.say(("쓴 할미꽃 물을 잎에 뿌리니 진딧물이 우수수 떨어진다." if had else "할미꽃 물을 밭에 고루 뿌렸다.")
              + f" {int(B['hlm.guard'])}일 동안 벌레가 안 붙는다.", "good")
        return True

    def hlm_guarded(self, s):
        return s.inv.get(GUARD, -1) >= self.day_no

    def hlm_view(self, p):
        """[x, y, 흰 씨앗, 꽃밭 안, 볼 수 있나, 캘 수 있나] — 봄, B["hlm.show"]m 안 (아직 못 봤으면 멀리서도)."""
        if p.bot or self.season != "봄":
            return None
        x, y = self.hlm_spot()
        if dist(x, y, p.x, p.y) > B["hlm.show"] and getattr(p, "hlm_looks", 0):
            return None
        inn = self._hlm_in(p)
        look = 1 if inn and getattr(p, "hlm_day", None) != self.day_no else 0
        dig = 1 if inn and getattr(p, "hlm_dig_day", None) != self.day_no and any(p.has(h) for h in HOES) else 0
        return [x, y, 1 if self.hlm_white() else 0, 1 if inn else 0, look, dig]
