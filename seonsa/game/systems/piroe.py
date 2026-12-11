"""피뢰침 (삼백일흔여덟째 장 "피뢰침").

- 발명(invent): 피뢰침(구리 3 + 쇠 2 + 장작 2, 돌도끼; Struct "피뢰침", place "rod"):
  긴 장대 끝에 뾰족한 구리 촉, 땅에 박은 구리 줄. 학교 옥상 꼭대기에 서 있던 그 쇠꼬챙이.
- 폭우에 벼락이 칠 때(bolt._step_bolt), 고른 사람 B["rod.reach"]m 안에 피뢰침이 있으면 나무 대신 피뢰침에 떨어진다:
  아무도 다치지 않는다 (사람이 피뢰침 B["rod.splash"]m 안에 붙어 서 있지 않는 한).
  벼락이 구리 줄을 타고 내려가며 피뢰침 짐에 **전지** 하나를 채운다 (많아야 B["rod.cap"]개). rod_take{id}로 꺼낸다.
- 기록: rod_built, rod_strikes(내 피뢰침이 받은 벼락), rod_saved(그 벼락에 피한 사람 수), rod_cells.
"""
from ..config import B
from ..terrain import dist

ROD, CELL = "피뢰침", "전지"


class PiroeSystem:
    COMMANDS = {"rod_take": ("_cmd_rod_take", True)}

    def rod_built(self, p, name):
        if name != ROD:
            return
        p.rod_built = getattr(p, "rod_built", 0) + 1
        if p.rod_built <= 1 and not p.bot:
            p.say("장대 끝에 뾰족한 구리 촉을 달고 구리 줄을 땅에 박았다. 이제 벼락은 이리로 떨어진다. 학교 옥상 꼭대기의 그 쇠꼬챙이.", "good")

    def rod_catch(self, p):
        """bolt._step_bolt: 벼락 맞을 사람 곁 피뢰침이 있으면 그리로. 받았으면 True."""
        rods = [s for s in self.structs.values() if s.kind == ROD and dist(s.x, s.y, p.x, p.y) <= B["rod.reach"]]
        if not rods:
            return False
        s = min(rods, key=lambda s: dist(s.x, s.y, p.x, p.y))
        self.broadcast("", "fx", s.x, s.y, 150, fx="bolt", x=s.x, y=s.y)
        self.broadcast("번쩍! 쾅! 벼락이 피뢰침 구리 촉에 내리꽂혀 줄을 타고 땅으로 빠졌다!", "danger", s.x, s.y, 150, snd="thunder")
        saved = 0
        for o in self.people.values():
            if not o.alive or not o.present:
                continue
            d = dist(o.x, o.y, s.x, s.y)
            if d <= B["rod.splash"] and not self.in_shelter(o.x, o.y):
                o.hp -= B["bolt.dmg"]
                o.cause = "벼락"
                o.bolt_hits = getattr(o, "bolt_hits", 0) + 1
                o.say("피뢰침에 너무 붙어 섰다! 찌르르...", "danger")
                if o.hp <= 0:
                    self._down(o, "벼락")
            elif d <= B["bolt.near"]:
                saved += 1
                o.bolt_safe = getattr(o, "bolt_safe", 0) + 1
        if s.inv.get(CELL, 0) < B["rod.cap"]:
            s.inv[CELL] = s.inv.get(CELL, 0) + 1
            self.structs_changed = True
        ow = self.people.get(s.owner)
        if ow is not None:
            ow.rod_strikes = getattr(ow, "rod_strikes", 0) + 1
            ow.rod_saved = getattr(ow, "rod_saved", 0) + saved
            if ow.active and not ow.bot and ow.rod_strikes <= 3:
                ow.out.append({"k": "good", "m": "피뢰침이 벼락을 받아냈다! 구리 줄에 남은 전기로 전지 하나가 찼다.", "x": s.x, "y": s.y})
        return True

    def _cmd_rod_take(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != ROD or dist(s.x, s.y, p.x, p.y) > 3.5:
            return p.say("피뢰침 곁에서 꺼낸다.")
        n = int(s.inv.get(CELL, 0))
        if n <= 0:
            return p.say("피뢰침에 찬 전지가 없다. 폭우에 벼락이 떨어지면 찬다.")
        got = p.add(CELL, n)
        if got <= 0:
            return p.say("가방이 꽉 찼다.")
        if n - got > 0:
            s.inv[CELL] = n - got
        else:
            s.inv.pop(CELL, None)
        self.structs_changed = True
        p.rod_cells = getattr(p, "rod_cells", 0) + got
        p.say(f"피뢰침 받침에서 벼락이 채운 전지 {got}개를 꺼냈다.", "good")
        return True
