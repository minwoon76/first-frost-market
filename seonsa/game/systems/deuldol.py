"""들돌 (칠백일곱째 장 "들돌").

- 마을 빈터(dld_spot)에 반들반들 닳은 둥근 **들돌**이 놓여 있다. 이 돌을 어깨 위로 들어 올려야 어른 몫을 한다는 옛말.
- 들기 (dld_lift, 돌 곁 B["dld.reach"]m, 하루 한 번): 기운(stamina) B["dld.stam"] 넘고 배가 B["dld.hunger"] 넘어야 제대로 힘을 쓴다.
  · 들 때마다 힘이 붙는다 (p.dld_pow +1). B["dld.need"]번째에 비로소 어깨 위로 — 그 전엔 무릎·허리·가슴까지.
  · 지치거나 배고픈데 무리하면 허리를 삐끗한다 (체력 −B["dld.strain"], 힘은 안 붙는다).
  · 한 번 들면(dld_done) 짐을 B["dld.cap"]개 더 진다 (entities.inv_cap). 곁(B["dld.crowd"]m)에서 본 주민들은 마음이 오른다(helped +1).
- 기록: dld_lifts, dld_strains, dld_done.
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, MEADOW, WRECK, dist, river_w, river_x

STAGES = ("무릎께까지 겨우 굴려 올렸다", "허리춤까지 들었다가 쿵 내려놓았다", "가슴팍까지 끌어안아 올렸다", "턱밑까지 올렸는데 팔이 부들부들 떨린다")


class DeuldolSystem:
    COMMANDS = {"dld_lift": ("_cmd_dld_lift", True)}

    def dld_spot(self):
        c = getattr(self, "_dld_cache", None)
        if c is not None:
            return c
        side = 1 if CAMP[0] >= river_x(CAMP[1]) else -1
        best = None
        for k in range(200):
            h = zlib.crc32(f"dld:{k}".encode())
            a = math.radians(h % 360)
            r = 10 + (h >> 9) % 10
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if self.cell(x, y) != MEADOW or dist(x, y, WRECK[0], WRECK[1]) < 30:
                continue
            if (x - river_x(y)) * side <= river_w(y) / 2 + 5:
                continue
            best = (round(x, 1), round(y, 1))
            break
        self._dld_cache = best or (round(CAMP[0] + 14, 1), round(CAMP[1] - 6, 1))
        return self._dld_cache

    def _cmd_dld_lift(self, p, msg):
        x, y = self.dld_spot()
        if dist(p.x, p.y, x, y) > B["dld.reach"]:
            return p.say("들돌 곁으로 가자.") or True
        if getattr(p, "dld_day", None) == self.day_no:
            return p.say("오늘은 팔이 후들거린다. 들돌은 하루 한 번, 내일 또 들자.") or True
        p.dld_day = self.day_no
        if p.stamina < B["dld.stam"] or p.hunger < B["dld.hunger"]:
            p.dld_strains = getattr(p, "dld_strains", 0) + 1
            p.hp = max(1.0, p.hp - B["dld.strain"])
            p.stamina = max(0.0, p.stamina - B["dld.cost"] / 2)
            return p.say("기운도 없고 배도 고픈데 무리해서 들다가 허리를 삐끗했다! 아이고... 든든히 먹고 쉬어서 다시 하자.", "warn") or True
        p.stamina = max(0.0, p.stamina - B["dld.cost"])
        p.dld_lifts = getattr(p, "dld_lifts", 0) + 1
        if getattr(p, "dld_done", False):
            p.joy = max(getattr(p, "joy", 0.0), B["dld.joy"] / 2)
            return p.say("들돌을 번쩍 들어 어깨 위로 넘겼다. 쿵! 이젠 몸이 기억한다.", "good") or True
        p.dld_pow = getattr(p, "dld_pow", 0) + 1
        need = max(1, int(B["dld.need"]))
        if p.dld_pow < need:
            k = min(len(STAGES) - 1, int((p.dld_pow - 1) * len(STAGES) / max(1, need - 1)))
            return p.say(f"끙... 들돌을 {STAGES[k]}. 날마다 들면 힘이 붙는다. ({p.dld_pow}/{need})", "info") or True
        p.dld_done = True
        p.joy = max(getattr(p, "joy", 0.0), B["dld.joy"])
        crowd = [o for o in self.people.values() if o is not p and o.alive and dist(o.x, o.y, p.x, p.y) <= B["dld.crowd"]]
        for o in crowd:
            if o.bot:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            elif getattr(o, "active", False):
                o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 들돌을 어깨 위로 넘겼다! 이제 어른 몫을 한다."})
        p.say(f"으라차차! 들돌을 어깨 위로 번쩍 넘겼다! 이제 어른 한 몫이다. 짐을 {int(B['dld.cap'])}개 더 질 수 있겠다."
              + (f" 지켜보던 {len(crowd)}명이 손뼉을 친다." if crowd else ""), "good")
        self.chr_add(f"{p.name}이(가) 마을 들돌을 어깨 위로 들어 올렸다")
        self.broadcast(f"{p.name}이(가) 들돌을 들었다! 이제 어른 몫을 한다.", "info", x=p.x, y=p.y)
        return True

    def dld_view(self, p):
        """[x, y, 오늘 들었나, 힘, 든 적 있나] — B["dld.show"]m 안."""
        if p.bot:
            return None
        x, y = self.dld_spot()
        if dist(x, y, p.x, p.y) > B["dld.show"]:
            return None
        return [x, y, 1 if getattr(p, "dld_day", None) == self.day_no else 0, getattr(p, "dld_pow", 0), 1 if getattr(p, "dld_done", False) else 0]
