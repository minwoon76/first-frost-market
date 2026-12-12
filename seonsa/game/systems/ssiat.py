"""씨앗 나눔 (오백서른여섯째 장 "씨앗 나눔").

- 봄·여름, 아는 주민에게 씨앗 하나를 나눠 준다 (snm_give{id, item}): 주민이 제 집 곁에 심어 가꾼다. 주민 정 +1.
  한 주민에 한 번에 하나씩, 동시에 B["snm.max"]집까지.
- B["snm.days"]일 지나면 다 자란다. 그 주민 곁에 가면 "덕분에 잘 자랐어요" 하며 거둔 것을 나눈다 (snm_take{id}):
  씨앗 하나가 B["snm.mult"]개의 열매로 (주민도 제 몫을 갖는다). 처음 거둘 때 정 +1 더.
- 거두기 전에 겨울이 오면 서리에 다 죽는다 (나눔은 끝, 남는 건 없다).
- 기록: snm{봇: [씨앗, 심은 날]} (저장), snm_given, snm_got, snm_lost.
"""
from ..config import B, ITEMS
from ..terrain import dist
from .farming import CROP_NAME

SEEDS = tuple(k for k, v in CROP_NAME.items() if v in ITEMS)


class SsiatSystem:
    COMMANDS = {"snm_give": ("_cmd_snm_give", True), "snm_take": ("_cmd_snm_take", True)}

    def _snm(self, p):
        return p.__dict__.setdefault("snm", {})

    def snm_seed(self, p):
        for k in SEEDS:
            if p.inv.get(k, 0) >= 1:
                return k
        return None

    def snm_ripe(self, p, bid):
        e = (getattr(p, "snm", None) or {}).get(str(bid))
        return bool(e) and self.day_no - e[1] >= B["snm.days"]

    def _snm_ok(self, p, o):
        return o and o.bot and o.alive and o.active and not o.downed and o.id in p.known

    def snm_view(self, p):
        """[1, 봇, 이름, 거둘 것] 다 자란 나눔이 30m 안에 있으면, 아니면 [0, 봇, 이름, 줄 씨앗] 나눠 줄 수 있으면."""
        if p.bot:
            return None
        self._snm_frost(p)
        mine = getattr(p, "snm", None) or {}
        best, bd = None, 30.0
        for sid, e in mine.items():
            o = self.people.get(int(sid))
            if self._snm_ok(p, o) and self.snm_ripe(p, o.id):
                d = dist(o.x, o.y, p.x, p.y)
                if d < bd:
                    best, bd = [1, o.id, o.name, CROP_NAME[e[0]]], d
        if best:
            return best
        seed = self.snm_seed(p)
        if not seed or self.season not in ("봄", "여름") or len(mine) >= B["snm.max"]:
            return None
        for o in self.people.values():
            if self._snm_ok(p, o) and str(o.id) not in mine:
                d = dist(o.x, o.y, p.x, p.y)
                if d < bd:
                    best, bd = [0, o.id, o.name, seed], d
        return best

    def _snm_frost(self, p):
        mine = getattr(p, "snm", None)
        if not mine or self.season != "겨울":
            return
        lost = len(mine)
        p.snm = {}
        p.snm_lost = getattr(p, "snm_lost", 0) + lost
        p.say(f"겨울이 와 이웃들 집 곁에 나눠 심은 것 {lost}곳이 서리에 다 죽었다. 내년엔 일찍 나누자.", "warn")

    def _cmd_snm_give(self, p, msg):
        o = self.people.get(msg.get("id"))
        item = msg.get("item")
        if not self._snm_ok(p, o) or dist(o.x, o.y, p.x, p.y) > B["snm.r"]:
            return p.say("곁에 가서 건네자.", "info") or True
        if item not in SEEDS or p.inv.get(item, 0) < 1:
            return p.say("나눠 줄 씨앗이 없다.", "info") or True
        if self.season not in ("봄", "여름"):
            return p.say("지금 심으면 못 거둔다. 봄·여름에 나누자.", "info") or True
        mine = self._snm(p)
        if str(o.id) in mine:
            return p.say(f"{o.name}은(는) 지난번 씨앗을 아직 가꾸는 중이다.", "info") or True
        if len(mine) >= B["snm.max"]:
            return p.say(f"벌써 {len(mine)}집에 나눴다. 그것부터 거두자.", "info") or True
        p.inv[item] -= 1
        if p.inv[item] <= 0:
            del p.inv[item]
        mine[str(o.id)] = [item, self.day_no]
        o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        p.snm_given = getattr(p, "snm_given", 0) + 1
        p.say(f"{o.name}에게 {item}을(를) 나눠 주었다. \"우리 집 앞에 심어 볼게요. 잘 크면 나눠 드릴게요!\" ({int(B['snm.days'])}일쯤)", "good")
        return True

    def _cmd_snm_take(self, p, msg):
        o = self.people.get(msg.get("id"))
        self._snm_frost(p)
        mine = self._snm(p)
        e = mine.get(str(msg.get("id")))
        if not e:
            return p.say("이 이웃에게 나눈 씨앗이 없다.", "info") or True
        if not self._snm_ok(p, o) or dist(o.x, o.y, p.x, p.y) > B["snm.r"]:
            return p.say("곁에 가서 받자.", "info") or True
        if not self.snm_ripe(p, o.id):
            left = int(B["snm.days"] - (self.day_no - e[1]))
            return p.say(f"{o.name}: \"아직 덜 자랐어요. {max(1, left)}일만 더 기다려요.\"", "info") or True
        crop = CROP_NAME[e[0]]
        n = int(B["snm.mult"])
        got = p.add(crop, n)
        if got <= 0:
            return p.say("가방이 꽉 찼다.", "warn") or True
        del mine[str(o.id)]
        o.inv[crop] = o.inv.get(crop, 0) + n
        first = not getattr(p, "snm_got", 0)
        p.snm_got = getattr(p, "snm_got", 0) + got
        if first:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        p.say(f"{o.name}: \"덕분에 잘 자랐어요. 이건 당신 몫!\" {crop} {got}개를 받았다. 씨앗 하나가 이렇게 불어났다.", "good")
        return True
