"""쇠똥구리 (오백여든다섯째 장 "쇠똥구리").

- 여름 낮, 지붕 밖 맨땅에 있으면 하루 한 번 곁(B["sdg.spawn"]m)에 쇠똥구리 한 마리가 나타난다.
  제 몸보다 큰 똥 경단을 뒷발로 밀며, 해를 보고 길을 잡아 B["sdg.dist"]m 떨어진 굴로 굴려 간다
  (빠르기 B["sdg.speed"]m/초, 물·벼랑·바위는 돌아간다). 자리는 crc32 로 정한다 (세계 난수 안 씀).
- 따라가기: 쇠똥구리에서 B["sdg.follow"]m 안에 있어야 한다. B["sdg.lose"]초 넘게 멀어지면 풀숲으로 사라진다.
- 굴에 닿으면 경단과 함께 쏙 들어간다. 굴 파 보기 (sdg_dig, 굴에서 B["sdg.r"]m 안):
  잘 삭은 똥 경단 = 거름 B["sdg.gain"]개 (밭 땅심을 살린다, compost.py), 기쁨 B["sdg.joy"]초. 처음이면 마을 이야기에 남는다.
  "쇠똥구리도 제 굴은 안다" — 회사에서 길 잃은 기분이던 사람에게 향수 -B["sdg.hyang"].
- 기록: sdg(지금 쫓는 것, 저장 안 함), sdg_day, sdg_follows, sdg_digs.
"""
import math
import zlib

from ..config import B
from ..terrain import CLIFF, ROCK, WATER, dist


class SoettongSystem:
    COMMANDS = {"sdg_dig": ("_cmd_sdg_dig", True)}

    def _sdg_ok_cell(self, x, y):
        return self.cell(x, y) not in (WATER, CLIFF, ROCK)

    def _sdg_spawn(self, p):
        h = zlib.crc32(f"sdg:{p.id}:{self.day_no}".encode())
        a0 = math.radians(h % 360)
        for k in range(8):
            a = a0 + k * math.pi / 4
            sx, sy = p.x + math.cos(a) * B["sdg.spawn"], p.y + math.sin(a) * B["sdg.spawn"]
            ta = a + math.radians(((h >> 9) % 120) - 60)
            tx, ty = sx + math.cos(ta) * B["sdg.dist"], sy + math.sin(ta) * B["sdg.dist"]
            if self._sdg_ok_cell(sx, sy) and self._sdg_ok_cell(tx, ty) and self._sdg_ok_cell((sx + tx) / 2, (sy + ty) / 2):
                return {"x": sx, "y": sy, "tx": tx, "ty": ty, "far": 0.0, "home": False}
        return None

    def _step_soettong(self, dt):
        self._sdg_acc = getattr(self, "_sdg_acc", 0.0) + dt
        if self._sdg_acc < 0.5:
            return
        step, self._sdg_acc = self._sdg_acc, 0.0
        summer_day = self.season == "여름" and self.dark < 0.3 and self.weather not in ("rain", "storm")
        for p in self.people.values():
            if p.bot or not p.alive or not p.active:
                continue
            s = getattr(p, "sdg", None)
            if s is None:
                if summer_day and getattr(p, "sdg_day", None) != self.day_no and not self.in_shelter(p.x, p.y) and self._sdg_ok_cell(p.x, p.y):
                    p.sdg_day = self.day_no
                    s = self._sdg_spawn(p)
                    if s:
                        p.sdg = s
                        p.say("발치에서 뭔가 꼼지락댄다. 쇠똥구리가 제 몸보다 큰 똥 경단을 뒷발로 굴리고 있다! 어디로 가나 따라가 볼까?", "info")
                continue
            if s["home"]:
                if dist(s["tx"], s["ty"], p.x, p.y) > 40 or self.day_no != p.sdg_day:
                    p.sdg = None
                continue
            d = dist(s["x"], s["y"], s["tx"], s["ty"])
            mv = B["sdg.speed"] * step
            if d <= mv:
                s["x"], s["y"], s["home"] = s["tx"], s["ty"], True
                p.sdg_follows = getattr(p, "sdg_follows", 0) + 1
                p.say("쇠똥구리가 경단을 끌어안고 작은 굴 속으로 쏙 들어갔다. 여기가 집이구나. 살살 파 볼까?", "info")
                continue
            s["x"] += (s["tx"] - s["x"]) / d * mv
            s["y"] += (s["ty"] - s["y"]) / d * mv
            if dist(s["x"], s["y"], p.x, p.y) > B["sdg.follow"]:
                s["far"] += step
                if s["far"] > B["sdg.lose"]:
                    p.sdg = None
                    p.say("눈을 뗀 사이 쇠똥구리가 풀숲으로 사라졌다. 내일 또 만나겠지.")
            else:
                s["far"] = 0.0

    def _cmd_sdg_dig(self, p, msg):
        s = getattr(p, "sdg", None)
        if not s or not s["home"]:
            return p.say("쇠똥구리 굴을 찾아야 판다. 경단 굴리는 쇠똥구리를 따라가 보자.") or True
        if dist(s["tx"], s["ty"], p.x, p.y) > B["sdg.r"]:
            return p.say("굴 앞으로 가자.") or True
        p.sdg = None
        p.sdg_digs = getattr(p, "sdg_digs", 0) + 1
        got = p.add("거름", int(B["sdg.gain"]))
        p.joy = max(getattr(p, "joy", 0.0), B["sdg.joy"])
        if hasattr(self, "_hyang_add"):
            self._hyang_add(p, -B["sdg.hyang"])
        if got:
            p.out.append({"k": "got", "m": f"+거름 {got}", "item": "거름"})
        if p.sdg_digs == 1:
            self.chr_add(f"{p.name}이(가) 쇠똥구리를 따라가 굴에서 거름을 얻었다")
        p.say(f"굴을 살살 파니 잘 삭은 똥 경단이 나왔다. 밭에 뿌리면 좋은 거름이다 (+{got}). "
              "쇠똥구리는 해를 보고 제 굴을 찾는다던데, 출퇴근길 2호선에서 길 잃은 기분이던 나보다 낫다.", "good")
        return True

    def sdg_view(self, p):
        """[x, y, 굴 x, 굴 y, 굴에 닿았나, 곁에 있나]."""
        s = getattr(p, "sdg", None)
        if p.bot or not s:
            return None
        near = dist(s["tx"], s["ty"], p.x, p.y) <= B["sdg.r"] if s["home"] else dist(s["x"], s["y"], p.x, p.y) <= B["sdg.follow"]
        return [round(s["x"], 2), round(s["y"], 2), round(s["tx"], 1), round(s["ty"], 1), 1 if s["home"] else 0, 1 if near else 0]
