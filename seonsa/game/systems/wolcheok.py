"""월척과 낚시 대회 (사백여든셋째 장 "월척").

- 낚은 물고기마다 길이(cm)를 잰다 (fishing → wc_catch): 대개 B["wc.mean"]cm 안팎, 지렁이 미끼면 조금 더 크다.
  - B["wc.big"]cm 넘으면 **월척**! 기쁨 B["wc.joy"]초, 곁 사람들이 본다. 내 최고 기록(wc_best)을 남긴다.
- 낚시 대회 열기(wc_open): 낚싯대를 들고 강가(fish.reach)에서. B["wc.call"]m 안 주민이 낚싯대를 메고 모여든다 (B["wc.max"]명까지).
  - B["wc.dur"]초 동안 가장 큰 놈을 낚은 이가 이긴다. 주민은 B["wc.bot_every"]초마다 한 번씩 낚는다.
  - 이기면 조가비 B["wc.prize"]와 큰 기쁨. 주민이 이겨도 함께한 고마움(helped)이 남는다.
  - 하루 한 번.
- 회사 실적표 대신, 강가에서 재는 한 뼘.
- 기록: wc_best, wc_big, wc_held, wc_wins.
"""
from ..config import B
from ..terrain import dist

ROD = "낚싯대"


class WolcheokSystem:
    COMMANDS = {"wc_open": ("_cmd_wc_open", True)}

    def _wc_len(self, bonus=0.0):
        return max(8.0, round(self.rng.gauss(B["wc.mean"] + bonus, B["wc.sd"]), 1))

    def wc_catch(self, p, worm=False):
        """fishing 이 물고기를 낚은 뒤 부른다. 길이를 재어 돌려준다."""
        cm = self._wc_len((B["wc.worm"] if worm else 0.0) + self.kkum_fish_bonus(p))   # 물고기 꿈 (haemong.py)
        p.wc_last = cm
        best = getattr(p, "wc_best", 0.0)
        c = getattr(self, "wc_contest", None)
        if c and p.id in c["ents"] and self.t < c["end"]:
            c["ents"][p.id] = max(c["ents"][p.id], cm)
        if cm >= B["wc.big"]:
            p.wc_big = getattr(p, "wc_big", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["wc.joy"])
            p.say(f"낚싯대가 활처럼 휜다! 끌어 올리니 {cm}cm — 월척이다!" + (" 내 최고 기록!" if cm > best else ""), "good")
            self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) {cm}cm 월척을 낚았다!", p.x, p.y)
        elif cm > best and best > 0:
            p.say(f"재어 보니 {cm}cm. 내 최고 기록이다!", "good")
        if cm > best:
            p.wc_best = cm
        return cm

    def _cmd_wc_open(self, p, msg):
        if not p.inv.get(ROD):
            return p.say("낚싯대부터 들고 오자.")
        if not self.near_river(p.x, p.y, B["fish.reach"]):
            return p.say("강가에서 열자.")
        if self.river_frozen:
            return p.say("강이 꽁꽁 얼었다. 얼음이 풀리면 열자.")
        c = getattr(self, "wc_contest", None)
        if c and self.t < c["end"]:
            return p.say("벌써 낚시 대회가 한창이다.")
        if getattr(p, "_wc_day", None) == self.day_no:
            return p.say("낚시 대회는 하루 한 번. 내일 또 열자.")
        bots = sorted([b for b in self.people.values() if b.bot and b.alive and b.present and not b.downed and b.bot.role != "thief"
                       and dist(b.x, b.y, p.x, p.y) < B["wc.call"] and getattr(b.bot, "listen_to", None) is None],
                      key=lambda b: dist(b.x, b.y, p.x, p.y))[:int(B["wc.max"])]
        humans = [q for q in self.people.values() if not q.bot and q.alive and q.present and q is not p and dist(q.x, q.y, p.x, p.y) < B["wc.call"] and q.inv.get(ROD)]
        if not bots and not humans:
            return p.say("함께 겨룰 사람이 곁에 없다. 주민 곁 강가에서 열자.")
        end = self.t + B["wc.dur"]
        p._wc_day = self.day_no
        p.wc_held = getattr(p, "wc_held", 0) + 1
        p.gather_until, p.gather_at = end, (p.x, p.y)
        for b in bots:
            b.bot.listen_to = p.id
        self.wc_contest = {"host": p.id, "end": end, "x": p.x, "y": p.y, "ents": {q.id: 0.0 for q in [p] + bots + humans}, "next": self.t + B["wc.bot_every"]}
        self.broadcast(f"{p.name}이(가) 강가에서 낚시 대회를 연다! 가장 큰 놈을 낚는 이가 이긴다.", "sound", p.x, p.y, B["wc.call"])
        p.say(f"낚시 대회를 열었다! {len(bots) + len(humans)}명이 낚싯대를 메고 모여든다. 가장 큰 놈을 낚아라!", "good")
        return True

    def wc_view(self):
        c = getattr(self, "wc_contest", None)
        if not c or self.t >= c["end"]:
            return None
        top = sorted(((v, k) for k, v in c["ents"].items() if v > 0), reverse=True)[:3]
        return [c["host"], round(c["end"] - self.t), [[self.people[k].name if k in self.people else "?", v] for v, k in top]]

    def _step_wolcheok(self, dt):
        c = getattr(self, "wc_contest", None)
        if not c:
            return
        if self.t < c["end"]:
            if self.t >= c["next"]:
                c["next"] = self.t + B["wc.bot_every"]
                for k in list(c["ents"]):
                    b = self.people.get(k)
                    if b and b.bot and b.alive and dist(b.x, b.y, c["x"], c["y"]) < B["wc.r"]:
                        c["ents"][k] = max(c["ents"][k], self._wc_len())
            return
        self.wc_contest = None
        ents = {k: v for k, v in c["ents"].items() if k in self.people}
        host = self.people.get(c["host"])
        if host:
            host.gather_until = 0
        if not any(v > 0 for v in ents.values()):
            if host:
                host.say("낚시 대회가 끝났다. 아무도 한 마리 못 낚았다. 오늘은 물고기들이 이겼다.", "info")
            return
        win_id = max(ents, key=lambda k: ents[k])
        win, cm = self.people[win_id], ents[win_id]
        win.wc_wins = getattr(win, "wc_wins", 0) + 1
        msg = f"낚시 대회 끝! {win.name}이(가) {cm}cm로 1등!"
        for k in ents:
            q = self.people[k]
            if q.bot:
                if host and not host.bot:
                    q.bot.helped[host.id] = q.bot.helped.get(host.id, 0) + 1
                continue
            if q is win:
                q.add("조가비", int(B["wc.prize"]))
                q.joy = max(getattr(q, "joy", 0.0), B["wc.joy"] * 1.5)
                q.say(msg + f" 내가 이겼다! 조가비 {int(B['wc.prize'])}개를 받았다.", "good")
            else:
                q.joy = max(getattr(q, "joy", 0.0), B["wc.joy"] * 0.5)
                q.say(msg + " 아깝다. 그래도 강바람 맞으며 다 같이 웃었다.", "info")
        self.broadcast(msg, "info", c["x"], c["y"], B["wc.call"])
