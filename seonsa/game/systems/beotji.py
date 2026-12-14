"""버찌 (육백예순여덟째 장 "버찌").

- 마을 가 풀밭 한 곳(bcj_spot, 앞 장 자리들과 25m 떨어진 곳)에 늙은 산벚나무가 서 있다.
  봄 4·5·6일째 연분홍 꽃이 피고 꽃잎이 눈처럼 흩날린다(꽃비). 여름 1·2·3일째 까맣게 익은 버찌가 달린다.
- 꽃비 보기 (bcj_look): 봄 꽃철, 나무 B["bcj.r"]m 안, 하루 한 번. 기쁨, 외로움 −B["bcj.ease"].
- 따기 (bcj_pick): 여름 버찌철, 나무 B["bcj.r"]m 안, 하루 한 번 "버찌" B["bcj.n"]알.
- 씨 멀리 뱉기: 버찌 한 알을 입에 넣고 숨을 크게 들이쉰 뒤(bcj_breath) 알맞은 때 "퉤!"(bcj_spit) 뱉는다.
  들이쉬고 B["bcj.peak"]초 언저리에 뱉을수록 멀리 간다(너무 빠르면 덜 모였고, 늦으면 숨이 샌다).
  거리 = B["bcj.base"] + B["bcj.gain"] × 맞춤 + 조금의 운. 걸으면서 뱉으면 절반. 내 최고 기록(bcj_best)이 남는다.
  곁(B["bcj.pair"]m)에 아는 봇이 있으면 따라 뱉어 겨룬다: 이기면 기쁨, 지면 봇이 으스댄다. 어느 쪽이든 정이 든다(하루 한 번).
- 기록: bcj_looks, bcj_picks, bcj_spits, bcj_best, bcj_wins.
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, MEADOW, dist

BERRY = "버찌"


class BeotjiSystem:
    COMMANDS = {"bcj_look": ("_cmd_bcj_look", True), "bcj_pick": ("_cmd_bcj_pick", True),
                "bcj_breath": ("_cmd_bcj_breath", True), "bcj_spit": ("_cmd_bcj_spit", True)}

    def bcj_spot(self):
        c = getattr(self, "_bcj_cache", None)
        if c is not None:
            return c
        avoid = []
        for f in ("hlm_spot", "jdr_field", "gjc_spot", "ekg_spot", "kwr_spot", "kmj_spot", "ckk_spot", "sso_spot",
                  "mgw_spot", "omj_spot"):
            try:
                v = getattr(self, f)()
                avoid.append((v[0], v[1]))
            except Exception:
                pass
        best, best_n = None, -1
        for k in range(200):
            h = zlib.crc32(f"bcj:{k}".encode())
            a = math.radians(h % 360)
            r = B["bcj.near"] + (h >> 9) % max(1, int(B["bcj.far"] - B["bcj.near"]))
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if self.cell(x, y) != MEADOW or any(dist(x, y, ax, ay) < 25 for ax, ay in avoid):
                continue
            if self.res_near(x, y, 6, "tree", need_amt=False):   # 다른 나무 그림에 가리지 않게
                continue
            n = sum(1 for dx in (-3, 0, 3) for dy in (-3, 0, 3) if self.cell(x + dx, y + dy) == MEADOW)
            if n > best_n:
                best, best_n = (round(x, 1), round(y, 1)), n
                if n == 9:
                    break
        self._bcj_cache = best or (round(CAMP[0], 1), round(CAMP[1] - B["bcj.near"], 1))
        return self._bcj_cache

    def bcj_stage(self):
        """0 잎만·맨가지, 1 꽃(봄 4~6일째), 2 버찌(여름 1~3일째)."""
        d = (self.day_no - 1) % 6
        if self.season == "봄" and d >= 3:
            return 1
        if self.season == "여름" and d <= 2:
            return 2
        return 0

    def _bcj_near(self, p):
        x, y = self.bcj_spot()
        return dist(x, y, p.x, p.y) <= B["bcj.r"]

    def _bcj_mate(self, p):
        best = None
        for o in self.people.values():
            if o is p or not o.bot or not o.alive or not o.active or o.id not in p.known:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d <= B["bcj.pair"] and (best is None or d < best[0]):
                best = (d, o)
        return best[1] if best else None

    def _cmd_bcj_look(self, p, msg):
        if self.bcj_stage() != 1:
            return p.say("산벚꽃은 늦봄에 핀다.") or True
        if not self._bcj_near(p):
            return p.say("산벚나무 아래로 가자. 꽃잎이 눈처럼 날린다.") or True
        if getattr(p, "bcj_look_day", None) == self.day_no:
            return p.say("오늘은 실컷 봤다.") or True
        p.bcj_look_day = self.day_no
        p.bcj_looks = getattr(p, "bcj_looks", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["bcj.joy"])
        if hasattr(self, "lonely_ease"):
            self.lonely_ease(p, B["bcj.ease"])
        p.say("바람이 불자 연분홍 꽃잎이 우수수 쏟아진다. 꽃비다. 어깨에 내려앉은 꽃잎 하나를 한참 들여다봤다.", "good")
        if p.bcj_looks == 1:
            self.chr_add(f"{p.name}이(가) 산벚나무 아래서 꽃비를 맞았다")
        return True

    def _cmd_bcj_pick(self, p, msg):
        if self.bcj_stage() != 2:
            return p.say("버찌는 초여름에 까맣게 익는다.") or True
        if not self._bcj_near(p):
            return p.say("산벚나무 아래로 가자. 까만 버찌가 다닥다닥 달렸다.") or True
        if getattr(p, "bcj_pick_day", None) == self.day_no:
            return p.say("오늘은 땄다. 새들 몫도 남겨 두자.") or True
        n = p.add(BERRY, int(B["bcj.n"]))
        if n <= 0:
            return p.say("짐이 꽉 찼다.") or True
        p.bcj_pick_day = self.day_no
        p.bcj_picks = getattr(p, "bcj_picks", 0) + 1
        p.say(f"까맣게 익은 버찌를 {n}알 땄다. 입술이 금세 검붉게 물든다. 씨는… 멀리 뱉어 볼까?", "good")
        if p.bcj_picks == 1:
            self.chr_add(f"{p.name}이(가) 산벚나무에서 버찌를 땄다")
        return True

    def _cmd_bcj_breath(self, p, msg):
        if not p.inv.get(BERRY):
            return p.say("입에 넣을 버찌가 없다.") or True
        p.bcj_breath_t = self.t
        p.say("버찌 한 알을 입에 쏙. 숨을 크게 들이쉰다… 흡!")
        return True

    def bcj_quality(self, p):
        """들이쉰 뒤 지난 초로 본 맞춤 0~1 (들이쉬지 않았으면 0)."""
        bt = getattr(p, "bcj_breath_t", None)
        if bt is None:
            return 0.0
        dt = self.t - bt
        if dt < 0 or dt > B["bcj.peak"] * 2.5:
            return 0.0
        return max(0.0, 1.0 - abs(dt - B["bcj.peak"]) / B["bcj.width"])

    def _bcj_roll(self, key):
        return zlib.crc32(key.encode()) % 1000 / 1000.0

    def _cmd_bcj_spit(self, p, msg):
        if not p.take(BERRY, 1):
            return p.say("뱉을 버찌 씨가 없다.") or True
        q = self.bcj_quality(p)
        p.bcj_breath_t = None
        p.bcj_spits = getattr(p, "bcj_spits", 0) + 1
        d = B["bcj.base"] + B["bcj.gain"] * q + B["bcj.luck"] * self._bcj_roll(f"bcj:{p.id}:{p.bcj_spits}")
        if abs(getattr(p, "mx", 0.0)) + abs(getattr(p, "my", 0.0)) > 0.01:
            d *= 0.5
        d = round(d, 1)
        p.bcj_last = (round(p.x + d, 1), round(p.y, 1), self.t, d)
        best = getattr(p, "bcj_best", 0.0)
        if d > best:
            p.bcj_best = d
        if q >= 0.8:
            line = f"퉤! 씨가 포물선을 그리며 {d}m 날아갔다. 숨이 딱 알맞았다!"
        elif q > 0:
            line = f"퉤! 씨가 {d}m 날아갔다."
        else:
            line = f"퉤… 숨을 제대로 못 모았다. 씨가 {d}m 앞에 톡 떨어졌다."
        if d > best and best > 0:
            line += f" 내 최고 기록이다! (전에는 {best}m)"
        p.say(line, "good" if q >= 0.8 else "")
        o = self._bcj_mate(p)
        if o:
            od = round(B["bcj.base"] + B["bcj.gain"] * (0.3 + 0.6 * self._bcj_roll(f"bcjb:{o.id}:{p.bcj_spits}"))
                       + B["bcj.luck"] * self._bcj_roll(f"bcjl:{o.id}:{p.bcj_spits}"), 1)
            if d > od:
                p.bcj_wins = getattr(p, "bcj_wins", 0) + 1
                p.joy = max(getattr(p, "joy", 0.0), B["bcj.joy"])
                o.say(f"퉤! …{od}m. 에이, 졌다! 너 씨 뱉기 장수구나.")
            else:
                o.say(f"퉤! 봐라, {od}m! 내가 이겼지? 하하하.")
            if getattr(o, "bcj_with", None) != (p.id, self.day_no):
                o.bcj_with = (p.id, self.day_no)
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
                if hasattr(self, "lonely_ease"):
                    self.lonely_ease(p, B["bcj.ease"])
        return True

    def bcj_view(self, p):
        """[x, y, 모습 0~2, 곁인가, 오늘 꽃 봤나, 오늘 땄나, 들이쉰 뒤 초(-1 아님), 최고 기록, 씨 떨어진 x, y(10초)]."""
        if p.bot:
            return None
        x, y = self.bcj_spot()
        bt = getattr(p, "bcj_breath_t", None)
        last = getattr(p, "bcj_last", None)
        if last and self.t - last[2] > 10.0:
            last = None
        if dist(x, y, p.x, p.y) > B["bcj.show"] and not p.inv.get(BERRY) and not last:
            return None
        return [x, y, self.bcj_stage(), 1 if self._bcj_near(p) else 0,
                1 if getattr(p, "bcj_look_day", None) == self.day_no else 0,
                1 if getattr(p, "bcj_pick_day", None) == self.day_no else 0,
                round(self.t - bt, 1) if bt is not None else -1, getattr(p, "bcj_best", 0.0),
                last[0] if last else None, last[1] if last else None]
