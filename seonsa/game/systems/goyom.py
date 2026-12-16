"""고욤 (칠백여덟째 장 "고욤").

"고욤 일흔이 감 하나만 못하다" — 고욤은 작고 떫지만, 그 나무는 감나무를 접붙이는 밑나무(대목)가 된다. 세 철에 걸친 일.
- 가을~겨울 B["gym.winter"]일째, 마을 둘레 풀밭 한 그루 고욤나무(gym_spot)에서 줍기 (gym_pick, 하루 한 번)
  → "고욤" B["gym.n"]개 + "고욤 씨" B["gym.seeds"]알.
- 심기 (gym_plant, 겨울 빼고): 내 집 곁(B["gym.home_r"]m)에 고욤 씨 → 집 짐 inv "고욤나무" = 심은 날.
- 접순 (gym_scion, 봄): 감나무(gamnamu.is_gamtree) 곁에서 "감나무 가지" 하나 꺾기.
- 접붙이기 (gym_graft, 봄): 심은 지 B["gym.grow"]일 넘은 내 고욤나무에 감나무 가지를 붙인다 → inv "접감" = 붙인 날.
- 거두기 (gym_harvest, 가을): 붙인 지 B["gym.bear"]일 넘으면 해마다 한 번 감 B["gym.yield"]개 (inv "접감딴해" = 그해).
- 기록: gym_picks, gym_planted, gym_grafts, gym_harvests.
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, MEADOW, WRECK, dist, river_w, river_x
from .gamnamu import is_gamtree

FRUIT, SEED, SCION, GAM = "고욤", "고욤 씨", "감나무 가지", "감"
K_TREE, K_GRAFT, K_YEAR = "고욤나무", "접감", "접감딴해"


class GoyomSystem:
    COMMANDS = {"gym_pick": ("_cmd_gym_pick", True), "gym_plant": ("_cmd_gym_plant", True),
                "gym_scion": ("_cmd_gym_scion", True), "gym_graft": ("_cmd_gym_graft", True),
                "gym_harvest": ("_cmd_gym_harvest", True)}

    def gym_spot(self):
        c = getattr(self, "_gym_cache", None)
        if c is not None:
            return c
        avoid = []
        for f in ("mdm_spot", "wcr_spot", "cnr_spot", "sbj_spot", "gjc_spot", "ekg_spot", "kwr_spot", "kmj_spot", "chs_spot", "dld_spot"):
            try:
                v = getattr(self, f)()
                avoid.append((v[0], v[1]))
            except Exception:
                pass
        side = 1 if CAMP[0] >= river_x(CAMP[1]) else -1
        best = None
        for k in range(240):
            h = zlib.crc32(f"gym:{k}".encode())
            a = math.radians(h % 360)
            r = 35 + (h >> 9) % 30
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if self.cell(x, y) != MEADOW or dist(x, y, WRECK[0], WRECK[1]) < 30 or any(dist(x, y, ax, ay) < 20 for ax, ay in avoid):
                continue
            if (x - river_x(y)) * side <= river_w(y) / 2 + 5:
                continue
            best = (round(x, 1), round(y, 1))
            break
        self._gym_cache = best or (round(CAMP[0] + 40, 1), round(CAMP[1] + 20, 1))
        return self._gym_cache

    def gym_fruiting(self):
        return self.season == "가을" or (self.season == "겨울" and self.season_day()[0] <= int(B["gym.winter"]))

    def _gym_year(self):
        return (self.day_no - 1) // 24

    def _gym_home(self, p, r=None):
        from .village import struct_role
        r = B["gym.home_r"] if r is None else r
        best = None
        for s in self.structs.values():
            if s.owner != p.id or struct_role(s.kind) != "shelter":
                continue
            d = dist(s.x, s.y, p.x, p.y)
            if d <= r and (best is None or d < best[0]):
                best = (d, s)
        return best[1] if best else None

    def gym_stage(self, s):
        """0 없음, 1 어린 고욤나무, 2 접붙일 만함(봄), 3 접붙임(자라는 중), 4 감 딸 수 있음, 5 올해 땄음."""
        inv = s.inv
        if inv.get(K_GRAFT) is not None:
            if self.season != "가을" or self.day_no - int(inv[K_GRAFT]) < int(B["gym.bear"]):
                return 3
            return 5 if inv.get(K_YEAR) == self._gym_year() else 4
        if inv.get(K_TREE) is not None:
            return 2 if self.season == "봄" and self.day_no - int(inv[K_TREE]) >= int(B["gym.grow"]) else 1
        return 0

    def _cmd_gym_pick(self, p, msg):
        if not self.gym_fruiting():
            return p.say("고욤은 서리 내린 가을부터 초겨울까지 달려 있다.") or True
        x, y = self.gym_spot()
        if dist(x, y, p.x, p.y) > B["gym.reach"]:
            return p.say("고욤나무 곁으로 가자.") or True
        if getattr(p, "gym_day", None) == self.day_no:
            return p.say("오늘은 닿는 데 고욤을 다 주웠다.") or True
        a = p.add(FRUIT, int(B["gym.n"]))
        b = p.add(SEED, int(B["gym.seeds"]))
        if a + b <= 0:
            return p.say("가방이 꽉 찼다.") or True
        p.gym_day = self.day_no
        p.gym_picks = getattr(p, "gym_picks", 0) + 1
        if p.gym_picks == 1:
            p.say(f"새끼손톱만 한 까만 고욤 {a}개를 주웠다. 씹으니 떫고 씨투성이다. '고욤 일흔이 감 하나만 못하다'더니... "
                  f"그래도 씨 {b}알은 받아 두자. 고욤나무에 감나무 가지를 붙이면 감나무가 된다던데.", "good")
            self.chr_add(f"{p.name}이(가) 고욤나무 아래에서 고욤을 주웠다")
        else:
            p.say(f"고욤 {a}개와 씨 {b}알을 주웠다.", "good")
        return True

    def _cmd_gym_plant(self, p, msg):
        if not p.inv.get(SEED):
            return p.say("심을 고욤 씨가 없다.") or True
        if self.season == "겨울":
            return p.say("땅이 얼었다. 봄이 오면 심자.") or True
        s = self._gym_home(p)
        if s is None:
            return p.say("내 집 곁에 심자.") or True
        if s.inv.get(K_TREE) is not None:
            return p.say("집 곁엔 벌써 고욤나무를 심었다.") or True
        p.take(SEED)
        s.inv[K_TREE] = self.day_no
        self.structs_changed = True
        p.gym_planted = getattr(p, "gym_planted", 0) + 1
        p.say("집 곁에 고욤 씨를 묻었다. 싹이 터 자라면 봄에 감나무 가지를 접붙이자.", "good")
        return True

    def _cmd_gym_scion(self, p, msg):
        if self.season != "봄":
            return p.say("접순은 물오르기 시작하는 봄에 꺾는다.") or True
        if p.inv.get(SCION):
            return p.say("감나무 가지는 이미 하나 있다.") or True
        r = self.res.get(msg.get("id"))
        if not r or not is_gamtree(r) or dist(p.x, p.y, r.x, r.y) > B["gym.reach"]:
            return p.say("감나무 곁에서 꺾자.") or True
        if not p.add(SCION, 1):
            return p.say("가방이 꽉 찼다.") or True
        p.say("감나무에서 눈이 통통한 가지 하나를 꺾었다. 마르기 전에 고욤나무에 붙이자.", "good")
        return True

    def _cmd_gym_graft(self, p, msg):
        s = self._gym_home(p)
        if s is None or s.inv.get(K_TREE) is None:
            return p.say("내 집 곁 고욤나무에 붙이자.") or True
        st = self.gym_stage(s)
        if st >= 3:
            return p.say("벌써 접붙였다. 이제 자라기를 기다리자.") or True
        if st != 2:
            return p.say("고욤나무가 아직 어리거나 철이 아니다. 봄에, 뿌리가 자리 잡은 뒤 붙이자.") or True
        if not p.inv.get(SCION):
            return p.say("붙일 감나무 가지가 없다. 봄에 감나무에서 하나 꺾어 오자.") or True
        p.take(SCION)
        s.inv[K_GRAFT] = self.day_no
        self.structs_changed = True
        p.gym_grafts = getattr(p, "gym_grafts", 0) + 1
        p.say("고욤나무 밑동을 비스듬히 쪼개 감나무 가지를 꽂고, 칡껍질로 친친 감아 진흙을 발랐다. 이 나무에 감이 열리면 내 감나무다!", "good")
        self.chr_add(f"{p.name}이(가) 고욤나무에 감나무를 접붙였다")
        return True

    def _cmd_gym_harvest(self, p, msg):
        s = self._gym_home(p)
        if s is None or s.inv.get(K_GRAFT) is None:
            return p.say("접붙인 감나무가 없다.") or True
        st = self.gym_stage(s)
        if st == 5:
            return p.say("올해 감은 땄다. 꼭대기 하나는 까치밥.") or True
        if st != 4:
            return p.say("접붙인 감나무가 아직 감을 맺지 않았다. 가을을 기다리자.") or True
        got = p.add(GAM, int(B["gym.yield"]))
        if not got:
            return p.say("가방이 꽉 찼다.") or True
        s.inv[K_YEAR] = self._gym_year()
        self.structs_changed = True
        p.gym_harvests = getattr(p, "gym_harvests", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["gym.joy"])
        p.say(f"내 손으로 접붙인 감나무에서 주황 감 {got}개를 땄다! 고욤 일흔보다 낫다. 꼭대기 하나는 까치밥으로 남겼다.", "good")
        if p.gym_harvests == 1:
            self.chr_add(f"{p.name}이(가) 손수 접붙인 감나무에서 첫 감을 땄다")
        return True

    def gym_view(self, p):
        """[x, y (야생, B["gym.show"]m 안이면), 열렸나, 오늘 주웠나, 내 집 [x, y] 또는 None, 집 나무 단계, 봄인가, 접순 꺾을 감나무 [id, x, y] 또는 None]."""
        if p.bot:
            return None
        x, y = self.gym_spot()
        near = dist(x, y, p.x, p.y) <= B["gym.show"]
        home = self._gym_home(p, B["gym.show"] * 5)
        if not near and home is None:
            return None
        scion = None
        if home is not None and self.season == "봄" and self.gym_stage(home) == 2 and not p.inv.get(SCION) and hasattr(self, "_gkt_trees"):
            ts = sorted(self._gkt_trees(), key=lambda q: dist(q[1], q[2], p.x, p.y))
            if ts:
                scion = list(ts[0])
        return [x if near else None, y if near else None, 1 if self.gym_fruiting() else 0, 1 if getattr(p, "gym_day", None) == self.day_no else 0,
                [round(home.x, 1), round(home.y, 1)] if home is not None else None, self.gym_stage(home) if home is not None else 0,
                1 if self.season == "봄" else 0, scion]
