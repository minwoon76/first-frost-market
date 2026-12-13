"""왜가리 (육백넷째 장 "왜가리").

- 마을에서 B["her.near"]~B["her.far"]m 떨어진 가장 빽빽한 나무숲(her_spot, 반지름 B["her.grove"]m)이 왜가리 숲이다.
  숲이 성하면(숲 나무의 남은 나무 / 가득 ≥ B["her.need"]) 봄·여름에 왜가리 떼가 우듬지에 둥지를 튼다 (her_here).
  옛말에 마을 숲에 백로·왜가리가 깃들면 풍년이 든다 — 왜가리가 있는 동안 B["her.farm_r"]m 안 밭은 B["her.farm"]배로 자란다
  (farming, her_grow).
- 그 숲에서 나무를 베면(gathering _finish_gather) 왜가리가 놀라 날아오르고, 숲이 B["her.need"] 밑으로 성글어지면
  나무가 다시 자랄 때까지 떠난다. 처음 떠나게 한 사람에게 한마디.
- 왜가리 구경(her_watch, 숲 B["her.r"]m 안, 낮, 하루 한 번): 기쁨 B["her.joy"]초, 해마다 처음이면 마을 이야기,
  곁(B["her.with"]m) 아는 이웃 하루 한 번 정 +1.
- 기록: her_day, her_watches, her_year(마을 이야기에 남긴 해), her_cut(왜가리를 쫓은 번), her_cheer_day.
"""
import zlib

from ..config import B
from ..terrain import CAMP, dist


class WaegariSystem:
    COMMANDS = {"her_watch": ("_cmd_her_watch", True)}

    def her_spot(self):
        c = getattr(self, "_her_cache", None)
        if c is not None:
            return c
        trees = [r for r in self.res.values() if r.kind == "tree"]
        best, bn = None, -1
        g = B["her.grove"]
        cand = [q for q in trees if B["her.near"] - g <= dist(q.x, q.y, CAMP[0], CAMP[1]) <= B["her.far"] + g]
        for r in cand:
            d = dist(r.x, r.y, CAMP[0], CAMP[1])
            if not (B["her.near"] <= d <= B["her.far"]):
                continue
            n = sum(1 for q in cand if abs(q.x - r.x) <= g and abs(q.y - r.y) <= g and dist(q.x, q.y, r.x, r.y) <= g)
            if n > bn or (n == bn and zlib.crc32(f"her:{r.id}".encode()) % 2):
                best, bn = r, n
        if best is None:
            x, y, ids = CAMP[0] + B["her.near"], CAMP[1], ()
        else:
            x, y = best.x, best.y
            ids = tuple(q.id for q in trees if dist(q.x, q.y, x, y) <= g)
        self._her_cache = (round(x, 1), round(y, 1), ids)
        return self._her_cache

    def her_health(self):
        _, _, ids = self.her_spot()
        have = full = 0.0
        for i in ids:
            r = self.res.get(i)
            if r:
                have += max(0, r.amt)
                full += max(1, getattr(r, "max", 1) or 1)
        return have / full if full else 0.0

    def her_here(self):
        return self.season in ("봄", "여름") and self.her_health() >= B["her.need"]

    def her_grow(self, s):
        """farming 자람 배율: 왜가리가 깃든 해 마을 밭은 잘 자란다."""
        if not self.her_here():
            return 1.0
        x, y, _ = self.her_spot()
        return B["her.farm"] if dist(x, y, s.x, s.y) <= B["her.farm_r"] else 1.0

    def her_chop(self, p, r, was_here):
        """gathering._finish_gather 뒤: 왜가리 숲 나무를 베었다."""
        if r.kind != "tree" or not was_here:
            return
        x, y, ids = self.her_spot()
        if r.id not in ids:
            return
        if self.her_here():
            if getattr(p, "_her_warn", -1e9) + 120 < self.t:
                p._her_warn = self.t
                p.say("쩌억! 도끼 소리에 우듬지의 왜가리들이 꽥꽥 날아올랐다가 다시 내려앉는다. 숲이 더 성글어지면 떠나겠다.", "warn")
            return
        p.her_cut = getattr(p, "her_cut", 0) + 1
        p.say("마지막 남은 둥지 나무가 흔들리자 왜가리 떼가 꽥꽥 울며 날아가 버렸다. 숲이 다시 우거질 때까지는 안 오겠다... 풍년 징조도 함께.", "danger")
        self.chr_add(f"{p.name}이(가) 나무를 베어 마을 숲의 왜가리 떼가 떠났다")

    def _cmd_her_watch(self, p, msg):
        x, y, _ = self.her_spot()
        if dist(x, y, p.x, p.y) > B["her.r"]:
            return p.say("왜가리 숲이 보이는 곳으로 가자.") or True
        if not self.her_here():
            if self.season in ("봄", "여름"):
                return p.say(f"숲이 성글어 왜가리가 둥지를 틀지 않았다 (나무 {int(self.her_health() * 100)}%). 나무가 다시 우거지면 온다.", "warn") or True
            return p.say("왜가리는 봄에 와서 여름을 나고 간다.") or True
        if self.dark >= 0.5:
            return p.say("어두워서 우듬지가 안 보인다.") or True
        if getattr(p, "her_day", None) == self.day_no:
            return p.say("오늘은 이미 왜가리 숲을 올려다봤다.") or True
        p.her_day = self.day_no
        p.her_watches = getattr(p, "her_watches", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["her.joy"])
        self._her_cheer(p)
        yr = ((self.day_no - 1) // max(1, int(B["time.season_days"])) + 1) // 4
        p.say("나무 우듬지마다 커다란 둥지. 잿빛 왜가리가 긴 목을 접고 서 있다가 큰 날개를 펄럭 펴고 강으로 날아간다. 꽈악 꽈악. 마을 숲에 왜가리가 깃들면 풍년이 든다더니.", "good")
        if getattr(p, "her_year", None) != yr:
            p.her_year = yr
            self.chr_add(f"마을 숲에 왜가리가 둥지를 틀었다. {p.name}이(가) 올해 풍년 들 징조라 했다")
        return True

    def _her_cheer(self, p):
        if getattr(p, "her_cheer_day", None) == self.day_no:
            return
        for o in self.people.values():
            if o is p or not o.bot or not o.alive or not o.active or o.id not in p.known:
                continue
            if dist(o.x, o.y, p.x, p.y) <= B["her.with"]:
                p.her_cheer_day = self.day_no
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
                o.say("올해 왜가리가 왔네! 그 숲 나무는 베지 말자. 풍년 들게.")
                return

    def her_view(self, p):
        """[x, y, 왔나, 숲 %, 곁, 오늘 봄, 둥지 나무 [[x,y]…]] — 봄·여름 B["her.show"]m 안."""
        if p.bot or self.season not in ("봄", "여름"):
            return None
        x, y, _ = self.her_spot()
        d = dist(x, y, p.x, p.y)
        if d > B["her.show"]:
            return None
        trees = []
        for i in self.her_spot()[2]:
            r = self.res.get(i)
            if r and r.amt > 0 and len(trees) < 6:
                trees.append([round(r.x, 1), round(r.y, 1)])
        return [x, y, 1 if self.her_here() else 0, int(self.her_health() * 100), 1 if d <= B["her.r"] else 0,
                1 if getattr(p, "her_day", None) == self.day_no else 0, trees]
