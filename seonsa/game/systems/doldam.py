"""돌담 (육백열여덟째 장 "돌담").

- 돌담(Struct, place "stonewall": 돌 6): 집 곁에 둥근 돌을 얼기설기 쌓아 올린 담. 처음엔 무릎 높이 (inv "쌓은" = 6).
- 돌 얹기(dam_stack{id}): 담 곁(B["dam.reach"]m)에서 가방의 돌을 한 번에 B["dam.per"]개까지 얹는다 (모두 B["dam.full"]개까지).
  누구 담이든 얹을 수 있다 — 남의 담에 얹으면 담 주인이 고마워한다 (봇이면 정 +1).
- 지나가던 아는 이웃(봇)이 하루 한 번, crc32 로 B["dam.bot"] 확률로 돌 하나를 얹어 준다 (_step_doldam). 마을이 같이 쌓는 담.
- 돌담은 바람을 막는다: 겨울 돌담 B["dam.r"]m 안은 추위가 ×(1 − B["dam.wind"]×쌓인 정도) (weather_cold, dam_cold).
  구멍 숭숭한 돌담은 바람을 흩뜨릴 뿐 쓰러지지 않는다.
- 다 쌓으면(B["dam.full"]) 마을 이야기에 남는다.
- 기록: dam_built, dam_stones(얹은 돌), dam_helped(남의 담에 얹은 번), dam_bot_day(저장 안 함).
"""
import zlib

from ..config import B
from ..terrain import dist

WALL = "돌담"
STONE = "돌"


class DoldamSystem:
    COMMANDS = {"dam_stack": ("_cmd_dam_stack", True)}

    def dam_built_note(self, p, name):
        if name != WALL:
            return
        p.dam_built = getattr(p, "dam_built", 0) + 1
        for s in self.structs.values():
            if s.kind == WALL and s.owner == p.id and not s.inv.get("쌓은"):
                s.inv["쌓은"] = 6
                self.structs_changed = True
        if p.dam_built <= 1 and not p.bot:
            p.say("둥근 돌을 얼기설기 무릎 높이로 쌓았다. 돌이 생길 때마다 하나씩 더 얹자. 담이 높아질수록 겨울바람이 덜 든다.", "good")

    def dam_fill(self, s):
        return min(1.0, s.inv.get("쌓은", 6) / max(1, B["dam.full"]))

    def dam_cold(self, p):
        if self.season != "겨울":
            return 1.0
        best = 0.0
        r = B["dam.r"]
        for s in self.structs.values():
            if s.kind == WALL and abs(s.x - p.x) <= r and abs(s.y - p.y) <= r and dist(s.x, s.y, p.x, p.y) <= r:
                best = max(best, self.dam_fill(s))
        return 1.0 - B["dam.wind"] * best

    def _cmd_dam_stack(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != WALL:
            return p.say("돌담이 아니다.") or True
        if dist(s.x, s.y, p.x, p.y) > B["dam.reach"]:
            return p.say("돌담 곁으로 가자.") or True
        have = s.inv.get("쌓은", 6)
        room = int(B["dam.full"]) - int(have)
        if room <= 0:
            return p.say("돌담이 다 쌓였다. 더 얹으면 무너진다.") or True
        n = min(room, int(B["dam.per"]), p.inv.get(STONE, 0))
        if n <= 0:
            return p.say("얹을 돌이 없다. 둥글둥글한 돌을 주워 오자.") or True
        p.take(STONE, n)
        s.inv["쌓은"] = int(have) + n
        self.structs_changed = True
        p.dam_stones = getattr(p, "dam_stones", 0) + n
        o = self.people.get(s.owner)
        tail = ""
        if o and o is not p:
            p.dam_helped = getattr(p, "dam_helped", 0) + 1
            if o.bot:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            tail = f" {o.name}의 담이다. 고마워하겠다."
        full = s.inv["쌓은"] >= B["dam.full"]
        p.say(f"돌 {n}개를 이리저리 맞춰 얹었다. 담이 {int(self.dam_fill(s) * 100)}% 쌓였다." + tail
              + (" 드디어 어깨 높이 돌담이 다 됐다! 바람이 돌 틈에서 흩어진다." if full else ""), "good")
        if full:
            self.chr_add(f"{(o or p).name}네 돌담이 다 쌓였다")
        return True

    def _step_doldam(self, dt):
        self._dam_acc = getattr(self, "_dam_acc", 0.0) + dt
        if self._dam_acc < 20.0:
            return
        self._dam_acc = 0.0
        if self.dark > 0.5:
            return
        done = self.__dict__.setdefault("dam_bot_day", {})
        for s in self.structs.values():
            if s.kind != WALL or done.get(s.id) == self.day_no or s.inv.get("쌓은", 6) >= B["dam.full"]:
                continue
            o = self.people.get(s.owner)
            if not o or o.bot:
                continue
            for b in self.people.values():
                if not b.bot or not b.alive or o.id not in b.known and b.id not in o.known:
                    continue
                if dist(b.x, b.y, s.x, s.y) > 15:
                    continue
                done[s.id] = self.day_no
                if (zlib.crc32(f"dam:{s.id}:{self.day_no}".encode()) % 1000) / 1000.0 < B["dam.bot"]:
                    s.inv["쌓은"] = int(s.inv.get("쌓은", 6)) + 1
                    self.structs_changed = True
                    if o.active:
                        o.out.append({"k": "info", "m": f"{b.name}이(가) 지나가다 돌담에 돌 하나를 얹어 주었다."})
                break

    def dam_view(self, p):
        """[[id, x, y, 쌓은, 모두, 내 것]] 곁(B["dam.reach"]+2m) 돌담."""
        if p.bot:
            return None
        out = [[s.id, round(s.x, 1), round(s.y, 1), int(s.inv.get("쌓은", 6)), int(B["dam.full"]), 1 if s.owner == p.id else 0]
               for s in self.structs.values() if s.kind == WALL and dist(s.x, s.y, p.x, p.y) <= B["dam.reach"] + 2]
        return out or None
