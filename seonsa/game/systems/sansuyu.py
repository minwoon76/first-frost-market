"""산수유 (육백예순다섯째 장 "산수유").

- 마을 가 풀밭 한 곳(sso_spot, 앞 장 풀밭들과 25m 떨어진 곳)에 늙은 산수유나무가 한 그루 서 있다.
- 봄 1·2·3일째, 잎보다 먼저 노란 좁쌀 같은 꽃이 나무를 뒤덮는다. 들에서 가장 먼저 피는 꽃이다.
  꽃 보기 (sso_look): 나무 B["sso.r"]m 안, 하루 한 번. 기쁨, 고향 그리움 −B["sso.hyang"] (그해 첫 꽃은 B["sso.first"]배).
- 가을 3일째부터 겨울 3일째까지 빨간 열매가 달린다. 그 뒤로는 새들이 다 따 먹는다.
  따기 (sso_pick): 나무 B["sso.r"]m 안, 하루 한 번 "산수유" B["sso.n"]알. 서리 맞은 겨울 열매는 B["sso.frost"]알 더.
- 씨 빼기 (sso_seed): 산수유 3알을 앞니로 하나하나 씨를 발라 "산수유 과육" 1. 시고 떫어 B["sso.sour"] 확률로
  이가 시큰해 얼굴을 찡그린다(sso_sour). 날로 먹은 산수유는 시기만 하다(items).
- 산수유 차 (레시피: 산수유 과육 1, 토기, 불): 마시면(sso_ate) B["sso.days"]일 동안 몸이 덥혀져
  추위로 고뿔 걸릴 확률이 B["sso.guard"]배가 된다 (sickness → sso_guard, 김치와 곱해진다).
- 기록: sso_looks, sso_picks, sso_seeds, sso_sour, sso_cups.
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, CYCLE, MEADOW, dist

BERRY, FLESH, TEA = "산수유", "산수유 과육", "산수유 차"


class SansuyuSystem:
    COMMANDS = {"sso_look": ("_cmd_sso_look", True), "sso_pick": ("_cmd_sso_pick", True),
                "sso_seed": ("_cmd_sso_seed", True)}

    def sso_spot(self):
        c = getattr(self, "_sso_cache", None)
        if c is not None:
            return c
        avoid = []
        for f in ("hlm_spot", "jdr_field", "gjc_spot", "ekg_spot", "kwr_spot", "kmj_spot", "ckk_spot"):
            try:
                v = getattr(self, f)()
                avoid.append((v[0], v[1]))
            except Exception:
                pass
        best, best_n = None, -1
        for k in range(200):
            h = zlib.crc32(f"sso:{k}".encode())
            a = math.radians(h % 360)
            r = B["sso.near"] + (h >> 9) % max(1, int(B["sso.far"] - B["sso.near"]))
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if self.cell(x, y) != MEADOW or any(dist(x, y, ax, ay) < 25 for ax, ay in avoid):
                continue
            n = sum(1 for dx in (-3, 0, 3) for dy in (-3, 0, 3) if self.cell(x + dx, y + dy) == MEADOW)
            if n > best_n:
                best, best_n = (round(x, 1), round(y, 1)), n
                if n == 9:
                    break
        self._sso_cache = best or (round(CAMP[0] + B["sso.near"], 1), round(CAMP[1], 1))
        return self._sso_cache

    def sso_stage(self):
        """0 맨가지, 1 노란 꽃, 2 잎·풋열매, 3 빨간 열매(가을), 4 서리 맞은 빨간 열매(겨울)."""
        d = (self.day_no - 1) % 6
        s = self.season
        if s == "봄":
            return 1 if d < 3 else 2
        if s == "여름":
            return 2
        if s == "가을":
            return 3 if d >= 2 else 2
        if s == "겨울":
            return 4 if d < 3 else 0
        return 0

    def _sso_near(self, p):
        x, y = self.sso_spot()
        return dist(x, y, p.x, p.y) <= B["sso.r"]

    def _cmd_sso_look(self, p, msg):
        if self.sso_stage() != 1:
            return p.say("산수유꽃은 이른 봄, 잎보다 먼저 핀다.") or True
        if not self._sso_near(p):
            return p.say("늙은 산수유나무 곁으로 가자. 노란 꽃이 안개처럼 피었다.") or True
        if getattr(p, "sso_look_day", None) == self.day_no:
            return p.say("오늘은 실컷 봤다.") or True
        p.sso_look_day = self.day_no
        p.sso_looks = getattr(p, "sso_looks", 0) + 1
        yr = (self.day_no - 1) // 24
        first = getattr(p, "sso_look_year", None) != yr
        p.sso_look_year = yr
        p.joy = max(getattr(p, "joy", 0.0), B["sso.joy"])
        if hasattr(self, "_hyang_add"):
            self._hyang_add(p, -B["sso.hyang"] * (B["sso.first"] if first else 1.0))
        if first:
            p.say("앙상한 가지 끝마다 노란 좁쌀 같은 꽃이 터졌다. 들에서 제일 먼저 피는 꽃. 겨울이 정말 끝났구나.", "good")
            self.chr_add(f"{p.name}이(가) 마을 가 산수유나무에서 그해 첫 봄꽃을 보았다")
        else:
            p.say("노란 산수유꽃 아래 서 있으니 볕이 한결 따스하다.", "good")
        return True

    def _cmd_sso_pick(self, p, msg):
        st = self.sso_stage()
        if st not in (3, 4):
            if st == 2 and self.season == "가을":
                return p.say("열매가 아직 퍼렇다. 며칠만 더 기다리자.") or True
            return p.say("빨간 산수유 열매는 가을에 익어 첫겨울까지 달려 있다.") or True
        if not self._sso_near(p):
            return p.say("늙은 산수유나무 곁으로 가자. 빨간 열매가 조롱조롱 달렸다.") or True
        if getattr(p, "sso_pick_day", None) == self.day_no:
            return p.say("오늘은 땄다. 새들 몫도 남겨 두자.") or True
        n = int(B["sso.n"]) + (int(B["sso.frost"]) if st == 4 else 0)
        p.sso_pick_day = self.day_no
        p.sso_picks = getattr(p, "sso_picks", 0) + 1
        p.add(BERRY, n)
        if st == 4:
            p.say(f"서리 맞아 쪼글쪼글해진 산수유를 {n}알 땄다. 서리를 맞아야 단맛이 든다더니 빛깔이 더 붉다.", "good")
        else:
            p.say(f"반짝반짝 빨간 산수유를 {n}알 땄다. 한 알 깨물어 보니… 시다! 씨를 발라 말려 차로 달여야겠다.", "good")
        if p.sso_picks == 1:
            self.chr_add(f"{p.name}이(가) 산수유를 땄다")
        return True

    def _cmd_sso_seed(self, p, msg):
        if p.inv.get(BERRY, 0) < 3:
            return p.say("산수유 세 알은 있어야 씨를 바른다.") or True
        p.take(BERRY, 3)
        p.add(FLESH, 1)
        p.sso_seeds = getattr(p, "sso_seeds", 0) + 1
        h = zlib.crc32(f"sso:{p.id}:{p.sso_seeds}".encode()) % 1000 / 1000.0
        if h < B["sso.sour"]:
            p.sso_sour = getattr(p, "sso_sour", 0) + 1
            p.say("앞니로 열매를 꾹 눌러 씨를 쏙 뺐다. 으으, 이가 시큰하다! 얼굴이 절로 찡그려진다. 산수유 과육 하나.")
        else:
            p.say("앞니로 살살 깨물어 씨를 쏙쏙 발라냈다. 옛날엔 마을 처녀들이 이렇게 했다던가. 산수유 과육 하나.", "good")
        return True

    def sso_guard(self, p):
        """sickness 추위 고뿔 확률 배율."""
        return B["sso.guard"] if getattr(p, "sso_until", 0) > self.t else 1.0

    def sso_ate(self, p, item):
        """items 먹은 뒤 훅."""
        if item == TEA:
            p.sso_cups = getattr(p, "sso_cups", 0) + 1
            p.sso_until = max(getattr(p, "sso_until", 0), self.t) + B["sso.days"] * CYCLE
            p.say("새콤하고 붉은 산수유 차. 뱃속부터 뜨끈해진다. 이 겨울 고뿔쯤은 거뜬하겠다.", "good")
        elif item == BERRY and not p.bot:
            p.say("시다! 떫다! 씨까지 씹혔다. 날로 먹을 게 못 된다. 씨를 발라 차로 달이자.")

    def sso_view(self, p):
        """[x, y, 모습 0~4, 곁인가, 오늘 꽃 봤나, 오늘 땄나] — B["sso.show"]m 안."""
        if p.bot:
            return None
        x, y = self.sso_spot()
        if dist(x, y, p.x, p.y) > B["sso.show"]:
            return None
        return [x, y, self.sso_stage(), 1 if self._sso_near(p) else 0,
                1 if getattr(p, "sso_look_day", None) == self.day_no else 0,
                1 if getattr(p, "sso_pick_day", None) == self.day_no else 0]
