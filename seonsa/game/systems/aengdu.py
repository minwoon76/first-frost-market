"""앵두 (오백열여덟째 장 "앵두").

- 여름 덤불을 뒤지다 보면 B["ang.find"] 확률로 빨간 **앵두**를 한 줌(1~3알) 딴다 (ang_find).
- 앵두를 먹으면(food "ang") 입안에 씨가 남는다 (B["ang.pit"]초). 그동안 씨를 멀리 뱉을 수 있다 (ang_spit{m}).
  m 0 살살 / 1 보통 / 2 힘껏. 힘껏은 멀리 가지만 B["ang.choke"] 확률로 사레가 들려 콜록 (0m, 기운 B["ang.cough"]).
  바람이 불면 (wg_wind) 더 멀리 간다. 그러니 바람 부는 날 보통으로 뱉는 게 꾀.
- 곁(B["ang.r"]m)의 아는 주민들도 따라 뱉는다 (주민마다 솜씨가 다르다). 누구보다 멀리 뱉으면 이긴다: 기쁨 B["ang.joy"].
  같이 뱉은 주민과 정 1.
- 기록: ang_found, ang_pit_until, ang_spits, ang_wins, ang_best(cm).
"""
import zlib

from ..config import B
from ..terrain import dist

BERRY = "앵두"
POWERS = ("살살", "보통", "힘껏")


class AengduSystem:
    COMMANDS = {"ang_spit": ("_cmd_ang_spit", True)}

    def ang_find(self, p, r):
        """gathering 이 덤불을 뒤진 뒤 부른다."""
        if p.bot or r.kind != "bush" or self.season != "여름" or self.rng.random() >= B["ang.find"]:
            return False
        got = p.add(BERRY, 1 + int(self.rng.random() * 3))
        if got <= 0:
            return False
        p.ang_found = getattr(p, "ang_found", 0) + got
        p.out.append({"k": "got", "m": f"+앵두 {got}", "item": BERRY})
        if p.ang_found <= 3:
            p.say("덤불 사이에 빨간 앵두가 조롱조롱! 어릴 적 담장 너머로 따 먹던 그 맛이다. 씨는… 퉤, 멀리 뱉어 볼까?", "good")
        return True

    def ang_eat(self, p):
        p.ang_pit_until = self.t + B["ang.pit"]
        if not p.bot:
            p.say("앵두를 톡 깨물었다. 새콤달콤! 입안에 동그란 씨가 굴러다닌다. (씨 뱉기)", "good")

    def ang_has_pit(self, p):
        return self.t < getattr(p, "ang_pit_until", 0.0)

    def _ang_wind(self):
        try:
            w = self.wg_wind()
        except Exception:
            w = 1.0
        return max(0.8, min(1.6, 0.6 + 0.4 * w))

    def _ang_rivals(self, p):
        return [o for o in self.people.values() if o.bot and o.alive and o.active and not o.downed and o.id in p.known
                and dist(o.x, o.y, p.x, p.y) <= B["ang.r"]]

    def _cmd_ang_spit(self, p, msg):
        if not self.ang_has_pit(p):
            return p.say("입안에 앵두씨가 없다. 앵두부터 먹자.")
        try:
            m = int(msg.get("m", 1))
        except (TypeError, ValueError):
            m = 1
        m = max(0, min(2, m))
        p.ang_pit_until = 0.0
        p.ang_spits = getattr(p, "ang_spits", 0) + 1
        wind = self._ang_wind()
        choke = B["ang.choke"] * (0.0 if m == 0 else 0.25 if m == 1 else 1.0)
        if self.rng.random() < choke:
            mine = 0
            p.stamina = max(0.0, p.stamina - B["ang.cough"])
            line = "힘껏 퉤— 하려다 씨가 목으로! 콜록콜록, 사레가 들렸다."
        else:
            base = (1.6, 2.6, 3.6)[m]
            mine = int(round((base + self.rng.random() * 1.2) * wind * 100))
            line = f"{POWERS[m]} 퉤! 앵두씨가 {mine / 100:.1f}m 날아갔다."
        rivals = self._ang_rivals(p)
        best_o, best_d = None, -1
        parts = []
        for o in rivals[:4]:
            skill = 0.8 + (zlib.crc32(f"ang:{o.id}".encode()) % 100) / 100 * 0.6   # 0.8~1.4
            d = int(round((2.0 + self.rng.random() * 1.4) * skill * wind * 100))
            parts.append(f"{o.name} {d / 100:.1f}m")
            if d > best_d:
                best_o, best_d = o, d
            if isinstance(getattr(o.bot, "helped", None), dict):
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        if mine > getattr(p, "ang_best", 0):
            p.ang_best = mine
        if wind > 1.05:
            line += " (바람을 탔다)"
        if not rivals:
            p.say(f"{line} 같이 뱉을 이웃이 있으면 겨뤄 볼 텐데.", "info")
            return True
        line += " · " + ", ".join(parts)
        if mine > best_d:
            p.ang_wins = getattr(p, "ang_wins", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["ang.joy"])
            p.say(f"{line}. 내가 제일 멀리 뱉었다! {best_o.name}: \"치, 바람 덕이야!\"", "good")
            self.broadcast(f"{p.name}이(가) 앵두씨 멀리 뱉기에서 이겼다 ({mine / 100:.1f}m).", "info", p.x, p.y, 15)
        else:
            p.say(f"{line}. {best_o.name}이(가) 제일 멀리 뱉었다. {best_o.name}: \"헤헤, 입술을 오므려야 돼.\"", "info")
        return True
