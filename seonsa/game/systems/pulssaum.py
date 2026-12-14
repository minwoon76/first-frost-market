"""풀싸움 (육백일흔셋째 장 "풀싸움").

- 질경이 칸(645장, 사람 발길 잦은 길가) B["jlg.r"]m 안에서 꽃대를 뽑는다 (pss_pick, 늦봄~가을, 하루 한 번 B["pss.n"]개,
  무성한 칸이면 하나 더). 여름까지는 낭창한 "질경이 꽃대", 가을엔 여물어 질긴 "여문 꽃대"(B["pss.tough"]배 세다).
- 풀싸움 (pss_fight{id, how}): 곁(B["pss.reach"]m) 아는 이웃과 꽃대를 엇걸어 당긴다. 꽃대 하나를 쓴다(여문 것부터).
  how 0 = 확 잡아채기, 1 = 천천히 당기기. 이웃마다 버릇이 있다(id 로 정해짐): 확 잡아채는 이웃은 천천히 버티면 이기고,
  천천히 당기는 이웃은 확 잡아채면 이긴다 (맞수면 +B["pss.counter"]). 한 번 겨뤄 본 이웃의 버릇은 기억한다(pss_know).
  끊어진 쪽이 진다. 이기면 기쁨, 이웃 정(하루 한 번 이웃마다). 하루 B["pss.max"]판.
- 기록: pss_picks, pss_fights, pss_wins, pss_know.
"""
import zlib

from ..config import B
from ..terrain import dist

GREEN, TOUGH = "질경이 꽃대", "여문 꽃대"
STYLE = ("확 잡아채기", "천천히 당기기")


class PulssaumSystem:
    COMMANDS = {"pss_pick": ("_cmd_pss_pick", True), "pss_fight": ("_cmd_pss_fight", True)}

    def pss_season(self):
        return self.season in ("여름", "가을") or (self.season == "봄" and (self.day_no - 1) % 6 >= 3)

    def pss_style(self, o):
        return zlib.crc32(f"pss:{o.id}".encode()) % 2

    def _pss_left(self, p):
        return int(B["pss.max"]) - (getattr(p, "pss_today", 0) if getattr(p, "pss_day", None) == self.day_no else 0)

    def _pss_mate(self, p, oid=None):
        best = None
        for o in self.people.values():
            if o is p or not o.bot or not o.alive or not o.active or o.id not in p.known:
                continue
            if oid is not None and o.id != oid:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d <= B["pss.reach"] and (best is None or d < best[0]):
                best = (d, o)
        return best[1] if best else None

    def _cmd_pss_pick(self, p, msg):
        if not self.pss_season():
            return p.say("질경이 꽃대는 늦봄부터 가을까지 올라온다.") or True
        if getattr(p, "pss_pick_day", None) == self.day_no:
            return p.say("오늘은 꽃대를 넉넉히 뽑았다.") or True
        near = self.jlg_near(p.x, p.y, B["jlg.r"]) if hasattr(self, "jlg_near") else []
        if not near:
            return p.say("질경이 꽃대는 사람 발길 잦은 길가 질경이에서 올라온다.") or True
        item = TOUGH if self.season == "가을" else GREEN
        n = p.add(item, int(B["pss.n"]) + (1 if near[0][3] >= 3 else 0))
        if n <= 0:
            return p.say("짐이 꽉 찼다.") or True
        p.pss_pick_day = self.day_no
        p.pss_picks = getattr(p, "pss_picks", 0) + 1
        if item == TOUGH:
            p.say(f"누렇게 여문 질경이 꽃대를 {n}개 뽑았다. 질기다! 풀싸움하면 잘 안 끊어지겠다.", "good")
        else:
            p.say(f"길가 질경이 꽃대를 {n}개 뽑았다. 어릴 적 이걸로 풀싸움을 했지. 엇걸어 당겨 끊어지는 쪽이 진다.", "good")
        return True

    def _cmd_pss_fight(self, p, msg):
        stem = TOUGH if p.inv.get(TOUGH) else (GREEN if p.inv.get(GREEN) else None)
        if not stem:
            return p.say("풀싸움할 질경이 꽃대가 없다.") or True
        if self._pss_left(p) <= 0:
            return p.say("오늘은 풀싸움 실컷 했다. 손가락이 풀물로 퍼렇다.") or True
        o = self._pss_mate(p, msg.get("id"))
        if not o:
            return p.say("풀싸움은 곁에 있는 아는 이웃과 한다.") or True
        how = 1 if msg.get("how") == 1 else 0
        if getattr(p, "pss_day", None) != self.day_no:
            p.pss_day, p.pss_today = self.day_no, 0
        p.pss_today += 1
        p.take(stem, 1)
        p.pss_fights = getattr(p, "pss_fights", 0) + 1
        st = self.pss_style(o)
        know = getattr(p, "pss_know", None)
        if not isinstance(know, dict):
            know = p.pss_know = {}
        first = str(o.id) not in know
        know[str(o.id)] = st
        h = zlib.crc32(f"pssf:{p.id}:{o.id}:{p.pss_fights}".encode())
        o_tough = self.season == "가을" and h % 3 != 0
        mine = (B["pss.tough"] if stem == TOUGH else 1.0) + (B["pss.counter"] if how != st else 0.0) + (h >> 4) % 100 / 100.0 * B["pss.luck"]
        theirs = (B["pss.tough"] if o_tough else 1.0) + (h >> 12) % 100 / 100.0 * B["pss.luck"]
        won = mine > theirs
        habit = "늘 확 잡아채는 버릇이 있다" if st == 0 else "늘 천천히 버티며 당기는 버릇이 있다"
        o.say("자, 걸어 봐! 하나 둘 셋!")
        p.pss_last = (round((p.x + o.x) / 2, 1), round((p.y + o.y) / 2, 1), self.t, 1 if won else 0)
        if won:
            p.pss_wins = getattr(p, "pss_wins", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["pss.joy"])
            line = f"{STYLE[how]}! 툭 — {o.name}의 꽃대가 끊어졌다. 이겼다!"
            o.say("에잇, 또 하자! 다음엔 안 진다.")
            if p.pss_wins == 1:
                self.chr_add(f"{p.name}이(가) {o.name}와(과) 풀싸움을 해서 이겼다")
        else:
            line = f"{STYLE[how]}… 뚝! 내 꽃대가 끊어졌다. 졌다."
            o.say("하하, 내 꽃대가 더 질기지!")
        if first:
            line += f" 겨뤄 보니 {o.name}은(는) {habit}. 다음엔 맞수로 당겨 보자."
        p.say(line, "good" if won else "")
        if getattr(o, "pss_with", None) != (p.id, self.day_no):
            o.pss_with = (p.id, self.day_no)
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        return True

    def pss_view(self, p):
        """[곁 이웃 id, 이름, 아는 버릇(-1 모름, 0 확, 1 천천히), 꽃대 수, 오늘 남은 판, 뽑을 수 있나, 겨룬 자리 x, y, 이겼나(3초)]."""
        if p.bot:
            return None
        stems = p.inv.get(TOUGH, 0) + p.inv.get(GREEN, 0)
        can_pick = (self.pss_season() and getattr(p, "pss_pick_day", None) != self.day_no and hasattr(self, "jlg_near")
                    and bool(self.jlg_near(p.x, p.y, B["jlg.r"])))
        last = getattr(p, "pss_last", None)
        if last and self.t - last[2] > 3.0:
            last = None
        if not stems and not can_pick and not last:
            return None
        o = self._pss_mate(p) if stems else None
        know = getattr(p, "pss_know", None) or {}
        return [o.id if o else None, o.name if o else None, know.get(str(o.id), -1) if o else -1, stems,
                self._pss_left(p), 1 if can_pick else 0, last[0] if last else None, last[1] if last else None,
                last[3] if last else 0]
