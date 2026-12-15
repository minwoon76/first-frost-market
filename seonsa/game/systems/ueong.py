"""우엉 (칠백쉰둘째 장 "우엉").

- 마을 둘레 풀밭 한 곳(uey_spot)에 우엉 덤불이 있다. 넓은 잎, 가을이면 갈색 가시 열매(도꼬마리 같은 갈고리)가 달린다.
- 우엉 캐기 (uey_dig): 가을, 덤불 곁(B["uey.reach"]m)에서 돌괭이로 깊이 판다 (B["uey.time"]초, 뿌리가 길다).
  우엉 B["uey.roots"]개. 한 사람 하루 한 번.
- 가시 열매: 가을에 덤불 B["uey.r"]m 안을 지나가면 바짓가랑이에 가시 열매가 다닥다닥 붙는다 (p.uey_burr, 하루 한 번 B["uey.stick"]개).
  떼면 (uey_pick) "우엉 가시" — 갈고리가 천에 찰싹 붙는다 (훗날 찍찍이가 이걸 본떠 만들어졌다).
- 가시 던지기 (uey_throw{id}): 아는 사람에게 B["uey.throw"]m 안에서 우엉 가시를 던져 옷에 붙인다. 붙은 사람도 웃고 나도 웃는다
  (기쁨 B["uey.joy"]초). 맞은 사람 옷에 가시가 붙는다 (떼면 그 사람 것).
- 우엉조림 (레시피: 우엉 2 + 소금 1, 토기·불): 짭조름하고 쫄깃한 밥반찬.
- 기록: uey_digs, uey_picked, uey_throws, uey_hit.
"""
import math
import zlib

from ..config import B
from ..terrain import dist, river_x, river_w, in_wreck, CAMP, MEADOW, GRAVEL

ROOT = "우엉"
BURR = "우엉 가시"


class UeongSystem:
    COMMANDS = {"uey_dig": ("_cmd_uey_dig", True), "uey_pick": ("_cmd_uey_pick", True), "uey_throw": ("_cmd_uey_throw", True)}

    def uey_spot(self):
        c = getattr(self, "_uey_cache", None)
        if c is not None:
            return c
        side = 1 if CAMP[0] >= river_x(CAMP[1]) else -1
        avoid = [self.ipb_tree(), self.dmj_spot()] + list(self.mru_trees())
        out = None
        for k in range(400):
            h = zlib.crc32(f"uey:{k}".encode())
            a = math.radians(h % 360)
            r = B["uey.near"] + (h >> 9) % 15
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if (all(self.cell(x + dx, y + dy) in (MEADOW, GRAVEL) for dx in (-2, 0, 2) for dy in (-2, 0, 2))
                    and not in_wreck(x, y) and not self.in_shelter(x, y)
                    and all(dist(x, y, q[0], q[1]) >= 12 for q in avoid)
                    and not any(dist(x, y, s.x, s.y) < 8 for s in self.structs.values())
                    and not any(dist(x, y, r.x, r.y) < 4 for r in self.res.values() if getattr(r, "kind", "") in ("tree", "bush"))
                    and (x - river_x(y)) * side > river_w(y) / 2 + 6):
                out = (round(x, 1), round(y, 1))
                break
        if out is None:
            out = (round(CAMP[0] + B["uey.near"], 1), round(CAMP[1] - 10, 1))
        self._uey_cache = out
        return out

    def _uey_near(self, p, r):
        x, y = self.uey_spot()
        return dist(x, y, p.x, p.y) <= r

    def uey_can_dig(self, p):
        return self.season == "가을" and getattr(p, "uey_dig_day", None) != self.day_no and self._uey_near(p, B["uey.reach"])

    def _cmd_uey_dig(self, p, msg):
        if not self._uey_near(p, B["uey.reach"]):
            return p.say("우엉 덤불 곁으로 가자.") or True
        if self.season != "가을":
            return p.say("우엉 뿌리는 가을에 굵어진다. 잎이 시들 무렵 캐자.") or True
        if getattr(p, "uey_dig_day", None) == self.day_no:
            return p.say("오늘은 한 뿌리 캤다. 다 캐면 내년에 안 난다. 내일 또 오자.") or True
        if not p.has("돌괭이"):
            return p.say("우엉 뿌리는 팔뚝만큼 깊이 박혀 있다. 맨손으론 못 뽑는다. 돌괭이로 파자.") or True
        self._set_action(p, "uey", B["uey.time"], {})
        return True

    def _finish_uey(self, p, a):
        if not self._uey_near(p, B["uey.reach"] + 1.0) or getattr(p, "uey_dig_day", None) == self.day_no:
            return
        p.uey_dig_day = self.day_no
        got = p.add(ROOT, int(B["uey.roots"]))
        p.uey_digs = getattr(p, "uey_digs", 0) + 1
        p.stamina = max(0.0, p.stamina - B["uey.cost"])
        p.say(f"흙을 깊이깊이 파 내려가 팔뚝만 한 우엉 뿌리 {got}개를 뽑았다! 흙냄새가 구수하다. 소금 넣고 졸이면 쫄깃한 우엉조림이 된다.", "good")
        if p.uey_digs == 1:
            self.chr_add(f"{p.name}이(가) 가을 풀밭에서 우엉을 캤다")

    def _step_ueong(self, dt):
        acc = getattr(self, "_uey_acc", 0.0) + dt
        if acc < 1.0:
            self._uey_acc = acc
            return
        self._uey_acc = 0.0
        if self.season != "가을":
            return
        x, y = self.uey_spot()
        for p in self.people.values():
            if not p.alive or p.bot or getattr(p, "uey_stick_day", None) == self.day_no:
                continue
            if dist(x, y, p.x, p.y) <= B["uey.r"]:
                p.uey_stick_day = self.day_no
                p.uey_burr = min(12, getattr(p, "uey_burr", 0) + int(B["uey.stick"]))
                p.say("앗, 바짓가랑이에 동글동글한 가시 열매가 다닥다닥 붙었다! 우엉 덤불이다. 갈고리가 천에 찰싹 달라붙어 잘 안 떨어진다.", "info")

    def _cmd_uey_pick(self, p, msg):
        n = int(getattr(p, "uey_burr", 0))
        if n <= 0:
            return p.say("옷에 붙은 가시가 없다.") or True
        got = p.add(BURR, n)
        p.uey_burr = n - max(0, got)
        p.uey_picked = getattr(p, "uey_picked", 0) + max(0, got)
        if got <= 0:
            return p.say("가방이 꽉 찼다.") or True
        p.say(f"우엉 가시 {got}개를 하나하나 떼어 냈다. 갈고리 끝이 천에 걸려 찍찍 소리가 난다. 동무 옷에 던져 붙이면 재밌겠다.", "good")
        return True

    def _uey_target(self, p, oid=None):
        best = None
        for o in self.people.values():
            if o is p or not o.alive or not getattr(o, "present", True) or (oid is not None and o.id != oid):
                continue
            if o.id not in p.known:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d <= B["uey.throw"] and (best is None or d < best[0]):
                best = (d, o)
        return best[1] if best else None

    def _cmd_uey_throw(self, p, msg):
        if not p.has(BURR):
            return p.say("던질 우엉 가시가 없다.") or True
        o = self._uey_target(p, msg.get("id"))
        if o is None:
            return p.say("가시를 던져 붙일 아는 동무가 곁에 없다.") or True
        p.take(BURR)
        o.uey_burr = min(12, getattr(o, "uey_burr", 0) + 1)
        p.uey_throws = getattr(p, "uey_throws", 0) + 1
        o.uey_hit = getattr(o, "uey_hit", 0) + 1
        joy = B["uey.joy"]
        p.joy = max(getattr(p, "joy", 0.0), joy)
        o.joy = max(getattr(o, "joy", 0.0), joy)
        p.say(f"휙! 우엉 가시를 {self.label_for(p, o)}의 등에 던져 붙였다. 찰싹 붙어서 안 떨어진다. 키득키득.", "good")
        if not o.bot:
            o.say(f"등에 뭔가 붙었다... {self.label_for(o, p)}이(가) 우엉 가시를 던졌다! 하하, 떼어서 도로 던져 주자.", "good")
        else:
            self.witness(p, lambda q: f"{self.label_for(q, p)}이(가) 우엉 가시를 던지며 장난친다.", p.x, p.y)
        return True

    def uey_view(self, p):
        """[덤불 x, y, 캘 수 있나 1/0, 옷에 붙은 가시, 던질 사람 id 또는 0] 또는 None (덤불 40m 밖이고 가시도 없으면)."""
        if p.bot:
            return None
        x, y = self.uey_spot()
        burr = int(getattr(p, "uey_burr", 0))
        if dist(x, y, p.x, p.y) > 40 and burr <= 0 and not p.has(BURR):
            return None
        o = self._uey_target(p) if p.has(BURR) else None
        return [x, y, 1 if self.uey_can_dig(p) else 0, burr, o.id if o else 0]
