"""고싸움 (칠백둘째 장 "고싸움").

- 정월 무렵(봄 1~3일째, 또는 정월 대보름날) 낮, 아는 이웃 B["gss.need"]명이 곁(B["gss.gather"]m)에 있으면 고싸움을 벌인다 (gss_start).
  이웃들이 짚으로 엮은 커다란 고(동부)를 메고, 나는 고 머리에 올라선 줄패장. 맞은편엔 서부 고가 온다.
- 한 판은 북소리 B["gss.beats"]번. 북은 B["gss.beat"]초마다 둥! 울린다. 북이 울리는 그 박(앞뒤 B["gss.win"]초)에
  "밀어라!" (gss_push) 를 외치면 메꾼들이 한꺼번에 밀어 기세가 B["gss.hit"] 오른다. 박을 놓치고 외치면 발이 꼬여 B["gss.miss"] 깎인다.
  한 박에 한 번만. 서부 고는 박마다 B["gss.opp_lo"]~B["gss.opp_hi"] 기세로 민다 (이웃 수가 많으면 내 쪽이 조금 더 세다).
- 판이 끝나면 기세가 센 쪽이 상대 고를 땅에 누른다. 세 판 두 판 먼저 이기면 이긴다.
  이기면 기쁨, 함께 멘 이웃마다 정(helped), 옛말에 동부가 이기면 그해 풍년 → 기록 gss_year.
- 기록: gss_plays, gss_wins, gss_bouts, gss_hits.
"""
from ..config import B
from ..terrain import CYCLE, DAY_LEN, dist


class GossaumSystem:
    COMMANDS = {"gss_start": ("_cmd_gss_start", True), "gss_push": ("_cmd_gss_push", True)}

    def gss_season(self):
        return self.season == "봄" and ((self.day_no - 1) % 6 < 3 or self.full_moon())

    def _gss_mates(self, p):
        return [o for o in self.people.values() if o is not p and o.bot and o.alive and o.active and o.id in p.known
                and dist(o.x, o.y, p.x, p.y) <= B["gss.gather"]]

    def _cmd_gss_start(self, p, msg):
        if getattr(p, "gss", None):
            return p.say("벌써 고를 메고 있다!") or True
        if getattr(p, "kdg", None) or getattr(p, "gcn", None):
            return p.say("다른 놀이를 하는 중이다. 끝나고 하자.") or True
        if not self.gss_season():
            return p.say("고싸움은 정월 대보름 무렵(봄 들머리)에 한다.") or True
        if self.t % CYCLE >= DAY_LEN:
            return p.say("밤엔 고를 못 멘다. 낮에 하자.") or True
        if getattr(p, "gss_day", None) == self.day_no and getattr(p, "gss_today", 0) >= int(B["gss.max"]):
            return p.say("오늘은 고싸움을 실컷 했다. 메꾼들 어깨가 남아나질 않는다.") or True
        mates = self._gss_mates(p)
        if len(mates) < int(B["gss.need"]):
            return p.say(f"고를 멜 이웃이 모자란다. 아는 이웃 {int(B['gss.need'])}명이 곁에 있어야 한다.") or True
        if getattr(p, "gss_day", None) != self.day_no:
            p.gss_day, p.gss_today = self.day_no, 0
        p.gss_today = getattr(p, "gss_today", 0) + 1
        ids = [o.id for o in mates[:6]]
        for o in mates[:6]:
            if hasattr(o, "bot") and o.bot:
                o.bot.listen_to = p.id
                o.bot.gather_until = self.t + B["gss.beat"] * B["gss.beats"] * 3 + 10
                o.bot.gather_at = (p.x, p.y)
        # [판, 지난 북 번호, 내 기세, 서부 기세, 다음 북 시각, 이긴 판, 진 판, 마지막으로 외친 북 번호, 메꾼 id]
        p.gss = [1, 0, 0.0, 0.0, self.t + B["gss.beat"], 0, 0, -1, ids]
        p.gss_plays = getattr(p, "gss_plays", 0) + 1
        p.say("\"고 들어라!\" 이웃들이 어깨에 고를 메고 일어선다. 고 머리에 올라섰다. 맞은편에서 서부 고가 다가온다. 북이 울리는 박에 맞춰 \"밀어라!\"", "good")
        return True

    def _gss_on_beat(self, g):
        """북 박 안인가 (다음 북 시각 g[4] 또는 지난 북 g[4]-beat 근처)."""
        d_next = g[4] - self.t
        d_prev = self.t - (g[4] - B["gss.beat"])
        return min(abs(d_next), abs(d_prev)) <= B["gss.win"]

    def _cmd_gss_push(self, p, msg):
        g = getattr(p, "gss", None)
        if not g:
            return p.say("고싸움을 하고 있지 않다.") or True
        if g[1] == 0 and g[4] - self.t > B["gss.beat"] - B["gss.win"]:
            return True   # 판 사이 숨 고르는 중 (첫 북 전)
        near_next = g[4] - self.t <= B["gss.win"]
        beat = g[1] + 1 if near_next or not self._gss_on_beat(g) else g[1]   # 이 외침이 맞추려는 북
        if beat <= g[7] or beat < 1:
            return True   # 그 북엔 벌써 외쳤다
        g[7] = beat
        if self._gss_on_beat(g):
            g[2] += B["gss.hit"] * (1.0 + 0.05 * max(0, len(g[8]) - int(B["gss.need"])))
            p.gss_hits = getattr(p, "gss_hits", 0) + 1
            p.out.append({"k": "good", "m": "둥! \"밀어라!\" — 메꾼들이 한 몸처럼 밀어붙인다!"})
        else:
            g[2] = max(0.0, g[2] - B["gss.miss"])
            p.out.append({"k": "warn", "m": "\"밀어…\" 박을 놓쳤다. 메꾼들 발이 엉켜 고가 휘청한다. 북소리에 맞추자!"})
        return True

    def _step_gossaum(self, dt):
        for p in self.people.values():
            g = getattr(p, "gss", None)
            if not g:
                continue
            if not p.alive or p.downed or not p.present:
                p.gss = None
                continue
            if self.t < g[4]:
                continue
            # 북이 울렸다: 서부가 민다 (박을 흘려보내면 내 쪽은 안 민다)
            g[3] += B["gss.opp_lo"] + (B["gss.opp_hi"] - B["gss.opp_lo"]) * self.rng.random()
            g[1] += 1
            g[4] = self.t + B["gss.beat"]
            if g[1] < int(B["gss.beats"]):
                continue
            won = g[2] >= g[3]
            p.gss_bouts = getattr(p, "gss_bouts", 0) + 1
            if won:
                g[5] += 1
                p.out.append({"k": "good", "m": f"와아! 동부 고가 서부 고를 땅에 눌렀다! ({g[5]}:{g[6]})"})
            else:
                g[6] += 1
                p.out.append({"k": "warn", "m": f"으악, 서부 고에 눌렸다. ({g[5]}:{g[6]}) 다음 판엔 북소리에 딱딱 맞추자."})
            need = 2
            if g[5] >= need or g[6] >= need:
                self._gss_end(p, g[5] >= need)
                continue
            g[0] += 1
            g[1], g[2], g[3], g[7] = 0, 0.0, 0.0, -1
            g[4] = self.t + B["gss.beat"] * 2   # 숨 고르고 다시

    def _gss_end(self, p, won):
        g = p.gss
        p.gss = None
        mates = [self.people.get(i) for i in g[8]]
        for o in mates:
            if o is not None and o.bot:
                o.bot.gather_until = self.t
                if won:
                    o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        if won:
            p.gss_wins = getattr(p, "gss_wins", 0) + 1
            p.gss_year = self.seol_year()
            p.joy = max(getattr(p, "joy", 0.0), B["gss.joy"])
            p.say("동부가 이겼다! 메꾼들이 고를 높이 들어 올리며 덩실덩실. \"올해는 풍년이다!\"", "good")
            if p.gss_wins == 1:
                self.chr_add(f"{p.name}이(가) 줄패장으로 고싸움에서 이겼다")
        else:
            p.joy = max(getattr(p, "joy", 0.0), B["gss.joy"] * 0.4)
            p.say("서부가 이겼다. 그래도 한바탕 신나게 놀았다. 이웃들이 어깨를 툭툭 친다.", "info")

    def gss_view(self, p):
        """[판, 박, 내 기세, 서부 기세, 다음 북까지 초, 이긴 판, 진 판, 이번 박 외쳤나, 메꾼 수, 북 간격, 박 창]"""
        g = getattr(p, "gss", None)
        if not g:
            return None
        pushed = 1 if g[7] >= g[1] + (1 if g[4] - self.t <= B["gss.win"] else 0) and g[7] >= 1 else 0
        return [g[0], g[1], round(g[2], 2), round(g[3], 2), round(max(0.0, g[4] - self.t), 2), g[5], g[6], pushed, len(g[8]),
                B["gss.beat"], B["gss.win"]]

    def gss_can(self, p):
        """HUD: 고싸움을 시작할 수 있나 (이웃 수)."""
        if p.bot or getattr(p, "gss", None) or not self.gss_season() or self.t % CYCLE >= DAY_LEN:
            return 0
        return len(self._gss_mates(p))
