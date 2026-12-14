"""물장군 (칠백서른둘째 장 "물장군").

- 여름, 물 댄 논마다 날마다 B["mjn.chance"] 확률로 물장군이 든다 (논 inv "물장군" = 1). 낮엔 진흙 속에 숨어 안 보인다.
  · 물장군 든 논에서 김을 매면 맨발을 B["mjn.bite"] 확률로 콕 찔린다: 체력 −B["mjn.hurt"] (kimmae → mjn_bite).
  · 논 속 올챙이·미꾸라지를 잡아먹어 논에서 미꾸라지가 덜 잡힌다 (mjn_miku 배율 B["mjn.miku"]).
- 잡기 (mjn_catch{id}): 밤(어둠 ≥ B["mjn.dark"])에 불 붙은 횃불을 들고 논 곁(B["mjn.r"]m)에 서면 불빛에 꾀어 물 위로 떠오른다.
  소쿠리로 떠서 잡는다 → **물장군** 1 (논에서 사라진다). 낮엔 못 잡는다.
- 기록: mjn_caught, mjn_bitten.
"""
import zlib

from ..config import B
from ..terrain import dist

KEY, BUG, SCOOP = "물장군", "물장군", "소쿠리"


class MuljanggunSystem:
    COMMANDS = {"mjn_catch": ("_cmd_mjn_catch", True)}

    def _mjn_paddies(self):
        return [s for s in self.structs.values() if s.kind == "논"]

    def _step_muljanggun(self, dt):
        if self.season != "여름" or getattr(self, "_mjn_day", None) == self.day_no:
            return
        self._mjn_day = self.day_no
        for s in self._mjn_paddies():
            if s.inv.get(KEY):
                continue
            if zlib.crc32(f"mjn:{s.id}:{self.day_no}".encode()) % 1000 / 1000.0 < B["mjn.chance"]:
                s.inv[KEY] = 1
                self.structs_changed = True

    def mjn_bite(self, p, s):
        """kimmae._finish_kim: 물장군 든 논에서 김매다 찔림. 덧붙일 말."""
        if s.kind != "논" or not s.inv.get(KEY) or self.rng.random() >= B["mjn.bite"]:
            return ""
        p.hp = max(1.0, p.hp - B["mjn.hurt"])
        p.mjn_bitten = getattr(p, "mjn_bitten", 0) + 1
        return " 앗, 따끔! 진흙 속 물장군이 앞발로 맨발을 콱 찔렀다. 밤에 횃불을 들고 와 잡아내자."

    def mjn_miku(self, s):
        """miku: 물장군 든 논은 미꾸라지가 덜 잡힌다."""
        return B["mjn.miku"] if s is not None and s.inv.get(KEY) else 1.0

    def _mjn_lit(self, p):
        return getattr(p, "torch", 0) > 0

    def _mjn_night(self):
        return self.dark >= B["mjn.dark"]

    def _mjn_near(self, p, r):
        best = None
        for s in self._mjn_paddies():
            if not s.inv.get(KEY):
                continue
            d = dist(s.x, s.y, p.x, p.y)
            if d <= r and (best is None or d < best[0]):
                best = (d, s)
        return best[1] if best else None

    def _cmd_mjn_catch(self, p, msg):
        s = self.structs.get(msg.get("id")) if msg.get("id") is not None else self._mjn_near(p, B["mjn.r"])
        if s is None or s.kind != "논" or not s.inv.get(KEY) or dist(s.x, s.y, p.x, p.y) > B["mjn.r"]:
            return p.say("물장군 든 논 곁으로 가자.") or True
        if not self._mjn_night() or not self._mjn_lit(p):
            return p.say("낮엔 진흙 속에 숨어 안 보인다. 밤에 횃불을 들고 오면 불빛에 꾀어 떠오른다.") or True
        if not p.inv.get(SCOOP):
            return p.say("소쿠리가 있어야 떠낸다.") or True
        if p.add(BUG) == 0:
            return p.say("가방이 꽉 찼다.") or True
        s.inv.pop(KEY, None)
        self.structs_changed = True
        p.mjn_caught = getattr(p, "mjn_caught", 0) + 1
        p.say("횃불을 비추자 넓적한 물장군이 불빛을 보고 물 위로 떠올랐다. 소쿠리로 휙 떠냈다! 집게 같은 앞발을 허우적거린다. "
              "이제 논 올챙이·미꾸라지가 무사하겠다.", "good")
        return True

    def mjn_view(self, p):
        """곁 논의 물장군 [[논 id, x, y, 떠올랐나]] (B["mjn.show"]m 안)."""
        if p.bot or self.season != "여름":
            return None
        up = 1 if self._mjn_night() and self._mjn_lit(p) else 0
        out = [[s.id, round(s.x, 1), round(s.y, 1), up if dist(s.x, s.y, p.x, p.y) <= B["mjn.lure"] else 0]
               for s in self._mjn_paddies() if s.inv.get(KEY) and dist(s.x, s.y, p.x, p.y) <= B["mjn.show"]]
        out = [e for e in out if e[3] or getattr(p, "mjn_bitten", 0) > 0]   # 낮엔 찔려 본 사람만 안다
        return out or None
