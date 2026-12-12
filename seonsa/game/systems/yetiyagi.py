"""지난 이야기 (사백아흔아홉째 장 "옛이야기").

- 주민들도 그날 아침 같은 지하철에 타고 있던 사람들이다. 가까워질수록 지난 삶을 조금씩 털어놓는다.
- 아는 주민 곁(B["yet.reach"]m)에서 "예전 이야기 듣기" (yet_ask{id}). 주민마다 하루 한 번.
  - 이야기는 주민마다 네 토막. 다음 토막은 정(helped)이 문턱(B["yet.bond1"]~B["yet.bond4"])을 넘어야 듣는다.
    모자라면 "아직은 좀…" 하고 웃는다 (정을 더 쌓으라는 실마리).
  - 들을 때마다 둘 다 외로움이 덜고 조금 더 가까워진다.
- 네 번째 토막은 모두 "그날 아침 사고"의 한 조각이다. 네 주민의 마지막 토막을 다 들으면 사고의 진실 한 줄이 맞춰진다 (yet_truth).
- 기록: yet_heard{봇역할: 들은 수}, yet_day{봇: 날}, yet_total, yet_truth.
"""
from ..config import B
from ..terrain import dist

STORIES = {
    "keeper": ("작은 국숫집을 했어요. 새벽 다섯 시면 육수부터 올렸죠. 불 앞에 서는 게 제 일이었어요.",
               "손님 중에 매일 혼자 오는 할아버지가 있었어요. 곱빼기를 시키고 꼭 반을 남기셨죠. 집에 있는 고양이 몫이라고.",
               "가게 문 닫은 지 석 달 됐어요. 그날은 면접 보러 가던 길이었어요. 남의 주방에서 다시 시작하려고.",
               "사고 나기 직전에 봤어요. 터널 벽에 빛이 번쩍했는데, 전기 불꽃이 아니라… 꼭 모닥불 같은 주황빛이었어요."),
    "thief": ("영업팀 대리였어요. 숫자 맞추는 게 일이었죠. 맞추고, 또 맞추고. 사람은 안 보이고 숫자만 보이더라고요.",
              "솔직히 말하면 회사 돈에 손댄 적이 있어요. 갚긴 했는데… 그 뒤로 남의 것 보면 손이 먼저 가요. 여기서도.",
              "그날은 사표를 내러 가던 날이었어요. 주머니에 봉투를 넣고. 근데 그 봉투, 여기 와서 불쏘시개로 썼어요.",
              "다들 휴대폰만 보고 있었는데 저는 창밖을 봤어요. 터널 안인데 창밖에 별이 떠 있었어요. 진짜로요."),
    "explorer": ("중학교 체육 선생이었어요. 운동장 백 바퀴씩 뛰게 하는 무서운 선생이요. 하하.",
                 "애들이 졸업할 때 운동화에 이름을 적어 줬어요. 제 신발장에 아직도 있을 거예요. 서른두 켤레.",
                 "그날은 전국 체전 심판 연수 가는 날이었어요. 호루라기를 목에 걸고 탔죠. 여기 와서 호랑이 쫓는 데 썼어요.",
                 "다들 쓰러질 때 저는 버티고 서 있었어요. 마지막에 들은 소리가… 안내 방송이 아니라 바람 소리, 아주 오래된 바람 소리였어요."),
    "timid": ("공대 4학년이에요. 아니, 이었어요. 졸업 논문이 '저전력 무선 센서망'이었어요. 여기선 쓸모없죠.",
              "사람 많은 데가 무서워서 늘 첫차를 탔어요. 그날도 첫차였는데 이상하게 사람이 꽉 찼더라고요.",
              "실은 그날 휴학계 내러 가던 길이었어요. 아무한테도 말 못 했는데… 여기선 말해도 되겠죠.",
              "제가 들고 있던 측정기 바늘이 미친 듯이 돌았어요. 시간… 시간 값이 거꾸로 셌어요. 그다음은 기억이 안 나요."),
}
TRUTH = ("주황빛 불꽃, 터널 속 별, 오래된 바람 소리, 거꾸로 세던 시간. "
         "그날 아침 그 열차는 터널을 지난 게 아니라, 아주 먼 옛날의 밤하늘 아래로 빠져나온 것이다.")


class YetiyagiSystem:
    COMMANDS = {"yet_ask": ("_cmd_yet_ask", True)}

    def _yet_need(self, n):
        return B[f"yet.bond{n + 1}"]

    def yet_can(self, p):
        """이야기를 들을 만한 아는 주민 (가까운 순 하나). [id, 다음 토막 번호, 들을 수 있나]"""
        days = getattr(p, "yet_day", None) or {}
        heard = getattr(p, "yet_heard", None) or {}
        best, bd = None, 30.0
        for o in self.people.values():
            if not o.bot or not o.alive or not o.active or o.id not in p.known or o.bot.role not in STORIES:
                continue
            n = heard.get(o.bot.role, 0)
            if n >= 4 or days.get(str(o.id)) == self.day_no:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d < bd:
                best, bd = (o.id, n, 1 if o.bot.helped.get(p.id, 0) >= self._yet_need(n) else 0), d
        return list(best) if best else None

    def _cmd_yet_ask(self, p, msg):
        o = self.people.get(msg.get("id"))
        if not o or not o.bot or not o.alive or dist(o.x, o.y, p.x, p.y) > B["yet.reach"]:
            return p.say("이야기 나눌 이웃이 곁에 없다.")
        role = o.bot.role
        if role not in STORIES:
            return p.say(f"{o.name}: \"나? 별 얘기 없어.\"")
        heard = dict(getattr(p, "yet_heard", None) or {})
        n = heard.get(role, 0)
        if n >= 4:
            return p.say(f"{o.name}: \"내 얘긴 다 했어. 이젠 네 얘기 좀 해 줘.\"")
        days = dict(getattr(p, "yet_day", None) or {})
        if days.get(str(o.id)) == self.day_no:
            return p.say(f"{o.name}: \"오늘은 여기까지. 내일 또 하자.\"")
        bond = o.bot.helped.get(p.id, 0)
        if bond < self._yet_need(n):
            return p.say(f"{o.name}이(가) 머뭇거린다. \"그건… 아직은 좀. 우리 좀 더 친해지면 말해 줄게.\" (정이 더 쌓여야 한다)", "info")
        days[str(o.id)] = self.day_no
        p.yet_day = days
        heard[role] = n + 1
        p.yet_heard = heard
        p.yet_total = getattr(p, "yet_total", 0) + 1
        o.bot.helped[p.id] = bond + 1
        if hasattr(self, "lonely_ease"):
            self.lonely_ease(p, B["yet.lonely"])
        p.say(f"{o.name}이(가) 불씨 쪽을 보며 이야기한다 ({n + 1}/4): \"{STORIES[role][n]}\"", "good")
        if n + 1 == 4:
            p.joy = max(getattr(p, "joy", 0.0), B["yet.joy"])
            done = sum(1 for r in STORIES if heard.get(r, 0) >= 4)
            if done >= len(STORIES) and not getattr(p, "yet_truth", 0):
                p.yet_truth = 1
                p.say(f"네 사람의 마지막 이야기가 맞춰졌다. {TRUTH}", "good")
                self.broadcast(f"{p.name}이(가) 그날 아침 사고의 조각을 다 맞췄다고 한다.", "info", p.x, p.y, 40)
            else:
                p.say(f"그날 아침의 조각을 하나 얻었다 ({done}/{len(STORIES)}). 다른 이웃들도 무언가 봤을지 모른다.", "info")
        return True
