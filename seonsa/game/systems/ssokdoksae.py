"""쏙독새 (육백여든한째 장 "쏙독새").

- 여름이면 마을 가 맨땅 풀밭 한 곳(sdk_spot)에 쏙독새가 둥지도 없이 알을 낳는다. 가랑잎 빛 깃털이라 낮엔 돌멩이와 분간이 안 된다.
  여름 1~4일째 알 둘, 5~6일째 솜털 새끼 둘 (sdk_stage). 해가 지면 "쏙독쏙독쏙독" 도마질 소리처럼 운다.
- 밟지 않기: 여름에 둥지 B["sdk.step"]m 안을 **뛰어** 지나면 알을 밟아 깨뜨린다 (w.sdk_broken_year = 해, 그해엔 끝).
  걸어서는 괜찮다 — 어미가 푸드덕 날아올라 날개를 퍼덕이며 다친 척 저만치 끈다.
- 밤에 들여다보기 (sdk_look): 둥지 B["sdk.r"]m 안, 해 진 뒤, 하루 한 번. 불빛(횃불·불가)에 눈이 빨갛게 빛난다.
  기쁨, 외로움 −B["sdk.ease"]. 새끼가 깬 뒤 보면 덤 기쁨.
- 쏙독새는 밤새 날벌레를 잡아먹는다: 여름밤, 둥지가 무사하면 B["sdk.mosq_r"]m 안 모기가 ×B["sdk.mosq"] (mosquito → sdk_mosq).
- 기록: sdk_looks, sdk_broke(밟은 번).
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, CYCLE, DAY_LEN, MEADOW, WRECK, dist


class SsokdoksaeSystem:
    COMMANDS = {"sdk_look": ("_cmd_sdk_look", True)}

    def sdk_spot(self):
        c = getattr(self, "_sdk_cache", None)
        if c is not None:
            return c
        avoid = []
        for f in ("hlm_spot", "jdr_field", "gjc_spot", "ekg_spot", "kwr_spot", "kmj_spot", "ckk_spot", "sso_spot",
                  "mgw_spot", "omj_spot", "bcj_spot", "ppk_spot", "tjj_spot", "chs_spot", "prs_spot"):
            try:
                v = getattr(self, f)()
                avoid.append((v[0], v[1]))
            except Exception:
                pass
        best = None
        for k in range(200):
            h = zlib.crc32(f"sdk:{k}".encode())
            a = math.radians(h % 360)
            r = B["sdk.near"] + (h >> 9) % max(1, int(B["sdk.far"] - B["sdk.near"]))
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if self.cell(x, y) != MEADOW or any(dist(x, y, ax, ay) < 25 for ax, ay in avoid):
                continue
            if self.res_near(x, y, 5, need_amt=False):
                continue
            if any(self.cell(x + dx, y + dy) != MEADOW for dx, dy in ((-6, 0), (6, 0), (0, -6), (0, 6))):
                continue   # 철길·물가에서 떨어진 너른 풀밭
            if dist(x, y, WRECK[0], WRECK[1]) < 30:
                continue   # 지하철 칸 잔해 곁은 빼고
            best = (round(x, 1), round(y, 1))
            break
        self._sdk_cache = best or (round(CAMP[0] - B["sdk.near"], 1), round(CAMP[1] + 8, 1))
        return self._sdk_cache

    def sdk_year(self):
        return ((self.day_no - 1) // 6 + 1) // 4

    def sdk_alive(self):
        return self.season == "여름" and getattr(self, "sdk_broken_year", -1) != self.sdk_year()

    def sdk_stage(self):
        """0 없음, 1 알, 2 새끼."""
        if not self.sdk_alive():
            return 0
        return 1 if (self.day_no - 1) % 6 <= 3 else 2

    def sdk_night(self):
        return self.t % CYCLE >= DAY_LEN * 0.97

    def _step_ssokdoksae(self, dt):
        self._sdk_acc = getattr(self, "_sdk_acc", 0.0) + dt
        if self._sdk_acc < 0.5:
            return
        self._sdk_acc = 0.0
        if not self.sdk_alive():
            return
        x, y = self.sdk_spot()
        for p in self.people.values():
            if not p.alive or not p.active or p.bot or dist(p.x, p.y, x, y) > B["sdk.step"]:
                continue
            if p.run and abs(p.mx) + abs(p.my) > 0:
                self.sdk_broken_year = self.sdk_year()
                p.sdk_broke = getattr(p, "sdk_broke", 0) + 1
                p.say("발밑에서 뭔가 바삭! 돌멩이인 줄 알았던 게 쏙독새 알이었다… 어미가 하늘을 맴돌며 운다. 올여름은 끝이다.", "warn")
                return
            if getattr(p, "sdk_flush_day", None) != self.day_no:
                p.sdk_flush_day = self.day_no
                p.say("발치에서 가랑잎 같은 새가 푸드덕 날아올라 날개를 질질 끌며 다친 척한다. 쏙독새다! 발밑에 "
                      + ("알 둘이 있다. 뛰지 말고 살살 비켜 가자." if self.sdk_stage() == 1 else "솜털 새끼 둘이 납작 엎드려 있다."), "info")

    def _cmd_sdk_look(self, p, msg):
        x, y = self.sdk_spot()
        if not self.sdk_alive():
            return p.say("쏙독새는 여름에 맨땅에 알을 낳는다." if self.season != "여름" else "올여름 쏙독새 둥지는 깨졌다…") or True
        if not self.sdk_night():
            return p.say("낮엔 가랑잎인 척 꼼짝 않는다. 해가 지면 운다.") or True
        if dist(p.x, p.y, x, y) > B["sdk.r"]:
            return p.say("쏙독쏙독 소리 나는 풀밭 맨땅 쪽으로 가자. 살살.") or True
        if getattr(p, "sdk_look_day", None) == self.day_no:
            return p.say("오늘 밤은 실컷 봤다.") or True
        p.sdk_look_day = self.day_no
        p.sdk_looks = getattr(p, "sdk_looks", 0) + 1
        chick = self.sdk_stage() == 2
        p.joy = max(getattr(p, "joy", 0.0), B["sdk.joy"] * (1.5 if chick else 1.0))
        if hasattr(self, "lonely_ease"):
            self.lonely_ease(p, B["sdk.ease"])
        p.say("\"쏙독쏙독쏙독…\" 누가 밤새 도마질하는 소리. 불빛에 땅바닥 두 점이 빨갛게 빛난다 — 쏙독새 눈이다."
              + (" 어미 날개 밑에서 솜털 새끼 둘이 꼬물거린다." if chick else " 어미가 알을 품고 꼼짝 않는다."), "good")
        if p.sdk_looks == 1:
            self.chr_add(f"{p.name}이(가) 여름밤 풀밭에서 쏙독새의 빨간 눈을 보았다")
        return True

    def sdk_mosq(self, p):
        """mosquito.py: 쏙독새가 밤새 날벌레를 잡는다."""
        if not self.sdk_alive():
            return 1.0
        x, y = self.sdk_spot()
        return B["sdk.mosq"] if dist(p.x, p.y, x, y) <= B["sdk.mosq_r"] else 1.0

    def sdk_view(self, p):
        """[둥지 x, y, 모습 1 알·2 새끼, 밤인가, 곁인가, 오늘 봤나] — 여름, B["sdk.show"]m 안."""
        if p.bot:
            return None
        st = self.sdk_stage()
        if not st:
            return None
        x, y = self.sdk_spot()
        if dist(p.x, p.y, x, y) > B["sdk.show"]:
            return None
        return [x, y, st, 1 if self.sdk_night() else 0, 1 if dist(p.x, p.y, x, y) <= B["sdk.r"] else 0,
                1 if getattr(p, "sdk_look_day", None) == self.day_no else 0]
