"""청설모 (팔백스물다섯째 장 "청설모").

- 겨울 빼고 낮에 나무 곁(B["csm.tree"]m)에 있으면 B["csm.every"]초마다 B["csm.spawn"] 확률로 귀 끝에 털이 뾰족한 **청설모**가
  나무줄기에 나타나 B["csm.stay"]초 동안 기웃댄다 (사람마다 하나, self.csm_wild, 저장 안 함). 뛰어서 다가가면 쪼르르 달아난다.
- 먹이 내밀기(csm_feed): 곁(B["csm.reach"]m)에서 도토리·잣·호두·밤·해바라기씨 하나. 날마다 한 번 정(p.csm_trust)이 든다.
  정이 B["csm.tame"] 쌓이면 손을 타 **어깨 위 청설모**가 된다 (p.csm_pet = 먹인 날).
- 어깨 위 청설모:
  · 가을에 나무를 하거나 열매를 따면 B["csm.find"] 확률로 도토리 하나를 물어다 준다 (csm_fetch, gathering).
  · 아침마다 외로움이 B["csm.lonely"] 가신다.
  · B["csm.hungry"]일 넘게 굶기면 숲으로 달아난다 (정도 처음부터). 아무 데서나 먹이를 주면 된다 (csm_feed).
- 기록: csm_trust, csm_pet, csm_feeds, csm_fetched, csm_tamed, csm_fled.
"""
import math
import random

from ..config import B
from ..terrain import dist

NUTS = ("도토리", "잣", "호두", "밤", "해바라기씨")


class CheongseolmoSystem:
    COMMANDS = {"csm_feed": ("_cmd_csm_feed", True)}

    def _csm_wilds(self):
        w = getattr(self, "csm_wild", None)
        if w is None:
            w = self.csm_wild = {}
        return w

    def _csm_tree(self, p, r):
        near = self.res_near(p.x, p.y, r, "tree", need_amt=False)
        return near[0][1] if near else None

    def _step_cheongseolmo(self, dt):
        self._csm_acc = getattr(self, "_csm_acc", 0.0) + dt
        if self._csm_acc < 1.0:
            return
        self._csm_acc = 0.0
        wilds = self._csm_wilds()
        if getattr(self, "_csm_day", None) != self.day_no:
            self._csm_day = self.day_no
            for p in self.people.values():
                if getattr(p, "csm_pet", None) is not None and not p.bot:
                    self.csm_morning(p)
        day_ok = self.season != "겨울" and self.dark < 0.3
        for pid in list(wilds):
            s = wilds[pid]
            p = self.people.get(pid)
            if not p or not p.present or self.t > s["until"] or not day_ok:
                del wilds[pid]
                continue
            if p.run and dist(p.x, p.y, s["x"], s["y"]) < B["csm.reach"] * 2:
                del wilds[pid]
                if p.active:
                    p.out.append({"k": "info", "m": "쪼르르! 청설모가 꼬리를 세우고 나무 위로 달아났다. 살금살금 다가가자."})
        if not day_ok or self.t - getattr(self, "_csm_roll_t", -1e9) < B["csm.every"]:
            return
        self._csm_roll_t = self.t
        for p in self.people.values():
            if p.bot or not p.active or not p.alive or p.waiting_train or p.id in wilds or getattr(p, "csm_pet", None) is not None:
                continue
            rng = getattr(self, "_csm_rng", None)
            if rng is None:
                rng = self._csm_rng = random.Random(7)   # 공용 w.rng 차례를 흔들지 않게 따로
            if rng.random() >= B["csm.spawn"]:
                continue
            t = self._csm_tree(p, B["csm.tree"])
            if not t:
                continue
            a = math.atan2(p.y - t.y, p.x - t.x)
            wilds[p.id] = {"x": t.x + math.cos(a) * 0.4, "y": t.y + math.sin(a) * 0.3, "until": self.t + B["csm.stay"]}
            if getattr(p, "csm_seen", 0) == 0:
                p.out.append({"k": "good", "m": "나무줄기에 귀 끝이 뾰족한 회색 청설모가 거꾸로 매달려 이쪽을 본다. 도토리라도 있으면 내밀어 볼까?"})
            p.csm_seen = getattr(p, "csm_seen", 0) + 1

    def _csm_nut(self, p):
        return next((n for n in NUTS if p.inv.get(n)), None)

    def _cmd_csm_feed(self, p, msg):
        nut = self._csm_nut(p)
        pet = getattr(p, "csm_pet", None)
        if pet is not None:
            if not nut:
                return p.say("청설모에게 줄 도토리·잣·호두·밤이 없다.") or True
            if pet == self.day_no:
                return p.say("오늘은 벌써 먹였다. 볼이 빵빵하다.") or True
            p.take(nut)
            p.csm_pet = self.day_no
            p.csm_feeds = getattr(p, "csm_feeds", 0) + 1
            p.say(f"어깨 위 청설모에게 {nut}을(를) 줬다. 두 손으로 붙잡고 오독오독 갉아 먹는다.", "good")
            return True
        s = self._csm_wilds().get(p.id)
        if not s or dist(s["x"], s["y"], p.x, p.y) > B["csm.reach"]:
            return p.say("먹이를 내밀 청설모가 곁에 없다.") or True
        if not nut:
            return p.say("내밀 도토리·잣·호두·밤이 없다.") or True
        if getattr(p, "csm_fed_day", None) == self.day_no:
            return p.say("청설모가 볼이 빵빵하다. 오늘은 그만. 내일 또 오자.") or True
        p.take(nut)
        p.csm_fed_day = self.day_no
        p.csm_feeds = getattr(p, "csm_feeds", 0) + 1
        p.csm_trust = getattr(p, "csm_trust", 0) + 1
        s["until"] = self.t + 20.0
        if p.csm_trust >= B["csm.tame"]:
            p.csm_pet = self.day_no
            p.csm_tamed = getattr(p, "csm_tamed", 0) + 1
            del self._csm_wilds()[p.id]
            p.say(f"{nut}을(를) 받아 든 청설모가 팔을 타고 쪼르르 올라와 어깨에 앉았다! 이제 내 청설모다. 굶기지 말자.", "good")
            return True
        p.say(f"손바닥에 {nut}을(를) 올려 가만히 내밀었다. 청설모가 조심조심 내려와 낚아채 간다. (정 {p.csm_trust}/{int(B['csm.tame'])})", "good")
        return True

    def csm_fetch(self, p, r):
        """gathering: 어깨 위 청설모가 가을에 도토리를 물어 온다."""
        if getattr(p, "csm_pet", None) is None or p.bot or self.season != "가을" or r.kind not in ("tree", "bush"):
            return False
        if self.rng.random() >= B["csm.find"]:
            return False
        if p.add("도토리", 1) <= 0:
            return False
        p.csm_fetched = getattr(p, "csm_fetched", 0) + 1
        p.out.append({"k": "got", "m": "+도토리 1", "item": "도토리"})
        p.say("어깨 위 청설모가 쪼르르 내려가더니 도토리 하나를 물고 왔다.", "good")
        return True

    def csm_morning(self, p):
        """날이 바뀔 때마다 (_step_cheongseolmo)."""
        pet = getattr(p, "csm_pet", None)
        if pet is None:
            return
        if self.day_no - pet > B["csm.hungry"]:
            p.csm_pet = None
            p.csm_trust = 0
            p.csm_fled = getattr(p, "csm_fled", 0) + 1
            if p.active:
                p.say("배고픈 청설모가 어깨에서 뛰어내려 숲으로 달아났다... 며칠이나 굶겼다.", "warn")
            return
        self.lonely_ease(p, B["csm.lonely"])   # 외로움 (oeroum.py)

    def csm_view(self, p):
        """[들 청설모 [x, y] 또는 None, 정, 어깨 위인가, 굶은 날, 오늘 먹였나]."""
        if p is None:
            return None
        s = self._csm_wilds().get(p.id)
        pet = getattr(p, "csm_pet", None)
        trust = getattr(p, "csm_trust", 0)
        if not s and pet is None:
            return None
        fed = (pet == self.day_no) if pet is not None else getattr(p, "csm_fed_day", None) == self.day_no
        return [[round(s["x"], 2), round(s["y"], 2)] if s else None, trust, 1 if pet is not None else 0,
                (self.day_no - pet) if pet is not None else 0, 1 if fed else 0]
