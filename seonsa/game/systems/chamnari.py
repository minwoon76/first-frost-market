"""참나리 (육백아흔여덟째 장 "참나리").

- 숲 가장자리 풀밭 한 곳(cnr_spot)에 참나리 무더기가 있다. 여름이면 주황 바탕에 검은 점 박힌 꽃이 고개를 숙이고 핀다.
  꽃 보기 (cnr_look, 하루 한 번): 기쁨.
- 여름 4~6일째: 잎겨드랑이마다 까만 구슬눈(주아)이 맺힌다. 따기 (cnr_pick, 하루 한 번) → "참나리 주아" B["cnr.bulbils"].
- 심기 (cnr_plant, 여름·가을, 풀밭, 주아 하나): 내가 선 자리에 묻는다 → 세계에 남는다 (w.cnr_beds, 저장).
  이듬해 여름부터 그 자리에 참나리가 핀다. 마을 누구나 본다. 남이 내 꽃 곁에 머물면 나에게 기록이 남는다 (cnr_admired).
- 가을: 땅속 비늘줄기를 캔다 (cnr_dig). 야생 무더기는 하루 한 번, 내가 심은 꽃은 해마다 한 번 (이듬해 가을부터) → "나리 뿌리".
  날로는 쓰다 (배탈). 불에 구우면 포근포근한 "나리 뿌리 구이".
- 기록: cnr_looks, cnr_picks, cnr_planted, cnr_dug, cnr_admired.
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, MEADOW, dist, in_wreck, river_w, river_x

BULBIL, ROOT = "참나리 주아", "나리 뿌리"
OFFS = ((0, 4), (4, 0), (-4, 0), (0, -4), (3, 3), (-3, 3), (3, -3), (-3, -3), (0, 6), (6, 0), (-6, 0), (0, -6))


class ChamnariSystem:
    COMMANDS = {"cnr_look": ("_cmd_cnr_look", True), "cnr_pick": ("_cmd_cnr_pick", True),
                "cnr_plant": ("_cmd_cnr_plant", True), "cnr_dig": ("_cmd_cnr_dig", True)}

    def init_chamnari(self):
        if not isinstance(getattr(self, "cnr_beds", None), list):
            self.cnr_beds = []   # [x, y, 심은 해, 주인 id, 주인 이름, 캔 해, 구경 받은 날]
        self._cnr_acc = 0.0

    def cnr_spot(self):
        c = getattr(self, "_cnr_cache", None)
        if c is not None:
            return c
        avoid = []
        for f in ("hlm_spot", "gjc_spot", "ekg_spot", "kwr_spot", "kmj_spot", "ckk_spot", "sso_spot", "mgw_spot", "omj_spot",
                  "bcj_spot", "ppk_spot", "tjj_spot", "chs_spot", "prs_spot", "sdk_spot", "wcr_spot"):
            try:
                v = getattr(self, f)()
                avoid.append((v[0], v[1]))
            except Exception:
                pass
        best, best_n = None, -1
        side = 1 if CAMP[0] >= river_x(CAMP[1]) else -1
        for k in range(240):
            h = zlib.crc32(f"cnr:{k}".encode())
            a = math.radians(h % 360)
            r = B["cnr.near"] + (h >> 9) % max(1, int(B["cnr.far"] - B["cnr.near"]))
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if self.cell(x, y) != MEADOW or any(dist(x, y, ax, ay) < 25 for ax, ay in avoid) or in_wreck(x, y):
                continue
            if (x - river_x(y)) * side <= river_w(y) / 2 + 5:   # 강 건너는 빼고
                continue
            n = sum(1 for dx in (-3, 0, 3) for dy in (-3, 0, 3) if self.cell(x + dx, y + dy) == MEADOW)
            if n > best_n:
                best, best_n = (round(x, 1), round(y, 1)), n
                if n == 9:
                    break
        self._cnr_cache = best or (round(CAMP[0] + B["cnr.near"], 1), round(CAMP[1], 1))
        return self._cnr_cache

    def cnr_stage(self):
        """0 겨울(없음), 1 여름 꽃, 2 여름 꽃+주아(4~6일), 3 가을 시든 줄기(캐기), 4 봄 새싹."""
        d = (self.day_no - 1) % 6
        s = self.season
        if s == "여름":
            return 2 if d >= 3 else 1
        if s == "가을":
            return 3
        if s == "봄":
            return 4
        return 0

    def _cnr_year(self):
        return self.seol_year()

    def _cnr_wild_near(self, p):
        x, y = self.cnr_spot()
        return dist(x, y, p.x, p.y) <= B["cnr.r"]

    def _cnr_bed_near(self, p, r=None):
        r = B["cnr.r"] if r is None else r
        best = None
        for b in self.cnr_beds:
            d = dist(b[0], b[1], p.x, p.y)
            if d <= r and (best is None or d < best[0]):
                best = (d, b)
        return best[1] if best else None

    def _cnr_grown(self, b):
        return self._cnr_year() > b[2]

    def cnr_plant_hint(self):
        """야생 무더기 곁 심을 만한 풀밭 한 점."""
        x, y = self.cnr_spot()
        for dx, dy in OFFS:
            px, py = x + dx, y + dy
            if self.cell(px, py) == MEADOW and not any(dist(px, py, b[0], b[1]) < B["cnr.gap"] for b in self.cnr_beds):
                return (round(px, 1), round(py, 1))
        return None

    def _cmd_cnr_look(self, p, msg):
        if self.cnr_stage() not in (1, 2):
            return p.say("참나리꽃은 여름에 핀다.") or True
        b = self._cnr_bed_near(p)
        if not self._cnr_wild_near(p) and not (b and self._cnr_grown(b)):
            return p.say("참나리 곁으로 가자.") or True
        if getattr(p, "cnr_look_day", None) == self.day_no:
            return p.say("오늘은 실컷 봤다.") or True
        p.cnr_look_day = self.day_no
        p.cnr_looks = getattr(p, "cnr_looks", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["cnr.joy"])
        mine = b is not None and b[3] == p.id and not self._cnr_wild_near(p)
        p.say("내가 묻은 구슬눈 하나가 이렇게 컸다. 주황 꽃잎이 뒤로 말리고 까만 점이 주근깨처럼 박혔다." if mine else
              "주황 꽃잎이 뒤로 활짝 말리고 까만 점이 주근깨처럼 박혔다. 고개 숙인 꽃 아래로 긴 꽃술이 흔들린다.", "good")
        return True

    def _cmd_cnr_pick(self, p, msg):
        st = self.cnr_stage()
        if st != 2:
            return p.say("잎겨드랑이 구슬눈은 한여름 끝물(여름 넷째 날부터)에 까맣게 여문다." if st == 1 else "구슬눈은 여름 끝물에 맺힌다.") or True
        if not self._cnr_wild_near(p):
            return p.say("참나리 무더기 곁으로 가자.") or True
        if getattr(p, "cnr_pick_day", None) == self.day_no:
            return p.say("오늘 여문 건 다 땄다.") or True
        got = p.add(BULBIL, int(B["cnr.bulbils"]))
        if got <= 0:
            return p.say("가방이 꽉 찼다.") or True
        p.cnr_pick_day = self.day_no
        p.cnr_picks = getattr(p, "cnr_picks", 0) + 1
        p.say(f"잎겨드랑이에 붙은 까만 구슬눈을 {got}알 똑똑 땄다. 땅에 묻어 두면 이듬해 여름 그 자리에 참나리가 핀다.", "good")
        return True

    def _cmd_cnr_plant(self, p, msg):
        if self.season not in ("여름", "가을"):
            return p.say("구슬눈은 여름 끝물이나 가을에 묻는다.") or True
        if not p.inv.get(BULBIL):
            return p.say("심을 참나리 구슬눈이 없다.") or True
        if self.cell(p.x, p.y) != MEADOW or self.in_shelter(p.x, p.y) or in_wreck(p.x, p.y):
            return p.say("햇볕 잘 드는 풀밭에 묻자.") or True
        if self._cnr_wild_near(p):
            return p.say("원래 무더기에 너무 붙었다. 몇 걸음 떨어진 데 묻자.") or True
        if any(dist(p.x, p.y, b[0], b[1]) < B["cnr.gap"] for b in self.cnr_beds):
            return p.say("바로 곁에 이미 묻은 데가 있다. 조금 떨어진 데 묻자.") or True
        if len(self.cnr_beds) >= int(B["cnr.max"]):
            return p.say("마을 둘레에 참나리가 넉넉하다. 더 묻을 자리가 없다.") or True
        p.take(BULBIL)
        self.cnr_beds.append([round(p.x, 1), round(p.y, 1), self._cnr_year(), p.id, p.name, -1, -1])
        p.cnr_planted = getattr(p, "cnr_planted", 0) + 1
        p.say("손가락으로 흙을 파고 까만 구슬눈을 묻었다. 이듬해 여름, 여기에 주황 참나리가 필 거다.", "good")
        if p.cnr_planted == 1:
            self.chr_add(f"{p.name}이(가) 풀밭에 참나리 구슬눈을 묻었다")
        return True

    def _cmd_cnr_dig(self, p, msg):
        if self.cnr_stage() != 3:
            return p.say("나리 뿌리는 잎이 시든 가을에 캔다.") or True
        if self._cnr_wild_near(p):
            if getattr(p, "cnr_dig_day", None) == self.day_no:
                return p.say("오늘은 그만 캐자. 다 캐면 내년에 꽃이 없다.") or True
            n = int(B["cnr.roots"])
            p.cnr_dig_day = self.day_no
        else:
            b = self._cnr_bed_near(p)
            if b is None:
                return p.say("참나리 곁으로 가자.") or True
            if b[3] != p.id:
                return p.say(f"{b[4]}이(가) 심은 참나리다. 남의 꽃 뿌리를 캘 순 없다.") or True
            if not self._cnr_grown(b):
                return p.say("올해 묻은 구슬눈은 아직 뿌리가 안 굵었다. 이듬해 가을에 캐자.") or True
            if b[5] == self._cnr_year():
                return p.say("올해는 벌써 캤다. 비늘 몇 쪽은 남겨 두어야 내년에 또 핀다.") or True
            b[5] = self._cnr_year()
            n = int(B["cnr.roots"])
        got = p.add(ROOT, n)
        if got <= 0:
            return p.say("가방이 꽉 찼다.") or True
        p.cnr_dug = getattr(p, "cnr_dug", 0) + 1
        p.say(f"시든 줄기 밑을 파니 하얀 비늘줄기가 마늘처럼 겹겹이 나왔다. 나리 뿌리 {got}개. 날로는 쓰니 불에 구워 먹자.", "good")
        return True

    def _step_chamnari(self, dt):
        self._cnr_acc += dt
        if self._cnr_acc < 2.0:
            return
        self._cnr_acc = 0.0
        if self.cnr_stage() not in (1, 2) or not self.cnr_beds:
            return
        for p in self.people.values():
            if p.bot or not p.alive or not p.present:
                continue
            for b in self.cnr_beds:
                if b[3] == p.id or b[6] == self.day_no or not self._cnr_grown(b) or dist(b[0], b[1], p.x, p.y) > B["cnr.admire_r"]:
                    continue
                b[6] = self.day_no
                o = self.people.get(b[3])
                if o is not None:
                    o.cnr_admired = getattr(o, "cnr_admired", 0) + 1
                    if o.present:
                        o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 네가 심은 참나리 곁에서 걸음을 멈추고 꽃을 들여다본다."})
                p.out.append({"k": "info", "m": f"누가 심었을까 — {b[4]}이(가) 묻은 참나리가 활짝 피었다."})

    def cnr_view(self, p):
        """[x, y, 단계, 오늘 땄나, 오늘 봤나, 오늘 캤나, 심을 자리 [x, y] 또는 None] — B["cnr.show"]m 안일 때만."""
        if p.bot:
            return None
        st = self.cnr_stage()
        if st == 0:
            return None
        x, y = self.cnr_spot()
        if dist(x, y, p.x, p.y) > B["cnr.show"]:
            return None
        h = self.cnr_plant_hint() if st in (2, 3) else None
        return [x, y, st, 1 if getattr(p, "cnr_pick_day", None) == self.day_no else 0,
                1 if getattr(p, "cnr_look_day", None) == self.day_no else 0,
                1 if getattr(p, "cnr_dig_day", None) == self.day_no else 0, list(h) if h else None]

    def cnr_beds_view(self, p):
        """심은 참나리: [[x, y, 다 컸나, 내 것, 올해 캤나]] (B["cnr.show"]m 안)."""
        if p.bot or self.cnr_stage() == 0:
            return None
        y0 = self._cnr_year()
        out = [[b[0], b[1], 1 if y0 > b[2] else 0, 1 if b[3] == p.id else 0, 1 if b[5] == y0 else 0]
               for b in self.cnr_beds if dist(b[0], b[1], p.x, p.y) <= B["cnr.show"]]
        return out or None
