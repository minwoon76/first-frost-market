"""파리 (팔백서른두째 장 "파리").

- 따뜻한 철(여름·가을, 봄은 덜) 낮에 가방에 날것(날고기·날생선… 먹으면 배탈 날 수 있는 것)이나 단것(꿀·조청·홍시…)을
  들고 다니거나, 두엄 더미 곁(B["pari.dung_r"]m)에 있으면 파리가 꼬인다 (p.pari, 0~B["pari.max"]).
  미끼 하나마다 초당 B["pari.rate"] 마리씩 (셋까지), 두엄 곁이면 B["pari.dung"] 더.
- 아무것도 없으면 B["pari.decay"]씩 흩어지고, 밤·겨울엔 사라진다. 타는 불 곁(B["pari.smoke_r"]m, 연기)에선 B["pari.smoke"]씩 쫓겨난다.
- B["pari.many"]마리 넘게 꼬인 채 먹으면 B["pari.sick"] 확률로 "파리 앉은 것"을 먹어 배탈 (pari_ate, 익힌 것도).
  B["pari.nag"]초마다 "윙윙" 성가시다.
- 파리채(레시피: 나뭇가지 1, 마른풀 2, 돌날)로 탁! (pari_swat, B["pari.cd"]초마다): B["pari.hit"] 확률로 1~3마리.
  잡은 수가 10·50·100이 되면 "파리 잡기 명수".
- 기록: pari_killed, pari_swats, pari_sick.
"""
import random

from ..config import B, ITEMS
from ..terrain import dist

SWEET = ("꿀", "조청", "식혜", "홍시", "수박", "참외", "엿", "곶감", "매실청")
HEAP = "두엄 더미"
FLESH = ("생고기", "물고기", "가재", "연어", "뱀장어", "은어", "메기", "붕어", "잉어", "빙어", "참게", "다슬기", "메뚜기")


class PariSystem:
    COMMANDS = {"pari_swat": ("_cmd_pari_swat", True)}

    def _pari_rng(self):
        r = getattr(self, "_pari_r", None)
        if r is None:
            r = self._pari_r = random.Random(23)
        return r

    def pari_bait(self, p):
        n = 0
        for k, c in p.inv.items():
            if c <= 0:
                continue
            if k in SWEET or k in FLESH:
                n += 1
        if self.ygn_smelly(p):   # 안 비운 요강 (yogang.py)
            n += 1
        return min(3, n)

    def _pari_dung(self, p):
        r = B["pari.dung_r"]
        return any(s.kind == HEAP and dist(s.x, s.y, p.x, p.y) <= r for s in self.structs.values())

    def _step_pari(self, dt):
        t = getattr(self, "_pari_t", 0.0) + dt
        if t < 1.0:
            self._pari_t = t
            return
        self._pari_t = 0.0
        s = self.season
        warm = s in ("여름", "가을") or (s == "봄" and self.day_no % 2 == 0)
        day = self.dark < 0.5
        for p in self.people.values():
            if p.bot or not p.alive or not p.active:
                continue
            n = getattr(p, "pari", 0.0)
            grow = 0.0
            if warm and day:
                grow = self.pari_bait(p) * B["pari.rate"] + (B["pari.dung"] if self._pari_dung(p) else 0.0)
                if s == "봄":
                    grow *= 0.5
            if grow > 0:
                n += grow * t
            else:
                n -= (B["pari.decay"] if warm and day else 1.0) * t
            if n > 0 and any(f.lit and f.fuel > 0 and dist(f.x, f.y, p.x, p.y) <= B["pari.smoke_r"] for f in self.fires.values()):
                n -= B["pari.smoke"] * t
                if n <= 0 and getattr(p, "pari", 0.0) >= 3:
                    p.say("불 연기에 파리들이 콜록대며 흩어졌다.", "info")
            n = max(0.0, min(B["pari.max"], n))
            old = getattr(p, "pari", 0.0)
            p.pari = n
            if n >= B["pari.many"]:
                if old < B["pari.many"]:
                    p.say("윙윙— 파리가 꼬인다. 날것·단것 냄새를 맡고 몰려들었다. 이대로 먹으면 배탈 나기 쉽다.", "warn")
                    p.pari_nag = self.t
                elif self.t - getattr(p, "pari_nag", 0.0) >= B["pari.nag"]:
                    p.pari_nag = self.t
                    p.say(self._pari_rng().choice(("윙윙윙... 귓가에서 파리가 떠나질 않는다.", "파리가 코끝에 앉았다. 휘휘 저어도 다시 온다.",
                                                    "먹을 것 위에 파리가 새까맣다.")), "info")

    def pari_ate(self, p, item):
        """먹을 때 파리가 많으면 배탈 (items._eat 에서). 걸렸으면 True."""
        n = getattr(p, "pari", 0.0)
        if n < B["pari.many"] or not (ITEMS.get(item) or {}).get("food"):
            return False
        if self._pari_rng().random() >= B["pari.sick"]:
            return False
        p.pari_sick = getattr(p, "pari_sick", 0) + 1
        self.fall_ill(p, "배탈", B["ill.time"] * B["ill.food_time"])
        p.say(f"{item}에 파리가 앉았다 갔다... 속이 부글부글한다. 배탈이다. 파리채로 쫓고 먹을걸.", "warn")
        return True

    def _cmd_pari_swat(self, p, msg):
        if not p.inv.get("파리채"):
            return p.say("파리채가 없다. 나뭇가지에 마른풀을 엮어 만들자.") or True
        if self.t - getattr(p, "pari_swat_t", -99.0) < B["pari.cd"]:
            return True
        p.pari_swat_t = self.t
        p.pari_swats = getattr(p, "pari_swats", 0) + 1
        n = getattr(p, "pari", 0.0)
        if n < 1:
            return p.say("탁! 허공을 쳤다. 파리가 없다.") or True
        rng = self._pari_rng()
        if rng.random() >= B["pari.hit"]:
            p.pari_last = [self.t, 0]
            return p.say(rng.choice(("탁! 놓쳤다. 파리가 약 올리듯 빙빙 돈다.", "휙— 빗나갔다. 앞발을 싹싹 비빈다.")), "info") or True
        k = min(int(n), rng.choice((1, 1, 2, 2, 3)))
        p.pari = max(0.0, n - k)
        before = getattr(p, "pari_killed", 0)
        p.pari_killed = before + k
        p.pari_last = [self.t, k]
        bits = [f"탁! 파리 {k}마리!" if k > 1 else "탁! 한 마리 잡았다."]
        for m in (10, 50, 100):
            if before < m <= p.pari_killed:
                bits.append({10: "벌써 열 마리째. 손목이 제법 빠르다.", 50: "쉰 마리! 파리 잡기 명수 소리를 듣겠다.",
                             100: "백 마리! 마을 파리가 내 이름만 들어도 떤다."}[m])
                p.joy = max(getattr(p, "joy", 0.0), 20.0)
        if p.pari < 1:
            bits.append("이제 조용하다.")
        p.say(" ".join(bits), "good")
        return True

    def pari_view(self, p):
        """[파리 수, 많은가, 잡은 수, 마지막 탁 뒤 초, 마지막에 잡은 수]"""
        if p is None:
            return None
        n = getattr(p, "pari", 0.0)
        last = getattr(p, "pari_last", None)
        if n < 1 and not (last and self.t - last[0] < 3):
            return None
        return [int(n), 1 if n >= B["pari.many"] else 0, getattr(p, "pari_killed", 0),
                round(self.t - last[0], 1) if last else 99, last[1] if last else 0]
