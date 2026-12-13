"""석청 (오백아흔여섯째 장 "석청").

- 불에서 곧장 남쪽으로 가면 끝에 깎아지른 벼랑이 있다. 그 바위틈에 산벌이 몇 해째 꿀을 쌓은 **석청** 벌집이 매달려 있다
  (sch_spot: 벼랑 3m 앞, 저장 안 함). 처음 B["sch.see"]m 안에 오면 알아본다.
- 석청 따기 (sch_take, 벼랑 B["sch.r"]m 안, 밧줄, 낮, 하루 한 번 해 볼 수 있음, 철마다 한 번 딸 수 있음):
  밧줄을 바위에 걸고 매달려 내려간다. 성공 확률 B["sch.base"] (+B["sch.smoke"] 횃불 연기로 벌을 달래면, +B["sch.skill"] 해 본 번마다, 많아야 0.9).
  성공: 석청 B["sch.n"]덩이. 실패: 반은 벌에 쏘여 체력 -B["sch.sting"], 반은 미끄러져 체력 -B["sch.fall"] (밧줄 덕에 떨어지진 않는다).
  비 오면 바위가 미끄러워 확률 ×B["sch.rain"].
- 석청(먹으면): 체력 +B["sch.heal"], 기쁨. 몇 해 묵은 꿀이라 약이 된다. 장터 값이 비싸다.
- 기록: sch_seen, sch_day(해 본 날), sch_season(딴 철 번호), sch_tries, sch_takes, sch_stings, sch_falls, sch_eaten.
"""
import zlib

from ..config import B
from ..terrain import CAMP, CLIFF, dist

SCH = "석청"


class SeokcheongSystem:
    COMMANDS = {"sch_take": ("_cmd_sch_take", True)}

    def sch_spot(self):
        s = getattr(self, "_sch_cache", None)
        if s:
            return s
        x, y = CAMP[0], CAMP[1]
        while y < 1990 and self.cell(x, y + 2) != CLIFF:
            y += 2.0
        self._sch_cache = (round(x, 1), round(y - 3.0, 1))
        return self._sch_cache

    def _sch_near(self, p, r):
        x, y = self.sch_spot()
        return dist(x, y, p.x, p.y) <= r

    def _sch_season_no(self):
        return (self.day_no - 1) // int(B["time.season_days"])

    def sch_ripe(self):
        return getattr(self, "sch_taken_season", None) != self._sch_season_no() and self.season != "겨울"

    def sch_chance(self, p):
        k = B["sch.base"] + (B["sch.smoke"] if p.torch > 0 else 0.0) + B["sch.skill"] * getattr(p, "sch_tries", 0)
        if self.weather in ("rain", "storm"):
            k *= B["sch.rain"]
        return max(0.0, min(0.9, k))

    def _cmd_sch_take(self, p, msg):
        if not self._sch_near(p, B["sch.r"]):
            return p.say("석청 벌집이 매달린 벼랑 끝으로 가야 한다.") or True
        if self.dark >= 0.5:
            return p.say("어두워서 벼랑을 탈 수 없다. 낮에 하자.") or True
        if not self.sch_ripe():
            return p.say("석청을 딴 자리에 벌이 다시 꿀을 채우는 중이다. " + ("겨울엔 벌이 웅크려 있다." if self.season == "겨울" else "다음 철에 오자.")) or True
        if not p.has("밧줄"):
            return p.say("맨몸으로 벼랑을 내려가는 건 미친 짓이다. 밧줄이 있어야 한다.") or True
        if getattr(p, "sch_day", None) == self.day_no:
            return p.say("오늘은 팔이 후들거린다. 내일 다시 해 보자.") or True
        p.sch_day = self.day_no
        k = self.sch_chance(p)
        p.sch_tries = getattr(p, "sch_tries", 0) + 1
        h = zlib.crc32(f"sch:{p.id}:{self.day_no}:{p.sch_tries}".encode())
        roll = (h % 10000) / 10000.0
        if roll < k:
            n = p.add(SCH, int(B["sch.n"]))
            self.sch_taken_season = self._sch_season_no()
            p.sch_takes = getattr(p, "sch_takes", 0) + 1
            if n:
                p.out.append({"k": "got", "m": f"+{SCH} {n}", "item": SCH})
            p.say("밧줄에 매달려 바위틈으로 손을 뻗었다. " + ("횃불 연기에 벌들이 얌전하다. " if p.torch > 0 else "벌들이 윙윙 대들지만 꾹 참았다. ")
                  + f"까맣게 묵은 벌집을 떼어 냈다. 석청 {n}덩이! 몇 해 묵은 꿀이라 약이 된다.", "good")
            if p.sch_takes == 1:
                self.chr_add(f"{p.name}이(가) 남쪽 벼랑에 매달려 석청을 땄다")
            return True
        if (h >> 16) & 1:
            p.hp = max(1.0, p.hp - B["sch.sting"])
            p.sch_stings = getattr(p, "sch_stings", 0) + 1
            p.say("벌떼가 새까맣게 달려들었다! 얼굴이며 손이며 쏘여 부랴부랴 올라왔다. 횃불 연기를 피우고 다시 오자.", "danger")
        else:
            p.hp = max(1.0, p.hp - B["sch.fall"])
            p.sch_falls = getattr(p, "sch_falls", 0) + 1
            p.say("발이 미끄러졌다! 밧줄에 대롱대롱 매달려 바위에 무릎을 찧었다. 간신히 기어 올라왔다.", "danger")
        return True

    def sch_ate(self, p, item):
        """items._eat 뒤: 석청은 약이 된다."""
        if item != SCH:
            return
        p.hp = min(100.0, p.hp + B["sch.heal"])
        p.sch_eaten = getattr(p, "sch_eaten", 0) + 1
        if p.sch_eaten == 1:
            p.say("혀가 얼얼할 만큼 진하고 쌉싸름한 단맛. 몸속 깊은 데서 기운이 올라온다.", "good")

    def _step_seokcheong(self, dt):
        self._sch_acc = getattr(self, "_sch_acc", 0.0) + dt
        if self._sch_acc < 5.0:
            return
        self._sch_acc = 0.0
        x, y = self.sch_spot()
        for p in self.people.values():
            if p.bot or not p.alive or not p.active or getattr(p, "sch_seen", None):
                continue
            if dist(x, y, p.x, p.y) <= B["sch.see"]:
                p.sch_seen = self.day_no
                p.say("벼랑 아래 바위틈에 시커먼 덩어리가 매달려 있고 벌이 들락거린다. 석청이다! 몇 해 묵은 산꿀. 밧줄이 있으면 내려가 볼 만하다.", "info")

    def sch_view(self, p):
        """[x, y, 꿀 있나, 곁인가, 해 볼 수 있나, 확률 %] — B["sch.show"]m 안에서만."""
        if p.bot:
            return None
        x, y = self.sch_spot()
        if dist(x, y, p.x, p.y) > B["sch.show"]:
            return None
        ripe = self.sch_ripe()
        near = self._sch_near(p, B["sch.r"])
        can = 1 if (near and ripe and p.has("밧줄") and self.dark < 0.5 and getattr(p, "sch_day", None) != self.day_no) else 0
        return [x, y, 1 if ripe else 0, 1 if near else 0, can, int(round(self.sch_chance(p) * 100))]
