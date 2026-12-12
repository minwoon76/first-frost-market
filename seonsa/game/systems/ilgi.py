"""일기장 (사백서른째 장 "일기장").

- 일기장(레시피, 한지 3 + 끈 1, 붓): 한지를 겹쳐 끈으로 꿰맸다. 출근길 지하철에서 쓰다 만 다이어리 생각이 난다.
- 일기 쓰기(use "일기장"): 해가 진 뒤(어둠 ≥ B["diary.dark"]) 하루 한 번, 먹이 있어야 한다 (B["diary.ink"]번 쓰면 먹 하나가 닳는다).
  하루를 돌아보면 마음이 가라앉는다: 기운 +B["diary.stamina"], 기쁨(joy).
  그날 새로 손에 익힌 것을 적는다 (diary_pages: 레시피 이름, 최대 B["diary.max"]개).
- 죽으면 일기장은 무덤에 남고, 적힌 만드는 법이 무덤의 그림(notes)에 더해진다 (survival._die → diary_on_death).
  무덤을 찾아온 사람이 읽고 배운다 (gathering._read_grave, 발명품이 아니어도).
- 기록: diary_made, diary_days, diary_pages, diary_ink_n.
"""
from ..config import B

DIARY = "일기장"
INK = "먹"


class IlgiSystem:
    COMMANDS = {}

    def diary_made(self, p, name):
        if name != DIARY:
            return
        p.diary_made = getattr(p, "diary_made", 0) + 1
        if p.diary_made <= 1 and not p.bot:
            p.say("한지를 겹쳐 끈으로 꿰맸다. 일기장이다. 해가 지면 오늘 하루를 적어 두자. 내가 없어도 누군가 읽을 것이다.", "good")

    def diary_use(self, p):
        """items._use "일기장"."""
        if self.dark < B["diary.dark"]:
            return p.say("일기는 해가 진 뒤, 하루를 다 보내고 쓴다.")
        if getattr(p, "diary_day", -1) == self.day_no:
            return p.say("오늘 일기는 벌써 썼다.")
        if not p.inv.get(INK):
            return p.say("먹이 없다. 숯을 물에 갈아 먹을 만들자.", "warn")
        p.diary_day = self.day_no
        p.diary_days = getattr(p, "diary_days", 0) + 1
        p.diary_ink_n = getattr(p, "diary_ink_n", 0) + 1
        if p.diary_ink_n >= B["diary.ink"]:
            p.diary_ink_n = 0
            p.take(INK, 1)
        pages = list(getattr(p, "diary_pages", None) or [])
        new = [r for r in sorted(getattr(p, "mastered", ())) if r not in pages and r != DIARY]
        add = new[:2]
        pages = (pages + add)[-int(B["diary.max"]):]
        p.diary_pages = pages
        p.stamina = min(100.0, getattr(p, "stamina", 100.0) + B["diary.stamina"])
        p.joy = max(getattr(p, "joy", 0.0), B["yut.joy"] * 0.6)
        what = f" '{add[0]}' 만드는 법도 적어 두었다." if add else ""
        return p.say(f"{self.day_no}일째 일기를 썼다. 오늘 하루가 한 장에 담긴다. 마음이 가라앉는다.{what} (일기 {p.diary_days}일)", "good")

    def diary_on_death(self, p, g):
        """survival._die: 일기장에 적힌 만드는 법이 무덤에 남는다."""
        if not g.inv.get(DIARY):
            return
        pages = [r for r in (getattr(p, "diary_pages", None) or []) if r not in g.notes]
        if pages:
            g.notes = list(g.notes) + pages
