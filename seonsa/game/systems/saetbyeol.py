"""샛별 (육백마흔넷째 장 "샛별").

- 맑은 날 해 뜨기 전 B["sbs.before"]초 동안 동쪽 하늘 낮게 샛별(금성)이 반짝인다 (sbs_on).
  옛사람은 샛별을 보고 일어나 들에 나갔다.
- 샛별 보기 (sbs_look): 그 동안 하루 한 번. 자다가도 일어나 본다 (잠을 깬다).
  · 해 뜬 뒤 B["sbs.secs"]초 동안 부지런해 일이 B["sbs.work"]배 시간에 끝난다 (survival._set_action, sbs_work).
  · 기력이 B["sbs.stamina"] 오른다. 처음이면 연대기. 곁(10m) 아는 이웃도 깨어 있으면 정 +1.
- 기록: sbs_looks.
"""
from ..config import B
from ..terrain import CYCLE, DAY_LEN, dist


class SaetbyeolSystem:
    COMMANDS = {"sbs_look": ("_cmd_sbs_look", True)}

    def sbs_on(self):
        if self.weather != "clear":
            return False
        tod = self.t % CYCLE
        return CYCLE - B["sbs.before"] <= tod < CYCLE

    def sbs_work(self, p):
        return B["sbs.work"] if not p.bot and getattr(p, "sbs_until", 0.0) > self.t else 1.0

    def _cmd_sbs_look(self, p, msg):
        if not self.sbs_on():
            return p.say("샛별은 맑은 날 해 뜨기 바로 전, 동쪽 하늘에 뜬다.") or True
        if getattr(p, "sbs_day", None) == self.day_no:
            return p.say("오늘 샛별은 벌써 봤다. 곧 해가 뜬다.") or True
        p.sbs_day = self.day_no
        if p.action and p.action.get("kind") == "sleep":
            p.action = None
        sunrise = self.t + (CYCLE - self.t % CYCLE)
        p.sbs_until = sunrise + B["sbs.secs"]
        p.stamina = min(100.0, getattr(p, "stamina", 0.0) + B["sbs.stamina"])
        p.sbs_looks = getattr(p, "sbs_looks", 0) + 1
        p.say("동쪽 하늘 낮게 샛별이 또렷하다. 출근길 지하철 창밖으론 한 번도 못 본 별. 오늘은 일찍 일어난 만큼 일이 술술 풀리겠다.", "good")
        if p.sbs_looks == 1:
            self.chr_add(f"{p.name}이(가) 새벽 샛별을 보고 일어났다")
        for o in self.people.values():
            if o is p or not o.bot or not o.alive or not o.active or o.id not in p.known:
                continue
            if dist(o.x, o.y, p.x, p.y) <= 10 and not (o.action and o.action.get("kind") == "sleep"):
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
                o.say("샛별 보고 일어나는 사람은 굶지 않는댔어. 같이 들에 나가자.")
                break
        return True

    def sbs_view(self, p):
        """[샛별 떴나, 오늘 봤나, 부지런 남은 초]"""
        if p.bot:
            return None
        on = self.sbs_on()
        left = max(0, int(getattr(p, "sbs_until", 0.0) - self.t))
        if not on and not left:
            return None
        return [1 if on else 0, 1 if getattr(p, "sbs_day", None) == self.day_no else 0, left]
