"""동박새 (칠백일흔다섯째 장 "동박새").

- 겨울 낮, 동백나무(dongbaek.dbk_spot)에 눈가에 흰 테를 두른 연둣빛 동박새가 떼로 와서 동백꽃 꿀을 빤다.
  벌·나비가 없는 한겨울, 동백꽃가루를 옮겨 주는 건 동박새뿐이다.
- 먹이 걸기 (dbs_feed): 겨울 낮, 동백나무 곁(B["dbs.reach"]m)에서 꿀 1이나 감(곶감) 1을 가지에 꽂아 둔다. 한 사람 하루 한 번.
  그해 겨울 먹이 건 날(세계 키 "dbs_feeds": {해: 날 수})이 쌓일수록 동박새가 더 많이 오고,
  이듬해 가을 동백 열매가 날마다 B["dbs.per"]개씩 더 달린다 (많아야 B["dbs.max"]개, dongbaek._cmd_dbk_pick → dbs_bonus).
- 겨울 낮 동백나무 곁(B["dbs.watch"]m)에 서면 하루 한 번 "동박새가 꽃에 부리를 박고 꿀을 빤다" 작은 기쁨 B["dbs.joy"]초 (dbs_watched).
- 기록: dbs_feeds_n(먹이 건 번), dbs_watched.
"""
from ..config import B
from ..terrain import dist

BAITS = ("꿀", "곶감", "감")


class DongbaksaeSystem:
    COMMANDS = {"dbs_feed": ("_cmd_dbs_feed", True)}

    def dbs_feeds(self):
        d = getattr(self, "dbs_feeds_map", None)
        if d is None:
            d = self.dbs_feeds_map = {}
        return d

    def dbs_now(self):
        return self.season == "겨울" and not self.is_night

    def dbs_bonus(self):
        """가을 동백 열매 덤: 지난해 겨울 먹이 건 날 × B["dbs.per"] (많아야 B["dbs.max"])."""
        n = int(self.dbs_feeds().get(str(self.seol_year() - 1), 0))
        return min(int(B["dbs.max"]), n * int(B["dbs.per"]))

    def dbs_birds(self):
        """지금 동백나무에 와 있는 동박새 수 (그림)."""
        if not self.dbs_now():
            return 0
        return min(8, 2 + int(self.dbs_feeds().get(str(self.seol_year()), 0)))

    def dbs_can_feed(self, p):
        x, y = self.dbk_spot()
        return (self.dbs_now() and getattr(p, "dbs_day", None) != self.day_no and dist(x, y, p.x, p.y) <= B["dbs.reach"]
                and any(p.inv.get(k, 0) > 0 for k in BAITS))

    def _cmd_dbs_feed(self, p, msg):
        x, y = self.dbk_spot()
        if dist(x, y, p.x, p.y) > B["dbs.reach"]:
            return p.say("동백나무 곁으로 가자.") or True
        if not self.dbs_now():
            return p.say("동박새는 한겨울 낮에 동백꽃을 찾아온다.") or True
        if getattr(p, "dbs_day", None) == self.day_no:
            return p.say("오늘은 먹이를 걸어 두었다.") or True
        bait = next((k for k in BAITS if p.inv.get(k, 0) > 0), None)
        if bait is None or not p.take(bait):
            return p.say("꿀이나 감이 있어야 동박새 먹이를 건다.") or True
        p.dbs_day = self.day_no
        p.dbs_feeds_n = getattr(p, "dbs_feeds_n", 0) + 1
        key = str(self.seol_year())
        f = self.dbs_feeds()
        f[key] = int(f.get(key, 0)) + 1
        self.structs_changed = True
        p.say(f"동백 가지에 {bait}을(를) 꽂아 두었다. 금세 연둣빛 동박새들이 \"찌르르\" 몰려와 쪼아 먹고는 꽃마다 부리를 박는다. 꽃가루를 묻혀 나르니 내년 가을 동백 열매가 많이 달리겠다.", "good")
        return True

    def _step_dongbaksae(self, dt):
        self._dbs_acc = getattr(self, "_dbs_acc", 0.0) + dt
        if self._dbs_acc < 3.0:
            return
        self._dbs_acc = 0.0
        if not self.dbs_now():
            return
        x, y = self.dbk_spot()
        for p in self.people.values():
            if p.bot or not p.alive or not getattr(p, "connected", False) or getattr(p, "dbs_watch_day", None) == self.day_no:
                continue
            if dist(x, y, p.x, p.y) > B["dbs.watch"]:
                continue
            p.dbs_watch_day = self.day_no
            p.dbs_watched = getattr(p, "dbs_watched", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["dbs.joy"])
            p.say("눈 덮인 동백나무에 눈가에 흰 테를 두른 연둣빛 동박새가 매달려, 새빨간 꽃에 부리를 박고 꿀을 빤다. 한겨울에도 꽃과 새가 서로 돕는다.", "info")

    def dbs_view(self, p):
        """겨울에 [나무 x, y, 먹이 걸 수 있나, 와 있는 새 수, 올겨울 먹이 건 날] 또는 None."""
        if p.bot or self.season != "겨울":
            return None
        x, y = self.dbk_spot()
        if dist(x, y, p.x, p.y) > 120 and not any(p.inv.get(k, 0) > 0 for k in BAITS):
            return None
        return [x, y, 1 if self.dbs_can_feed(p) else 0, self.dbs_birds(), int(self.dbs_feeds().get(str(self.seol_year()), 0))]
