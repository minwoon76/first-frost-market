"""너구리 (육백여덟째 장 "너구리").

- 여름·가을 밤(어둠 B["ngr.dark"] 넘게) 지붕 밖에서 깨어 있으면, 밤마다 B["ngr.chance"] 확률(crc32 사람·날)로
  너구리 한 마리가 B["ngr.spawn"]m 쯤 떨어진 데서 뒤뚱뒤뚱 나타난다 (p.ngr, 저장 안 함).
- B["ngr.close"]m 안으로 다가가면 너구리가 벌렁 뒤집혀 혀를 빼물고 **죽은 척**한다.
  - 가만히 기다리기(ngr_wait): B["ngr.wait"]초 동안 B["ngr.still"]m 넘게 움직이지 않으면 너구리가 한쪽 눈을 슬쩍 뜨고
    벌떡 일어나 뒤뚱뒤뚱 달아난다 — 웃음(기쁨 B["ngr.joy"]초). 처음이면 마을 이야기. 곁(B["ngr.with"]m) 아는 이웃도 깔깔(정 +1).
  - 집어 들기(ngr_grab): 살아 있다! 손을 콱 물고(체력 -B["ngr.bite"]) 달아난다.
  - 잡기(ngr_hunt, 돌창·활): 생고기 1 + 너구리 가죽 1. 가죽 + 뼈바늘 → **너구리 털모자**(스라소니 털모자처럼 덜 춥다).
- B["ngr.life"]초가 지나거나 날이 밝으면 숲으로 돌아간다.
- 기록: ngr_day(만난 밤), ngr_fooled(기다려 본 번), ngr_bitten, ngr_hunted.
"""
import math
import zlib

from ..config import B
from ..terrain import dist

PELT = "너구리 가죽"


class NeoguriSystem:
    COMMANDS = {"ngr_wait": ("_cmd_ngr_wait", True), "ngr_grab": ("_cmd_ngr_grab", True), "ngr_hunt": ("_cmd_ngr_hunt", True)}

    def _ngr_season(self):
        return self.season in ("여름", "가을")

    def _step_neoguri(self, dt):
        self._ngr_acc = getattr(self, "_ngr_acc", 0.0) + dt
        if self._ngr_acc < 1.0:
            return
        step, self._ngr_acc = self._ngr_acc, 0.0
        for p in self.people.values():
            if p.bot or not p.alive or not p.present:
                continue
            n = getattr(p, "ngr", None)
            if n:
                self._ngr_tick(p, n, step)
                continue
            if not self._ngr_season() or self.dark < B["ngr.dark"] or getattr(p, "ngr_day", None) == self.day_no:
                continue
            if self.in_shelter(p.x, p.y) or (p.action and p.action.get("kind") == "sleep"):
                continue   # 자는 사람에겐 안 온다
            p.ngr_day = self.day_no
            if (zlib.crc32(f"ngr:{p.id}:{self.day_no}".encode()) % 1000) / 1000.0 >= B["ngr.chance"]:
                continue
            a = (zlib.crc32(f"ngra:{p.id}:{self.day_no}".encode()) % 628) / 100.0
            p.ngr = {"x": p.x + math.cos(a) * B["ngr.spawn"], "y": p.y + math.sin(a) * B["ngr.spawn"], "t": self.t, "s": 0}
            p.say("부스럭... 덤불에서 눈가가 까만 너구리 한 마리가 뒤뚱뒤뚱 나온다. 살금살금 다가가 볼까?")

    def _ngr_tick(self, p, n, step):
        if self.t - n["t"] > B["ngr.life"] or self.dark < 0.3:
            p.ngr = None
            return
        d = dist(n["x"], n["y"], p.x, p.y)
        if n["s"] == 0:
            if d <= B["ngr.close"]:
                n["s"], n["dead"] = 1, self.t
                p.say("앗, 너구리가 벌렁 뒤집혔다! 네 다리를 쳐들고 혀까지 빼물었다. 죽은 척이다... 가만히 기다려 볼까, 집어 들어 볼까?")
            else:   # 내 쪽으로 냄새 맡으며 느릿느릿
                k = min(1.0, B["ngr.speed"] * step / max(0.1, d))
                n["x"] += (p.x - n["x"]) * k * 0.5
                n["y"] += (p.y - n["y"]) * k * 0.5
            return
        w = n.get("wait")
        if w is None:
            return
        if dist(p.x, p.y, n["wx"], n["wy"]) > B["ngr.still"]:
            n.pop("wait", None)
            p.say("움직이니까 너구리가 다시 꼼짝 않는다. 가만히, 숨죽이고 기다려야 한다.", "warn")
            return
        if self.t - w >= B["ngr.wait"]:
            p.ngr = None
            p.ngr_fooled = getattr(p, "ngr_fooled", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["ngr.joy"])
            p.say("...한쪽 눈을 슬쩍 뜨더니 벌떡! 뒤뚱뒤뚱 줄행랑. 푸하하, 죽은 척 연기가 기가 막혔다.", "good")
            self._ngr_laugh(p)
            if p.ngr_fooled == 1:
                self.chr_add(f"{p.name}이(가) 죽은 척하는 너구리를 끝까지 기다려 줬다. 벌떡 일어나 줄행랑쳤다나")

    def _ngr_laugh(self, p):
        for o in self.people.values():
            if o is p or not o.bot or not o.alive or not o.active or o.id not in p.known:
                continue
            if dist(o.x, o.y, p.x, p.y) <= B["ngr.with"]:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
                o.say("푸하하! 저 능청 좀 봐. 너구리가 사람보다 낫네!")
                return

    def _ngr_dead(self, p):
        n = getattr(p, "ngr", None)
        if not n or n["s"] != 1 or dist(n["x"], n["y"], p.x, p.y) > B["ngr.close"] + 1.0:
            return None
        return n

    def _cmd_ngr_wait(self, p, msg):
        n = self._ngr_dead(p)
        if not n:
            return p.say("죽은 척하는 너구리 곁에서 할 수 있다.") or True
        n["wait"], n["wx"], n["wy"] = self.t, p.x, p.y
        p.say("쉿... 꼼짝 않고 기다린다. 너구리도 꼼짝 않는다. 누가 이기나.")
        return True

    def _cmd_ngr_grab(self, p, msg):
        n = self._ngr_dead(p)
        if not n:
            return p.say("죽은 척하는 너구리 곁에서 할 수 있다.") or True
        p.ngr = None
        p.hp = max(1.0, p.hp - B["ngr.bite"])
        p.ngr_bitten = getattr(p, "ngr_bitten", 0) + 1
        p.say("덥석 집어 드는 순간 — 콱! 손을 물고 쏜살같이 달아났다. 죽은 게 아니었다!", "danger")
        return True

    def _cmd_ngr_hunt(self, p, msg):
        n = self._ngr_dead(p)
        if not n:
            return p.say("죽은 척하는 너구리 곁에서 할 수 있다.") or True
        if not (p.has("돌창") or p.has("활")):
            return p.say("돌창이나 활이 있어야 잡는다.") or True
        if p.count() + 2 > p.inv_cap():
            return p.say("가방이 꽉 찼다.", "warn") or True
        p.ngr = None
        p.add("생고기")
        p.add(PELT)
        p.ngr_hunted = getattr(p, "ngr_hunted", 0) + 1
        p.out.append({"k": "got", "m": f"+생고기 +{PELT}", "item": PELT})
        p.say("죽은 척하던 너구리를 잡았다. 생고기와 두툼한 너구리 가죽. 뼈바늘로 꿰매면 털모자가 되겠다.", "warn")
        return True

    def ngr_hat(self, p):
        """weather 추위: 너구리 털모자 (스라소니 털모자와 겹쳐 쓰지는 않는다)."""
        return B["lynx.hat"] if (p.has("너구리 털모자") and not p.has("스라소니 털모자")) else 1.0

    def ngr_view(self, p):
        """[x, y, 상태(0 걷기·1 죽은 척), 기다린 비율 0~1, 곁]"""
        n = getattr(p, "ngr", None)
        if p.bot or not n:
            return None
        w = n.get("wait")
        prog = min(1.0, (self.t - w) / max(1.0, B["ngr.wait"])) if w is not None else 0.0
        return [round(n["x"], 1), round(n["y"], 1), n["s"], round(prog, 2),
                1 if dist(n["x"], n["y"], p.x, p.y) <= B["ngr.close"] + 1.0 else 0]
