"""꺽지 (칠백마흔넷째 장 "꺽지").

- 초여름(여름 B["kgj.days"]일째까지) 강가에서 가재 잡으려 돌을 들추면(gjj_lift → kgj_lift),
  B["kgj.chance"] 확률로 돌 밑에 노란 알이 다닥다닥 붙어 있고, 얼룩덜룩한 아빠 꺽지가 지느러미를 세우고 알을 지키고 있다.
  (하루 한 번, 그 들춤은 가재 대신 꺽지 둥지.)
- 돌을 든 채 고른다 (B["kgj.wait"]초 안에):
  · 도로 덮어 주기 (kgj_back): 돌을 살며시 내려놓는다. 기쁨 B["kgj.joy"]초, 그 강 토막(25m) 물고기가 가득 찬다 (새끼가 깬다).
  · 알 털어 가기 (kgj_take): 가방 "꺽지알" 1 (한입거리). 아빠 꺽지가 손을 물어 체력 −B["kgj.bite"],
    곁(B["kgj.see"]m)의 아는 이웃은 혀를 찬다.
  · 머뭇거리다 B["kgj.wait"]초가 지나면 팔이 저려 돌을 놓친다 — 알 반이 깨진다 (kgj_dropped).
- 기록: kgj_found, kgj_saved, kgj_taken, kgj_dropped.
"""
import zlib

from ..config import B
from ..terrain import dist


class KkeokjiSystem:
    COMMANDS = {"kgj_back": ("_cmd_kgj_back", True), "kgj_take": ("_cmd_kgj_take", True)}

    def kgj_lift(self, p):
        """gajae 돌 들추기: 꺽지 둥지면 글을 하고 True (가재는 없다)."""
        if p.bot or self.season != "여름" or self.season_day()[0] > int(B["kgj.days"]):
            return False
        if getattr(p, "kgj_day", None) == self.day_no or getattr(p, "kgj", None):
            return False
        h = zlib.crc32(f"kgj:{p.id}:{self.day_no}:{getattr(p, 'gjj_n', 0)}".encode())
        if (h % 1000) / 1000.0 >= B["kgj.chance"]:
            return False
        p.kgj_day = self.day_no
        p.kgj = {"x": round(p.x, 2), "y": round(p.y, 2), "t": self.t}
        p.kgj_found = getattr(p, "kgj_found", 0) + 1
        p.say("돌을 들추니 밑바닥에 좁쌀 같은 노란 알이 다닥다닥 붙었다! 얼룩덜룩한 물고기 한 마리가 "
              "등지느러미를 곤두세우고 달아나지도 않고 노려본다. 아빠 꺽지가 알을 지키고 있다. "
              "돌을 도로 덮어 줄까, 알을 털어 갈까?", "warn")
        return True

    def _step_kkeokji(self, dt):
        self._kgj_acc = getattr(self, "_kgj_acc", 0.0) + dt
        if self._kgj_acc < 1.0:
            return
        self._kgj_acc = 0.0
        for p in self.people.values():
            k = getattr(p, "kgj", None)
            if not k:
                continue
            if not p.alive or self.t - k["t"] >= B["kgj.wait"] or dist(p.x, p.y, k["x"], k["y"]) > 4:
                p.kgj = None
                p.kgj_dropped = getattr(p, "kgj_dropped", 0) + 1
                if p.alive:
                    p.say("머뭇거리는 새 팔이 저려 돌을 털썩 놓쳤다. 알이 반쯤 으깨졌다… 꺽지가 남은 알 위를 맴돈다.", "warn")

    def _cmd_kgj_back(self, p, msg):
        k = getattr(p, "kgj", None)
        if not k:
            return p.say("들고 있는 돌이 없다.") or True
        p.kgj = None
        p.kgj_saved = getattr(p, "kgj_saved", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["kgj.joy"])
        self.fish_stock.pop(self._fish_seg(k["y"]), None)   # 새끼가 깨 이 여울 물고기가 가득 찬다
        p.say("돌을 알 위에 살며시 도로 덮었다. 아빠 꺽지가 지느러미를 내리고 돌 밑으로 쏙 들어간다. "
              "알이 깨면 이 여울에 물고기가 늘겠다.", "good")
        if p.kgj_saved == 1:
            self.chr_add(f"{p.name}이(가) 알을 지키는 아빠 꺽지의 돌을 도로 덮어 주었다")
        return True

    def _cmd_kgj_take(self, p, msg):
        k = getattr(p, "kgj", None)
        if not k:
            return p.say("들고 있는 돌이 없다.") or True
        if not p.add("꺽지알"):
            return p.say("가방이 꽉 찼다.") or True
        p.kgj = None
        p.kgj_taken = getattr(p, "kgj_taken", 0) + 1
        p.hp = max(1.0, p.hp - B["kgj.bite"])
        p.out.append({"k": "got", "m": "+꺽지알", "item": "꺽지알"})
        p.say("알을 손으로 훑어 내는데 아빠 꺽지가 달려들어 손가락을 콱 물었다! 아야… 꺽지는 텅 빈 돌 밑을 한참 맴돈다.", "warn")
        for o in self.people.values():
            if o is p or not o.bot or not o.alive or not o.active or o.id not in p.known:
                continue
            if dist(o.x, o.y, p.x, p.y) <= B["kgj.see"]:
                o.say("에이, 알 지키는 꺽지 알을 털면 쓰나. 그러다 여울에 고기 씨가 마른다.")
                break
        return True

    def kgj_view(self, p):
        """돌을 들고 있으면 [남은 초, x, y]. 아직 꺽지 둥지를 못 본 사람에게 초여름 낮이면 [-1] (안내). 아니면 None."""
        k = getattr(p, "kgj", None)
        if p.bot:
            return None
        if not k:
            if (not getattr(p, "kgj_found", 0) and self.season == "여름" and self.season_day()[0] <= int(B["kgj.days"])
                    and self.dark < 0.5 and getattr(p, "kgj_day", None) != self.day_no and not self.river_frozen):
                return [-1]
            return None
        return [max(0, int(B["kgj.wait"] - (self.t - k["t"]))), k["x"], k["y"]]
