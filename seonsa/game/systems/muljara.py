"""물자라 (칠백서른여덟째 장 "물자라").

- 여름 논에서 김을 매다 보면 (kimmae → mjr_find) B["mjr.chance"] 확률로 등에 알을 잔뜩 업은 물자라를 줍는다 (가방 "물자라").
  물자라는 아빠가 알을 등에 지고 다니며 지킨다. 물 밖에선 B["mjr.live"]초 지나면 알이 말라 버린다 (mjr_dried).
- 놓아주기 (mjr_free): 논 곁(B["mjr.reach"]m)에서 물에 놓아준다 → 그 논 짐 "물자라" = 놓아준 날.
  B["mjr.days"]일 동안 알에서 깬 새끼들이 장구벌레를 잡아먹어, 그 논 B["mjr.r"]m 안에선 여름밤 모기가 B["mjr.mosq"]배 (mosquito → mjr_mosq).
- 기록: mjr_found, mjr_freed, mjr_dried.
"""
from ..config import B
from ..terrain import dist

BUG, KEY = "물자라", "물자라"


class MuljaraSystem:
    COMMANDS = {"mjr_free": ("_cmd_mjr_free", True)}

    def mjr_find(self, p, s):
        """kimmae 김매기 끝: 덧붙일 글."""
        if s.kind != "논" or self.season != "여름" or p.bot or p.has(BUG):
            return ""
        if self.rng.random() >= B["mjr.chance"]:
            return ""
        if p.add(BUG, 1) <= 0:
            return ""
        p.mjr_t = self.t
        p.mjr_found = getattr(p, "mjr_found", 0) + 1
        return (" 김 뿌리에 매달려 납작한 벌레가 딸려 나왔다. 등에 동글동글한 알을 빼곡히 업었다 — 물자라다!"
                " 물자라는 아빠가 알을 업고 지킨다. 알이 마르기 전에 논물에 놓아주자.")

    def _step_muljara(self, dt):
        self._mjr_acc = getattr(self, "_mjr_acc", 0.0) + dt
        if self._mjr_acc < 2.0:
            return
        self._mjr_acc = 0.0
        for p in self.people.values():
            if p.bot or not p.alive or not p.has(BUG):
                continue
            t0 = getattr(p, "mjr_t", None)
            if t0 is None:
                p.mjr_t = self.t
                continue
            if self.t - t0 >= B["mjr.live"]:
                p.take(BUG, p.inv.get(BUG, 0))
                p.mjr_t = None
                p.mjr_dried = getattr(p, "mjr_dried", 0) + 1
                p.say("가방 속 물자라 등의 알이 바싹 말라 버렸다. 아빠 물자라도 꼼짝을 안 한다… 빨리 놓아줄걸.", "warn")

    def _mjr_paddy(self, p):
        best = None
        for s in self.structs.values():
            if s.kind != "논":
                continue
            d = dist(s.x, s.y, p.x, p.y)
            if d <= B["mjr.reach"] and (best is None or d < best[0]):
                best = (d, s)
        return best[1] if best else None

    def _cmd_mjr_free(self, p, msg):
        if not p.has(BUG):
            return p.say("놓아줄 물자라가 없다.") or True
        s = self._mjr_paddy(p)
        if s is None:
            return p.say("논 곁으로 가서 논물에 놓아주자.") or True
        p.take(BUG)
        p.mjr_t = None
        s.inv[KEY] = self.day_no
        self.structs_changed = True
        p.mjr_freed = getattr(p, "mjr_freed", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["mjr.joy"])
        p.say("논물에 살며시 내려놓으니 물자라가 알을 업은 채 벼 포기 사이로 헤엄쳐 들어간다. "
              "새끼들이 깨면 장구벌레를 잡아먹어 이 논 둘레엔 모기가 덜하겠다.", "good")
        if p.mjr_freed == 1:
            self.chr_add(f"{p.name}이(가) 알을 업은 아빠 물자라를 논에 놓아주었다")
        return True

    def _mjr_live(self, s):
        d = s.inv.get(KEY)
        return d is not None and self.day_no - int(d) <= int(B["mjr.days"])

    def mjr_mosq(self, p):
        """mosquito: 물자라 새끼가 사는 논 곁."""
        if self.season != "여름":
            return 1.0
        for s in self.structs.values():
            if s.kind == "논" and self._mjr_live(s) and dist(s.x, s.y, p.x, p.y) <= B["mjr.r"]:
                return B["mjr.mosq"]
        return 1.0

    def mjr_view(self, p):
        """[가진 물자라 알 마를 때까지 초(없으면 −1), 곁 논 id(없으면 0), [[물자라 사는 논 x, y]]] 또는 None."""
        if p.bot:
            return None
        left = -1
        if p.has(BUG) and getattr(p, "mjr_t", None) is not None:
            left = max(0, round(B["mjr.live"] - (self.t - p.mjr_t)))
        near = self._mjr_paddy(p) if p.has(BUG) else None
        live = [[round(s.x, 1), round(s.y, 1)] for s in self.structs.values()
                if s.kind == "논" and self._mjr_live(s) and dist(s.x, s.y, p.x, p.y) <= 60]
        if left < 0 and not live:
            return None
        return [left, near.id if near else 0, live]
