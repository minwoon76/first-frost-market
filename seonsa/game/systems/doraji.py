"""도라지 (이백열한째 장 "도라지").

- 풀숲 여섯 군데 중 하나엔 도라지가 섞여 있다 (그림과 같은 해시: is_doraji). 여름·가을이면 보랏빛·흰 별꽃이 풍선처럼 부풀었다가 핀다.
- 캐기(doraji_dig{id}): 그 풀숲 곁에서 B["doraji.time"]초 (FINISH "doraji"). 돌괭이가 있으면 B["doraji.hoe"]뿌리, 맨손이면 1뿌리.
  캔 자리는 그해엔 다시 안 난다 (저장 안 함). 곁(B["doraji.pair"]m)에 사람이 있으면 도라지 타령을 함께 불러 둘 다 기쁘다.
- 도라지(food "doraji" 1): 쌉싸름하다. 기운 조금.
- 도라지청(레시피, 도라지 2 + 꿀 1, 토기, 2병): 마시면 고뿔이 B["doraji.cure"] 확률로 낫고,
  B["doraji.secs"]초 동안 목이 든든해 고뿔이 B["doraji.ward"] 확률로 비켜 간다 (sickness.fall_ill → doraji_ward).
- 기록: doraji_dug, doraji_roots, doraji_songs, doraji_cured, doraji_wards.
"""
from ..config import B
from ..terrain import dist
from .solbang import js_hash

ROOT = "도라지"


def is_doraji(r):
    return r.kind == "grass" and int(js_hash(r.id, 47) * 6) == 2


class DorajiSystem:
    COMMANDS = {
        "doraji_dig": ("_cmd_doraji_dig", True),
    }

    def _doraji_dug(self):
        d = getattr(self, "_doraji_dug_map", None)
        if d is None:
            d = self._doraji_dug_map = {}
        return d

    def doraji_ok(self, r):
        return is_doraji(r) and self.season in ("여름", "가을") and self._doraji_dug().get(r.id) != self.seol_year()

    def doraji_gone_ids(self):
        y = self.seol_year()
        return [rid for rid, yy in self._doraji_dug().items() if yy == y]

    def _cmd_doraji_dig(self, p, msg):
        r = self.res.get(msg.get("id"))
        if not r or dist(p.x, p.y, r.x, r.y) > B["doraji.reach"]:
            return p.say("도라지 꽃 곁에 서야 한다.")
        if not is_doraji(r):
            return p.say("여긴 도라지가 없다. 보랏빛 별꽃이 핀 풀숲을 찾자.")
        if self.season not in ("여름", "가을"):
            return p.say("도라지는 꽃 피는 여름·가을에 찾아 캔다.")
        if not self.doraji_ok(r):
            return p.say("올해는 벌써 캐 간 자리다.")
        self._set_action(p, "doraji", B["doraji.time"], {"rid": r.id})

    def _finish_doraji(self, p, a):
        r = self.res.get(a.get("rid"))
        if not r or not self.doraji_ok(r):
            return p.say("도라지가 없다.")
        want = int(B["doraji.hoe"]) if p.has("돌괭이") else 1
        got = p.add(ROOT, want)
        if got <= 0:
            return p.say("가방이 꽉 찼다.")
        self._doraji_dug()[r.id] = self.seol_year()
        self.res_changed.add(r.id)
        p.doraji_dug = getattr(p, "doraji_dug", 0) + 1
        p.doraji_roots = getattr(p, "doraji_roots", 0) + got
        p.out.append({"k": "got", "m": f"+도라지 {got}", "item": ROOT})
        mate = next((q for q in self.people.values() if q is not p and q.alive and q.present
                     and dist(q.x, q.y, p.x, p.y) <= B["doraji.pair"]), None)
        if mate:
            p.doraji_songs = getattr(p, "doraji_songs", 0) + 1
            for q in (p, mate):
                q.joy = max(getattr(q, "joy", 0.0), B["doraji.joy"])
            if not mate.bot:
                mate.out.append({"k": "good", "m": f"{self.label_for(mate, p)}이(가) 도라지를 캐며 \"도라지 도라지 백도라지\"를 부른다. 절로 따라 부른다."})
        p.say(f"흙을 헤치고 하얀 도라지 뿌리 {got}개를 캤다." + ("" if p.has("돌괭이") else " 돌괭이로 캐면 더 많이 나온다.")
              + (" \"도라지 도라지 백도라지~\" 곁 사람과 함께 부르니 흥이 난다." if mate else "")
              + " 꿀에 재워 도라지청을 담그면 고뿔에 좋다.", "good")

    def doraji_eat(self, p, kind):
        """items._eat food "doraji" (1 뿌리, 2 도라지청)."""
        if kind != 2:
            p.stamina = min(100.0, getattr(p, "stamina", 100.0) + B["doraji.stamina"])
            return
        p.doraji_until = self.t + B["doraji.secs"]
        if getattr(p, "ill", "") == "고뿔" and self.rng.random() < B["doraji.cure"]:
            p.doraji_cured = getattr(p, "doraji_cured", 0) + 1
            self.cure(p)
            p.say("달큰 쌉싸름한 도라지청을 마셨다. 칼칼하던 목이 풀리고 콧물이 멎었다.", "good")
        else:
            p.say("도라지청을 마셨다. 목이 든든하다. 한동안 고뿔이 덜 붙겠다.", "good")

    def doraji_ward(self, p, kind):
        """sickness.fall_ill 에서."""
        if kind != "고뿔" or p.bot or self.t >= getattr(p, "doraji_until", 0.0) or self.rng.random() >= B["doraji.ward"]:
            return False
        p.doraji_wards = getattr(p, "doraji_wards", 0) + 1
        p.say("으슬으슬 고뿔 기운이 스쳤지만 도라지청 덕에 목이 든든해 털어 냈다.", "good")
        return True
