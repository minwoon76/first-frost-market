"""인쇄기와 신문 (삼백여든아홉째 장 "신문").

- 발명(invent): 인쇄기(쇠 2 + 구리 1 + 장작 4 + 돌 2, 돌도끼; Struct "인쇄기", place "press"):
  나무 틀에 쇠 나사를 박아 누르는 판. 구리로 부어 낸 활자. 매일 아침 지하철에서 펼쳐 보던 그 무가지.
- 신문 찍기(news_print{id}): 인쇄기 곁(B["news.reach"]m)에서 한지 1 + 먹 1 → 신문 B["news.copies"]부.
  찍은 날이 적힌다 (p.news_day = 찍은 날). 하루 지난 신문도 읽을 수 있지만 소식은 읽는 그때 세상 그대로다.
- 신문 읽기(items._use "신문", news_read): 한 부를 쓴다. 머리기사:
  · 호랑이: 읽는 사람 B["news.tiger"]m 안 가장 가까운 호랑이의 방향·거리 (없으면 "잠잠하다") — p.news_warn_until 동안 안내.
  · 철: 다음 철까지 남은 날 (겨울이 오면 "겨울까지 n일" 강조).
  · 발명: 이 땅의 마지막 발명 둘. 떠난 사람: 가장 최근에 죽은 사람.
  읽으면 기쁨 B["news.joy"]초. 곁(B["news.share"]m)에 있는 주민에게도 소식이 퍼져 기뻐한다 (news_shared).
- 기록: press_built, news_printed, news_read, news_shared.
"""
import math

from ..config import B
from ..terrain import dist

PRESS = "인쇄기"
NEWS = "신문"
SEASONS = ["봄", "여름", "가을", "겨울"]
DIRS = ["동쪽", "남동쪽", "남쪽", "남서쪽", "서쪽", "북서쪽", "북쪽", "북동쪽"]


class SinmunSystem:
    COMMANDS = {"news_print": ("_cmd_news_print", True)}

    def press_built(self, p, name):
        if name != PRESS:
            return
        p.press_built = getattr(p, "press_built", 0) + 1
        if p.press_built <= 1 and not p.bot:
            p.say("나무 틀에 쇠 나사를 박아 누르는 판을 만들었다. 출근길 지하철에서 펼쳐 보던 무가지가 떠오른다. 이제 이 땅에도 신문이 나온다.", "good")

    def _cmd_news_print(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != PRESS or dist(s.x, s.y, p.x, p.y) > B["news.reach"]:
            return p.say("인쇄기 곁에서 찍는다.")
        if not (p.has("한지") and p.has("먹")):
            return p.say("신문을 찍으려면 한지 1장과 먹 1개가 있어야 한다.")
        p.take("한지", 1)
        p.take("먹", 1)
        n = p.add(NEWS, int(B["news.copies"]) + self.tpw_news(p))   # 타자기 (tajagi.py)
        p.news_day = self.day_no
        p.news_printed = getattr(p, "news_printed", 0) + n
        p.out.append({"k": "got", "m": f"+{NEWS} {n}", "item": NEWS})
        if p.news_printed <= n and not p.bot:
            p.say(f"활자에 먹을 바르고 한지를 대어 나사를 꾹 눌렀다. 「선사 일보」 {n}부! 첫 신문이다.", "good")
        else:
            p.say(f"「선사 일보」 {self.day_no}일째 판을 {n}부 찍었다.", "good")
        return True

    def _news_tiger(self, p):
        best = None
        for tg in self.tigers.values():
            d = dist(tg.x, tg.y, p.x, p.y)
            if d <= B["news.tiger"] and (best is None or d < best[0]):
                best = (d, tg)
        if not best:
            return None, "호랑이 소식은 잠잠하다."
        d, tg = best
        a = math.atan2(tg.y - p.y, tg.x - p.x)
        k = int(round(a / (math.pi / 4))) % 8
        return tg, f"호랑이가 {DIRS[k]} {int(round(d / 10.0) * 10)}m 쯤에서 보였다. 조심!"

    def _news_season(self):
        sd = int(B["time.season_days"])
        left = sd - ((self.day_no - 1) % sd)
        nxt = SEASONS[(SEASONS.index(self.season) + 1) % 4]
        return nxt, left

    def news_lines(self, p):
        tg, tline = self._news_tiger(p)
        nxt, left = self._news_season()
        lines = [tline, f"{nxt}까지 {left}일." + (" 땔감과 먹을 것을 쟁여 두자." if nxt == "겨울" else "")]
        inv = self.inventions[-2:]
        if inv:
            lines.append("발명: " + ", ".join(f"{e['name']}({e['by']}, {e['day']}일째)" for e in reversed(inv)))
        if self.lives:
            last = max(self.lives, key=lambda e: e.get("day", 0))
            lines.append(f"부고: {last['name']}({last['job']}), {last['day']}일째. {last['cause']}")
        return tg, lines

    def news_read(self, p):
        if not p.has(NEWS):
            return p.say("읽을 신문이 없다.")
        p.take(NEWS, 1)
        tg, lines = self.news_lines(p)
        p.news_read = getattr(p, "news_read", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["news.joy"])
        if tg is not None:
            p.news_warn_until = self.t + B["news.warn"]
        if not p.bot:
            p.say(f"「선사 일보」 — " + " / ".join(lines), "good" if tg is None else "warn")
        for o in self.people.values():
            if o is p or not o.alive or not o.bot or not o.present or dist(o.x, o.y, p.x, p.y) > B["news.share"]:
                continue
            o.joy = max(getattr(o, "joy", 0.0), B["news.joy"] * 0.5)
            p.news_shared = getattr(p, "news_shared", 0) + 1
        return True
