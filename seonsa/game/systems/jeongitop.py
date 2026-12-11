"""전기톱 (삼백마흔여섯째 장 "전기톱").

- 발명(invent): 전기톱(쇠 3 + 구리 2 + 장작 1, 돌도끼): 쇠 톱니를 이은 사슬을 구리 줄 감은 작은 전동기가 돌린다.
  가방 속 전지 하나가 B["saw.secs"]초 동안 톱을 돌린다 (p.saw_left). 다 닳으면 가방 전지를 저절로 갈아 끼운다.
- 나무에서 장작을 팰 때(gather mode "log") 전기톱이 돌면 걸리는 시간이 B["saw.k"]배, 장작이 B["saw.extra"]개 더 나온다.
- 부우웅- 하는 소리가 커서 B["saw.scare"]m 안 호랑이가 놀라 물러난다 (_tiger_flee).
- 기록: saw_made, saw_cuts, saw_cells, saw_scares.
"""
from ..config import B
from ..terrain import dist

SAW, CELL = "전기톱", "전지"


class JeongitopSystem:
    def saw_made(self, p, name):
        if name != SAW:
            return
        p.saw_made = getattr(p, "saw_made", 0) + 1
        if p.saw_made <= 1 and not p.bot:
            p.say("쇠 톱니 사슬을 구리 전동기에 걸었다. 가방에 전지가 있으면 장작을 순식간에 팬다. 소리가 커서 짐승도 놀랄 것이다.", "good")

    def saw_ready(self, p):
        """전기톱이 있고 돌릴 전기(남은 초나 가방 전지)가 있는가"""
        return p.has(SAW) and (getattr(p, "saw_left", 0.0) > 0 or p.has(CELL))

    def saw_speed(self, p, r, mode):
        """gathering._start_gather: 전기톱으로 장작 패기는 빠르다"""
        p.saw_cut_ = False
        if mode != "log" or not self.saw_ready(p):
            return 1.0
        p.saw_cut_ = True
        return B["saw.k"]

    def saw_log(self, p, r, item):
        """gathering._finish_gather: 전기톱 장작. 전기를 쓰고, 덤 장작, 곁 짐승을 놀라게 한다."""
        if item != "장작" or not getattr(p, "saw_cut_", False):
            return
        p.saw_cut_ = False
        use = 3.0 * B["saw.k"]
        if getattr(p, "saw_left", 0.0) < use and p.has(CELL):
            p.take(CELL)
            p.saw_left = getattr(p, "saw_left", 0.0) + B["saw.secs"]
            p.saw_cells = getattr(p, "saw_cells", 0) + 1
        p.saw_left = max(0.0, getattr(p, "saw_left", 0.0) - use)
        p.saw_cuts = getattr(p, "saw_cuts", 0) + 1
        n = p.add("장작", int(B["saw.extra"]))
        if n:
            p.out.append({"k": "got", "m": f"+장작 {n}", "item": "장작"})
        self.broadcast("", "sound", p.x, p.y, B["saw.scare"] * 2, snd="saw")
        for tg in list(self.tigers.values()):
            if dist(tg.x, tg.y, p.x, p.y) <= B["saw.scare"] and tg.state != "trapped":
                self._tiger_flee(tg, p, B["mega.flee"])
                p.saw_scares = getattr(p, "saw_scares", 0) + 1
        if p.saw_cuts == 1 and not p.bot:
            p.say("부우우웅-! 전기톱 날이 닿자 통나무가 단숨에 갈라졌다. 장작이 쏟아진다.", "good")
        elif p.saw_left <= 0 and not p.has(CELL) and not p.bot:
            p.say("전기톱이 푸르르 멎었다. 전지가 다 됐다. 다음엔 도끼로 패자.", "warn")
