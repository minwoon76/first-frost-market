"""장아찌 (육백아흔아홉째 장 "장아찌").

- 장독(Struct "장독") 된장 속에 채소를 박아 둔다 (jaj_put{id}, B["jaj.r"]m 안, 장독 임자나 임자 없는 장독).
  장독에 된장이 없으면 내 가방 된장 한 덩이를 독 바닥에 깔고 박는다. 박을 수 있는 채소: 무·도라지·머위·참외·연근.
  한 장독에 B["jaj.cap"]쪽까지, 한 번에 한 판 (장독 inv "박이:무" 등 + "박이일" = 박은 날).
- B["jaj.days"]일이 지나면 짭조름하게 삭은 장아찌가 된다. 꺼내기 (jaj_take{id}) → "무장아찌" 등.
- 장아찌는 상하지 않는 밑반찬. 밥(쌀밥·보리밥·콩조밥·조 죽)을 먹을 때 장아찌가 있으면 한 쪽 곁들여
  배가 B["jaj.rice"] 더 부르고, 짭짤한 반찬에 밥이 든든해 B["jaj.full_secs"]초 동안 배가 B["jaj.full"]배로 천천히 꺼진다
  (items._eat → jaj_side, survival → jaj_hunger). 겨울엔 든든함이 B["jaj.winter"]배 오래 간다 (푸성귀 없는 철).
- 기록: jaj_puts, jaj_taken, jaj_rice.
"""
from ..config import B
from ..terrain import dist

CROCK = "장독"
VEG = ("무", "도라지", "머위", "참외", "연근")
RICE = ("쌀밥", "보리밥", "콩조밥", "조 죽")
DAYK = "박이일"


def pickled(v):
    return v + "장아찌"


PICKLES = tuple(pickled(v) for v in VEG)


class JangajjiSystem:
    COMMANDS = {"jaj_put": ("_cmd_jaj_put", True), "jaj_take": ("_cmd_jaj_take", True)}

    def _jaj_crock(self, p, sid=None, r=None):
        r = B["jaj.r"] if r is None else r
        if sid is not None:
            s = self.structs.get(sid)
            return s if s is not None and s.kind == CROCK and dist(p.x, p.y, s.x, s.y) <= r else None
        best = None
        for s in self.structs.values():
            if s.kind != CROCK:
                continue
            d = dist(p.x, p.y, s.x, s.y)
            if d <= r and (best is None or d < best[0]):
                best = (d, s)
        return best[1] if best else None

    @staticmethod
    def _jaj_pieces(s):
        return sum(s.inv.get("박이:" + v, 0) for v in VEG)

    def _jaj_ripe_left(self, s):
        """다 익기까지 남은 날 (0 이면 다 익음)."""
        return max(0, int(B["jaj.days"]) - (self.day_no - int(s.inv.get(DAYK, self.day_no))))

    def _cmd_jaj_put(self, p, msg):
        s = self._jaj_crock(p, msg.get("id"))
        if s is None:
            return p.say("장독 곁에서 장아찌를 박는다.") or True
        if s.owner not in (None, "", p.id) and getattr(s, "brewer", None) != p.id:
            return p.say("남의 장독에 함부로 손대지 않는다.") or True
        if self._jaj_pieces(s) > 0:
            return p.say("이 장독엔 벌써 장아찌가 삭고 있다. 꺼낸 뒤에 또 박자.") or True
        have = [(v, p.inv.get(v, 0)) for v in VEG if p.inv.get(v, 0) > 0]
        if not have:
            return p.say("박을 채소가 없다. 무·도라지·머위·참외·연근 같은 걸 된장에 박는다.") or True
        if s.inv.get("된장", 0) <= 0:
            if not p.inv.get("된장"):
                return p.say("장독에 된장이 없다. 된장 한 덩이가 있어야 채소를 박는다.") or True
            p.take("된장", 1)   # 독 바닥에 깔고 채소를 박는다 (퍼낼 된장은 아니다)
        room, put = int(B["jaj.cap"]), []
        for v, n in have:
            k = min(n, room)
            if k <= 0:
                break
            p.take(v, k)
            s.inv["박이:" + v] = s.inv.get("박이:" + v, 0) + k
            room -= k
            put.append(f"{v} {k}쪽")
        s.inv[DAYK] = self.day_no
        self.structs_changed = True
        p.jaj_puts = getattr(p, "jaj_puts", 0) + 1
        p.say(f"{', '.join(put)}을(를) 된장 속에 꾹꾹 박고 뚜껑을 덮었다. {int(B['jaj.days'])}날 지나면 짭조름한 장아찌가 된다.", "good")
        return True

    def _cmd_jaj_take(self, p, msg):
        s = self._jaj_crock(p, msg.get("id"))
        if s is None or self._jaj_pieces(s) <= 0:
            return p.say("박아 둔 장아찌가 없다.") or True
        left = self._jaj_ripe_left(s)
        if left > 0:
            return p.say(f"아직 덜 삭았다. {left}날 더 기다리자.") or True
        got = []
        for v in VEG:
            n = s.inv.get("박이:" + v, 0)
            if n <= 0:
                continue
            k = p.add(pickled(v), n)
            if k <= 0:
                break
            if k < n:
                s.inv["박이:" + v] = n - k
            else:
                s.inv.pop("박이:" + v, None)
            got.append(f"{pickled(v)} {k}")
        if not got:
            return p.say("가방이 꽉 찼다.") or True
        if self._jaj_pieces(s) <= 0:
            s.inv.pop(DAYK, None)
        self.structs_changed = True
        p.jaj_taken = getattr(p, "jaj_taken", 0) + 1
        p.say(f"된장 속에서 꺼내니 거무스름하게 삭았다. {', '.join(got)}. 오래 두고 먹는 밑반찬이다 — 밥 먹을 때 한 쪽씩.", "good")
        if p.jaj_taken == 1:
            self.chr_add(f"{p.name}이(가) 된장에 박아 둔 장아찌를 처음 꺼냈다")
        return True

    def jaj_side(self, p, item):
        """items._eat: 밥 먹을 때 장아찌 한 쪽."""
        if item not in RICE:
            return 0.0
        pk = next((x for x in PICKLES if p.inv.get(x)), None)
        if pk is None:
            return 0.0
        p.take(pk)
        p.jaj_rice = getattr(p, "jaj_rice", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["jaj.joy"])
        win = self.season == "겨울"
        if p.jaj_rice <= 2 or (win and p.jaj_rice % 5 == 0):
            p.say(f"밥 한 술에 {pk} 한 쪽. 짭조름 아삭한 게 밥도둑이다." + (" 푸성귀 없는 겨울엔 이만한 반찬이 없다." if win else ""), "good")
        p.jaj_full_until = self.t + B["jaj.full_secs"] * (B["jaj.winter"] if win else 1.0)
        return B["jaj.rice"]

    def jaj_hunger(self, p):
        """survival: 장아찌 곁들인 밥은 든든하다."""
        return B["jaj.full"] if self.t < getattr(p, "jaj_full_until", 0.0) else 1.0

    def jaj_view(self, p):
        """가까운 장독: [id, x, y, 박은 쪽, 남은 날, 장독 된장 있나, 내가 쓸 수 있나] (B["jaj.show"]m 안)."""
        if p.bot:
            return None
        s = self._jaj_crock(p, None, B["jaj.show"])
        if s is None:
            return None
        n = self._jaj_pieces(s)
        mine = s.owner in (None, "", p.id) or getattr(s, "brewer", None) == p.id
        return [s.id, round(s.x, 2), round(s.y, 2), n, self._jaj_ripe_left(s) if n else 0, 1 if s.inv.get("된장", 0) > 0 else 0, 1 if mine else 0]
