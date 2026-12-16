"""장독 뚜껑과 비설거지 (이백여든다섯째 장 "비설거지").

- 장이 익는 장독은 볕 좋은 날 뚜껑을 열어 두면(명령 jd_open{id}, 장독 inv "열림"=1) 햇볕을 받아
  B["jd.sun"]배 빨리 익는다 (맑고 해 있을 때만). 뚜껑 열기는 장독 임자(담근 사람)만.
- 열린 채 비가 오면: 빗방울이 듣기 시작하고 B["jd.grace"]초 안에 닫지 않으면 빗물이 들어
  익음이 B["jd.rain_loss"]만큼 줄어든다 (한 번 비에 한 번, inv "젖음"). 밤이슬도 맞히면 B["jd.dew_loss"] 준다.
- 비가 오면 곁(B["jd.warn"]m)의 사람에게 "비설거지!" 알림. 뚜껑 닫기(jd_close{id})는 누구든 한다:
  남의 장독을 닫아 주면 임자가 고마워한다 (jd_helped, 주민이면 helped). 곁의 주민도 B["jd.bot_r"]m 안이면 대신 닫아 준다.
- 기록: jd_opens, jd_closes, jd_helped(남의 장독을 닫아 준 수), jd_spoiled(내 장독이 젖은 수).
"""
from ..config import B
from ..terrain import dist

CROCK = "장독"


class JangdokSystem:
    COMMANDS = {"jd_open": ("_cmd_jd_open", True), "jd_close": ("_cmd_jd_close", True)}

    def jd_sunny(self):
        return self.weather not in ("rain", "storm") and self.dark <= 0.45

    def jd_sun_mult(self, s):
        """ferment.jang_rate 에 곱한다."""
        return B["jd.sun"] if s.inv.get("열림") and self.jd_sunny() else 1.0

    def _jd_owner(self, s):
        return self.people.get(getattr(s, "brewer", None) or s.owner)

    def _cmd_jd_open(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != CROCK:
            return p.say("장독 곁에서 한다.")
        if p.id not in (getattr(s, "brewer", None), s.owner):
            return p.say("남의 장독 뚜껑은 함부로 열지 않는다.")
        if s.inv.get("익음", 0) <= 0:
            return p.say("익히는 장이 없다.")
        if s.inv.get("열림"):
            return p.say("뚜껑은 벌써 열려 있다.")
        if not self.jd_sunny():
            return p.say("볕이 없다. 맑은 낮에 열자." if self.weather not in ("rain", "storm") else "비가 온다! 열면 장이 젖는다.")
        s.inv["열림"] = 1
        s.inv.pop("젖음", None)
        self.structs_changed = True
        p.jd_opens = getattr(p, "jd_opens", 0) + 1
        p.say("장독 뚜껑을 열어 볕을 쬐였다. 햇살에 장이 반짝인다. 비 오거나 해 지면 꼭 닫자 (비설거지).", "good")
        return True

    def _jd_close(self, s, who):
        s.inv.pop("열림", None)
        s.inv.pop("_rain", None)
        self.structs_changed = True
        o = self._jd_owner(s)
        if who is not None and o is not None and o is not who:
            who.jd_helped = getattr(who, "jd_helped", 0) + 1
            o.known.add(who.id)
            who.known.add(o.id)
            if o.bot:
                o.bot.helped[who.id] = o.bot.helped.get(who.id, 0) + 1
            elif o.present:
                o.out.append({"k": "good", "m": f"{self.label_for(o, who)}이(가) 내 장독 뚜껑을 대신 닫아 줬다. 고맙다!", "x": s.x, "y": s.y})
        return o

    def _cmd_jd_close(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != CROCK or not s.inv.get("열림"):
            return p.say("열린 장독 곁에서 닫는다.")
        o = self._jd_close(s, p)
        p.jd_closes = getattr(p, "jd_closes", 0) + 1
        mine = o is p or o is None
        p.say("장독 뚜껑을 꼭 닫았다." + ("" if mine else " 이웃 장독이 젖지 않게 대신 닫아 줬다."), "good")
        return True

    def _step_jangdok(self, dt):
        acc = getattr(self, "_jd_acc", 0.0) + dt
        if acc < 2.0:
            self._jd_acc = acc
            return
        self._jd_acc = 0.0
        rain = self.weather in ("rain", "storm")
        night = self.dark > 0.45
        for s in self.structs.values():
            if s.kind != CROCK or not s.inv.get("열림"):
                continue
            if s.inv.get("익음", 0) <= 0:   # 다 익었다
                s.inv.pop("열림", None)
                s.inv.pop("_rain", None)
                continue
            if not rain and not night:
                continue
            t0 = s.inv.get("_rain")
            if t0 is None:
                s.inv["_rain"] = self.t
                for o in self.people.values():
                    if o.alive and o.present and not o.bot and dist(o.x, o.y, s.x, s.y) <= B["jd.warn"]:
                        o.out.append({"k": "warn", "m": "비설거지! 장독 뚜껑이 열려 있다. 얼른 닫자." if rain else "해가 졌다. 밤이슬 맞기 전에 장독 뚜껑을 닫자.", "x": s.x, "y": s.y})
                continue
            helper = next((o for o in self.people.values() if o.bot and o.alive and o.present and not o.downed
                           and not (o.action and o.action.get("kind") == "sleep") and dist(o.x, o.y, s.x, s.y) <= B["jd.bot_r"]), None)
            if helper:
                self._jd_close(s, helper)
                continue
            if self.t - t0 < B["jd.grace"] or s.inv.get("젖음"):
                continue
            s.inv["젖음"] = 1
            loss = B["jd.rain_loss"] if rain else B["jd.dew_loss"]
            s.inv["익음"] = max(0.5, s.inv.get("익음", 0) - loss)
            self.structs_changed = True
            o = self._jd_owner(s)
            if o:
                o.jd_spoiled = getattr(o, "jd_spoiled", 0) + 1
                if not o.bot and o.present:
                    o.out.append({"k": "warn", "m": ("장독에 빗물이 들었다! 장 맛이 싱거워졌다." if rain else "장독이 밤이슬을 맞았다. 장 맛이 덜하다.") + " 뚜껑을 닫자.", "x": s.x, "y": s.y})
