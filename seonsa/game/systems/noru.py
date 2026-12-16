"""노루 새끼 (육백서른넷째 장 "노루 새끼").

- 봄 B["nru.from"]일째부터, 낮에 풀밭(MEADOW)을 걷다 보면 하루 한 번 crc32 확률 B["nru.chance"]로
  풀숲에 웅크린 얼룩 노루 새끼를 만난다 (p.nru {x, y, t, touched}, 저장 안 함, 곁 B["nru.spawn"]m).
  어미는 젖 먹이러 올 때만 오고, 새끼는 숨죽인 채 꼼짝 않는다.
- 쓰다듬기(nru_pat): 너무 귀여워서 만지면 사람 냄새가 밴다 (touched).
- 떠나기: 새끼에게서 B["nru.away"]m 넘게 멀어지면 끝난다 (_step_noru).
  · 안 만지고 두고 오면 → 해 질 녘 어미가 와서 데려간다. 기쁨 B["nru.joy"]초, nru_left +1 (처음이면 연대기).
    "버려진 줄 알고 데려오면 안 된다. 어미는 가까이 있다."
  · 만졌으면 → 어미가 냄새를 맡고 머뭇거린다. 그날 밤 새끼 우는 소리가 난다. 마음이 무겁다 (외로움 +B["nru.sad"]), nru_touched +1.
- 기록: nru_seen, nru_left, nru_touched.
"""
import zlib

from ..config import B
from ..terrain import MEADOW, dist


class NoruSystem:
    COMMANDS = {"nru_pat": ("_cmd_nru_pat", True)}

    def _nru_ok(self):
        return self.season == "봄" and self.season_day()[0] >= B["nru.from"] and self.dark < 0.4

    def _step_noru(self, dt):
        self._nru_acc = getattr(self, "_nru_acc", 0.0) + dt
        if self._nru_acc < 2.0:
            return
        self._nru_acc = 0.0
        ok = self._nru_ok()
        for p in self.people.values():
            if p.bot or not p.alive or not p.active:
                continue
            n = getattr(p, "nru", None)
            if n:
                if dist(n["x"], n["y"], p.x, p.y) > B["nru.away"]:
                    p.nru = None
                    if n["touched"]:
                        p.nru_touched = getattr(p, "nru_touched", 0) + 1
                        if hasattr(self, "lonely_of"):
                            p.lonely = min(100.0, self.lonely_of(p) + B["nru.sad"])
                        p.say("뒤돌아보니 멀리서 어미 노루가 서성이기만 하고 새끼에게 가지 않는다. 내 냄새 때문이다... 마음이 무겁다.", "warn")
                    else:
                        p.nru_left = getattr(p, "nru_left", 0) + 1
                        p.joy = max(getattr(p, "joy", 0.0), B["nru.joy"])
                        p.say("살금살금 물러났다. 조금 뒤 덤불에서 어미 노루가 나와 새끼를 핥아 준다. 잘했다.", "good")
                        if p.nru_left == 1:
                            self.chr_add(f"{p.name}이(가) 풀숲의 노루 새끼를 건드리지 않고 어미에게 돌려주었다")
                continue
            if not ok or getattr(p, "nru_day", None) == self.day_no or self.cell(p.x, p.y) != MEADOW or self.in_shelter(p.x, p.y):
                continue
            if zlib.crc32(f"nru:{p.id}:{int(self.t // 2)}".encode()) % 1000 / 1000.0 >= B["nru.chance"]:
                continue
            p.nru_day = self.day_no
            h = zlib.crc32(f"nrux:{p.id}:{self.day_no}".encode())
            x, y = p.x + (h % 7 - 3) * B["nru.spawn"] / 3, p.y + ((h >> 4) % 7 - 3) * B["nru.spawn"] / 3
            if self.cell(x, y) != MEADOW:
                x, y = p.x + 1.5, p.y
            p.nru = {"x": round(x, 1), "y": round(y, 1), "t": self.t, "touched": False}
            p.nru_seen = getattr(p, "nru_seen", 0) + 1
            p.say("어? 풀숲에 얼룩무늬 노루 새끼가 웅크리고 있다. 꼼짝도 안 하고 큰 눈만 끔벅인다. 어미는 어디 갔지?", "info")

    def _cmd_nru_pat(self, p, msg):
        n = getattr(p, "nru", None)
        if not n or dist(n["x"], n["y"], p.x, p.y) > B["nru.reach"]:
            return p.say("노루 새끼 곁으로 가야 한다.") or True
        if n["touched"]:
            return p.say("벌써 쓰다듬었다. 이제 그만 두고 가자.") or True
        n["touched"] = True
        p.say("보들보들한 등을 쓰다듬었다. 새끼가 파르르 떤다. ...사람 냄새가 배면 어미가 안 온다던데.", "warn")
        return True

    def nru_view(self, p):
        """[x, y, 만졌나, 거리] — 노루 새끼를 만났을 때."""
        n = getattr(p, "nru", None) if not p.bot else None
        if not n:
            return None
        return [n["x"], n["y"], 1 if n["touched"] else 0, round(dist(n["x"], n["y"], p.x, p.y), 1)]
