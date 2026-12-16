"""까마중 (육백예순째 장 "까마중").

- 마을 가 풀밭 한 곳(kmj_spot, 앞 장 풀밭들과 25m 떨어진 곳)에 까마중 덤불이 있다.
  늦여름부터 첫가을까지 작은 열매가 송이송이 달리는데, 까맣게 익은 것만 달고 풋것(초록)은 독이 있다.
- 익은 몫(kmj_ratio): 여름 3·4·5·6일째 0.2·0.45·0.7·0.9, 가을 1·2·3일째 1.0·0.8·0.5, 그 밖엔 없음.
- 따기 (kmj_pick): 덤불 B["kmj.r"]m 안, 하루 한 번 B["kmj.n"]알 — 익은 몫만큼 "까마중", 나머지는 "풋까마중".
  일찍 따면 풋것이 잔뜩 섞인다. 기다릴수록 까만 것이 는다.
- 까마중을 먹으면(items 먹은 뒤 kmj_ate) 달큰하다. 혀가 보랏빛으로 물들어(B["kmj.tongue"]초)
  곁(B["kmj.pair"]m) 아는 봇이 하루 한 번 놀리며 웃고 정이 든다. 풋까마중은 먹으면 배탈이 잘 난다(items.json sick_chance).
- 기록: kmj_picks, kmj_eaten, kmj_green.
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, MEADOW, dist

RIPE, GREEN = "까마중", "풋까마중"
RATIO = {"여름": (0.0, 0.0, 0.2, 0.45, 0.7, 0.9), "가을": (1.0, 0.8, 0.5, 0.0, 0.0, 0.0)}


class KamajungSystem:
    COMMANDS = {"kmj_pick": ("_cmd_kmj_pick", True)}

    def kmj_spot(self):
        c = getattr(self, "_kmj_cache", None)
        if c is not None:
            return c
        avoid = []
        for f in ("hlm_spot", "jdr_field", "gjc_spot", "ekg_spot", "kwr_spot"):
            try:
                v = getattr(self, f)()
                avoid.append((v[0], v[1]))
            except Exception:
                pass
        best, best_n = None, -1
        for k in range(200):
            h = zlib.crc32(f"kmj:{k}".encode())
            a = math.radians(h % 360)
            r = B["kmj.near"] + (h >> 9) % max(1, int(B["kmj.far"] - B["kmj.near"]))
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if self.cell(x, y) != MEADOW or any(dist(x, y, ax, ay) < 25 for ax, ay in avoid):
                continue
            n = sum(1 for dx in (-3, 0, 3) for dy in (-3, 0, 3) if self.cell(x + dx, y + dy) == MEADOW)
            if n > best_n:
                best, best_n = (round(x, 1), round(y, 1)), n
                if n == 9:
                    break
        self._kmj_cache = best or (round(CAMP[0], 1), round(CAMP[1] + B["kmj.near"], 1))
        return self._kmj_cache

    def kmj_ratio(self):
        t = RATIO.get(self.season)
        if not t:
            return 0.0
        return t[(self.day_no - 1) % 6]

    def kmj_stage(self):
        """0 없음, 1 꽃·풋열매만(여름 1·2일째), 2 열매 달림."""
        if self.kmj_ratio() > 0:
            return 2
        return 1 if self.season == "여름" else 0

    def _kmj_near(self, p):
        x, y = self.kmj_spot()
        return dist(x, y, p.x, p.y) <= B["kmj.r"]

    def _cmd_kmj_pick(self, p, msg):
        st = self.kmj_stage()
        if st == 1:
            return p.say("까마중이 하얀 꽃을 달고 풋열매만 맺었다. 며칠 지나 까맣게 익으면 따자.") or True
        if not st:
            return p.say("까마중은 늦여름부터 첫가을까지 까맣게 익는다.") or True
        if not self._kmj_near(p):
            return p.say("까마중 덤불 곁으로 가자.") or True
        if getattr(p, "kmj_day", None) == self.day_no:
            return p.say("오늘은 딸 만큼 땄다. 내일 또 익는다.") or True
        n = int(B["kmj.n"])
        ripe = int(round(n * self.kmj_ratio()))
        green = n - ripe
        got = p.add(RIPE, ripe) if ripe else 0
        if green:
            p.add(GREEN, green)
        p.kmj_day = self.day_no
        p.kmj_picks = getattr(p, "kmj_picks", 0) + 1
        p.kmj_green = getattr(p, "kmj_green", 0) + green
        if not green:
            p.say(f"송이송이 까맣게 익은 까마중 {got}알을 땄다. 손끝이 보랏빛으로 물든다.", "good")
        elif ripe:
            p.say(f"까마중 {ripe}알, 풋까마중 {green}알을 땄다. 초록 풋것은 독이 있어 먹으면 배탈이 난다. 며칠 기다리면 더 까맣게 익는다.", "warn")
        else:
            p.say(f"서둘렀다. 죄다 초록 풋까마중 {green}알이다. 이건 먹으면 탈이 난다.", "warn")
        if p.kmj_picks == 1:
            self.chr_add(f"{p.name}이(가) 마을 가에서 까마중을 땄다")
        return True

    def _kmj_mate(self, p):
        best = None
        for o in self.people.values():
            if o is p or not o.bot or not o.alive or not o.active or o.id not in p.known:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d <= B["kmj.pair"] and (best is None or d < best[0]):
                best = (d, o)
        return best[1] if best else None

    def kmj_ate(self, p, item):
        """items 먹은 뒤 훅."""
        if item != RIPE:
            return
        p.kmj_eaten = getattr(p, "kmj_eaten", 0) + 1
        p.kmj_tongue_until = self.t + B["kmj.tongue"]
        if p.kmj_eaten == 1:
            p.say("톡 터지며 달큰한 즙이 퍼진다. 어릴 때 시골 길가에서 따 먹던 그 맛이다. 혀가 보랏빛으로 물들었겠지.", "good")
        o = self._kmj_mate(p)
        if o and getattr(o, "kmj_with", None) != (p.id, self.day_no):
            o.kmj_with = (p.id, self.day_no)
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            if hasattr(self, "lonely_ease"):
                self.lonely_ease(o, B["kmj.ease"])
            if hasattr(self, "lonely_ease"):
                self.lonely_ease(p, B["kmj.ease"])
            o.say("푸하하, 혀가 시퍼렇다! 까마중 먹었구나. 나도 하나만 줘 봐.")

    def kmj_view(self, p):
        """[덤불 x, y, 철(1 꽃·2 열매), 곁인가, 오늘 땄나, 익은 몫 %, 혀 물듦] — B["kmj.show"]m 안."""
        if p.bot:
            return None
        st = self.kmj_stage()
        if not st:
            return None
        x, y = self.kmj_spot()
        if dist(x, y, p.x, p.y) > B["kmj.show"]:
            return None
        return [x, y, st, 1 if self._kmj_near(p) else 0, 1 if getattr(p, "kmj_day", None) == self.day_no else 0,
                int(round(self.kmj_ratio() * 100)), 1 if self.t < getattr(p, "kmj_tongue_until", 0.0) else 0]
