"""손금 보기 (오백여든여덟째 장 "손금").

- 곁(B["plm.r"]m)의 아는 주민 손바닥을 펴 놓고 손금을 봐 준다 (plm_read{id}, 주민마다 철마다 한 번, 해 진 뒤 불가에서 —
  어스름 불빛에 보는 게 제맛이다).
- 손금은 핑계고, 실은 그 사람을 얼마나 아느냐다. 아는 것이 많을수록 "용하다!":
  · 좋아하는 먹을 것을 안다 (취향, cwi_known) → "먹을 복이 손바닥에 있네. 특히 ○○."
  · 생일을 안다 (이웃 생일, nbd_known) → "생명선이 ○일 뒤쯤 환하게 빛나는데... 생일이지?"
  · 잠꼬대로 속내를 들었다 (밤도둑, jkd_thief) → "손바닥에 검은 점... 밤마다 남의 장작이 눈에 밟히지?"
  · 정이 깊다 (helped ≥ B["plm.close"]) → "인연선이 굵어. 곁에 오래 있을 사람이 있구먼."
  맞힌 것 둘 넘으면 "용하다!" 정 +B["plm.hit"], 소문이 나 용한 손금쟁이 이름이 오른다 (plm_fame; B["plm.famous"]이면 마을 이야기).
  하나면 "그럴듯하네" 정 +1. 하나도 없으면 뻔한 소리 — 겁 많은 이(timid)만 믿고 정 +1, 나머지는 "에이~".
- 기록: plm_done{주민 id: 철 번호}, plm_reads, plm_hits, plm_fame.
"""
from ..config import B
from ..terrain import dist


class SongeumSystem:
    COMMANDS = {"plm_read": ("_cmd_plm_read", True)}

    def _plm_season(self):
        return (self.day_no - 1) // max(1, int(B["time.season_days"]))

    def _plm_target(self, p):
        done = getattr(p, "plm_done", None) or {}
        sn = self._plm_season()
        best, bd = None, B["plm.r"]
        for o in self.people.values():
            if o is p or not o.bot or not o.alive or not o.active or o.id not in p.known or done.get(str(o.id)) == sn:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d <= bd:
                best, bd = o, d
        return best

    def plm_can(self, p):
        if p.bot or self.dark < B["plm.dark"] or not self.fire_at(p.x, p.y):
            return None
        return self._plm_target(p)

    def _plm_facts(self, p, o):
        lines = []
        k = (getattr(p, "cwi_known", None) or {}).get(str(o.id)) or [0, 0, 0]
        if (k[0] or k[2]) and hasattr(self, "cwi_taste"):
            like, _, best = self.cwi_taste(o.id)
            lines.append(f"먹을 복이 손바닥에 그득하네. 특히 {best if k[2] else like}을(를) 먹는 날엔 일이 술술 풀리겠어.")
        if str(o.id) in (getattr(p, "nbd_known", None) or {}) and hasattr(self, "nbd_left"):
            left = self.nbd_left(o)
            lines.append("생명선이 바로 오늘 환하게 빛나는데... 오늘 생일이지?" if left == 0 else f"생명선이 {left}날 뒤쯤 환하게 빛나는데... 그날 생일이지?")
        if o.id in (getattr(p, "jkd_thief", None) or []):
            lines.append("손바닥 가운데 검은 점이 있어... 밤마다 남의 장작더미가 눈에 밟히지? 조심해야 해.")
        if o.bot.helped.get(p.id, 0) >= B["plm.close"]:
            lines.append("인연선이 굵고 길어. 곁에 오래 있을 사람이 하나 있구먼... 누굴까?")
        return lines

    def _cmd_plm_read(self, p, msg):
        o = self.people.get(msg.get("id"))
        if self.dark < B["plm.dark"] or not self.fire_at(p.x, p.y):
            return p.say("손금은 해 진 뒤 불빛에 비춰 봐야 잘 보인다. 불가에서 하자.") or True
        ok = (o is not None and o.bot and o.alive and o.id in p.known and dist(o.x, o.y, p.x, p.y) <= B["plm.r"]
              and (getattr(p, "plm_done", None) or {}).get(str(o.id)) != self._plm_season())
        if not ok:
            return p.say("손금 봐 줄 이웃이 곁에 없거나, 이번 철엔 벌써 봐 줬다.") or True
        done = dict(getattr(p, "plm_done", None) or {})
        done[str(o.id)] = self._plm_season()
        p.plm_done = done
        p.plm_reads = getattr(p, "plm_reads", 0) + 1
        facts = self._plm_facts(p, o)
        head = f"{o.name}의 손바닥을 불빛에 비춰 보며 짐짓 진지하게 손금을 짚었다."
        if len(facts) >= 2:
            p.plm_hits = getattr(p, "plm_hits", 0) + 1
            p.plm_fame = getattr(p, "plm_fame", 0) + 1
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["plm.hit"])
            tail = f" {o.name}: \"어머, 용하다! 어떻게 알았어?\" 눈이 휘둥그레진다. 소문이 날 것 같다."
            if p.plm_fame == int(B["plm.famous"]):
                self.chr_add(f"{p.name}이(가) 용한 손금쟁이로 소문났다")
                tail += " (마을에 용한 손금쟁이라는 소문이 돌기 시작했다!)"
            p.say(f"{head} \"{' '.join(facts[:2])}\"{tail}", "good")
        elif facts:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            p.say(f"{head} \"{facts[0]}\" {o.name}: \"오... 그럴듯한데?\" 고개를 갸웃하며 손바닥을 다시 들여다본다.", "good")
        else:
            if getattr(o.bot, "role", "") == "timid":
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
                p.say(f"{head} \"음... 고생 끝에 낙이 온다고 나오네.\" {o.name}이(가) 손을 꼭 쥐며 \"정말요? 다행이다...\" 한다.", "good")
            else:
                p.say(f"{head} \"음... 고생 끝에 낙이 온다고 나오네.\" {o.name}: \"에이~ 그건 누구나 그렇지.\" 그 사람을 더 알아야 맞히겠다.", "info")
        return True

    def plm_view(self, p):
        """[id, 이름, x, y] 손금 봐 줄 수 있는 이웃."""
        o = self.plm_can(p)
        return [o.id, o.name, round(o.x, 1), round(o.y, 1)] if o else None
