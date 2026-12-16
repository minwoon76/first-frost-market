"""대롱 청진기 (팔백스물아홉째 장 "청진기").

- **청진기**(대나무 1 + 가죽 1, 돌날): 속이 빈 대나무 대롱 끝에 가죽을 댄 나무 청진기. 처음 청진기도 나무 대롱이었다.
- 이웃 가슴 듣기(cjg_listen{id}): 곁(B["cjg.reach"]m) 사람·주민의 속을 듣고 어디가 아픈지 안다 —
  앓는 병, 체함, 몸살, 이앓이, 무좀, 멀미, 땀띠, 이(머릿니). 들은 이는 마음이 놓여 기쁘다. 아픈 데가 있으면
  무엇으로 낫는지 일러 준다. 주민은 한 번 더 믿는다 (사람마다 하루 한 번).
- 땅에 대고 듣기(cjg_ground, B["cjg.gap"]초에 한 번, 가만히 서서): B["cjg.ground"]m 안 범·곰·멧돼지 발소리를
  방향과 거리로 듣는다 ("북동쪽 멀리서 묵직한 발소리"). 밤길 나서기 전에.
- 기록: cjg_listens, cjg_found(아픈 데 찾은 번), cjg_grounds, cjg_heard(들은 짐승 수), cjg_listened(진찰받은 번).
"""
import math

from ..config import B
from ..terrain import dist

TUBE = "청진기"
DIRS = ("동", "남동", "남", "남서", "서", "북서", "북", "북동")


def _dir(dx, dy):
    a = math.degrees(math.atan2(dy, dx)) % 360   # y+ 가 남쪽
    return DIRS[int((a + 22.5) // 45) % 8]


class CheongjingiSystem:
    COMMANDS = {"cjg_listen": ("_cmd_cjg_listen", True), "cjg_ground": ("_cmd_cjg_ground", True)}

    def cjg_ailments(self, o):
        out = []
        ill = getattr(o, "ill", "") or ""
        if ill:
            out.append((ill, "약초를 달여 먹이자"))
        if hasattr(self, "che_on") and self.che_on(o):
            out.append(("체함", "등을 두드려 주거나 매실청·수정과"))
        if getattr(o, "mom_on", False):
            out.append(("몸살", "푹 자고 따뜻한 것을 먹자"))
        if getattr(o, "chi_ache", False):
            out.append(("이앓이", "실로 썩은 이를 뽑자"))
        if getattr(o, "mjm_on", False):
            out.append(("무좀", "볕에 발을 말리거나 소금물"))
        if getattr(o, "mlm_sick", False):
            out.append(("멀미", "내려서 쉬거나 매실청"))
        if getattr(o, "ttd_on", False):
            out.append(("땀띠", "찬물에 씻고 메밀가루"))
        if getattr(o, "lice", 0) >= 50:
            out.append(("머릿니", "참빗으로 빗자"))
        return out

    def _cmd_cjg_listen(self, p, msg):
        if not p.has(TUBE):
            return p.say("청진기가 없다. 대나무 대롱에 가죽을 대어 만들자.") or True
        o = self.people.get(msg.get("id"))
        if not o or o is p or not o.alive or o.waiting_train or dist(o.x, o.y, p.x, p.y) > B["cjg.reach"]:
            return p.say("가슴에 대롱을 댈 이웃이 곁에 없다.") or True
        days = dict(getattr(p, "cjg_day", None) or {})
        if days.get(str(o.id)) == self.day_no:
            return p.say(f"{self.label_for(p, o)}는(은) 오늘 벌써 들어 봤다.") or True
        days[str(o.id)] = self.day_no
        p.cjg_day = days
        p.cjg_listens = getattr(p, "cjg_listens", 0) + 1
        o.cjg_listened = getattr(o, "cjg_listened", 0) + 1
        o.joy = max(getattr(o, "joy", 0.0), B["mood.joy_secs"])
        p.known.add(o.id)
        o.known.add(p.id)
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        ail = self.cjg_ailments(o)
        nm = self.label_for(p, o)
        if not ail:
            p.say(f"{nm}의 가슴에 대롱을 대고 귀를 기울였다. 쿵, 쿵… 심장 소리가 고르다. 숨소리도 맑다. 튼튼하다!", "good")
        else:
            p.cjg_found = getattr(p, "cjg_found", 0) + 1
            p.say(f"{nm}의 가슴에 대롱을 대고 귀를 기울였다. " + " · ".join(f"{a} — {c}" for a, c in ail) + ".", "info")
        if o.active and not o.bot:
            o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 대롱을 가슴에 대고 속을 들어 주었다."
                          + (" 아픈 데: " + ", ".join(a for a, _ in ail) if ail else " 튼튼하단다.")})
        elif o.bot:
            o.say("어때요, 괜찮대요?" if not ail else "역시… 어쩐지 속이 안 좋더라고요.")
        return True

    def _cmd_cjg_ground(self, p, msg):
        if not p.has(TUBE):
            return p.say("청진기가 없다.") or True
        if abs(getattr(p, "mx", 0)) + abs(getattr(p, "my", 0)) > 0.05:
            return p.say("걸으면서는 못 듣는다. 멈춰 서서 땅에 대자.") or True
        if self.t - getattr(p, "cjg_g_t", -1e9) < B["cjg.gap"]:
            return p.say("귀가 아직 얼얼하다. 조금 있다 다시 대 보자.") or True
        p.cjg_g_t = self.t
        p.cjg_grounds = getattr(p, "cjg_grounds", 0) + 1
        R = B["cjg.ground"]
        heard = []
        for tg in self.tigers.values():
            d = dist(tg.x, tg.y, p.x, p.y)
            if d <= R:
                heard.append((d, "범", _dir(tg.x - p.x, tg.y - p.y)))
        for a in self.animals.values():
            if a.kind in ("bear", "boar"):
                d = dist(a.x, a.y, p.x, p.y)
                if d <= R and not getattr(a, "asleep", False):
                    heard.append((d, "곰" if a.kind == "bear" else "멧돼지", _dir(a.x - p.x, a.y - p.y)))
        heard.sort()
        p.cjg_heard = getattr(p, "cjg_heard", 0) + len(heard)
        p.cjg_last = [[k, dr, int(d)] for d, k, dr in heard[:4]]
        p.cjg_last_t = self.t
        if not heard:
            return p.say("땅에 대롱을 대고 숨을 죽였다… 바람 소리, 벌레 소리뿐. 가까이엔 큰 짐승이 없다.", "good") or True
        def far(d):
            return "가까이서" if d < R * 0.35 else ("조금 떨어져" if d < R * 0.7 else "멀리서")
        lines = [f"{dr}쪽 {far(d)} " + ("묵직하게 사뿐사뿐, 범 발소리" if k == "범" else ("쿵쿵 무거운 곰 발소리" if k == "곰" else "푸르륵 멧돼지 발굽 소리")) for d, k, dr in heard[:3]]
        p.say("땅에 대롱을 대고 숨을 죽였다… " + " / ".join(lines) + ".", "warn" if any(k == "범" for _, k, _ in heard) else "info")
        return True

    def cjg_view(self, p):
        """[땅에서 들은 것 [[짐승, 방향, 거리]], 들은 지 초, 다시 들을 때까지 초] — 청진기 없으면 None."""
        if p is None or not p.has(TUBE):
            return None
        return [getattr(p, "cjg_last", None) or [], int(min(9999, self.t - getattr(p, "cjg_last_t", -1e9))),
                max(0, int(B["cjg.gap"] - (self.t - getattr(p, "cjg_g_t", -1e9)))), getattr(p, "cjg_listens", 0), getattr(p, "cjg_grounds", 0)]
