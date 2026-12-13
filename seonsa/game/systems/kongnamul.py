"""콩나물 (육백열아홉째 장 "콩나물").

- 콩나물 앉히기(knm_start): 시루(가방) + 콩 B["knm.beans"]. 시루 바닥에 짚을 깔고 불린 콩을 앉혀 보자기로 덮는다.
  (p.knm = {"d": 앉힌 날, "g": 자란 날, "w": 오늘 물 준 번, "wd": 물 준 날, "t": 마지막 물 준 때, "dry": 목마른 날})
- 물 주기(knm_water): 물 토기(→ 빈 토기)나 강가에서. 하루 B["knm.need"]번, B["knm.gap"]초 넘게 띄워 준다.
  날이 바뀔 때(_step_kongnamul) 어제 다 줬으면 하루 자라고, 못 줬으면 목마른 날 +1.
  목마른 날이 B["knm.dry"]번이면 콩나물이 말라 버린다 (시루는 남는다).
- B["knm.days"]일 자라면 거두기(knm_take): 콩 하나에 B["knm.yield"]줌 "콩나물". 겨울에도 방 안에서 키우는 푸성귀.
- 콩나물국(레시피: 콩나물 2 + 물 토기 1, 불): 시원하고 따끈한 국. 먹으면(items, knm_ate)
  술기운이 싹 가시고(해장, tipsy_until), 고뿔이면 crc32 로 B["knm.cure"] 확률로 낫는다.
- 기록: knm, knm_grown, knm_lost, knm_waters, knm_soups.
"""
import zlib

from ..config import B

POT = "시루"
BEAN = "콩"
SPROUT = "콩나물"
SOUP = "콩나물국"


class KongnamulSystem:
    COMMANDS = {"knm_start": ("_cmd_knm_start", True), "knm_water": ("_cmd_knm_water", True),
                "knm_take": ("_cmd_knm_take", True)}

    def _knm_ready(self, p):
        k = getattr(p, "knm", None)
        return bool(k) and k.get("g", 0) >= B["knm.days"]

    def _cmd_knm_start(self, p, msg):
        if getattr(p, "knm", None):
            return p.say("시루엔 벌써 콩나물이 자라고 있다.") or True
        if not p.has(POT):
            return p.say("시루가 있어야 한다. 진흙으로 바닥에 구멍 뚫린 시루를 굽자.") or True
        n = int(B["knm.beans"])
        if p.inv.get(BEAN, 0) < n:
            return p.say(f"콩이 {n}줌 있어야 한다.") or True
        p.take(BEAN, n)
        p.knm = {"d": self.day_no, "g": 0, "w": 0, "wd": self.day_no, "t": -1e9, "dry": 0, "n": n}
        p.say("시루 바닥에 짚을 깔고 불린 콩을 앉혔다. 보자기로 덮어 볕을 가렸다. 하루 두 번씩 물을 주자. 콩나물은 물 먹고 큰다.", "good")
        return True

    def _cmd_knm_water(self, p, msg):
        k = getattr(p, "knm", None)
        if not k:
            return p.say("시루에 콩을 앉혀야 물을 준다.") or True
        if self._knm_ready(p):
            return p.say("콩나물이 다 컸다. 거두자.") or True
        if k.get("wd") != self.day_no:
            k["wd"], k["w"] = self.day_no, 0
        if k["w"] >= B["knm.need"]:
            return p.say("오늘 물은 넉넉히 줬다. 너무 주면 뿌리가 썩는다.") or True
        if self.t - k.get("t", -1e9) < B["knm.gap"]:
            return p.say("방금 물을 줬다. 조금 있다 또 주자.") or True
        river = self.hic_water(p) and not p.has("물 토기")
        if not p.has("물 토기") and not river:
            return p.say("물 토기가 있거나 강가여야 물을 준다.") or True
        if not river:
            p.take("물 토기", 1)
            p.add("토기")
        k["w"] += 1
        k["t"] = self.t
        p.knm = k
        p.knm_waters = getattr(p, "knm_waters", 0) + 1
        p.say("보자기를 들추고 시루에 물을 쪼르륵 부었다. 물이 바닥 구멍으로 졸졸 빠진다. 노란 콩 대가리가 오종종하다.", "good")
        return True

    def _cmd_knm_take(self, p, msg):
        if not self._knm_ready(p):
            return p.say("콩나물이 아직 덜 컸다.") or True
        n = int(p.knm.get("n", B["knm.beans"])) * int(B["knm.yield"])
        got = p.add(SPROUT, n)
        if got <= 0:
            return p.say("가방이 꽉 찼다.") or True
        p.knm = None
        p.knm_grown = getattr(p, "knm_grown", 0) + 1
        p.out.append({"k": "got", "m": f"+{SPROUT} {got}", "item": SPROUT})
        p.say(f"보자기를 걷으니 노란 콩나물이 시루 가득 빽빽하다! {got}줌을 뽑았다. 국을 끓이자.", "good")
        if p.knm_grown == 1:
            self.chr_add(f"{p.name}이(가) 시루에 콩나물을 길렀다")
        return True

    def _step_kongnamul(self, dt):
        self._knm_acc = getattr(self, "_knm_acc", 0.0) + dt
        if self._knm_acc < 10.0:
            return
        self._knm_acc = 0.0
        for p in self.people.values():
            k = getattr(p, "knm", None)
            if p.bot or not k or self._knm_ready(p):
                continue
            last = k.get("chk", k["d"])
            if last == self.day_no:
                continue
            for d in range(last, self.day_no):   # 지나간 날마다 셈한다 (자고 일어나면 여러 날일 수 있다)
                if k.get("wd") == d and k.get("w", 0) >= B["knm.need"]:
                    k["g"] = k.get("g", 0) + 1
                elif d != k["d"]:                      # 앉힌 날은 봐준다
                    k["dry"] = k.get("dry", 0) + 1
            k["chk"] = self.day_no
            if k.get("dry", 0) >= B["knm.dry"]:
                p.knm = None
                p.knm_lost = getattr(p, "knm_lost", 0) + 1
                if p.active:
                    p.say("시루를 들춰 보니 콩나물이 비쩍 말라 버렸다... 물을 자주 못 줬다. 시루는 남았다.", "warn")
                continue
            p.knm = k
            if self._knm_ready(p) and p.active:
                p.say("시루 보자기가 불룩하다. 콩나물이 다 컸다!", "good")

    def knm_ate(self, p, item):
        """items: 콩나물국을 먹었다."""
        if item != SOUP:
            return
        p.knm_soups = getattr(p, "knm_soups", 0) + 1
        bits = []
        if getattr(p, "tipsy_until", 0) > self.t:
            p.tipsy_until = self.t
            bits.append("속이 확 풀린다. 술기운이 싹 가셨다.")
        if getattr(p, "ill", "") == "고뿔" and (zlib.crc32(f"knm:{p.id}:{p.knm_soups}".encode()) % 1000) / 1000.0 < B["knm.cure"]:
            self.cure(p)
            bits.append("땀을 한 바가지 흘리고 나니 고뿔이 떨어졌다.")
        if bits:
            p.say(" ".join(bits), "good")

    def knm_view(self, p):
        """[자란 날, 다 클 날, 오늘 물 준 번, 하루 물, 목마른 날, 거둘 수 있음, 지금 물 줄 수 있음] — 콩나물이 자랄 때만."""
        k = getattr(p, "knm", None)
        if p.bot or not k:
            return None
        w = k.get("w", 0) if k.get("wd") == self.day_no else 0
        ready = self._knm_ready(p)
        can_water = 1 if (not ready and w < B["knm.need"] and self.t - k.get("t", -1e9) >= B["knm.gap"]
                          and (p.has("물 토기") or self.hic_water(p))) else 0
        return [k.get("g", 0), int(B["knm.days"]), w, int(B["knm.need"]), k.get("dry", 0), 1 if ready else 0, can_water]
