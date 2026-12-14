"""파랑새 (육백여든째 장 "파랑새").

- 여름이면 숲 가장자리 큰 나무 한 그루(prs_spot) 우듬지에 파랑새가 앉는다. 청록빛 몸에 붉은 부리.
  하늘로 솟구쳐 공중제비를 돌며 날벌레를 낚아채고는 다시 우듬지로 돌아온다.
- 지켜보기 (prs_watch): 나무 B["prs.r"]m 안, 낮, B["prs.time"]초 동안 가만히 (움직이면 놓친다). 하루 한 번.
  기쁨, 고향 그리움 −B["prs.hyang"]. "파랑새를 보면 복이 온다" — B["prs.luck"]초 동안 행운
  (tokkipul.tkp_luck_until 을 늘린다: 거둘 때 B["tkp.luck_extra"] 확률로 하나 더).
- 겁이 많다: B["prs.shy"]m 안에서 누가 뛰면 휙 날아가 B["prs.away"]초 동안 안 돌아온다 (w.prs_gone_until).
- 기록: prs_seen(본 날), prs_scared(날려 보낸 번).
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, CYCLE, DAY_LEN, MEADOW, dist


class ParangsaeSystem:
    COMMANDS = {"prs_watch": ("_cmd_prs_watch", True)}

    def prs_spot(self):
        c = getattr(self, "_prs_cache", None)
        if c is not None:
            return c
        best = None
        for k in range(300):
            h = zlib.crc32(f"prs:{k}".encode())
            a = math.radians(h % 360)
            r = B["prs.near"] + (h >> 9) % max(1, int(B["prs.far"] - B["prs.near"]))
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            t = self.res_near(x, y, 8, "tree", need_amt=False)
            if not t:
                continue
            tr = t[0][1]
            open_n = sum(1 for dx in (-6, 0, 6) for dy in (-6, 0, 6) if self.cell(tr.x + dx, tr.y + dy) == MEADOW)
            if open_n >= 4:   # 숲 가장자리: 곁이 트인 나무
                best = (round(tr.x, 1), round(tr.y, 1))
                break
        self._prs_cache = best or (round(CAMP[0] + B["prs.near"], 1), round(CAMP[1] - 10, 1))
        return self._prs_cache

    def prs_here(self):
        return self.season == "여름" and self.t % CYCLE < DAY_LEN and self.t >= getattr(self, "prs_gone_until", 0.0)

    def _step_parangsae(self, dt):
        self._prs_acc = getattr(self, "_prs_acc", 0.0) + dt
        if self._prs_acc < 0.5:
            return
        self._prs_acc = 0.0
        if self.season != "여름":
            return
        x, y = self.prs_spot()
        here = self.prs_here()
        for p in self.people.values():
            if not p.alive or not p.active:
                continue
            w = getattr(p, "prs_watching", None)
            if here and p.run and abs(p.mx) + abs(p.my) > 0 and dist(p.x, p.y, x, y) <= B["prs.shy"]:
                self.prs_gone_until = self.t + B["prs.away"]
                here = False
                if not p.bot:
                    p.prs_scared = getattr(p, "prs_scared", 0) + 1
                    p.say("우듬지에서 파란 새가 화들짝 날아올라 숲 너머로 사라졌다. 뛰는 발소리에 놀랐나 보다.", "warn")
                for q in self.people.values():
                    if getattr(q, "prs_watching", None):
                        q.prs_watching = None
                continue
            if not w:
                continue
            t0, wx, wy = w
            if not here:
                p.prs_watching = None
                continue
            if dist(p.x, p.y, wx, wy) > 0.5:
                p.prs_watching = None
                p.say("고개를 돌리는 사이 파랑새가 어디 갔는지 놓쳤다. 가만히 지켜봐야 한다.")
                continue
            if self.t - t0 >= B["prs.time"]:
                p.prs_watching = None
                self._prs_done(p)

    def _cmd_prs_watch(self, p, msg):
        x, y = self.prs_spot()
        if self.season != "여름":
            return p.say("파랑새는 여름에 와서 여름에 떠난다.") or True
        if not self.prs_here():
            return p.say("파랑새가 안 보인다. 날아갔거나 날이 저물었다.") or True
        if dist(p.x, p.y, x, y) > B["prs.r"]:
            return p.say("숲 가장자리 큰 나무 곁으로 가자. 우듬지에 파란 새가 앉아 있다.") or True
        if getattr(p, "prs_day", None) == self.day_no:
            return p.say("오늘은 실컷 봤다. 복은 욕심내면 달아난다.") or True
        p.prs_watching = (self.t, p.x, p.y)
        p.mx = p.my = 0.0
        p.say("숨을 죽이고 우듬지를 올려다본다...", "info")
        return True

    def _prs_done(self, p):
        p.prs_day = self.day_no
        p.prs_seen = getattr(p, "prs_seen", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["prs.joy"])
        if hasattr(self, "_hyang_add"):
            self._hyang_add(p, -B["prs.hyang"])
        p.tkp_luck_until = max(getattr(p, "tkp_luck_until", 0.0), self.t) + B["prs.luck"]
        p.say("청록빛 새가 하늘로 솟구쳐 공중제비를 돌더니 잠자리를 낚아채 우듬지로 돌아온다. 파랑새다! "
              "파랑새를 보면 복이 온다더니, 오늘은 왠지 일이 잘 풀릴 것 같다.", "good")
        if p.prs_seen == 1:
            self.chr_add(f"{p.name}이(가) 숲 가장자리에서 파랑새를 보았다")

    def prs_view(self, p):
        """[나무 x, y, 앉아 있나, 곁인가, 오늘 봤나, 지켜보는 중] — 여름, B["prs.show"]m 안."""
        if p.bot or self.season != "여름":
            return None
        x, y = self.prs_spot()
        if dist(p.x, p.y, x, y) > B["prs.show"]:
            return None
        return [x, y, 1 if self.prs_here() else 0, 1 if dist(p.x, p.y, x, y) <= B["prs.r"] else 0,
                1 if getattr(p, "prs_day", None) == self.day_no else 0, 1 if getattr(p, "prs_watching", None) else 0]
