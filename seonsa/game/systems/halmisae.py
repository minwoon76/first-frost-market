"""할미새 (육백마흔아홉째 장 "할미새").

- 봄·여름 낮, 비가 오지 않으면 마을 앞 강가 돌(동쪽 둑, CAMP 에서 강 따라 B["hms.y"]m)에 할미새가 앉아
  긴 꽁지를 까딱까딱 흔든다. 몇 번 까딱하고 쉬고, 또 몇 번 까딱하고 쉰다.
- 꽁지 까딱 (hms_bob{n}): 할미새 B["hms.r"]m 안에서, 새가 쉬기 전에 몇 번 까딱했나 세어 그 수만큼 따라 까딱한다.
  맞으면 한 판 맞힘, 틀리면 맞힌 판 하나를 잃는다. 판마다 수(2~5)는 굴림.
  B["hms.need"]판 맞히면 그날 할미새가 동무가 된다 (hms_friend, 하루 한 번): 기쁨 B["hms.joy"]초, 외로움 −B["hms.ease"].
  곁(B["hms.pair"]m) 아는 이웃은 보고 웃으며 정 +1.
- 기록: hms_bobs, hms_wins, hms_friends.
"""
import zlib

from ..config import B
from ..terrain import CAMP, CYCLE, DAY_LEN, WATER, dist, river_x, river_w


class HalmisaeSystem:
    COMMANDS = {"hms_bob": ("_cmd_hms_bob", True)}

    def hms_spot(self):
        """(새 x, y, 설 x, y) — 동쪽 둑 물가 돌."""
        c = getattr(self, "_hms_c", None)
        if c and c[0] == B["hms.y"]:
            return c[1]
        y = CAMP[1] + B["hms.y"]
        edge = river_x(y) + river_w(y) / 2
        bx, sx = edge + 0.4, edge + 2.8
        for _ in range(8):
            if self.cell(sx, y) != WATER:
                break
            sx += 1.0
        r = (round(bx, 1), round(float(y), 1), round(sx, 1), round(float(y), 1))
        self._hms_c = (B["hms.y"], r)
        return r

    def hms_here(self):
        return (self.season in ("봄", "여름") and (self.t % CYCLE) < DAY_LEN and self.dark < 0.4
                and self.weather not in ("rain", "storm"))

    def _hms_need_n(self, p):
        k = getattr(p, "hms_round", 0)
        return 2 + zlib.crc32(f"hms:{p.id}:{self.day_no}:{k}".encode()) % 4

    def _hms_day(self, p):
        if getattr(p, "hms_day", None) != self.day_no:
            p.hms_day, p.hms_round, p.hms_won = self.day_no, 0, 0

    def _hms_mate(self, p):
        best = None
        for o in self.people.values():
            if o is p or not o.bot or not o.alive or not o.active or o.id not in p.known:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d <= B["hms.pair"] and (best is None or d < best[0]):
                best = (d, o)
        return best[1] if best else None

    def _cmd_hms_bob(self, p, msg):
        if not self.hms_here():
            return p.say("할미새는 봄·여름 맑은 낮에 강가 돌에 앉는다.") or True
        bx, by, sx, sy = self.hms_spot()
        if min(dist(bx, by, p.x, p.y), dist(sx, sy, p.x, p.y)) > B["hms.r"]:
            return p.say("강가 돌 위 할미새 곁으로 가자.") or True
        self._hms_day(p)
        if getattr(p, "hms_friend_day", None) == self.day_no:
            return p.say("할미새가 벌써 동무다. 내 곁 돌로 폴짝폴짝 따라온다.") or True
        try:
            n = int(msg.get("n", 0))
        except (TypeError, ValueError):
            n = 0
        p.hms_bobs = getattr(p, "hms_bobs", 0) + 1
        need = self._hms_need_n(p)
        p.hms_round += 1
        if n != need:
            p.hms_won = max(0, p.hms_won - 1)
            p.say(f"까딱 {n}번… 할미새는 {need}번 흔들었다. 새가 고개를 갸웃한다. 다시 잘 세어 보자.")
            return True
        p.hms_won += 1
        p.hms_wins = getattr(p, "hms_wins", 0) + 1
        if p.hms_won < int(B["hms.need"]):
            p.say(f"할미새 꽁지 {need}번, 나도 {need}번 까딱! 새가 고개를 갸웃하더니 또 흔든다. ({p.hms_won}/{int(B['hms.need'])})", "good")
            return True
        p.hms_friend_day = self.day_no
        p.hms_friends = getattr(p, "hms_friends", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["hms.joy"])
        if hasattr(self, "lonely_ease"):
            self.lonely_ease(p, B["hms.ease"])
        p.say("할미새가 쪼르르 다가와 내 발치 돌에 앉는다. 까딱, 까딱. 우리 둘이 같이 꽁지를 흔든다. 동무가 됐다!", "good")
        o = self._hms_mate(p)
        if o:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            if hasattr(self, "lonely_ease"):
                self.lonely_ease(o, B["hms.ease"])
            o.say("하하하, 둘이 똑같이 엉덩이를 흔드네!")
        if p.hms_friends == 1:
            self.chr_add(f"{p.name}이(가) 강가 할미새와 꽁지 까딱 놀이를 했다")
        return True

    def hms_view(self, p):
        """[새 x, y, 설 x, y, 이번 판 까딱 수, 판 번호, 맞힌 판, 동무, 곁] — B["hms.show"]m 안."""
        if p.bot or not self.hms_here():
            return None
        bx, by, sx, sy = self.hms_spot()
        d = min(dist(bx, by, p.x, p.y), dist(sx, sy, p.x, p.y))
        if d > B["hms.show"]:
            return None
        self._hms_day(p)
        return [bx, by, sx, sy, self._hms_need_n(p), p.hms_round, p.hms_won,
                1 if getattr(p, "hms_friend_day", None) == self.day_no else 0, 1 if d <= B["hms.r"] else 0]
