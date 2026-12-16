"""요강 (팔백서른여섯째 장 "요강").

- 오줌(p.pee, 0~100)은 늘 조금씩(B["ygn.rate"]/초) 차고, 국·차·식혜·동동주·수박처럼 물기 많은 것을 먹으면
  B["ygn.drink"]씩 더 찬다. 낮에 깨어 바깥(쉼터 밖)에 있으면 B["ygn.day"] 넘을 때 풀숲에서 저절로 볼일을 본다.
- 밤에 자다가 B["ygn.wake"]를 넘으면 잠이 깬다 ("오줌 마렵다…").
  · 요강(레시피: 진흙 2 + 장작 1, 불가에서 굽는다)이 있으면 방 안에서 볼일(ygn_use) → 다시 잔다. 요강이 찬다.
  · 없으면 캄캄한 밖으로 나가야 한다: 쉼터 밖에 B["ygn.out"]초 있으면 볼일. 겨울밤엔 체온 B["ygn.cold"] 뚝.
  · 그냥 다시 자면 참는다: B["ygn.hold"]초 넘게 자면 B["ygn.wet"] 확률로 이불에 지도를 그린다
    (기쁨 깎임, 키 쓰고 소금 얻으러 갈 날 — kii.py). 아니면 또 깬다.
- 찬 요강은 아침에 비워야 한다(ygn_empty): 두엄 더미 곁이면 삭는 것 B["ygn.compost"] 더(거름이 빨리), 뒷간 곁이면 똥 하나 더.
  안 비우면 냄새: 파리가 꼬인다 (pari.pari_bait).
- 기록: ygn_wakes, ygn_uses, ygn_outs, ygn_wet, ygn_empties.
"""
import random

from ..config import B, ITEMS
from ..terrain import dist

POT = "요강"
DRINKS = ("국", "차", "식혜", "동동주", "막걸리", "수정과", "화채", "수박", "물", "숭늉", "미음", "죽")
HEAP = "두엄 더미"
DG = "뒷간"


class YogangSystem:
    COMMANDS = {"ygn_use": ("_cmd_ygn_use", True), "ygn_empty": ("_cmd_ygn_empty", True)}

    def _ygn_rng(self):
        r = getattr(self, "_ygn_r", None)
        if r is None:
            r = self._ygn_r = random.Random(41)
        return r

    def ygn_ate(self, p, item):
        """items._eat: 물기 많은 것을 먹으면 오줌이 찬다."""
        if p.bot:
            return
        f = (ITEMS.get(item) or {}).get("food") or {}
        if f.get("chamoe") or any(item.endswith(d) or d in item for d in DRINKS):
            p.pee = min(100.0, getattr(p, "pee", 0.0) + B["ygn.drink"])

    def ygn_smelly(self, p):
        """pari: 안 비운 요강은 파리를 부른다."""
        return bool(getattr(p, "ygn_full", 0)) and p.inv.get(POT, 0) > 0

    def _ygn_asleep(self, p):
        return bool(p.action and p.action.get("kind") == "sleep")

    def _ygn_relieve(self, p, msg, kind="info"):
        p.pee = 0.0
        p.ygn_woke = 0.0
        p.ygn_sleep0 = 0.0
        if msg:
            p.say(msg, kind)

    def _cmd_ygn_use(self, p, msg):
        if not p.inv.get(POT):
            return p.say("요강이 없다.") or True
        if getattr(p, "pee", 0.0) < 20:
            return p.say("아직 마렵지 않다.") or True
        if getattr(p, "ygn_full", 0):
            return p.say("요강이 벌써 찼다. 비우고 와야 한다.", "warn") or True
        p.ygn_full = 1
        p.ygn_uses = getattr(p, "ygn_uses", 0) + 1
        self._ygn_relieve(p, "방 안에서 요강에 쪼르륵— 시원하다. 이불 밖은 위험해. 아침에 비우자." if self.dark >= 0.5
                          else "요강에 볼일을 봤다. 비우러 가야겠다.", "good")
        return True

    def _cmd_ygn_empty(self, p, msg):
        if not getattr(p, "ygn_full", 0) or not p.inv.get(POT):
            return p.say("비울 요강이 없다.") or True
        heap = dg = None
        for s in self.structs.values():
            if dist(s.x, s.y, p.x, p.y) <= 3.5:
                if s.kind == HEAP:
                    heap = s
                elif s.kind == DG:
                    dg = s
        if not heap and not dg:
            return p.say("두엄 더미나 뒷간 곁에서 비우자.") or True
        p.ygn_full = 0
        p.ygn_empties = getattr(p, "ygn_empties", 0) + 1
        if heap:
            heap.inv["삭는"] = heap.inv.get("삭는", 0) + int(B["ygn.compost"])
            self.structs_changed = True
            p.say("요강을 두엄 더미에 쏟았다. 오줌 먹은 두엄은 잘 삭아 좋은 거름이 된다. 냇물에 요강을 헹궜다.", "good")
        else:
            dg.inv["똥"] = dg.inv.get("똥", 0) + 1
            self.structs_changed = True
            p.say("요강을 뒷간에 비웠다. 말끔하다.", "good")
        return True

    def _step_yogang(self, dt):
        self._ygn_acc = getattr(self, "_ygn_acc", 0.0) + dt
        if self._ygn_acc < 1.0:
            return
        t = self._ygn_acc
        self._ygn_acc = 0.0
        for p in self.people.values():
            if p.bot or not p.alive or not p.active or p.downed:
                continue
            pee = min(100.0, getattr(p, "pee", 0.0) + B["ygn.rate"] * t)
            p.pee = pee
            asleep = self._ygn_asleep(p)
            inside = self.in_shelter(p.x, p.y)
            if asleep:
                if pee < B["ygn.wake"]:
                    continue
                s0 = getattr(p, "ygn_sleep0", 0.0) or 0.0
                if getattr(p, "ygn_woke", 0.0):   # 깼다가 참고 다시 잤다
                    if not s0:
                        p.ygn_sleep0 = self.t
                        continue
                    if self.t - s0 < B["ygn.hold"]:
                        continue
                    p.ygn_sleep0 = 0.0
                    if self._ygn_rng().random() < B["ygn.wet"]:
                        p.ygn_wet = getattr(p, "ygn_wet", 0) + 1
                        p.joy = 0.0
                        self._ygn_relieve(p, "아뿔싸... 따뜻해서 좋았는데 이불에 지도를 그렸다. 아침에 키를 쓰고 이웃에게 소금 얻으러 가야 하나...", "warn")
                        continue
                p.action = None
                p.ygn_woke = self.t
                p.ygn_wakes = getattr(p, "ygn_wakes", 0) + 1
                p.say("오줌이 마려워 잠이 깼다. " + ("요강에 보자." if p.inv.get(POT) and not getattr(p, "ygn_full", 0)
                                                    else "밖은 캄캄하다... 얼른 나가서 보고 오자. 요강이 있으면 방 안에서 볼 텐데."), "warn")
                continue
            if inside or pee < 25:
                p.ygn_out = 0.0
                continue
            if getattr(p, "ygn_woke", 0.0) or pee >= B["ygn.day"]:
                out = getattr(p, "ygn_out", 0.0) + t
                p.ygn_out = out
                if out < B["ygn.out"]:
                    continue
                p.ygn_out = 0.0
                night = self.dark >= 0.5
                if getattr(p, "ygn_woke", 0.0):
                    p.ygn_outs = getattr(p, "ygn_outs", 0) + 1
                cold = night and self.season == "겨울"
                if cold:
                    p.warmth = max(0.0, p.warmth - B["ygn.cold"])
                self._ygn_relieve(p, ("으스스, 찬바람에 볼일을 보고 왔다. 얼른 이불 속으로!" if cold else "캄캄한 밖에서 얼른 볼일을 봤다. 풀벌레 소리만 들린다.")
                                  if night else ("풀숲에서 시원하게 볼일을 봤다." if self._ygn_rng().random() < 0.15 else None), "info")

    def ygn_view(self, p):
        """[오줌, 깨어서 마려운가, 요강 찼나, 요강 있나]"""
        if p is None or p.bot:
            return None
        pee = getattr(p, "pee", 0.0)
        woke = 1 if getattr(p, "ygn_woke", 0.0) and pee >= 20 and not self._ygn_asleep(p) else 0
        full = 1 if getattr(p, "ygn_full", 0) and p.inv.get(POT) else 0
        if not woke and not full and pee < 50:
            return None
        return [int(pee), woke, full, 1 if p.inv.get(POT) else 0]
