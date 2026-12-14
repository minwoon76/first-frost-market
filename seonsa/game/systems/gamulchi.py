"""가물치 (칠백서른여섯째 장 "가물치").

- 살아난 둠벙(dbg_alive)이 B["gmc.days"]일 넘게 고여 있으면, 여름·가을 날마다 B["gmc.chance"] 확률로 가물치가 든다
  (둠벙 짐 "가물치" = 1). 임자에게 알린다. 가물치는 미꾸라지를 다 잡아먹는다 — 둠벙 건지기에 미꾸라지가 안 나온다 (gmc_block).
- 가물치는 아가미 말고도 공기로 숨을 쉰다: B["gmc.cycle"]초마다 B["gmc.up"]초 동안 물 위로 머리를 내밀고 "뻐끔" 숨을 쉰다
  (둠벙마다 때가 다르다, gmc_up).
- 가물치 잡기 (gmc_catch{id}): 둠벙 곁 B["gmc.reach"]m.
  · 떠올랐을 때 잡으면: 족대가 있으면 틀림없이, 맨손이면 B["gmc.hand"] 확률 (미끌미끌, 힘이 세다).
  · 가라앉았을 때 헛손질하면 첨벙! 놀라서 B["gmc.scare"]초 동안 안 떠오른다.
- 가물치(물건) → 가물치 곰국 (레시피, 토기·불): 몸을 추스르는 보양식.
- 기록: gmc_seen(든 것을 안 번), gmc_caught, gmc_miss.
"""
import zlib

from ..config import B
from ..terrain import dist

FISH = "가물치"


class GamulchiSystem:
    COMMANDS = {"gmc_catch": ("_cmd_gmc_catch", True)}

    def _step_gamulchi(self, dt):
        self._gmc_acc = getattr(self, "_gmc_acc", 0.0) + dt
        if self._gmc_acc < 30.0:
            return
        self._gmc_acc = 0.0
        if self.season not in ("여름", "가을"):
            return
        for s in self.ponds():
            if s.kind != "둠벙" or s.inv.get(FISH) or s.inv.get("가물치본날") == self.day_no:
                continue
            s.inv["가물치본날"] = self.day_no
            if not self.dbg_alive(s) or s.inv.get("산 지", 0) < B["gmc.days"]:
                continue
            if zlib.crc32(f"gmc:{s.id}:{self.day_no}".encode()) % 10000 >= B["gmc.chance"] * 10000:
                continue
            s.inv[FISH] = 1
            self.structs_changed = True
            o = self.people.get(s.owner)
            if o and o.alive and not o.bot:
                o.gmc_seen = getattr(o, "gmc_seen", 0) + 1
                o.say("둠벙 물이 크게 출렁였다. 시커먼 등에 뱀 머리… 가물치가 들어왔다! 미꾸라지를 다 잡아먹겠다. "
                      "가물치는 가끔 물 위로 머리를 내밀고 숨을 쉰다 — 그때를 노려 잡자.", "warn")

    def gmc_up(self, s):
        """가물치가 지금 물 위에 떠 있나."""
        if not s.inv.get(FISH) or self.t < s.inv.get("가물치놀람", 0.0):
            return False
        cyc = B["gmc.cycle"]
        return (self.t + (s.id * 7.3) % cyc) % cyc < B["gmc.up"]

    def gmc_next(self, s):
        """다음에 떠오르기까지 초."""
        cyc = B["gmc.cycle"]
        t0 = max(self.t, s.inv.get("가물치놀람", 0.0))
        ph = (t0 + (s.id * 7.3) % cyc) % cyc
        return (t0 - self.t) + (0.0 if ph < B["gmc.up"] else cyc - ph)

    def gmc_block(self, p, s):
        """dumbeong 건지기: 가물치가 있으면 미꾸라지가 없다."""
        if not s.inv.get(FISH):
            return False
        p.say("소쿠리로 바닥을 훑었는데 미꾸라지가 한 마리도 없다. 가물치가 다 잡아먹었다! 가물치부터 잡자.", "warn")
        return True

    def _cmd_gmc_catch(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != "둠벙" or not s.inv.get(FISH):
            return p.say("가물치가 든 둠벙 곁에서 잡자.") or True
        if dist(s.x, s.y, p.x, p.y) > B["gmc.reach"]:
            return p.say("둠벙 곁으로 가자.") or True
        if s.owner != p.id:
            return p.say("남의 둠벙이다.") or True
        if not self.gmc_up(s):
            s.inv["가물치놀람"] = self.t + B["gmc.scare"]
            p.gmc_miss = getattr(p, "gmc_miss", 0) + 1
            self.structs_changed = True
            return p.say("첨벙! 물만 쳤다. 가물치가 놀라 바닥 진흙으로 숨어 버렸다. 한참 있어야 다시 올라온다. 숨 쉬러 머리를 내밀 때를 기다리자.", "warn") or True
        if not p.has("족대") and self.rng.random() >= B["gmc.hand"]:
            s.inv["가물치놀람"] = self.t + B["gmc.scare"] * 0.5
            p.gmc_miss = getattr(p, "gmc_miss", 0) + 1
            return p.say("두 손으로 덥석 움켜쥐었는데 꼬리를 한 번 치더니 쑥 빠져나갔다! 힘이 장사다. 족대가 있으면 좋을 텐데.", "warn") or True
        if p.add(FISH, 1) <= 0:
            return p.say("가방이 꽉 찼다.") or True
        s.inv.pop(FISH, None)
        s.inv.pop("가물치놀람", None)
        self.structs_changed = True
        p.gmc_caught = getattr(p, "gmc_caught", 0) + 1
        how = "족대를 쑥 밀어 넣어" if p.has("족대") else "두 손으로 아가미 밑을 꽉 움켜쥐어"
        p.say(f"뻐끔 숨 쉬러 올라온 순간, {how} 건져 올렸다! 팔뚝만 한 가물치가 펄떡인다. 이제 둠벙에 미꾸라지가 다시 늘겠다. 푹 고면 가물치 곰국이다.", "good")
        if p.gmc_caught == 1:
            self.chr_add(f"{p.name}이(가) 둠벙에서 숨 쉬러 올라온 가물치를 잡았다")
        return True

    def gmc_view(self, p):
        """[[둠벙 id, x, y, 떠 있나, 다음 떠오르기까지 초]] (내 둠벙, 가물치 든 것)."""
        if p.bot:
            return None
        out = [[s.id, round(s.x, 1), round(s.y, 1), int(self.gmc_up(s)), round(self.gmc_next(s), 1)]
               for s in self.ponds() if s.kind == "둠벙" and s.inv.get(FISH) and s.owner == p.id and dist(s.x, s.y, p.x, p.y) <= 60]
        return out or None
