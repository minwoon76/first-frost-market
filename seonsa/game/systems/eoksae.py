"""억새밭 (오백아흔셋째 장 "억새밭").

- 불에서 B["eok.near"]~B["eok.far"]m 떨어진 들판 언덕에 억새밭이 있다 (풀밭 칸이 가장 많이 모인 곳, crc32 로 고름 — 저장 안 함).
  처음 B["eok.see"]m 안에 오면 알아본다. 철마다 모습이 다르다 (봄 새순, 여름 푸른 숲, 가을 은빛 물결, 겨울 마른 대).
- 억새 구경 (eok_walk, 가을, 밭 B["eok.r"]m 안, 하루 한 번): 바람에 은빛 물결이 출렁인다.
  고향 생각 -B["eok.ease"], 함께 온 아는 이웃(B["eok.with"]m 안)마다 외로움 덜고 정 +1.
- 억새 베기 (eok_cut, 가을·겨울, 밭 안, 하루 한 번, 돌날이나 낫): 억새 B["eok.cut"]개 (낫이면 B["eok.sickle"]배).
- 억새 이엉(레시피: 억새 6, 끈 1): 지붕에 얹으면(thatch) 이엉처럼 지붕이 오르고, 억새 지붕은 삭는 것이 B["eok.decay"]배다.
  보통 이엉을 다시 얹으면 억새 지붕이 아니게 된다 (s.inv["억새"]).
- 기록: eok_seen, eok_day(구경한 날), eok_walks, eok_cut_day, eok_cuts, eok_roofs.
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, MEADOW, dist

EOK = "억새"
EOK_IEONG = "억새 이엉"
SICKLES = ("청동 낫", "쇠낫", "낫")


class EoksaeSystem:
    COMMANDS = {"eok_walk": ("_cmd_eok_walk", True), "eok_cut": ("_cmd_eok_cut", True)}

    def eok_spot(self):
        c = getattr(self, "_eok_cache", None)
        if c is not None:
            return c
        best, best_n = None, -1
        for k in range(160):
            h = zlib.crc32(f"eok:{k}".encode())
            a = math.radians(h % 360)
            r = B["eok.near"] + (h >> 9) % max(1, int(B["eok.far"] - B["eok.near"]))
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if self.cell(x, y) != MEADOW:
                continue
            n = sum(1 for dx in (-8, 0, 8) for dy in (-8, 0, 8) if self.cell(x + dx, y + dy) == MEADOW)
            if n > best_n:
                best, best_n = (round(x, 1), round(y, 1)), n
                if n == 9:
                    break
        self._eok_cache = best or (round(CAMP[0] + B["eok.near"], 1), round(CAMP[1], 1))
        return self._eok_cache

    def _eok_in(self, p):
        x, y = self.eok_spot()
        return dist(x, y, p.x, p.y) <= B["eok.r"]

    def _eok_sickle(self, p):
        return next((t for t in SICKLES if p.has(t)), None)

    def _cmd_eok_walk(self, p, msg):
        if not self._eok_in(p):
            return p.say("억새밭 한가운데로 가야 한다.") or True
        if self.season != "가을":
            return p.say("억새는 가을이 되어야 은빛으로 핀다.") or True
        if getattr(p, "eok_day", None) == self.day_no:
            return p.say("오늘은 벌써 억새밭을 실컷 거닐었다.") or True
        p.eok_day = self.day_no
        p.eok_walks = getattr(p, "eok_walks", 0) + 1
        self._hyang_add(p, -B["eok.ease"])
        x, y = self.eok_spot()
        mates = [o for o in self.people.values()
                 if o is not p and o.bot and o.alive and o.active and o.id in p.known and dist(o.x, o.y, x, y) <= B["eok.with"]]
        for o in mates:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            self.lonely_ease(p, B["eok.lonely"])
        windy = self.dark > 0.3
        line = ("해 질 녘 억새가 노을빛으로 물들어 온 언덕이 불타는 듯하다." if windy
                else "바람이 한 번 지날 때마다 억새가 은빛 물결로 쏴아 출렁인다.")
        if mates:
            names = ", ".join(self.label_for(p, o) for o in mates)
            p.say(f"{line} {names}와(과) 키 넘는 억새 사이를 헤치며 걸었다. 아무 말 안 해도 좋았다.", "good")
        else:
            p.say(f"{line} 어릴 적 할머니 손잡고 걷던 억새 길이 생각나 한참을 서 있었다. 마음이 차분해진다.", "good")
        if p.eok_walks == 1:
            self.chr_add(f"{p.name}이(가) 가을 억새밭을 거닐었다")
        return True

    def _cmd_eok_cut(self, p, msg):
        if not self._eok_in(p):
            return p.say("억새밭 한가운데로 가야 한다.") or True
        if self.season not in ("가을", "겨울"):
            return p.say("억새는 가을에 패서 겨울까지 마른 대가 선다. 그때 베자.") or True
        if getattr(p, "eok_cut_day", None) == self.day_no:
            return p.say("오늘은 이만 베자. 손바닥이 억새 잎에 베여 쓰라리다.") or True
        sickle = self._eok_sickle(p)
        if not sickle and not p.has("돌날"):
            return p.say("억새 잎은 칼날 같아 맨손으론 못 벤다. 돌날이나 낫이 있어야 한다.") or True
        n = int(B["eok.cut"] * (B["eok.sickle"] if sickle else 1.0))
        got = p.add(EOK, n)
        if not got:
            return p.say("가방이 꽉 찼다.", "warn") or True
        p.eok_cut_day = self.day_no
        p.eok_cuts = getattr(p, "eok_cuts", 0) + got
        p.out.append({"k": "got", "m": f"+{EOK} {got}", "item": EOK})
        p.say(f"{'낫으로 쓱싹쓱싹' if sickle else '돌날로 한 줌씩'} 억새 {got}단을 베었다. 마른풀보다 질기고 길다. 엮어서 지붕을 이면 오래간다 (억새 이엉: 억새 6, 끈 1).", "good")
        return True

    def eok_decay(self, s):
        """thatch: 억새 지붕은 덜 삭는다."""
        return B["eok.decay"] if s.inv.get(EOK) else 1.0

    def eok_thatch_item(self, p):
        """thatch._cmd_thatch: 얹을 이엉 (억새 이엉이 있으면 그것)."""
        return EOK_IEONG if p.has(EOK_IEONG) else "이엉"

    def eok_thatched(self, p, s, item):
        if item == EOK_IEONG:
            s.inv[EOK] = 1
            p.eok_roofs = getattr(p, "eok_roofs", 0) + 1
            p.say("억새 이엉이라 빗물이 잘 흘러내린다. 이 지붕은 오래가겠다.", "good")
        else:
            s.inv.pop(EOK, None)

    def _step_eoksae(self, dt):
        self._eok_acc = getattr(self, "_eok_acc", 0.0) + dt
        if self._eok_acc < 5.0:
            return
        self._eok_acc = 0.0
        x, y = self.eok_spot()
        for p in self.people.values():
            if p.bot or not p.alive or not p.active or getattr(p, "eok_seen", None):
                continue
            if dist(x, y, p.x, p.y) <= B["eok.see"]:
                p.eok_seen = self.day_no
                p.say({"가을": "언덕 하나가 통째로 은빛이다. 억새밭이다! 바람 따라 물결이 인다.",
                       "겨울": "누렇게 마른 억새 대가 언덕을 덮었다. 억새밭이다. 베어다 지붕을 이으면 좋겠다.",
                       }.get(self.season, "키를 넘는 풀이 언덕을 덮었다. 억새밭이다. 가을이면 은빛으로 피겠지."), "info")

    def eok_view(self, p):
        """[x, y, 철(0 봄 1 여름 2 가을 3 겨울), 밭 안, 구경 가능, 베기 가능] — B["eok.show"]m 안에서만 (가을에 아직 안 거닐었으면 멀리서도)."""
        if p.bot:
            return None
        x, y = self.eok_spot()
        sea_name = self.season
        if dist(x, y, p.x, p.y) > B["eok.show"] and not (sea_name == "가을" and not getattr(p, "eok_walks", 0)):
            return None
        sea = {"봄": 0, "여름": 1, "가을": 2, "겨울": 3}.get(self.season, 1)
        inn = self._eok_in(p)
        walk = 1 if (inn and sea == 2 and getattr(p, "eok_day", None) != self.day_no) else 0
        cut = 1 if (inn and sea >= 2 and getattr(p, "eok_cut_day", None) != self.day_no
                    and (self._eok_sickle(p) or p.has("돌날"))) else 0
        return [x, y, sea, 1 if inn else 0, walk, cut]
