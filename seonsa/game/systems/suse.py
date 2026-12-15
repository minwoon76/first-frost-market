"""섣달그믐 밤새기 (이백여든째 장 "수세").

- 겨울 마지막 날 해가 지면 섣달그믐 밤이다 (_suse_night = night_index, wx.suse). "그믐밤에 자면 눈썹이 센다."
- 그 밤에 한 번이라도 잠들면(행동 "sleep") 그 사람은 잔 것으로 친다 (suse_slept = night_index).
- 날이 밝으면(어둠 0.3 밑) 셈한다:
  - 안 자고 버틴 사람: 새해 복(suse_luck = 그 설의 seol_year), 기쁨. 곁(B["suse.with"]m)에 함께 새운 이웃이 있으면 서로 이름을 안다.
    새해 복이 있으면 설날 하루 일이 B["suse.work"]배로 빠르다 (_set_action, 설날 is_seol 동안).
  - 잠든 사람: 눈썹이 하얗게 센다 (brow_until, B["suse.brow"]초 얼굴에 보인다, gear "brow"). 놀림거리일 뿐 해는 없다.
- 장난: 그믐밤에 곁(B["suse.reach"]m)에서 잠든 이웃 눈썹에 가루(가루·메밀가루·도토리 가루)를 하얗게 바른다
  (명령 suse_flour{id}, 가루 1). 그 사람은 바로 눈썹이 하얗고 잠에서 깬다. 바른 사람은 낄낄 기쁘다 (suse_pranks).
- 기록: suse_awake, suse_slept_n, suse_pranks, suse_pranked.
"""
from ..config import B
from ..terrain import dist

FLOURS = ("가루", "메밀가루", "도토리 가루")


class SuseSystem:
    COMMANDS = {"suse_flour": ("_cmd_suse_flour", True)}

    def suse_eve(self):
        return self.season == "겨울" and self.season_day()[1] == 1

    def suse_on(self):
        return getattr(self, "_suse_night", None) == self.night_index and self.dark > 0.3 and getattr(self, "_suse_done", None) != self.night_index

    def brow_white(self, p):
        return self.t < getattr(p, "brow_until", 0.0)

    def suse_work(self, p):
        return B["suse.work"] if self.is_seol() and getattr(p, "suse_luck", None) == self.seol_year() else 1.0

    def _step_suse(self, dt):
        if self.suse_eve() and self.dark > 0.5 and getattr(self, "_suse_night", None) != self.night_index:
            self._suse_night = self.night_index
            for p in self.people.values():
                if p.active and not p.bot:
                    p.say("섣달그믐 밤이다. \"그믐밤에 자면 눈썹이 센다!\" 불가에 모여 묵은해를 지키며 밤을 새우자.", "info")
        if getattr(self, "_suse_night", None) != self.night_index or getattr(self, "_suse_done", None) == self.night_index:
            return
        if self.dark > 0.3:
            for p in self.people.values():
                if p.alive and p.present and p.action and p.action.get("kind") == "sleep":
                    p.suse_slept = self.night_index
            return
        self._suse_done = self.night_index   # 날이 밝았다: 셈
        stayed = [p for p in self.people.values() if p.alive and p.present and not p.bot and getattr(p, "suse_slept", None) != self.night_index]
        year = self.seol_year()
        for p in self.people.values():
            if not p.alive or not p.present or p.bot:
                continue
            if getattr(p, "suse_slept", None) == self.night_index:
                p.brow_until = max(getattr(p, "brow_until", 0.0), self.t + B["suse.brow"])
                p.suse_slept_n = getattr(p, "suse_slept_n", 0) + 1
                p.say("아침에 물에 비춰 보니 눈썹이 허옇다! 그믐밤에 잠들었더니 정말 눈썹이 셌다. 이웃들이 킥킥댄다.", "warn")
                continue
            p.suse_awake = getattr(p, "suse_awake", 0) + 1
            p.suse_luck = year
            p.joy = max(getattr(p, "joy", 0.0), B["suse.joy"])
            mates = [o for o in stayed if o is not p and dist(o.x, o.y, p.x, p.y) <= B["suse.with"]]
            for o in mates:
                p.known.add(o.id)
                o.known.add(p.id)
            p.say("눈 한 번 안 붙이고 묵은해를 지켰다. 동이 튼다. 새해 복 많이 받자! (설날 하루 일이 손에 착착 붙는다)" + (f" 곁의 {len(mates)}명과 함께 새웠다." if mates else ""), "good")

    def _cmd_suse_flour(self, p, msg):
        if not self.suse_on():
            return p.say("눈썹 장난은 섣달그믐 밤에 한다.")
        o = self.people.get(msg.get("id"))
        if not o or o is p or not o.alive or not o.present or dist(o.x, o.y, p.x, p.y) > B["suse.reach"]:
            return p.say("곁으로 살금살금 가자.")
        if not (o.action and o.action.get("kind") == "sleep"):
            return p.say(f"{self.label_for(p, o)}은(는) 눈을 뜨고 있다. 잠들면 하자.")
        fl = next((f for f in FLOURS if p.inv.get(f)), None)
        if not fl:
            return p.say("눈썹에 바를 가루가 없다.")
        p.take(fl)
        o.suse_slept = self.night_index
        o.brow_until = max(getattr(o, "brow_until", 0.0), self.t + B["suse.brow"])
        o.action = None
        o.suse_pranked = getattr(o, "suse_pranked", 0) + 1
        p.suse_pranks = getattr(p, "suse_pranks", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["suse.joy"])
        p.known.add(o.id)
        o.known.add(p.id)
        if not o.bot:
            o.out.append({"k": "warn", "m": f"간질간질... 눈을 뜨니 {self.label_for(o, p)}이(가) 낄낄댄다. 눈썹에 하얀 가루가! \"그믐밤에 자면 눈썹 센다 했지!\""})
        return p.say(f"잠든 {self.label_for(p, o)}의 눈썹에 {fl}을(를) 살살 발랐다. 하얗게 셌다! 낄낄.", "good")
