"""도깨비바늘 (육백스물아홉째 장 "도깨비바늘").

- 가을, 풀밭(MEADOW)을 걸어 다니면 도깨비바늘 씨앗이 옷에 달라붙는다 (_step_dobaneul 2초,
  B["dbn.move"]m 넘게 움직였으면 crc32 확률 B["dbn.stick"], 하나씩 B["dbn.max"]개까지, p.dbn 저장).
- B["dbn.itch"]개 넘게 붙으면 따끔따끔 성가셔서 고단함이 초마다 B["dbn.fat"]씩 쌓인다 (gwaro._mom_set).
- 떼기:
  · 혼자 떼기(dbn_pick): 앞에 붙은 것은 한 번에 B["dbn.self"]개씩. 등에 붙은 B["dbn.back"]개는 손이 안 닿는다.
  · 떼 달라기(dbn_ask{id}): 곁(B["dbn.r"]m) 아는 이웃이 등에 붙은 것까지 다 떼 준다 (이웃마다 하루 한 번, helped+1).
  · 몰래 붙이기(dbn_prank{id}): 하나를 이웃 등에 몰래 붙인다. 정(helped)이 B["dbn.trust"] 넘으면 깔깔 웃고(helped+1, 기쁨),
    아니면 투덜댄다(helped−1). 하루 한 번.
- 떼어 낸 씨앗은 "도깨비바늘"로 가방에 남는다 (장난에 쓴다). 찍찍이가 이걸 보고 만든 거였다.
- 기록: dbn_got(붙은 수), dbn_picks, dbn_asks, dbn_pranks, dbn_laughs.
"""
import zlib

from ..config import B
from ..terrain import MEADOW, dist

SEED = "도깨비바늘"


class DobaneulSystem:
    COMMANDS = {"dbn_pick": ("_cmd_dbn_pick", True), "dbn_ask": ("_cmd_dbn_ask", True), "dbn_prank": ("_cmd_dbn_prank", True)}

    def _step_dobaneul(self, dt):
        self._dbn_acc = getattr(self, "_dbn_acc", 0.0) + dt
        if self._dbn_acc < 2.0:
            return
        step, self._dbn_acc = self._dbn_acc, 0.0
        fall = self.season == "가을"
        for p in self.people.values():
            if p.bot or not p.alive or not p.active:
                continue
            last = getattr(p, "_dbn_last", None)
            p._dbn_last = (p.x, p.y)
            n = getattr(p, "dbn", 0)
            if n >= B["dbn.itch"] and hasattr(self, "_mom_set"):
                self._mom_set(p, self.fatigue_of(p) + B["dbn.fat"] * step)
                if not getattr(p, "_dbn_warned", False):
                    p._dbn_warned = True
                    p.say(f"옷에 도깨비바늘이 {n}개나 붙어 따끔따끔하다. 떼어 내자. 등에 붙은 건 누구한테 떼 달라고 하자.", "warn")
            if not fall or last is None or n >= B["dbn.max"]:
                continue
            if dist(last[0], last[1], p.x, p.y) < B["dbn.move"] or self.cell(p.x, p.y) != MEADOW or self.in_shelter(p.x, p.y):
                continue
            if zlib.crc32(f"dbn:{p.id}:{int(self.t * 10)}".encode()) % 1000 / 1000.0 >= B["dbn.stick"]:
                continue
            p.dbn = n + 1
            p.dbn_got = getattr(p, "dbn_got", 0) + 1
            if p.dbn_got == 1:
                p.say("어? 바짓가랑이에 까만 바늘 같은 씨앗이 잔뜩 붙었다. 도깨비바늘이다! 풀숲을 지나면 자꾸 붙는다.", "info")

    def dbn_back(self, p):
        return min(getattr(p, "dbn", 0), int(B["dbn.back"]))

    def _dbn_front(self, p):
        return getattr(p, "dbn", 0) - self.dbn_back(p)

    def _dbn_set(self, p, n):
        p.dbn = max(0, int(n))
        if p.dbn < B["dbn.itch"]:
            p._dbn_warned = False

    def _cmd_dbn_pick(self, p, msg):
        front = self._dbn_front(p)
        if getattr(p, "dbn", 0) <= 0:
            return p.say("붙은 도깨비바늘이 없다.") or True
        if front <= 0:
            return p.say("남은 건 등에 붙었다. 손이 안 닿는다. 이웃한테 떼 달라고 하자.") or True
        k = min(front, int(B["dbn.self"]))
        self._dbn_set(p, p.dbn - k)
        p.add(SEED, k)
        p.dbn_picks = getattr(p, "dbn_picks", 0) + 1
        back = self.dbn_back(p)
        p.say(f"도깨비바늘 {k}개를 하나하나 떼어 냈다." + (f" 등에 {back}개가 아직 따끔하다." if back and p.dbn == back else ""), "good")
        return True

    def _dbn_bot(self, p, msg):
        o = self.people.get(msg.get("id"))
        if not o or not o.bot or not o.alive or o.id not in p.known or dist(o.x, o.y, p.x, p.y) > B["dbn.r"]:
            p.say("곁에 아는 이웃이 없다.")
            return None
        return o

    def _cmd_dbn_ask(self, p, msg):
        o = self._dbn_bot(p, msg)
        if not o:
            return True
        if getattr(p, "dbn", 0) <= 0:
            return p.say("붙은 게 없다.") or True
        days = getattr(p, "dbn_ask_day", None) or {}
        if days.get(o.id) == self.day_no:
            return p.say(f"{o.name}은(는) 오늘 벌써 떼 줬다. 또 붙이고 왔냐며 웃는다.") or True
        days[o.id] = self.day_no
        p.dbn_ask_day = days
        k = p.dbn
        self._dbn_set(p, 0)
        p.add(SEED, k)
        o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        p.dbn_asks = getattr(p, "dbn_asks", 0) + 1
        o.say("가만 있어 봐, 등에 이게 다 뭐야. 고슴도치 됐네!")
        p.say(f"{o.name}이(가) 등에 붙은 것까지 {k}개를 다 떼어 줬다. 시원하다.", "good")
        return True

    def _cmd_dbn_prank(self, p, msg):
        o = self._dbn_bot(p, msg)
        if not o:
            return True
        if not p.has(SEED) and getattr(p, "dbn", 0) <= 0:
            return p.say("붙일 도깨비바늘이 없다. 풀숲에서 묻혀 오자.") or True
        if getattr(p, "dbn_prank_day", None) == self.day_no:
            return p.say("장난은 하루 한 번만. 너무 하면 미움 산다.") or True
        p.dbn_prank_day = self.day_no
        if not p.take(SEED, 1):
            self._dbn_set(p, p.dbn - 1)
        p.dbn_pranks = getattr(p, "dbn_pranks", 0) + 1
        h = o.bot.helped.get(p.id, 0)
        if h >= B["dbn.trust"]:
            o.bot.helped[p.id] = h + 1
            o.joy = max(getattr(o, "joy", 0.0), B["dbn.joy"])
            p.joy = max(getattr(p, "joy", 0.0), B["dbn.joy"])
            p.dbn_laughs = getattr(p, "dbn_laughs", 0) + 1
            o.say("야! 언제 붙였어? 하하, 너도 이리 와 봐!")
            p.say(f"{o.name} 등에 몰래 도깨비바늘을 붙였다. 들켜서 둘이 깔깔 웃었다.", "good")
            if p.dbn_laughs == 1:
                self.chr_add(f"{p.name}이(가) {o.name} 등에 도깨비바늘을 붙이고 함께 웃었다")
        else:
            o.bot.helped[p.id] = max(0, h - 1)
            o.say("뭐야, 따갑잖아. 친하지도 않은데 장난은...")
            p.say(f"{o.name}이(가) 언짢아한다. 아직 그런 장난할 사이가 아니다.", "warn")
        return True

    def dbn_view(self, p):
        """[붙은 수, 등 수, 떼 줄 이웃 [id, 이름] 또는 null, 장난칠 수 있나] — 붙었거나 씨앗이 있을 때."""
        if p.bot:
            return None
        n = getattr(p, "dbn", 0)
        if n <= 0 and not p.has(SEED):
            return None
        days = getattr(p, "dbn_ask_day", None) or {}
        near = None
        for o in self.people.values():
            if o is p or not o.bot or not o.alive or o.id not in p.known or dist(o.x, o.y, p.x, p.y) > B["dbn.r"]:
                continue
            near = o
            if days.get(o.id) != self.day_no:
                break
        ask = [near.id, near.name] if (near and n > 0 and days.get(near.id) != self.day_no) else None
        prank = [near.id, near.name] if (near and getattr(p, "dbn_prank_day", None) != self.day_no) else None
        return [n, self.dbn_back(p), ask, prank]
