"""버킷리스트 (사백마흔째 장 "버킷리스트").

- **버킷리스트**(한지 1 + 숯 1): 회사에서 미뤄 두기만 했던 "죽기 전에 해 볼 것"을 이 땅에서 다시 적는다.
- 처음 펼치면(bucket_use) 꿈 목록(DREAMS)에서 아직 못 해 본 것 B["bucket.n"]개를 뽑아 적는다 (p.bucket, 저장).
  다시 펼치면 이룬 것·남은 것을 읽는다.
- 이룬 꿈은 저절로 지워진다 (_step_beokit, 5초마다): 기쁨 B["bucket.joy"]초, 기력 가득, bucket_got +1.
  다 이루면 "다 해 봤다" (bucket_full): 기쁨 두 배, 곁 사람들이 알아본다.
- 기록: bucket (뽑은 꿈 열쇠 목록), bucket_got (이룬 꿈 열쇠 목록), bucket_full.
"""
from ..config import B
from ..terrain import CYCLE

ITEM = "버킷리스트"

# (열쇠, 기록 이름, 목표, 적는 말)
DREAMS = (
    ("race", "race_wins", 1, "운동회 달리기 1등 하기"),
    ("hwm", "hwm_held", 1, "내 집 집들이 하기"),
    ("bday", "bday_wishes", 1, "생일 촛불 불기"),
    ("cap", "cap_opened", 1, "타임캡슐 열어 보기"),
    ("snowman", "snowmen", 1, "눈사람 만들기"),
    ("go", "go_wins", 1, "바둑 한 판 이기기"),
    ("lynx", "lynx_killed", 1, "스라소니 잡기"),
    ("bandit", "bdt_beaten", 1, "산적 물리치기"),
    ("rail", "rail_rides", 1, "기차 타 보기"),
    ("glide", "gl_flights", 1, "하늘을 날아 보기"),
    ("balloon", "bal_flights", 1, "열기구 타기"),
    ("star", "byeol_wishes", 1, "별똥별에 소원 빌기"),
    ("pearl", "dive_pearls", 1, "진주 캐기"),
    ("salmon", "salmon_caught", 1, "연어 잡기"),
    ("diary", "diary_days", 10, "일기 열흘 쓰기"),
    ("friends", "#known", 10, "이웃 열 명 사귀기"),
    ("days", "#days", 100, "이 땅에서 백 날 살기"),
    ("wed", "#spouse", 1, "짝 맺기"),
)
BY_KEY = {d[0]: d for d in DREAMS}


class BeokitSystem:
    COMMANDS = {}

    def bucket_val(self, p, rec):
        if rec == "#known":
            return len(getattr(p, "known", ()))
        if rec == "#days":
            return int((self.t - getattr(p, "born", self.t)) // CYCLE)
        if rec == "#spouse":
            return 1 if getattr(p, "spouse", None) else 0
        v = getattr(p, rec, 0)
        return len(v) if isinstance(v, (list, set, dict)) else (v or 0)

    def bucket_done_now(self, p, key):
        d = BY_KEY.get(key)
        return bool(d) and self.bucket_val(p, d[1]) >= d[2]

    def bucket_use(self, p):
        lst = getattr(p, "bucket", None)
        if not lst:
            todo = [d[0] for d in DREAMS if not self.bucket_done_now(p, d[0])]
            self.rng.shuffle(todo)
            p.bucket = todo[:int(B["bucket.n"])]
            p.bucket_got = []
            names = " / ".join(BY_KEY[k][3] for k in p.bucket)
            p.say(f"한지에 숯으로 꾹꾹 적었다. 죽기 전에 해 볼 것: {names}. 회사 다닐 땐 '언젠가'라고만 했던 것들이다.", "good")
            return True
        got = getattr(p, "bucket_got", None) or []
        left = [BY_KEY[k][3] for k in lst if k not in got and k in BY_KEY]
        done = [BY_KEY[k][3] for k in got if k in BY_KEY]
        p.say(f"버킷리스트 — 이룬 것 {len(done)}/{len(lst)}" + (f": {', '.join(done)}" if done else "") + (f". 남은 것: {', '.join(left)}" if left else ". 다 해 봤다!"), "info")
        return True

    def bucket_view(self, p):
        lst = getattr(p, "bucket", None) or []
        got = getattr(p, "bucket_got", None) or []
        return [[BY_KEY[k][3], 1 if k in got else 0] for k in lst if k in BY_KEY]

    def _step_beokit(self, dt):
        self._bucket_acc = getattr(self, "_bucket_acc", 0.0) + dt
        if self._bucket_acc < 5.0:
            return
        self._bucket_acc = 0.0
        for p in self.people.values():
            lst = getattr(p, "bucket", None)
            if not lst or p.bot or not p.alive or getattr(p, "bucket_full", 0):
                continue
            got = getattr(p, "bucket_got", None)
            if got is None:
                got = p.bucket_got = []
            for k in lst:
                if k in got or not self.bucket_done_now(p, k):
                    continue
                got.append(k)
                p.joy = max(getattr(p, "joy", 0.0), B["bucket.joy"])
                p.stamina = 100.0
                p.say(f"버킷리스트 한 줄을 지웠다: {BY_KEY[k][3]}! ({len(got)}/{len(lst)}) 가슴이 벅차다.", "good")
            if len(got) >= len(lst):
                p.bucket_full = 1
                p.joy = max(getattr(p, "joy", 0.0), B["bucket.joy"] * 2)
                p.say("버킷리스트를 다 지웠다. 이 땅에서, 하고 싶던 걸 다 해 봤다. 지하철에서 졸던 내가 상상이나 했을까.", "good")
                self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 버킷리스트를 다 이뤘단다!", p.x, p.y)
