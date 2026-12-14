"""오미자 (육백예순일곱째 장 "오미자").

- 숲 가장자리 한 곳(omj_spot, 앞 장 자리들과 25m 떨어진 곳) 나무를 오미자 덩굴이 타고 오른다.
  가을 1~4일째 빨간 오미자가 포도송이처럼 달린다.
- 따기 (omj_pick): 덩굴 B["omj.r"]m 안, 하루 한 번 "오미자" B["omj.n"]알.
- 맛보기 (omj_taste): 오미자 한 알을 씹을 때마다 아직 못 찾은 맛 하나를 알게 된다.
  껍질은 시고, 살은 달고, 씨를 깨물면 맵고, 오래 씹으면 쓰고, 다 삼키고 나면 혀끝이 짜다. 다섯 맛(omj_tastes 비트)을
  다 찾으면 기쁨, 고향 그리움 −B["omj.hyang"], 연대기.
- 오미자 화채 (레시피: 오미자 3·꿀 1, 토기): 마시면 B["omj.secs"]초 동안 땡볕 더위가 ×B["omj.cool"]로 덜 쌓인다
  (heat.heat_k → omj_heat).
- 기록: omj_picks, omj_tastes, omj_cups.
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, FOREST, MEADOW, dist

BERRY, DRINK = "오미자", "오미자 화채"
TASTES = (
    ("신맛", "빨간 껍질을 앞니로 톡 터뜨렸다. 시다! 침이 고인다. 첫째 맛, 신맛."),
    ("단맛", "말랑한 살을 혀로 굴리니 은근히 달다. 둘째 맛, 단맛."),
    ("매운맛", "씨를 오도독 깨물었다. 혀끝이 알싸하게 맵다! 셋째 맛, 매운맛."),
    ("쓴맛", "씨까지 오래오래 씹으니 뒷맛이 쌉싸름하다. 넷째 맛, 쓴맛."),
    ("짠맛", "꿀꺽 삼키고 입맛을 다시니… 혀끝에 짭조름한 맛이 남는다. 다섯째 맛, 짠맛."),
)


class OmijaSystem:
    COMMANDS = {"omj_pick": ("_cmd_omj_pick", True), "omj_taste": ("_cmd_omj_taste", True)}

    def omj_spot(self):
        c = getattr(self, "_omj_cache", None)
        if c is not None:
            return c
        avoid = []
        for f in ("hlm_spot", "jdr_field", "gjc_spot", "ekg_spot", "kwr_spot", "kmj_spot", "ckk_spot", "sso_spot", "mgw_spot"):
            try:
                v = getattr(self, f)()
                avoid.append((v[0], v[1]))
            except Exception:
                pass
        e = B["omj.edge"]
        best, best_d = None, None
        for k in range(300):
            h = zlib.crc32(f"omj:{k}".encode())
            a = math.radians(h % 360)
            r = B["omj.near"] + (h >> 9) % max(1, int(B["omj.far"] - B["omj.near"]))
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if self.cell(x, y) != MEADOW or any(dist(x, y, ax, ay) < 25 for ax, ay in avoid):
                continue
            if not any(self.cell(x + dx, y + dy) == FOREST for dx in (-e, 0, e) for dy in (-e, 0, e)):
                continue
            if best_d is None or r < best_d:
                best, best_d = (round(x, 1), round(y, 1)), r
        self._omj_cache = best or (round(CAMP[0] - B["omj.near"], 1), round(CAMP[1] + 10, 1))
        return self._omj_cache

    def omj_ripe(self):
        return self.season == "가을" and (self.day_no - 1) % 6 <= 3

    def omj_found(self, p):
        m = getattr(p, "omj_tastes", 0)
        return sum(1 for k in range(5) if m >> k & 1)

    def _cmd_omj_pick(self, p, msg):
        if not self.omj_ripe():
            return p.say("오미자는 첫가을에 빨갛게 익는다.") or True
        x, y = self.omj_spot()
        if dist(x, y, p.x, p.y) > B["omj.r"]:
            return p.say("숲 가장자리 오미자 덩굴 곁으로 가자.") or True
        if getattr(p, "omj_pick_day", None) == self.day_no:
            return p.say("오늘은 땄다. 내일 또 따자.") or True
        n = p.add(BERRY, int(B["omj.n"]))
        if n <= 0:
            return p.say("짐이 꽉 찼다.") or True
        p.omj_pick_day = self.day_no
        p.omj_picks = getattr(p, "omj_picks", 0) + 1
        p.say(f"덩굴에 포도송이처럼 매달린 빨간 오미자를 {n}알 땄다. 한 알에 다섯 맛이 다 들었다던데… 씹어 볼까?", "good")
        if p.omj_picks == 1:
            self.chr_add(f"{p.name}이(가) 숲 가장자리에서 오미자를 땄다")
        return True

    def _cmd_omj_taste(self, p, msg):
        m = getattr(p, "omj_tastes", 0)
        if m == 31:
            return p.say("다섯 맛은 다 찾았다. 남은 오미자는 꿀이랑 화채로 타 먹자.") or True
        if not p.take(BERRY, 1):
            return p.say("씹어 볼 오미자가 없다.") or True
        k = next(i for i in range(5) if not m >> i & 1)
        p.omj_tastes = m | (1 << k)
        p.say(TASTES[k][1], "good")
        if p.omj_tastes == 31:
            p.joy = max(getattr(p, "joy", 0.0), B["omj.joy"])
            if hasattr(self, "_hyang_add"):
                self._hyang_add(p, -B["omj.hyang"])
            p.say("시고, 달고, 맵고, 쓰고, 짜다. 정말 한 알에 다섯 맛이 다 있다! 할머니가 오미자차 타 주시던 생각이 난다.", "good")
            self.chr_add(f"{p.name}이(가) 오미자 한 알에서 다섯 맛을 다 찾아냈다")
        return True

    def omj_heat(self, p):
        """heat: 오미자 화채."""
        return B["omj.cool"] if self.t < getattr(p, "omj_cool_until", 0.0) else 1.0

    def omj_ate(self, p, item):
        """items 먹은 뒤 훅."""
        if item == DRINK:
            p.omj_cups = getattr(p, "omj_cups", 0) + 1
            p.omj_cool_until = max(getattr(p, "omj_cool_until", 0.0), self.t) + B["omj.secs"]
            p.say("새콤달콤한 분홍빛 오미자 화채. 속이 쨍하게 시원하다. 한낮 땡볕도 견딜 만하겠다.", "good")

    def omj_view(self, p):
        """[x, y, 익었나, 곁인가, 오늘 땄나, 찾은 맛 수] — 덩굴 B["omj.show"]m 안이거나 오미자를 지녔을 때."""
        if p.bot:
            return None
        x, y = self.omj_spot()
        if dist(x, y, p.x, p.y) > B["omj.show"] and not p.inv.get(BERRY):
            return None
        return [x, y, 1 if self.omj_ripe() else 0, 1 if dist(x, y, p.x, p.y) <= B["omj.r"] else 0,
                1 if getattr(p, "omj_pick_day", None) == self.day_no else 0, self.omj_found(p)]
