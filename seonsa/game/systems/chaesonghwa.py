"""채송화 (육백일흔일곱째 장 "채송화").

- 마을 가 볕 바른 풀밭 한 곳(chs_spot)에 채송화가 깔려 핀다. 여름 3일째~가을 3일째 까만 채송화 씨가 여문다.
  따기 (chs_pick): B["chs.r"]m 안, 하루 한 번 "채송화 씨" B["chs.n"]개.
- 장독대에 심기 (chs_plant{id}): 내 장독 B["chs.reach"]m 안에서 씨 하나를 둘레에 뿌린다 (장독 inv "채송화" = 심은 날).
  B["chs.grow"]일 지나면 여름·가을마다 장독대 둘레에 알록달록 핀다 (inv "채송화꽃" = 1, 해마다 제 씨로 다시 난다).
- 쉬파리: 여름, 뚜껑 연(jangdok "열림") 장독에 장이 익고 있으면 30초마다 B["chs.fly"] 확률로 쉬파리가 날아들어
  구더기가 슨다 → 익음 −B["chs.maggot"]. 장독대에 채송화가 피어 있으면 벌레가 덜 꼬여 안 든다.
- 채송화는 해가 나야 꽃잎을 연다. 흐리거나 비 오면, 밤이면 꼭 오므린다 (그림). 들여다보기 (chs_look, 꽃 핀 내 장독 곁,
  하루 한 번): 기쁨, 고향 그리움 −B["chs.hyang"]. 흐린 날 오므린 꽃을 보면 "비가 오려나" 귀띔.
- 기록: chs_picks, chs_plants, chs_looks, chs_maggots(구더기 슨 번).
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, MEADOW, dist

SEED, KEY, BLOOM, CROCK = "채송화 씨", "채송화", "채송화꽃", "장독"


class ChaesonghwaSystem:
    COMMANDS = {"chs_pick": ("_cmd_chs_pick", True), "chs_plant": ("_cmd_chs_plant", True), "chs_look": ("_cmd_chs_look", True)}

    def chs_spot(self):
        c = getattr(self, "_chs_cache", None)
        if c is not None:
            return c
        avoid = []
        for f in ("hlm_spot", "jdr_field", "gjc_spot", "ekg_spot", "kwr_spot", "kmj_spot", "ckk_spot", "sso_spot",
                  "mgw_spot", "omj_spot", "bcj_spot", "ppk_spot", "tjj_spot"):
            try:
                v = getattr(self, f)()
                avoid.append((v[0], v[1]))
            except Exception:
                pass
        best, best_n = None, -1
        for k in range(200):
            h = zlib.crc32(f"chs:{k}".encode())
            a = math.radians(h % 360)
            r = B["chs.near"] + (h >> 9) % max(1, int(B["chs.far"] - B["chs.near"]))
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if self.cell(x, y) != MEADOW or any(dist(x, y, ax, ay) < 25 for ax, ay in avoid):
                continue
            if self.res_near(x, y, 6, "tree", need_amt=False):
                continue
            n = sum(1 for dx in (-3, 0, 3) for dy in (-3, 0, 3) if self.cell(x + dx, y + dy) == MEADOW)
            if n > best_n:
                best, best_n = (round(x, 1), round(y, 1)), n
                if n == 9:
                    break
        self._chs_cache = best or (round(CAMP[0] + B["chs.near"], 1), round(CAMP[1] + 5, 1))
        return self._chs_cache

    def chs_seedtime(self):
        d = (self.day_no - 1) % 6
        return (self.season == "여름" and d >= 2) or (self.season == "가을" and d <= 2)

    def chs_season(self):
        return self.season in ("여름", "가을")

    def chs_open(self):
        """해가 나야 꽃잎을 연다."""
        return self.weather not in ("cloudy", "rain", "storm") and self.dark <= 0.4

    def chs_bloom(self, s):
        return bool(s and s.kind == CROCK and s.inv.get(BLOOM))

    def _step_chaesonghwa(self, dt):
        self._chs_acc = getattr(self, "_chs_acc", 0.0) + dt
        if self._chs_acc < 30.0:
            return
        self._chs_acc = 0.0
        on = self.chs_season()
        for s in self.structs.values():
            if s.kind != CROCK:
                continue
            d0 = s.inv.get(KEY)
            want = 1 if d0 is not None and on and self.day_no - d0 >= B["chs.grow"] else 0
            if want != (1 if s.inv.get(BLOOM) else 0):
                if want:
                    s.inv[BLOOM] = 1
                else:
                    s.inv.pop(BLOOM, None)
                self.structs_changed = True
            if self.season != "여름" or not s.inv.get("열림") or not s.inv.get("메주") or s.inv.get("익음", 0) <= 0:
                continue
            if want or self.rng.random() >= B["chs.fly"]:
                continue
            s.inv["익음"] = max(0.0, s.inv.get("익음", 0) - B["chs.maggot"])
            self.structs_changed = True
            o = self.people.get(getattr(s, "brewer", None) or s.owner)
            if o:
                o.chs_maggots = getattr(o, "chs_maggots", 0) + 1
                if o.active and not o.bot:
                    o.out.append({"k": "warn", "m": "뚜껑 연 장독에 쉬파리가 날아들어 구더기가 슬었다! 걷어 냈지만 장 맛이 덜해졌다. "
                                  "장독대 둘레에 채송화를 심으면 벌레가 덜 꼬인다던데.", "x": s.x, "y": s.y})

    def _chs_crock(self, p, sid=None, planted=False):
        best = None
        for s in self.structs.values():
            if s.kind != CROCK or s.owner != p.id or (KEY in s.inv) != planted:
                continue
            if sid is not None and s.id != sid:
                continue
            d = dist(s.x, s.y, p.x, p.y)
            if d <= B["chs.reach"] and (best is None or d < best[0]):
                best = (d, s)
        return best[1] if best else None

    def _cmd_chs_pick(self, p, msg):
        if not self.chs_seedtime():
            return p.say("채송화 씨는 한여름부터 첫가을까지 여문다.") or True
        x, y = self.chs_spot()
        if dist(x, y, p.x, p.y) > B["chs.r"]:
            return p.say("채송화 깔린 볕 바른 풀밭으로 가자.") or True
        if getattr(p, "chs_pick_day", None) == self.day_no:
            return p.say("오늘은 씨를 받았다. 남은 건 내년 꽃 몫이다.") or True
        n = int(B["chs.n"])
        if not p.add(SEED, n):
            return p.say("가방이 꽉 찼다.") or True
        p.chs_pick_day = self.day_no
        p.chs_picks = getattr(p, "chs_picks", 0) + 1
        p.out.append({"k": "got", "m": f"+채송화 씨 {n}", "item": SEED})
        p.say("통통한 채송화 씨 주머니를 손톱으로 톡 터뜨리니 깨알 같은 까만 씨가 쏟아진다. 장독대에 뿌리면 좋겠다.", "good")
        return True

    def _cmd_chs_plant(self, p, msg):
        if not p.has(SEED):
            return p.say("채송화 씨가 없다.") or True
        s = self._chs_crock(p, msg.get("id"))
        if not s:
            return p.say("채송화 안 심은 내 장독 곁으로 가자.") or True
        p.take(SEED, 1)
        s.inv[KEY] = self.day_no
        self.structs_changed = True
        p.chs_plants = getattr(p, "chs_plants", 0) + 1
        p.say(f"장독 둘레 받침돌 틈에 채송화 씨를 솔솔 뿌렸다. {int(B['chs.grow'])}날쯤 지나면 알록달록 피겠지. 벌레도 덜 꼬인다더라.", "good")
        if p.chs_plants == 1:
            self.chr_add(f"{p.name}이(가) 장독대 둘레에 채송화를 심었다")
        return True

    def _cmd_chs_look(self, p, msg):
        s = None
        for x in self.structs.values():
            if self.chs_bloom(x) and dist(x.x, x.y, p.x, p.y) <= B["chs.reach"]:
                s = x
                break
        if not s:
            return p.say("채송화 핀 장독대 곁으로 가자.") or True
        if getattr(p, "chs_look_day", None) == self.day_no:
            return p.say("오늘은 실컷 봤다.") or True
        p.chs_look_day = self.day_no
        p.chs_looks = getattr(p, "chs_looks", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["chs.joy"])
        if hasattr(self, "_hyang_add"):
            self._hyang_add(p, -B["chs.hyang"])
        if self.chs_open():
            p.say("빨강·노랑·분홍 채송화가 장독대 둘레에 다닥다닥 피었다. 할머니 집 장독대가 꼭 이랬다.", "good")
        elif self.weather == "cloudy":
            p.say("채송화가 꽃잎을 꼭 오므렸다. 해가 숨었으니... 비가 오려나. 장독 뚜껑부터 덮자.", "info")
        else:
            p.say("채송화가 꽃잎을 꼭 오므리고 잠들었다. 해가 나면 다시 활짝 열겠지.", "good")
        return True

    def chs_view(self, p):
        """[자리 x, y, 씨 여무나, 곁인가, 오늘 땄나, 심을 장독 id|null, 볼 꽃 장독 id|null, 꽃 열렸나]."""
        if p.bot:
            return None
        x, y = self.chs_spot()
        plant = self._chs_crock(p) if p.has(SEED) else None
        look = None
        if getattr(p, "chs_look_day", None) != self.day_no:
            look = next((s for s in self.structs.values() if self.chs_bloom(s) and dist(s.x, s.y, p.x, p.y) <= B["chs.reach"]), None)
        lure = self.chs_seedtime() and any(s.kind == CROCK and s.owner == p.id and KEY not in s.inv for s in self.structs.values())
        if dist(x, y, p.x, p.y) > B["chs.show"] and not plant and not look and not lure:   # 채송화 안 심은 내 장독이 있으면 멀리서도 알려 준다
            return None
        return [x, y, 1 if self.chs_seedtime() else 0, 1 if dist(x, y, p.x, p.y) <= B["chs.r"] else 0,
                1 if getattr(p, "chs_pick_day", None) == self.day_no else 0, plant.id if plant else None,
                look.id if look else None, 1 if self.chs_open() else 0]
