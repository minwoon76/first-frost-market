"""폭포 (오백일흔넷째 장 "폭포").

- 강 위쪽(PF_Y) 바위턱에서 강물이 하얗게 쏟아진다. 처음 B["pf.see"]m 안에 오면 폭포를 찾는다 (pf_found).
  마을에서 처음 찾은 사람은 마을 이야기에 남는다.
- 폭포 수련 (pf_train, 폭포 곁 B["pf.r"]m, 해 있을 때, 하루 한 번, 겨울엔 얼어서 못 한다):
  찬 물줄기를 맞으면 고단함이 B["pf.ease"] 풀리고 더위가 가신다. 대신 체온이 B["pf.chill"] 내려간다.
  그 뒤 B["pf.days"]일 동안 몸이 단련되어 밤 추위를 B["pf.tough"]배로 덜 탄다 (survival, pf_cold).
  B["pf.mile"]번마다 마을 이야기에 남는다.
- 폭포 뒤 굴 (pf_cave, 철마다 한 번): 물줄기 뒤로 기어 들어가면 B["pf.crystal"] 확률로 수정, 아니면 조가비·구리돌.
  겨울엔 폭포가 얼어 고드름 기둥 사이로 들어간다.
- 무지개: 맑은 날 아침(B["pf.morning"] 앞) 폭포 곁 B["pf.see"]m 안에 있으면 물보라에 무지개가 선다 —
  하루 한 번 기쁨 B["pf.joy"]초, 외로움이 B["pf.ease_lonely"] 풀린다.
- 기록: pf_found, pf_n(수련), pf_until, pf_caves, pf_season, pf_rainbows, pf_day, pf_rain_day.
"""
from ..config import B
from ..core import CYCLE
from ..terrain import DAY_LEN, dist, river_w, river_x

PF_Y = 330.0
GOODS = ("조가비", "구리돌")


class PokpoSystem:
    COMMANDS = {"pf_train": ("_cmd_pf_train", True), "pf_cave": ("_cmd_pf_cave", True)}

    def pf_spot(self):
        return river_x(PF_Y), PF_Y, river_w(PF_Y)

    def _pf_near(self, p, r):
        x, y, _ = self.pf_spot()
        return dist(x, y, p.x, p.y) <= r

    def _pf_season_key(self):
        return f"{(self.day_no - 1) // max(1, int(B['time.season_days']))}"

    def pf_cold(self, p):
        return B["pf.tough"] if self.t < getattr(p, "pf_until", 0.0) else 1.0

    def pf_can_train(self, p):
        return (not p.bot and self.season != "겨울" and self.dark < 0.5 and self._pf_near(p, B["pf.r"])
                and getattr(p, "pf_day", None) != self.day_no)

    def pf_can_cave(self, p):
        return not p.bot and self._pf_near(p, B["pf.r"]) and getattr(p, "pf_season", None) != self._pf_season_key()

    def _cmd_pf_train(self, p, msg):
        if not self._pf_near(p, B["pf.r"]):
            return p.say("폭포 밑까지 가야 물줄기를 맞는다.") or True
        if self.season == "겨울":
            return p.say("폭포가 꽁꽁 얼어 고드름 기둥이 됐다. 봄에 다시 오자.") or True
        if self.dark >= 0.5:
            return p.say("밤 폭포는 발밑이 안 보여 위험하다. 해 뜨면 오자.") or True
        if getattr(p, "pf_day", None) == self.day_no:
            return p.say("오늘은 이미 폭포를 맞았다. 하루에 두 번은 무리다.") or True
        p.pf_day = self.day_no
        p.pf_n = getattr(p, "pf_n", 0) + 1
        if hasattr(self, "_mom_set"):
            self._mom_set(p, getattr(p, "fatigue", 0.0) - B["pf.ease"])
        p.heat = 0.0
        p.warmth = max(0.0, p.warmth - B["pf.chill"])
        p.pf_until = self.t + B["pf.days"] * CYCLE
        p.say("우르르 쏟아지는 물줄기 밑에 이를 악물고 섰다. 어깨가 얼얼하고 숨이 턱 막히더니… 머리가 맑아진다. "
              "며칠은 밤 추위도 덜 타겠다.", "good")
        if p.pf_n % int(B["pf.mile"]) == 0:
            self.chr_add(f"{p.name}이(가) 폭포 수련을 {p.pf_n}번 했다")
        return True

    def _cmd_pf_cave(self, p, msg):
        if not self._pf_near(p, B["pf.r"]):
            return p.say("폭포 곁으로 가야 물줄기 뒤로 들어갈 수 있다.") or True
        key = self._pf_season_key()
        if getattr(p, "pf_season", None) == key:
            return p.say("폭포 뒤 굴은 이번 철엔 다 뒤졌다. 철이 바뀌면 물살에 또 뭔가 떠밀려 온다.") or True
        p.pf_season = key
        first = not getattr(p, "pf_caves", 0)
        p.pf_caves = getattr(p, "pf_caves", 0) + 1
        way = "얼어붙은 고드름 기둥 사이로" if self.season == "겨울" else "흠뻑 젖으며 물줄기 뒤로"
        if first or self.rng.random() < B["pf.crystal"]:
            item = "수정"
        else:
            item = self.rng.choice(GOODS)
        if p.add(item, 1) <= 0:
            return p.say(f"{way} 들어가 {item}을(를) 찾았지만 가방이 꽉 찼다.") or True
        p.out.append({"k": "got", "m": f"+{item}", "item": item})
        if first:
            self.chr_add(f"{p.name}이(가) 폭포 뒤에 숨은 굴을 찾았다")
            p.say(f"{way} 기어 들어가니 서늘한 굴이 나왔다! 바위틈에 {item}이(가) 반짝인다. 철마다 와 보자.", "good")
        else:
            p.say(f"{way} 굴에 들어갔다. 물살에 떠밀려 온 {item}을(를) 주웠다.", "good")
        return True

    def _step_pokpo(self, dt):
        self._pf_acc = getattr(self, "_pf_acc", 0.0) + dt
        if self._pf_acc < 5.0:
            return
        self._pf_acc = 0.0
        x, y, _ = self.pf_spot()
        bow = self.pf_rainbow()
        for p in self.people.values():
            if p.bot or not p.alive or not p.active or dist(x, y, p.x, p.y) > B["pf.see"]:
                continue
            if not getattr(p, "pf_found", None):
                p.pf_found = self.day_no
                p.say("쏴아아— 귀가 먹먹하다. 바위턱에서 강물이 하얗게 쏟아진다. 폭포다! "
                      "물줄기를 맞으면 몸이 단련되고, 그 뒤엔 뭔가 숨어 있을 것 같다.", "good")
                if not any(getattr(q, "pf_found", None) for q in self.people.values() if q is not p):
                    self.chr_add(f"{p.name}이(가) 강 위쪽에서 폭포를 찾았다")
            if bow and getattr(p, "pf_rain_day", None) != self.day_no:
                p.pf_rain_day = self.day_no
                p.pf_rainbows = getattr(p, "pf_rainbows", 0) + 1
                p.joy = max(getattr(p, "joy", 0.0), B["pf.joy"])
                self.lonely_ease(p, B["pf.ease_lonely"])
                p.say("아침 햇살에 물보라가 일더니 폭포 앞에 작은 무지개가 섰다. 한참을 넋 놓고 봤다.", "good")

    def pf_rainbow(self):
        return (self.season != "겨울" and self.weather == "clear" and self.dark < 0.3
                and (self.t % CYCLE) < DAY_LEN * B["pf.morning"])

    def pf_view(self, p):
        if p.bot:
            return None
        x, y, w = self.pf_spot()
        if dist(x, y, p.x, p.y) > 140:
            return None
        return [round(x, 1), round(y, 1), round(w, 1), 1 if self.pf_can_train(p) else 0, 1 if self.pf_can_cave(p) else 0,
                1 if self.pf_rainbow() else 0, 1 if self.season == "겨울" else 0, 1 if getattr(p, "pf_found", None) else 0]
