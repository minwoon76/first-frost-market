"""달팽이 경주 (오백쉰여섯째 장 "달팽이").

- 비 오는 동안이나 비 그친 뒤 B["snl.after"]초 안, 봄~가을 곁(B["snl.res_r"]m)에 풀·덤불이 있으면 달팽이를 찾는다
  (snl_find, 하루 B["snl.tries"]번, B["snl.find"] 확률). 한 마리를 기른다 (p.snl = [빠르기 1~5, 잡은 날], 저장). 겨울엔 놓아준다.
- 경주 (snl_race{id}): 곁(B["snl.r"]m) 아는 주민의 달팽이와 넓적돌 위 B["snl.len"]칸 겨루기 (주민마다 하루 한 번).
  주민 달팽이 빠르기는 crc32(주민·날) 1~5. 초마다 (B["snl.base"] + 빠르기 × B["snl.per"]) × 0.5~1.5 칸, B["snl.nap"] 확률로 멈춰 쉰다.
- 이슬 뿌리기 (snl_dew): 경주마다 B["snl.dews"]번, B["snl.dew_secs"]초 동안 내 달팽이가 B["snl.boost"]배. 멈춘 달팽이도 깨운다.
- 이기면 주민 정 +1, 기쁨, 빠르기 +1 (최대 5) 아니면 그대로. 경주는 저장하지 않는다 (w.snl_races).
- 기록: snl_found, snl_races_n, snl_wins, snl_race_day{봇: 날}, snl_day[날, 번].
"""
import zlib

from ..config import B
from ..core import CYCLE
from ..terrain import dist


class DalpaengiSystem:
    COMMANDS = {"snl_find": ("_cmd_snl_find", True), "snl_race": ("_cmd_snl_race", True), "snl_dew": ("_cmd_snl_dew", True)}

    def _snl_races(self):
        if not hasattr(self, "snl_races"):
            self.snl_races = {}
        return self.snl_races

    def _snl_have(self, p):
        s = getattr(p, "snl", None)
        if not s:
            return None
        if self.season == "겨울":
            p.snl = None
            if not p.bot and p.active:
                p.say("날이 추워지자 달팽이가 껍데기 속으로 쏙 들어가 문을 닫았다. 낙엽 밑에 살며시 놓아 주었다.", "info")
            return None
        return s

    def _snl_wet(self):
        return self.weather in ("rain", "storm") or self.t - getattr(self, "last_rain", -1e9) < B["snl.after"]

    def _snl_can_find(self, p):
        if self.season == "겨울" or not self._snl_wet() or self._snl_have(p):
            return False
        d = getattr(p, "snl_day", None) or [None, 0]
        if d[0] == self.day_no and d[1] >= B["snl.tries"]:
            return False
        return bool(self.res_near(p.x, p.y, B["snl.res_r"], kind="grass", need_amt=False)
                    or self.res_near(p.x, p.y, B["snl.res_r"], kind="bush", need_amt=False))

    def _cmd_snl_find(self, p, msg):
        if not self._snl_can_find(p):
            return p.say("비 온 뒤 풀숲·덤불 곁에서 찾자. (한 마리면 넉넉하다)") or True
        d = getattr(p, "snl_day", None) or [None, 0]
        p.snl_day = [self.day_no, (d[1] if d[0] == self.day_no else 0) + 1]
        if self.rng.random() >= B["snl.find"]:
            return p.say("젖은 잎 뒤를 살폈지만 빈 껍데기뿐이다.", "info") or True
        sp = 1 + int(self.rng.random() * 5)
        p.snl = [sp, self.day_no]
        p.snl_found = getattr(p, "snl_found", 0) + 1
        p.say(f"촉촉한 잎 위에서 달팽이를 찾았다! 더듬이를 쭉 내민다. (빠르기 {sp})", "good")
        return True

    def snl_bot_speed(self, o):
        return 1 + zlib.crc32(f"snl:{o.id}:{self.day_no}".encode()) % 5

    def snl_rival(self, p):
        days = getattr(p, "snl_race_day", None) or {}
        best, bd = None, 30.0
        for o in self.people.values():
            if not o.bot or not o.alive or not o.active or o.downed or o.id not in p.known or days.get(str(o.id)) == self.day_no:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d < bd:
                best, bd = o, d
        return best

    def _cmd_snl_race(self, p, msg):
        s = self._snl_have(p)
        if not s:
            return p.say("경주시킬 달팽이가 없다.") or True
        if p.id in self._snl_races():
            return p.say("경주가 한창이다!") or True
        o = self.people.get(msg.get("id"))
        if not o or not o.bot or not o.alive or o.id not in p.known or dist(o.x, o.y, p.x, p.y) > B["snl.r"]:
            return p.say("달팽이 경주를 할 이웃이 곁에 없다.") or True
        days = dict(getattr(p, "snl_race_day", None) or {})
        if days.get(str(o.id)) == self.day_no:
            return p.say(f"{o.name}: \"우리 달팽이는 오늘 한 판 했어요. 내일 해요.\"", "info") or True
        days[str(o.id)] = self.day_no
        p.snl_race_day = days
        p.snl_races_n = getattr(p, "snl_races_n", 0) + 1
        self._snl_races()[p.id] = {"bot": o.id, "me": 0.0, "them": 0.0, "dews": int(B["snl.dews"]), "dew_until": 0.0,
                                   "nap_me": 0.0, "nap_them": 0.0, "sp": s[0], "bsp": self.snl_bot_speed(o)}
        p.say(f"넓적돌에 금을 긋고 나란히 놓았다. {o.name}의 달팽이(빠르기 {self.snl_bot_speed(o)})와 출발!", "info")
        return True

    def _cmd_snl_dew(self, p, msg):
        r = self._snl_races().get(p.id)
        if not r:
            return p.say("경주 중이 아니다.") or True
        if r["dews"] <= 0:
            return p.say("이슬을 다 털었다. 이제 응원만!") or True
        r["dews"] -= 1
        r["dew_until"] = self.t + B["snl.dew_secs"]
        r["nap_me"] = 0.0
        p.say("풀잎 이슬을 톡톡 털어 앞길을 적셨다. 달팽이가 미끄러지듯 나아간다!", "info")
        return True

    def _snl_move(self, speed, boost, dt):
        return (B["snl.base"] + speed * B["snl.per"]) * (0.5 + self.rng.random()) * boost * dt

    def _step_dalpaengi(self, dt):
        races = getattr(self, "snl_races", None)
        if not races:
            return
        self._snl_acc = getattr(self, "_snl_acc", 0.0) + dt
        if self._snl_acc < 0.5:
            return
        step, self._snl_acc = self._snl_acc, 0.0
        L = B["snl.len"]
        for pid, r in list(races.items()):
            p, o = self.people.get(pid), self.people.get(r["bot"])
            if not p or not p.alive or not p.active or not o or not o.alive:
                races.pop(pid, None)
                continue
            dew = self.t < r["dew_until"]
            for side, sp in (("me", r["sp"]), ("them", r["bsp"])):
                nap = "nap_" + side
                if self.t < r[nap]:
                    continue
                if not (side == "me" and dew) and self.rng.random() < B["snl.nap"] * step:
                    r[nap] = self.t + 2 + self.rng.random() * 3
                    if side == "me":
                        p.say("어라? 내 달팽이가 더듬이를 집어넣고 멈췄다…", "info")
                    continue
                r[side] += self._snl_move(sp, B["snl.boost"] if (side == "me" and dew) else 1.0, step)
            if r["me"] >= L or r["them"] >= L:
                races.pop(pid, None)
                if r["me"] >= r["them"]:
                    p.snl_wins = getattr(p, "snl_wins", 0) + 1
                    o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
                    p.joy = max(getattr(p, "joy", 0.0), B["snl.joy"])
                    s = getattr(p, "snl", None)
                    if s and s[0] < 5:
                        s[0] += 1
                    p.say(f"내 달팽이가 금을 먼저 넘었다! 이겼다! {o.name}: \"와, 그 녀석 날쌘데요?\"", "good")
                else:
                    p.say(f"{o.name}의 달팽이가 한 뼘 먼저 들어왔다. 졌다… {o.name}: \"다음엔 이슬을 아껴 봐요.\"", "info")

    def snl_view(self, p):
        if p.bot:
            return None
        r = self._snl_races().get(p.id) if hasattr(self, "snl_races") else None
        if r:
            o = self.people.get(r["bot"])
            return {"race": [round(r["me"], 1), round(r["them"], 1), B["snl.len"], r["dews"], o.name if o else "?",
                             1 if self.t < r["nap_me"] else 0]}
        s = self._snl_have(p)
        find = 1 if self._snl_can_find(p) else 0
        if not s and not find:
            return None
        o = self.snl_rival(p) if s else None
        return {"have": s[0] if s else 0, "find": find, "rival": [o.id, o.name, self.snl_bot_speed(o)] if o else None}
