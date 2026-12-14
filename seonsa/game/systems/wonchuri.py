"""원추리 (육백아흔여섯째 장 "원추리").

- 숲 가장자리 풀밭 한 곳(wcr_spot, 앞 장 자리들과 25m 떨어진 곳)에 원추리 무더기가 있다.
- 봄 1~3일째: 연한 새순이 올라온다. 따기 (wcr_pick, B["wcr.r"]m 안, 하루 한 번) → "원추리 순" B["wcr.n"].
  날로 먹으면 아린 독에 배탈이 날 수 있다 (items "원추리 순" sick_chance). 끓는 물에 데친 "원추리 나물"(레시피, 불)은 탈 없이 달큰하다.
  봄 4일째부터는 잎이 억세져 못 먹는다.
- 여름: 꽃대 끝에 주황 꽃이 하루 한 송이씩 피었다 진다 (하루꽃 — 날마다 핀 자리가 다르다).
  꽃 보기 (wcr_look, 하루 한 번): 근심을 잊는다 (망우초). 기쁨, 외로움 −B["wcr.ease"], 고향 그리움 −B["wcr.hyang"],
  그날 하루(B["wcr.forget"]초) 외로움이 B["wcr.lonely"]배로 더디게 쌓인다 (oeroum → wcr_lonely).
- 기록: wcr_picks, wcr_looks, wcr_ate(나물), wcr_sick.
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, DAY_LEN, CYCLE, MEADOW, dist, river_w, river_x

SHOOT, NAMUL = "원추리 순", "원추리 나물"


class WonchuriSystem:
    COMMANDS = {"wcr_pick": ("_cmd_wcr_pick", True), "wcr_look": ("_cmd_wcr_look", True)}

    def wcr_spot(self):
        c = getattr(self, "_wcr_cache", None)
        if c is not None:
            return c
        avoid = []
        for f in ("hlm_spot", "gjc_spot", "ekg_spot", "kwr_spot", "kmj_spot", "ckk_spot", "sso_spot", "mgw_spot", "omj_spot",
                  "bcj_spot", "ppk_spot", "tjj_spot", "chs_spot", "prs_spot", "sdk_spot"):
            try:
                v = getattr(self, f)()
                avoid.append((v[0], v[1]))
            except Exception:
                pass
        best, best_n = None, -1
        side = 1 if CAMP[0] >= river_x(CAMP[1]) else -1
        for k in range(240):
            h = zlib.crc32(f"wcr:{k}".encode())
            a = math.radians(h % 360)
            r = B["wcr.near"] + (h >> 9) % max(1, int(B["wcr.far"] - B["wcr.near"]))
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if self.cell(x, y) != MEADOW or any(dist(x, y, ax, ay) < 25 for ax, ay in avoid):
                continue
            if (x - river_x(y)) * side <= river_w(y) / 2 + 5:   # 강 건너는 빼고 (마을 쪽 뭍)
                continue
            n = sum(1 for dx in (-3, 0, 3) for dy in (-3, 0, 3) if self.cell(x + dx, y + dy) == MEADOW)
            if n > best_n:
                best, best_n = (round(x, 1), round(y, 1)), n
                if n == 9:
                    break
        self._wcr_cache = best or (round(CAMP[0] - B["wcr.near"], 1), round(CAMP[1], 1))
        return self._wcr_cache

    def wcr_stage(self):
        """0 없음, 1 새순(봄 1~3), 2 억센 잎(봄 4~6), 3 하루꽃(여름 낮), 4 꽃 진 저녁(여름 밤)."""
        d = (self.day_no - 1) % 6
        s = self.season
        if s == "봄":
            return 1 if d < 3 else 2
        if s == "여름":
            return 3 if self.t % CYCLE < DAY_LEN else 4
        return 0

    def wcr_flower(self):
        """오늘 핀 꽃 자리 (날마다 다른 꽃대)."""
        x, y = self.wcr_spot()
        h = zlib.crc32(f"wcrf:{self.day_no}".encode())
        a = (h % 628) / 100.0
        return (round(x + math.cos(a) * 0.9, 2), round(y + math.sin(a) * 0.6, 2))

    def _wcr_near(self, p):
        x, y = self.wcr_spot()
        return dist(x, y, p.x, p.y) <= B["wcr.r"]

    def _cmd_wcr_pick(self, p, msg):
        st = self.wcr_stage()
        if st == 2:
            return p.say("원추리 잎이 벌써 억세졌다. 새순은 봄 첫머리에만 먹는다.") or True
        if st != 1:
            return p.say("원추리 새순은 이른 봄에 올라온다.") or True
        if not self._wcr_near(p):
            return p.say("원추리 무더기 곁으로 가자.") or True
        if getattr(p, "wcr_pick_day", None) == self.day_no:
            return p.say("오늘 딸 만큼 땄다. 내일 또 올라온다.") or True
        got = p.add(SHOOT, int(B["wcr.n"]))
        if got <= 0:
            return p.say("가방이 꽉 찼다.") or True
        p.wcr_pick_day = self.day_no
        p.wcr_picks = getattr(p, "wcr_picks", 0) + 1
        p.say(f"연둣빛 원추리 새순을 {got}개 똑똑 땄다. 날로 먹으면 아리다 — 끓는 물에 데쳐 나물로 무치자.", "good")
        return True

    def _cmd_wcr_look(self, p, msg):
        st = self.wcr_stage()
        if st == 4:
            return p.say("오늘 핀 원추리꽃은 해 질 녘 벌써 오므라들었다. 내일 아침 새 꽃이 핀다.") or True
        if st != 3:
            return p.say("원추리꽃은 여름에 핀다.") or True
        if not self._wcr_near(p):
            return p.say("원추리 무더기 곁으로 가자.") or True
        if getattr(p, "wcr_look_day", None) == self.day_no:
            return p.say("오늘 꽃은 실컷 봤다. 내일 또 새 꽃이 핀다.") or True
        p.wcr_look_day = self.day_no
        p.wcr_looks = getattr(p, "wcr_looks", 0) + 1
        p.wcr_forget_until = self.t + B["wcr.forget"]
        p.joy = max(getattr(p, "joy", 0.0), B["wcr.joy"])
        if hasattr(self, "lonely_ease"):
            self.lonely_ease(p, B["wcr.ease"])
        if hasattr(self, "_hyang_add"):
            self._hyang_add(p, -B["wcr.hyang"])
        first = " 옛사람들은 이 꽃을 보면 근심을 잊는다고 망우초라 불렀다지." if p.wcr_looks == 1 else ""
        p.say(f"주황 원추리꽃이 활짝 피었다. 이 꽃은 딱 하루 피고 진다. 오늘 하루만큼은 근심을 내려놓자.{first}", "good")
        if p.wcr_looks == 1:
            self.chr_add(f"{p.name}이(가) 하루 피고 지는 원추리꽃을 보며 근심을 잊었다")
        return True

    def wcr_lonely(self, p):
        """oeroum.py: 원추리꽃 본 날은 외로움이 더디게 쌓인다."""
        return B["wcr.lonely"] if self.t < getattr(p, "wcr_forget_until", 0.0) else 1.0

    def wcr_ate(self, p, name):
        """items.py: 데친 나물·날순 기록."""
        if name == NAMUL:
            p.wcr_ate = getattr(p, "wcr_ate", 0) + 1

    def wcr_view(self, p):
        """[x, y, 단계, 오늘 땄나, 오늘 봤나, 오늘 꽃 [x, y] 또는 None, 근심 잊은 남은 초] — B["wcr.show"]m 안일 때만."""
        if p.bot:
            return None
        st = self.wcr_stage()
        if st == 0:
            return None
        x, y = self.wcr_spot()
        if dist(x, y, p.x, p.y) > B["wcr.show"]:
            return None
        return [x, y, st, 1 if getattr(p, "wcr_pick_day", None) == self.day_no else 0,
                1 if getattr(p, "wcr_look_day", None) == self.day_no else 0,
                list(self.wcr_flower()) if st == 3 else None, round(max(0.0, getattr(p, "wcr_forget_until", 0.0) - self.t))]
