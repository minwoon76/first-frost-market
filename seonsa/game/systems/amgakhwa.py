"""암각화 (육백마흔째 장 "암각화").

- 마을에서 가장 가까운 바위 지대(ROCK) 가장자리에 너른 바위 벽이 있다 (akh_spot, 기본 ≈599,584).
- 바위에 새기기 (akh_carve{pic}): 낮, 바위 B["akh.r"]m 안, 돌날·돌도끼 같은 날붙이가 있을 때 하루 한 번.
  새길 수 있는 그림은 내가 겪은 것만 (PICS): 사람·해는 늘, 물고기(물고기를 낚아 봤으면)·사슴(사냥)·멧돼지·곰(잡아 봤으면)·집(지붕 있는 내 집).
  같은 그림은 한 번만. 기쁨 B["akh.joy"]초, 처음이면 연대기. 곁 아는 이웃은 들여다보며 정 +1.
- 바위 벽은 모든 사람 것: 남들이 새긴 그림(이름과 함께)도 보인다. 남이 새긴 그림을 처음 보면 외로움 −B["akh.ease"]
  ("여기도 사람이 살았구나") — 하루 한 번 (akh_read 따로 없이 새기거나 가까이 가면).
- B["akh.full"]가지를 다 새기면 "바위에 이야기를 남긴 사람" (akh_done, 연대기).
- 기록(사람): akh_pics [[그림, 날]], akh_seen_day.
"""
import math

from ..config import B
from ..terrain import CAMP, DAY_LEN, CYCLE, ROCK, dist

PICS = ("사람", "해", "물고기", "사슴", "멧돼지", "곰", "집")
TOOLS = ("돌날", "돌도끼", "구리 도끼", "돌창", "청동 칼")


class AmgakhwaSystem:
    COMMANDS = {"akh_carve": ("_cmd_akh_carve", True)}

    def akh_spot(self):
        return self._akh_find()[:2]

    def akh_rock(self):
        return self._akh_find()[2:]

    def _akh_find(self):
        c = getattr(self, "_akh_cache", None)
        if c is not None:
            return c
        best = None
        for a in range(0, 360, 5):
            ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
            for d in range(10, int(B["akh.far"]), 2):
                x, y = CAMP[0] + ca * d, CAMP[1] + sa * d
                if self.cell(x, y) == ROCK:
                    if not best or d < best[0]:
                        best = (d, x - ca * 2.0, y - sa * 2.0, x, y)
                    break
        if best:
            self._akh_cache = (round(best[1], 1), round(best[2], 1), round(best[3], 1), round(best[4], 1))
        else:
            self._akh_cache = (round(CAMP[0], 1), round(CAMP[1] - 60, 1), round(CAMP[0], 1), round(CAMP[1] - 62.5, 1))
        return self._akh_cache

    def akh_can(self, p, pic):
        if pic in ("사람", "해"):
            return True
        if pic == "물고기":
            return getattr(p, "fish_caught", 0) > 0
        if pic == "사슴":
            return getattr(p, "hunts", 0) > 0
        if pic == "멧돼지":
            return getattr(p, "boar_kills", 0) > 0
        if pic == "곰":
            return getattr(p, "bear_kills", 0) > 0
        if pic == "집":
            return any(s.owner == p.id and self.in_shelter(s.x, s.y) is s for s in self.structs.values())
        return False

    def _akh_mine(self, p):
        return [x[0] for x in (getattr(p, "akh_pics", None) or [])]

    def akh_wall(self):
        out = []
        for q in self.people.values():
            for pic, day in (getattr(q, "akh_pics", None) or []):
                out.append((day, pic, q.name, q.id))
        out.sort()
        return out

    def _akh_daytime(self):
        return (self.t % CYCLE) < DAY_LEN

    def _akh_tool(self, p):
        return next((t for t in TOOLS if p.has(t)), None)

    def _akh_read(self, p):
        if getattr(p, "akh_seen_day", None) == self.day_no:
            return
        others = [w for w in self.akh_wall() if w[3] != p.id]
        if not others:
            return
        p.akh_seen_day = self.day_no
        if hasattr(self, "lonely_ease"):
            self.lonely_ease(p, B["akh.ease"])
        d, pic, name, _ = others[-1]
        p.say(f"바위 벽에 {name}이(가) 새긴 {pic} 그림이 있다. 나만 여기 사는 게 아니구나.", "good")

    def _cmd_akh_carve(self, p, msg):
        x, y = self.akh_spot()
        if dist(x, y, p.x, p.y) > B["akh.r"]:
            return p.say("마을 곁 바위 지대의 너른 바위 벽에 새길 수 있다.") or True
        if not self._akh_daytime():
            return p.say("어두워서 금이 안 보인다. 낮에 새기자.") or True
        tool = self._akh_tool(p)
        if not tool:
            return p.say("바위를 쪼을 날붙이(돌날·돌도끼)가 있어야 한다.") or True
        if getattr(p, "akh_day", None) == self.day_no:
            return p.say("오늘은 팔이 저려 더는 못 쫀다. 내일 또 새기자.") or True
        pic = msg.get("pic")
        if pic not in PICS:
            return p.say("무엇을 새길까?") or True
        if pic in self._akh_mine(p):
            return p.say(f"{pic}은(는) 벌써 새겼다. 다른 걸 새기자.") or True
        if not self.akh_can(p, pic):
            return p.say(f"{pic}을(를) 새기기엔 아직 겪은 게 없다. 겪은 것만 새길 수 있다.") or True
        self._akh_read(p)
        p.akh_day = self.day_no
        pics = list(getattr(p, "akh_pics", None) or [])
        pics.append([pic, self.day_no])
        p.akh_pics = pics
        p.joy = max(getattr(p, "joy", 0.0), B["akh.joy"])
        p.say(f"{tool}로 바위를 톡톡 쪼아 {pic}을(를) 새겼다. 천 년 뒤 누가 보면 알까? 여기 누가 살았다는 걸.", "good")
        if len(pics) == 1:
            self.chr_add(f"{p.name}이(가) 마을 곁 바위에 {pic} 그림을 처음 새겼다")
        if len(pics) == int(B["akh.full"]):
            p.akh_done = 1
            self.chr_add(f"{p.name}이(가) 바위에 제 이야기를 다 새겼다")
            p.say("바위 벽에 내 이야기가 다 담겼다. 사람, 해, 사냥, 집… 여기서 살아낸 날들.", "good")
        for o in self.people.values():
            if o is p or not o.bot or not o.alive or not o.active or o.id not in p.known:
                continue
            if dist(o.x, o.y, p.x, p.y) <= 10:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
                o.say(f"오, {pic}이다! 나도 언젠가 하나 새겨야지.")
                break
        return True

    def _step_amgakhwa(self, dt):
        self._akh_acc = getattr(self, "_akh_acc", 0.0) + dt
        if self._akh_acc < 3.0:
            return
        self._akh_acc = 0.0
        x, y = self.akh_spot()
        for p in self.people.values():
            if not p.bot and p.alive and p.active and dist(x, y, p.x, p.y) <= B["akh.r"] and self._akh_daytime():
                self._akh_read(p)

    def akh_view(self, p):
        """[x, y, 오늘 새길 수 있나, [새길 수 있는 그림], [[그림, 이름, 내 것]] (최근 B["akh.show_n"]), 새긴 수, 바위 x, y] — B["akh.show"]m 안."""
        if p.bot:
            return None
        x, y = self.akh_spot()
        mine = self._akh_mine(p)
        far = B["akh.show"] * (3 if not mine else 1)
        if dist(x, y, p.x, p.y) > far:
            return None
        can = 1 if (self._akh_daytime() and self._akh_tool(p) and getattr(p, "akh_day", None) != self.day_no) else 0
        avail = [k for k in PICS if k not in mine and self.akh_can(p, k)] if can else []
        wall = [[pic, name, 1 if pid == p.id else 0] for d, pic, name, pid in self.akh_wall()[-int(B["akh.show_n"]):]]
        rx, ry = self.akh_rock()
        return [x, y, can, avail, wall, len(mine), rx, ry]
