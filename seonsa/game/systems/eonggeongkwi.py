"""엉겅퀴 (육백마흔여덟째 장 "엉겅퀴").

- 마을 둘레 풀밭 한 곳(ekg_spot, 할미꽃·종다리·구절초 풀밭과 25m 떨어진 곳)에 엉겅퀴 무리가 있다.
  여름엔 가시 돋친 잎 위로 보랏빛 꽃이 피고, 가을엔 꽃이 하얀 갓털이 되어 바람에 날린다.
- 잎 따기 (ekg_pick): 여름·가을 무리 B["ekg.r"]m 안, 하루 한 번 "엉겅퀴 잎" B["ekg.n"]장.
  돌날·털장갑·매 장갑 없이 맨손이면 가시에 찔린다 (체력 −B["ekg.prick"]).
- 엉겅퀴 잎을 찧어 상처에 붙이면 피가 멎는다 (items._use → ekg_use):
  체력이 100보다 적을 때 체력 +B["ekg.hp"], B["ekg.cool"]초에 한 번.
  처음 붙인 사람은 "피 멎는 풀"을 안다 (ekg_heals).
- 가을 갓털 불기 (ekg_blow): 무리 곁에서 하루 한 번 후— 불면 갓털이 날아간다. 기쁨, 외로움 −B["ekg.ease"].
  곁(B["ekg.pair"]m) 아는 이웃이 있으면 같이 불며 정 +1.
- 기록: ekg_picks, ekg_heals, ekg_blows.
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, MEADOW, dist

LEAF = "엉겅퀴 잎"
SAFE = ("돌날", "털장갑", "매 장갑")


class EonggeongkwiSystem:
    COMMANDS = {"ekg_pick": ("_cmd_ekg_pick", True), "ekg_blow": ("_cmd_ekg_blow", True)}

    def ekg_spot(self):
        c = getattr(self, "_ekg_cache", None)
        if c is not None:
            return c
        avoid = []
        for f in ("hlm_spot", "jdr_field", "gjc_spot"):
            if hasattr(self, f):
                v = getattr(self, f)()
                avoid.append((v[0], v[1]))
        best, best_n = None, -1
        for k in range(200):
            h = zlib.crc32(f"ekg:{k}".encode())
            a = math.radians(h % 360)
            r = B["ekg.near"] + (h >> 9) % max(1, int(B["ekg.far"] - B["ekg.near"]))
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if self.cell(x, y) != MEADOW or any(dist(x, y, ax, ay) < 25 for ax, ay in avoid):
                continue
            n = sum(1 for dx in (-4, 0, 4) for dy in (-4, 0, 4) if self.cell(x + dx, y + dy) == MEADOW)
            if n > best_n:
                best, best_n = (round(x, 1), round(y, 1)), n
                if n == 9:
                    break
        self._ekg_cache = best or (round(CAMP[0] + B["ekg.near"], 1), round(CAMP[1], 1))
        return self._ekg_cache

    def ekg_stage(self):
        """0 없음, 1 꽃(여름), 2 갓털(가을)."""
        return {"여름": 1, "가을": 2}.get(self.season, 0)

    def _ekg_near(self, p):
        x, y = self.ekg_spot()
        return dist(x, y, p.x, p.y) <= B["ekg.r"]

    def _cmd_ekg_pick(self, p, msg):
        if not self.ekg_stage():
            return p.say("엉겅퀴는 여름·가을에 잎이 억세다. 지금은 시들었다.") or True
        if not self._ekg_near(p):
            return p.say("엉겅퀴 무리 곁으로 가자.") or True
        if getattr(p, "ekg_day", None) == self.day_no:
            return p.say("오늘은 딸 만큼 땄다. 내일 또 따자.") or True
        p.ekg_day = self.day_no
        n = int(B["ekg.n"])
        p.add(LEAF, n)
        p.ekg_picks = getattr(p, "ekg_picks", 0) + 1
        if any(p.inv.get(k) for k in SAFE):
            p.say(f"가시 돋친 엉겅퀴 잎을 {n}장 조심조심 땄다. 찧어 상처에 붙이면 피가 멎는다던데.", "good")
        else:
            p.hp = max(1.0, p.hp - B["ekg.prick"])
            p.say(f"아얏! 맨손으로 잡았다가 가시에 찔렸다. 그래도 엉겅퀴 잎 {n}장. 돌날로 베면 덜 찔리겠다.", "warn")
        if p.ekg_picks == 1:
            self.chr_add(f"{p.name}이(가) 풀밭에서 엉겅퀴 잎을 땄다")
        return True

    def ekg_use(self, p):
        if p.hp >= 100:
            return p.say("다친 데가 없다. 엉겅퀴 잎은 아껴 두자.")
        if self.t - getattr(p, "ekg_t", -1e9) < B["ekg.cool"]:
            return p.say("방금 붙인 잎이 아직 상처를 덮고 있다.")
        p.take(LEAF, 1)
        p.ekg_t = self.t
        p.hp = min(100.0, p.hp + B["ekg.hp"])
        p.ekg_heals = getattr(p, "ekg_heals", 0) + 1
        p.say("엉겅퀴 잎을 돌로 짓찧어 상처에 꾹 붙였다. 쓰라리더니 피가 멎는다.", "good")
        if p.ekg_heals == 1:
            self.chr_add(f"{p.name}이(가) 엉겅퀴가 피 멎는 풀인 걸 알아냈다")

    def _ekg_mate(self, p):
        best = None
        for o in self.people.values():
            if o is p or not o.bot or not o.alive or not o.active or o.id not in p.known:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d <= B["ekg.pair"] and (best is None or d < best[0]):
                best = (d, o)
        return best[1] if best else None

    def _cmd_ekg_blow(self, p, msg):
        if self.ekg_stage() != 2:
            return p.say("엉겅퀴 갓털은 가을에 생긴다.") or True
        if not self._ekg_near(p):
            return p.say("엉겅퀴 무리 곁으로 가자.") or True
        if getattr(p, "ekg_blow_day", None) == self.day_no:
            return p.say("오늘은 실컷 불었다.") or True
        p.ekg_blow_day = self.day_no
        p.ekg_blow_t = self.t
        p.ekg_blows = getattr(p, "ekg_blows", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["ekg.joy"])
        if hasattr(self, "lonely_ease"):
            self.lonely_ease(p, B["ekg.ease"])
        o = self._ekg_mate(p)
        if o:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            if hasattr(self, "lonely_ease"):
                self.lonely_ease(o, B["ekg.ease"])
            o.say("후— 누가 더 멀리 날리나 해 보자!")
            p.say(f"{o.name}와(과) 나란히 엉겅퀴 갓털을 후— 불었다. 하얀 솜털이 하늘로 둥둥 떠간다.", "good")
        else:
            p.say("엉겅퀴 갓털을 후— 불었다. 하얀 솜털이 바람을 타고 둥둥 떠간다.", "good")
        return True

    def ekg_view(self, p):
        """[x, y, 철(1 꽃·2 갓털), 곁, 오늘 땄나, 오늘 불었나, 막 불었나] — B["ekg.show"]m 안."""
        st = self.ekg_stage()
        if p.bot or not st:
            return None
        x, y = self.ekg_spot()
        if dist(x, y, p.x, p.y) > B["ekg.show"]:
            return None
        return [x, y, st, 1 if self._ekg_near(p) else 0,
                1 if getattr(p, "ekg_day", None) == self.day_no else 0,
                1 if getattr(p, "ekg_blow_day", None) == self.day_no else 0,
                1 if self.t - getattr(p, "ekg_blow_t", -99.0) < 6.0 else 0]
