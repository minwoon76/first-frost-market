"""물떼새 (칠백스물셋째 장 "물떼새").

- 봄 B["mtd.from"]일째~여름 B["mtd.to"]일째, 강가 자갈밭(mtd_spot)에 꼬마물떼새가 알을 품는다. 둥지는 자갈 사이 오목한 자리에
  자갈 무늬 알 넷 — 곁에 가지 않으면 안 보인다.
- B["mtd.alarm"]m 안으로 다가가면 어미가 둥지에서 포르르 일어나 날개 한쪽을 질질 끌며 다친 척 비틀비틀 달아난다 (의상행동).
  따라가면 어미는 늘 몇 걸음 앞에서 비틀거리며 둥지에서 멀리 꾀어낸다. 둥지에서 B["mtd.lead"]m 넘게 꾀이면 어미가 멀쩡히 날아올라
  "삐삐—" 비웃듯 운다: 속았다 (mtd_fooled). 어미는 B["mtd.back"]초 뒤 둥지로 돌아온다.
- 어미가 일어난 자리를 잘 봐 두었다가 곁(B["mtd.find_r"]m)에서 자갈밭을 살피면(mtd_find) 둥지를 찾는다 (해마다 한 번 기록).
  · 알을 줍거나(mtd_take: 물떼새 알 B["mtd.eggs"]) — 어미가 그해엔 다시 안 품는다.
  · 그냥 두고 B["mtd.watch"]m 밖으로 물러나 B["mtd.still"]초 꼼짝 않으면 어미가 돌아와 알을 품는 걸 본다 (mtd_watched, 기쁨).
  두고 간 알은 여름 B["mtd.to"]일째 지나 깨어 새끼가 자갈밭을 종종 뛴다.
- 기록: mtd_fooled, mtd_found, mtd_taken, mtd_watched, mtd_year(찾은 해).
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, WRECK, dist, river_w, river_x

EGG = "물떼새 알"


class MulttesaeSystem:
    COMMANDS = {"mtd_find": ("_cmd_mtd_find", True), "mtd_take": ("_cmd_mtd_take", True)}

    def _mtd_year(self):
        return (self.day_no - 1) // 24

    def mtd_spot(self):
        c = getattr(self, "_mtd_cache", None)
        if c is not None:
            return c
        avoid = []
        for f in ("dnm_spot", "umn_spot", "chp_spot", "gym_spot", "mdm_spot", "wcr_spot", "dld_spot", "omj_spot", "ckk_spot", "sso_spot", "bcj_spot"):
            try:
                v = getattr(self, f)()
                avoid.append((float(v[0]), float(v[1])))
            except Exception:
                pass
        side = 1 if CAMP[0] >= river_x(CAMP[1]) else -1
        best = None
        for k in range(600):
            h = zlib.crc32(f"mtd:{k}".encode())
            y = CAMP[1] + ((h % 180) - 90)
            x = river_x(y) + side * (river_w(y) / 2 + 1.5 + (h >> 8) % 3)
            if dist(x, y, WRECK[0], WRECK[1]) < 30 or dist(x, y, CAMP[0], CAMP[1]) < 30 or any(dist(x, y, ax, ay) < 18 for ax, ay in avoid):
                continue
            best = (round(x, 1), round(y, 1))
            break
        self._mtd_cache = best or (round(river_x(CAMP[1] - 50) + side * (river_w(CAMP[1] - 50) / 2 + 2), 1), round(CAMP[1] - 50, 1))
        return self._mtd_cache

    def mtd_season(self):
        d = self.season_day()[0]
        return (self.season == "봄" and d >= int(B["mtd.from"])) or (self.season == "여름" and d <= int(B["mtd.to"]))

    def _mtd_nest_on(self):
        """어미가 품는 둥지가 있나 (올해 알을 안 주웠고 철이 맞나)."""
        return self.mtd_season() and getattr(self, "mtd_robbed", -1) != self._mtd_year()

    def _step_multtesae(self, dt):
        if not self._mtd_nest_on():
            return
        nx, ny = self.mtd_spot()
        for p in self.people.values():
            if p.bot or not p.alive:
                continue
            lure = getattr(p, "mtd_lure", None)
            d = dist(p.x, p.y, nx, ny)
            if lure is None:
                if self.t < getattr(p, "_mtd_back", 0.0) or getattr(p, "mtd_year", None) == self._mtd_year() and getattr(p, "_mtd_known", False):
                    pass
                elif d <= B["mtd.alarm"] and d > B["mtd.find_r"]:
                    a = math.atan2(ny - p.y, nx - p.x)   # 나를 등지고 둥지 너머로
                    p.mtd_lure = [round(nx + math.cos(a) * 1.5, 2), round(ny + math.sin(a) * 1.5, 2), self.t]
                    p.say("자갈밭에서 작은 새가 포르르 일어났다! 날개 한쪽을 질질 끌며 비틀비틀... 다쳤나? 어미가 일어난 자리를 잘 봐 두자.", "info")
                self._mtd_watch(p, d, dt)
                continue
            bx, by = lure[0], lure[1]
            db = dist(p.x, p.y, bx, by)
            if dist(bx, by, nx, ny) > B["mtd.lead"]:
                p.mtd_lure = None
                p._mtd_back = self.t + B["mtd.back"]
                p.mtd_fooled = getattr(p, "mtd_fooled", 0) + 1
                p.say("다친 줄 알았던 새가 멀쩡히 날아올라 \"삐삐삐—\" 운다. 속았다! 둥지에서 멀리 꾀어낸 것이다. 어미가 일어난 자리로 돌아가 보자.", "warn")
                continue
            if db < B["mtd.keep"]:   # 쫓아오면 몇 걸음 앞으로 비틀비틀
                a = math.atan2(by - p.y, bx - p.x)
                step = min(B["mtd.speed"] * dt, B["mtd.keep"] - db + 0.5)
                lure[0], lure[1] = round(bx + math.cos(a) * step, 2), round(by + math.sin(a) * step, 2)
            elif d > B["mtd.alarm"] * 1.5 and db > B["mtd.keep"] * 2.5:   # 따라오지 않으면 둥지로 살그머니
                p.mtd_lure = None
                p._mtd_back = self.t + B["mtd.back"] * 0.5

    def _mtd_watch(self, p, d, dt):
        if not getattr(p, "_mtd_known", False) or getattr(p, "_mtd_watched_y", None) == self._mtd_year():
            return
        last = getattr(p, "_mtd_last", None)
        moved = last is None or dist(p.x, p.y, last[0], last[1]) > 0.15
        since = self.t if moved else last[2]
        p._mtd_last = (p.x, p.y, since)
        if d >= B["mtd.watch"] and d <= B["mtd.watch"] * 2.5 and self.t - since >= B["mtd.still"]:
            p._mtd_watched_y = self._mtd_year()
            p.mtd_watched = getattr(p, "mtd_watched", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["mtd.joy"])
            p.say("꼼짝 않고 지켜보니, 어미 물떼새가 종종걸음으로 둥지로 돌아와 알 위에 살포시 앉는다. 다친 척은 다 연극이었구나. 마음이 따뜻해진다.", "good")

    def _cmd_mtd_find(self, p, msg):
        if not self._mtd_nest_on():
            return p.say("자갈뿐이다.") or True
        nx, ny = self.mtd_spot()
        if dist(p.x, p.y, nx, ny) > B["mtd.find_r"]:
            return p.say("자갈뿐이다. 어미가 일어난 자리를 더 잘 살펴보자.") or True
        p.mtd_lure = None
        p._mtd_known = True
        if getattr(p, "mtd_year", None) != self._mtd_year():
            p.mtd_year = self._mtd_year()
            p.mtd_found = getattr(p, "mtd_found", 0) + 1
        p.say("발치를 자세히 보니 자갈 사이 오목한 자리에 자갈 무늬 알 넷이 오종종하다! 하마터면 밟을 뻔했다. 주울까, 물러나 지켜볼까?", "good")
        return True

    def _cmd_mtd_take(self, p, msg):
        nx, ny = self.mtd_spot()
        if not self._mtd_nest_on() or not getattr(p, "_mtd_known", False) or dist(p.x, p.y, nx, ny) > B["mtd.find_r"]:
            return p.say("둥지 곁으로 가자.") or True
        got = p.add(EGG, int(B["mtd.eggs"]))
        self.mtd_robbed = self._mtd_year()
        p.mtd_taken = getattr(p, "mtd_taken", 0) + 1
        p.mtd_lure = None
        p.say(f"물떼새 알 {got}개를 주웠다. 어미가 멀리서 \"삐— 삐—\" 애타게 운다...", "warn")
        return True

    def mtd_view(self, p):
        """[둥지 x, y (알 때만), 어미 [x, y] 또는 None, 둥지 찾았나, 새끼 났나, 지켜봤나]."""
        if p.bot:
            return None
        nx, ny = self.mtd_spot()
        d = dist(p.x, p.y, nx, ny)
        hatched = self.season == "여름" and self.season_day()[0] > int(B["mtd.to"]) and self.season_day()[0] <= int(B["mtd.to"]) + 2 and getattr(self, "mtd_robbed", -1) != self._mtd_year()
        if d > B["mtd.show"] or not (self._mtd_nest_on() or hatched):
            return None
        lure = getattr(p, "mtd_lure", None)
        known = bool(getattr(p, "_mtd_known", False)) and self._mtd_nest_on()
        return [nx, ny, [lure[0], lure[1]] if lure else None, 1 if known else 0, 1 if hatched else 0,
                1 if getattr(p, "_mtd_watched_y", None) == self._mtd_year() else 0]
