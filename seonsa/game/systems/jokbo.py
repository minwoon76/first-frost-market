"""족보 (팔백쉰둘째 장 "족보").

- 족보(레시피: 한지 3 + 먹 1, 붓): 한지를 묶어 맨 책. 이 땅에 먼저 와서 먼저 간 사람들을 적는다.
- 족보에 올리기(jbo_write{id}): 이름 있는 무덤 곁(B["jbo.r"]m)에서, 무덤 주인의 이름·하던 일·산 날을 적는다.
  · 처음 적는 무덤이면 마음이 놓인다: 기쁨 B["jbo.joy"], 외로움 -B["jbo.ease"] ("나 혼자가 아니었다").
  · 무덤 주인이 알던 발명(g.notes) 가운데 내가 모르는 것이 있으면 그 하나를 마음에 품는다 (p.dream_want) →
    그날 밤 꿈에 선대가 나타나 일러 줄지도.
- 족보 펼쳐 읽기(쓰기 단추): 적힌 이름들과, 이 땅에서 먼저 간 사람 수(lives, 주민 빼고)를 읽는다.
- 기록: jbo(적은 무덤 id 문자열 목록), jbo_names, jbo_dreams, jbo_reads.
"""
import random

from ..config import B
from ..terrain import dist

BOOK = "족보"


class JokboSystem:
    COMMANDS = {"jbo_write": ("_cmd_jbo_write", True)}

    def _jbo_rng(self):
        r = getattr(self, "_jbo_r", None)
        if r is None:
            r = self._jbo_r = random.Random(852)
        return r

    def _jbo_graves(self, p, r):
        done = set(getattr(p, "jbo", None) or [])
        out = []
        for g in self.graves.values():
            if not g.name or g.cause == "drop" or str(g.id) in done:
                continue
            d = dist(g.x, g.y, p.x, p.y)
            if d <= r:
                out.append((d, g))
        out.sort(key=lambda q: q[0])
        return [g for _, g in out]

    def _cmd_jbo_write(self, p, msg):
        if not p.inv.get(BOOK):
            return p.say("족보가 없다. 한지를 묶고 먹을 갈자.") or True
        g = self.graves.get(msg.get("id"))
        if not g or not g.name or g.cause == "drop" or dist(g.x, g.y, p.x, p.y) > B["jbo.r"]:
            return p.say("이름 있는 무덤 곁에서 적자.") or True
        done = list(getattr(p, "jbo", None) or [])
        if str(g.id) in done:
            return p.say(f"{g.name}은(는) 벌써 족보에 올렸다.") or True
        done.append(str(g.id))
        p.jbo = done
        names = list(getattr(p, "jbo_names", None) or [])
        names.append(g.name)
        p.jbo_names = names[-30:]
        p.joy = max(getattr(p, "joy", 0.0), B["jbo.joy"])
        self.lonely_ease(p, B["jbo.ease"])
        days = max(1, int(round((g.lived or 0) / 3600.0)))
        job = f"{g.job}(으)로 " if g.job else ""
        line = f"붓에 먹을 찍어 족보에 또박또박 적었다. \"{g.name} — {job}{days}일을 이 땅에서 살다 갔다.\" 나 혼자가 아니었구나."
        unknown = [n for n in (getattr(g, "notes", None) or []) if n not in p.knows]
        if unknown:
            want = self._jbo_rng().choice(unknown)
            p.dream_want = want
            p.jbo_dreams = getattr(p, "jbo_dreams", 0) + 1
            line += f" 무덤 곁 나무의 새김을 보니 '{want}'을(를) 알던 이였다. 오늘 밤 꿈에 일러 줄 것만 같다."
        p.say(line, "good")
        return True

    def jbo_read(self, p):
        """items._use "족보" 가 부른다."""
        p.jbo_reads = getattr(p, "jbo_reads", 0) + 1
        names = list(getattr(p, "jbo_names", None) or [])
        before = sum(1 for e in (getattr(self, "lives", None) or []) if not e.get("bot"))
        if not names:
            p.say(f"족보를 펼쳤다. 아직 빈 장뿐이다. 이 땅에 먼저 와서 먼저 간 사람이 {before}명. 무덤을 찾아 이름을 적자." if before else "족보를 펼쳤다. 아직 빈 장뿐이다. 무덤을 찾아 이름을 적자.", "info")
            return True
        shown = ", ".join(names[-6:])
        more = f" 외 {len(names) - 6}명" if len(names) > 6 else ""
        p.say(f"족보를 펼쳐 읽는다. {shown}{more}. 모두 {len(names)}명을 적었다. 이 땅에 먼저 간 사람은 {before}명. 그들이 닦은 길 위에 내가 산다.", "info")
        return True

    def jbo_view(self, p):
        """[족보 가졌나, 곁 적을 무덤 id, 적은 수, 가까운 안 적은 무덤 [x, y] (300m)]"""
        if p is None or p.bot:
            return None
        has = 1 if p.inv.get(BOOK) else 0
        n = len(getattr(p, "jbo", None) or [])
        if not has and not n:
            return None
        near = self._jbo_graves(p, B["jbo.r"])
        far = self._jbo_graves(p, 300.0)
        return [has, near[0].id if near else None, n, [round(far[0].x, 1), round(far[0].y, 1)] if far else None]
