"""전기수 (팔백마흔둘째 장 "전기수").

- 장날(jangnal_day) 낮, 사람이 있는 곳 가까운 타는 불가(B["jgs.near"]m 안, 없으면 사람 곁)에 이야기책 읽어 주는
  **전기수**가 자리를 편다 (w.jgs, 저장 안 함). 해 질 녘이면 떠난다.
- 곁(B["jgs.r"]m)에서 이야기 듣기(jgs_listen): 흥부전·토끼전을 한 대목씩 읽어 준다.
  그날 첫 대목은 그냥, 다음 대목부터는 조가비 B["jgs.price"]개. 하루에 B["jgs.max"]대목까지.
  대목마다 가장 궁금한 데서 딱 멈춘다 — "다음 대목이 궁금하면 조가비를 던지시오!" (요전법)
  다 못 들으면 다음 장날에 이어서 (p.jgs_ep).
- 곁(B["jgs.crowd"]m) 주민·사람도 같이 듣고 기쁘다. 한 이야기를 끝까지 들으면 큰 기쁨 B["jgs.joy_end"].
- 기록: jgs_ep, jgs_heard, jgs_paid, jgs_done, jgs_day, jgs_today.
"""
from ..config import B
from ..terrain import dist

MONEY = "조가비"

TALES = [
    ("흥부전", [
        "옛날 옛적 어느 마을에 놀부와 흥부 형제가 살았것다. 형 놀부는 심술보가 오장육보에 하나 더 달린 욕심쟁이라, 부모 물려준 논밭을 혼자 다 차지하고 착한 아우 흥부네 식구를 맨몸으로 내쫓았겠다. 흥부가 아이들 주렁주렁 데리고 쫓겨 가는데—",
        "흥부는 수숫대로 움막을 얽고 품을 팔아 하루하루 연명하는데, 하루는 굶다 못해 형님 댁에 쌀 한 됫박 꾸러 갔것다. 그런데 부엌에서 형수가 밥 푸던 주걱을 번쩍 들더니—",
        "철썩! 주걱으로 흥부 뺨을 후려치니, 볼에 붙은 밥풀을 떼어 먹으며 흥부 하는 말이 \"형수님, 이쪽 뺨도 쳐 주시오.\" 서럽게 돌아온 이듬해 봄, 흥부네 처마에 제비가 집을 지었는데 구렁이가 스르르 기어오르더니—",
        "새끼 제비 한 마리가 둥지에서 떨어져 다리가 똑 부러졌구나. 흥부가 가엾다고 당사실로 동여매어 고이 길러 강남으로 보냈것다. 이듬해 봄, 그 제비가 돌아와 흥부 발치에 무언가를 똑 떨어뜨리는데—",
        "박씨 한 알이라! 심었더니 지붕을 덮도록 박이 주렁주렁. 가을 되어 큰 박 하나를 슬근슬근 톱질하니, 쩍 갈라진 박 속에서 쏟아져 나오는 것이—",
        "금은보화가 와르르! 흥부네가 하루아침에 부자가 되었단 소문을 듣고 놀부가 배가 아파 데굴데굴. 제 손으로 제비 다리를 똑 부러뜨려 동여매 보냈더니, 이듬해 놀부도 박씨를 얻었것다. 박을 타니 쏟아져 나오는 것이—",
        "도깨비 떼가 우르르! 놀부 재산을 몽땅 털어 가고 집까지 허물어 버렸네. 거지가 된 놀부가 흥부를 찾아가니, 흥부는 형님을 원망하기는커녕 얼싸안고 제 집에 모셨더라. 놀부도 그제야 뉘우치고 형제가 오순도순 잘 살았다는 이야기— 에헴, 흥부전 끝!",
    ]),
    ("토끼전", [
        "동해 용왕이 병이 들어 백약이 무효라, 도사가 이르기를 \"육지 토끼의 간을 먹어야 낫는다.\" 하니 신하들이 서로 미루는데, 자라가 썩 나서며 \"소신이 가오리다!\" 토끼 화상을 품에 넣고 뭍으로 엉금엉금 올라가는데—",
        "산속에서 토끼를 만난 자라가 \"용궁에 가면 벼슬도 주고 산해진미가 넘친다오.\" 꾀니, 귀가 솔깃한 토끼가 자라 등에 덥석 올라탔것다. 깊은 바다로 쑥쑥 내려가 용궁 문 앞에 닿으니 군사들이 우르르 달려들어—",
        "토끼를 꽁꽁 묶어 용왕 앞에 꿇리니, 용왕 하는 말이 \"네 간을 내어 과인의 병을 고치라!\" 토끼가 그제야 속은 줄 알고 눈앞이 캄캄한데, 꾀주머니를 굴리더니 시치미를 뚝 떼고 하는 말이—",
        "\"아이고 대왕님, 소토는 간을 꺼내 바위틈에 말려 두고 다니옵니다. 미리 말씀하셨으면 챙겨 왔을 것을!\" 용왕이 그 말을 곧이듣고 자라더러 토끼를 도로 업고 가 간을 가져오라 하니, 뭍에 닿자마자 토끼가—",
        "깡충 뛰어내려 \"이 미련한 자라야, 간을 빼놓고 다니는 짐승이 어디 있더냐!\" 약을 올리고 숲으로 쏙 달아났구나. 자라는 하늘을 우러러 탄식하고, 꾀 많은 토끼는 그물에 걸리고 독수리에 채일 뻔하면서도 요리조리 살아났다는 이야기— 에헴, 토끼전 끝!",
    ]),
]


def tale_at(ep):
    """누적 대목 번호 → (이야기 번호, 그 이야기 안 대목 번호). 끝나면 None."""
    for i, (_, eps) in enumerate(TALES):
        if ep < len(eps):
            return i, ep
        ep -= len(eps)
    return None


TOTAL = sum(len(e) for _, e in TALES)


class JeongisuSystem:
    COMMANDS = {"jgs_listen": ("_cmd_jgs_listen", True)}

    def _jgs_spawn(self):
        for p in self.people.values():
            if p.bot or not p.alive or not p.active or getattr(p, "waiting_train", False):
                continue
            if getattr(p, "jgs_ep", 0) >= TOTAL:
                continue
            best = None
            for f in self.fires.values():
                if not f.lit:
                    continue
                d = dist(f.x, f.y, p.x, p.y)
                if d <= B["jgs.near"] and (best is None or d < best[0]):
                    best = (d, f)
            if best:
                x, y = best[1].x - 2.4, best[1].y + 0.8
            else:
                x, y = p.x + 3.0, p.y + 1.0
            self.jgs = {"x": x, "y": y, "day": self.day_no}
            self.broadcast("장터 한쪽에 갓 쓴 전기수가 자리를 펴고 이야기책을 펼친다. \"자, 흥부전 한 대목 들어 보시오!\"", "info", x, y, 120)
            return

    def _cmd_jgs_listen(self, p, msg):
        g = getattr(self, "jgs", None)
        if not g or g["day"] != self.day_no or not self.jangnal_day():
            return p.say("전기수는 장날에만 온다.") or True
        if dist(g["x"], g["y"], p.x, p.y) > B["jgs.r"]:
            return p.say("전기수 곁으로 가야 들린다.") or True
        ep = getattr(p, "jgs_ep", 0)
        at = tale_at(ep)
        if at is None:
            return p.say("전기수가 아는 이야기는 다 들었다. \"허허, 다음엔 새 책을 구해 오리다.\"") or True
        if getattr(p, "jgs_day", -1) != self.day_no:
            p.jgs_day = self.day_no
            p.jgs_today = 0
        if p.jgs_today >= int(B["jgs.max"]):
            return p.say("\"오늘은 목이 쉬어 여기까지! 다음 장날에 이어 읽어 드리리다.\"") or True
        price = 0 if p.jgs_today == 0 else int(B["jgs.price"])
        if price and p.inv.get(MONEY, 0) < price:
            return p.say(f"\"다음 대목이 궁금하면 조가비 {price}개를 던지시오!\" 조가비가 없다.") or True
        if price:
            p.take(MONEY, price)
            p.jgs_paid = getattr(p, "jgs_paid", 0) + price
        ti, k = at
        title, eps = TALES[ti]
        p.jgs_ep = ep + 1
        p.jgs_today += 1
        p.jgs_heard = getattr(p, "jgs_heard", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["jgs.joy"])
        last = k == len(eps) - 1
        tail = "" if last else " …딱! 전기수가 책을 덮는다. \"다음 대목이 궁금하면 조가비를 던지시오!\""
        p.say(f"[{title} {k + 1}대목] {eps[k]}{tail}", "good" if last else "info")
        n = 0
        for o in self.people.values():
            if o is p or not o.alive or dist(o.x, o.y, g["x"], g["y"]) > B["jgs.crowd"]:
                continue
            o.joy = max(getattr(o, "joy", 0.0), B["jgs.joy"])
            n += 1
        if n:
            self.broadcast(f"전기수가 {title}을(를) 읽는다. 둘러선 {n}명이 숨을 죽이고 듣는다.", "sound", g["x"], g["y"], B["jgs.crowd"])
        if last:
            p.jgs_done = getattr(p, "jgs_done", 0) + 1
            p.joy = max(p.joy, B["jgs.joy_end"])
            p.say(f"{title}을(를) 끝까지 들었다! 둘러선 이들과 손뼉을 치며 웃는다. 회사 다닐 땐 드라마 다음 화를 기다렸는데, 여기선 장날을 기다린다.", "good")
        return True

    def _step_jeongisu(self, dt):
        self._jgs_acc = getattr(self, "_jgs_acc", 0.0) + dt
        if self._jgs_acc < 5.0:
            return
        self._jgs_acc = 0.0
        g = getattr(self, "jgs", None)
        if not self.jangnal_day():
            if g:
                self.jgs = None
            return
        if g and g["day"] == self.day_no:
            return
        self._jgs_spawn()

    def jgs_view(self, p):
        """[x, y, 누적 대목, 전체, 이야기 제목, 다음 대목 번호, 오늘 남은 대목, 값(0 공짜), 곁인가]"""
        if p is None or p.bot:
            return None
        g = getattr(self, "jgs", None)
        if not g or g["day"] != self.day_no or not self.jangnal_day() or dist(g["x"], g["y"], p.x, p.y) > 300:
            return None
        ep = getattr(p, "jgs_ep", 0)
        at = tale_at(ep)
        today = getattr(p, "jgs_today", 0) if getattr(p, "jgs_day", -1) == self.day_no else 0
        title, k = (TALES[at[0]][0], at[1] + 1) if at else (None, 0)
        return [round(g["x"], 1), round(g["y"], 1), ep, TOTAL, title, k, max(0, int(B["jgs.max"]) - today),
                0 if today == 0 else int(B["jgs.price"]), 1 if dist(g["x"], g["y"], p.x, p.y) <= B["jgs.r"] else 0]
