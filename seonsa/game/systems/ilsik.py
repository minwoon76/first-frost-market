"""불개와 일식 (이백열여섯째 장 "불개와 일식").

- B["ilsik.first"]째 날부터 B["ilsik.every"]일마다 한낮(해 뜬 뒤 낮 길이의 B["ilsik.at"] 무렵)에 B["ilsik.len"]초 동안 해가 이지러진다.
  옛사람들은 하늘의 불개가 해를 물었다고 했다. 가운데에서 가장 깊고(ilsik_depth 0~1), 어둠은 깊이 × B["ilsik.dark"] (core.dark).
- 어둑해지면 굴의 호랑이도 밤인 줄 알고 B["ilsik.tigers"]마리 깬다. 해가 돌아오면 굴로 돌아간다.
- 불개 쫓기(ilsik_bang): 일식 동안 토기나 북을 두드리며 소리치면 B["ilsik.scare"]m 안 호랑이가 놀라 달아나고 마음이 든든해진다 (기쁨).
  함께 두드린 사람이 있으면 해가 돌아올 때 모두 B["ilsik.stamina"] 기운을 얻는다 (해마다 한 번 아님, 일식마다).
- 별을 본 사람(첨성대 star_gazes·망원경 scope_looks)은 전날부터 일식을 미리 안다 (view wx.ilsikSoon).
- 기록: ilsik_seen, ilsik_bangs, ilsik_saved.
"""
import math

from ..config import B
from ..entities import Tiger
from ..terrain import DAY_LEN, CYCLE, DEN, dist


class IlsikSystem:
    COMMANDS = {
        "ilsik_bang": ("_cmd_ilsik_bang", True),
    }

    def ilsik_day(self, day=None):
        day = self.day_no if day is None else day
        first, every = int(B["ilsik.first"]), max(1, int(B["ilsik.every"]))
        return day >= first and (day - first) % every == 0

    def ilsik_depth(self):
        if not self.ilsik_day():
            return 0.0
        start = DAY_LEN * B["ilsik.at"]
        ph = (self.tod - start) / max(1.0, B["ilsik.len"])
        if ph < 0 or ph >= 1:
            return 0.0
        return math.sin(math.pi * ph)

    def ilsik_dark(self):
        return self.ilsik_depth() * B["ilsik.dark"]

    def ilsik_soon(self, p):
        """별을 본 사람만: 오늘 일식이 아직이면 0, 내일이면 1, 아니면 None."""
        if not (getattr(p, "star_gazes", 0) or getattr(p, "scope_looks", 0)):
            return None
        if self.ilsik_day() and self.tod < DAY_LEN * B["ilsik.at"]:
            return 0
        if self.ilsik_day(self.day_no + 1):
            return 1
        return None

    def _cmd_ilsik_bang(self, p, msg):
        if self.ilsik_depth() <= 0:
            return p.say("하늘에 해가 멀쩡하다. 두드릴 까닭이 없다.")
        tool = "북" if p.has("북") else "토기" if p.has("토기") else None
        if not tool:
            return p.say("두드릴 것이 없다. 토기나 북을 들자.")
        if self.t < getattr(p, "ilsik_next", 0):
            return
        p.ilsik_next = self.t + 3.0
        p.ilsik_bangs = getattr(p, "ilsik_bangs", 0) + 1
        p.ilsik_bang_day = self.day_no
        p.joy = max(getattr(p, "joy", 0.0), B["ilsik.joy"])
        scared = 0
        for tg in self.tigers.values():
            if tg.state in ("prowl", "approach", "stalk", "charge") and dist(tg.x, tg.y, p.x, p.y) <= B["ilsik.scare"]:
                self._tiger_flee(tg, p, 20.0)
                scared += 1
        p.say(f"{tool}을(를) 둥둥 두드리며 소리쳤다. \"불개야 물러가라! 해를 놓아라!\""
              + (" 호랑이가 소리에 놀라 달아난다!" if scared else ""), "good")
        self.broadcast(f"어디선가 {tool} 두드리는 소리와 함께 \"불개야 물러가라!\" 외침이 들린다.", "world", p.x, p.y, 120, snd="drum")

    def _step_ilsik(self, dt):
        d = self.ilsik_depth()
        on = getattr(self, "_ilsik_on", False)
        if d > 0 and not on:
            self._ilsik_on = True
            self._ilsik_tg = []
            for i in range(int(B["ilsik.tigers"])):
                tg = Tiger(self.nid(), DEN[0] + i * 15, DEN[1])
                tg.state_t = self.t + 20.0 + i * 15.0
                tg.state = "waking"
                self.tigers[tg.id] = tg
                self._ilsik_tg.append(tg.id)
            for p in self.people.values():
                if p.alive and p.present and not p.bot:
                    p.ilsik_seen = getattr(p, "ilsik_seen", 0) + 1
                    p.out.append({"k": "danger", "m": "한낮인데 해 한쪽이 검게 이지러진다! 하늘의 불개가 해를 물었다. 어둑해지면 호랑이가 깰지도 모른다. 토기나 북을 두드려 불개를 쫓자!"})
        elif d <= 0 and on:
            self._ilsik_on = False
            for tid in getattr(self, "_ilsik_tg", []):
                tg = self.tigers.get(tid)
                if tg and tg.state != "trapped":
                    tg.state, tg.target = "home", None
            self._ilsik_tg = []
            bangers = [p for p in self.people.values() if p.alive and getattr(p, "ilsik_bang_day", None) == self.day_no]
            for p in self.people.values():
                if not p.alive or not p.present or p.bot:
                    continue
                if bangers:
                    p.out.append({"k": "good", "m": f"해가 다시 둥글어졌다. {len(bangers)}사람이 두드린 소리에 불개가 놀라 해를 뱉고 달아났다!"})
                else:
                    p.out.append({"k": "good", "m": "해가 다시 둥글어졌다. 불개가 해를 뱉고 갔다."})
            if len(bangers) >= 2:
                for p in bangers:
                    p.stamina_bonus = min(B["ginseng.max"], getattr(p, "stamina_bonus", 0.0) + B["ilsik.stamina"])
                    p.ilsik_saved = getattr(p, "ilsik_saved", 0) + 1
                    p.say(f"함께 불개를 쫓아냈다. 마음이 하나로 모여 기운이 솟는다 (뛰어도 {int(p.stamina_bonus)}% 덜 지친다).", "good")
