"""뻐꾸기 (육백일흔째 장 "뻐꾸기").

- 마을 가 덤불 한 곳(ppk_spot, 앞 장 자리들과 25m 떨어진 곳)에 해마다 뱁새(붉은머리오목눈이)가 둥지를 튼다.
  그 둥지에 뻐꾸기가 몰래 제 알을 하나 낳고 간다(탁란).
- 둥지 모습(ppk_stage, 날짜로): 봄 1~3일째 둥지 짓기(1) → 봄 4·5일째 알(2): 파란 뱁새 알 넷 + 크고 얼룩진 알 하나
  → 봄 6일째 깸(3) → 여름 1·2일째 먹이 받아먹기(4) → 여름 3일째 둥지 떠나기(5) → 그 밖엔 빈 둥지(0).
- 들여다보기 (ppk_look): 둥지 B["ppk.r"]m 안, 하루 한 번. 본 모습은 ppk_seen 비트로 남고, 2~5를 다 보면 연대기.
- 알 골라내기 (ppk_remove): 알 철(2)에만, 그해 한 번(w.ppk_removed = 해). 크고 얼룩진 뻐꾸기 알을 둥지에서 꺼낸다.
  · 꺼내지 않으면: 뻐꾸기 새끼가 먼저 깨어 뱁새 알을 등으로 밀어 떨어뜨리고, 제 몸보다 작은 뱁새 어미에게
    먹이를 받아먹다가 떠난다. 떠나는 날 멀리서 "뻐꾹" 운다. (자연은 그런 것이다: 외로움 −B["ppk.ease"])
  · 꺼내면: 뱁새 새끼 넷이 자라 포르르 둥지를 떠난다. (기쁨 B["ppk.joy"]) 그 대신 그해 봄 뻐꾸기 소리는 없다.
  둘 다 옳고 그른 것이 없다. 마을 모두가 같은 둥지를 본다.
- 기록: ppk_looks, ppk_seen, ppk_fledges, ppk_removes.
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, MEADOW, dist


class PpeokkugiSystem:
    COMMANDS = {"ppk_look": ("_cmd_ppk_look", True), "ppk_remove": ("_cmd_ppk_remove", True)}

    def ppk_spot(self):
        c = getattr(self, "_ppk_cache", None)
        if c is not None:
            return c
        avoid = []
        for f in ("hlm_spot", "jdr_field", "gjc_spot", "ekg_spot", "kwr_spot", "kmj_spot", "ckk_spot", "sso_spot",
                  "mgw_spot", "omj_spot", "bcj_spot"):
            try:
                v = getattr(self, f)()
                avoid.append((v[0], v[1]))
            except Exception:
                pass
        best, best_n = None, -1
        for k in range(200):
            h = zlib.crc32(f"ppk:{k}".encode())
            a = math.radians(h % 360)
            r = B["ppk.near"] + (h >> 9) % max(1, int(B["ppk.far"] - B["ppk.near"]))
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if self.cell(x, y) != MEADOW or any(dist(x, y, ax, ay) < 25 for ax, ay in avoid):
                continue
            if self.res_near(x, y, 5, "tree", need_amt=False):
                continue
            n = sum(1 for dx in (-3, 0, 3) for dy in (-3, 0, 3) if self.cell(x + dx, y + dy) == MEADOW)
            if n > best_n:
                best, best_n = (round(x, 1), round(y, 1)), n
                if n == 9:
                    break
        self._ppk_cache = best or (round(CAMP[0] + B["ppk.near"], 1), round(CAMP[1] + 5, 1))
        return self._ppk_cache

    def ppk_year(self):
        return ((self.day_no - 1) // 6 + 1) // 4   # 봄에 바뀐다 (봄 둥지와 그 여름 새끼가 같은 해)

    def ppk_stage(self):
        d = (self.day_no - 1) % 6
        if self.season == "봄":
            return 1 if d < 3 else (2 if d < 5 else 3)
        if self.season == "여름":
            return 4 if d < 2 else (5 if d == 2 else 0)
        return 0

    def ppk_removed(self):
        return getattr(self, "ppk_removed_year", -1) == self.ppk_year()

    def _ppk_near(self, p):
        x, y = self.ppk_spot()
        return dist(x, y, p.x, p.y) <= B["ppk.r"]

    def _cmd_ppk_look(self, p, msg):
        st = self.ppk_stage()
        if not st:
            return p.say("빈 둥지다. 늦봄이면 뱁새가 또 둥지를 튼다.") or True
        if not self._ppk_near(p):
            return p.say("덤불 속 뱁새 둥지 곁으로 살금살금 가자.") or True
        if getattr(p, "ppk_look_day", None) == self.day_no:
            return p.say("오늘은 들여다봤다. 너무 자주 보면 어미가 둥지를 버린다.") or True
        p.ppk_look_day = self.day_no
        p.ppk_looks = getattr(p, "ppk_looks", 0) + 1
        seen = getattr(p, "ppk_seen", 0)
        p.ppk_seen = seen | (1 << st)
        rm = self.ppk_removed()
        if st == 1:
            p.say("덤불 속에서 콩알만 한 뱁새 한 쌍이 마른풀을 물어다 작은 밥그릇 같은 둥지를 엮는다. 쫑쫑쫑, 부지런하다.")
        elif st == 2:
            if rm:
                p.say("둥지에 파란 뱁새 알 넷이 오종종하다. 어미가 품으러 돌아왔다.")
            else:
                p.say("둥지에 파란 뱁새 알 넷… 그런데 하나가 유난히 크고 얼룩덜룩하다. 저건 뱁새 알이 아니다. "
                      "아까 덤불 위를 맴돌던 회색 새, 뻐꾸기다! 남의 둥지에 몰래 알을 낳고 갔구나.")
        elif st == 3:
            if rm:
                p.say("알에서 빨간 살갗의 뱁새 새끼 넷이 깨어났다. 노란 입을 쩍쩍 벌린다.", "good")
            else:
                p.say("큰 알이 제일 먼저 깼다. 눈도 못 뜬 뻐꾸기 새끼가 등으로 뱁새 알을 하나씩 둥지 밖으로 밀어 떨어뜨린다… "
                      "그게 저 새가 사는 법이란다.")
        elif st == 4:
            if rm:
                p.say("뱁새 새끼 넷이 깃털이 돋아 둥지가 비좁다. 어미가 쉴 새 없이 벌레를 물어 온다.", "good")
            else:
                p.say("둥지를 꽉 채운 덩치 큰 뻐꾸기 새끼에게, 제 몸보다 훨씬 작은 뱁새 어미가 벌레를 물어다 입에 넣어 준다. "
                      "제 새끼인 줄 아는 걸까. 뭉클하기도 하고 서글프기도 하다.")
        else:
            p.ppk_fledges = getattr(p, "ppk_fledges", 0) + 1
            if rm:
                p.joy = max(getattr(p, "joy", 0.0), B["ppk.joy"])
                p.say("뱁새 새끼 넷이 포르르 포르르 덤불 사이로 날아올랐다! 어미가 쫑쫑 부르며 앞장선다. 잘 살아라.", "good")
            else:
                if hasattr(self, "lonely_ease"):
                    self.lonely_ease(p, B["ppk.ease"])
                p.say("뻐꾸기 새끼가 훌쩍 날아갔다. 잠시 뒤 먼 숲에서 뻐꾹— 뻐꾹— 소리가 들린다. 뱁새 어미는 빈 둥지 곁에서 한참 운다. "
                      "자연은 그런 것이다.", "good")
        if (p.ppk_seen & 0b111100) == 0b111100 and (seen & 0b111100) != 0b111100:
            self.chr_add(f"{p.name}이(가) 뱁새 둥지의 한 해를 처음부터 끝까지 지켜보았다")
        return True

    def _cmd_ppk_remove(self, p, msg):
        if self.ppk_stage() != 2:
            return p.say("골라낼 알이 없다.") or True
        if self.ppk_removed():
            return p.say("뻐꾸기 알은 벌써 누가 꺼냈다.") or True
        if not self._ppk_near(p):
            return p.say("뱁새 둥지 곁으로 가자.") or True
        self.ppk_removed_year = self.ppk_year()
        p.ppk_removes = getattr(p, "ppk_removes", 0) + 1
        p.say("크고 얼룩진 뻐꾸기 알을 살며시 집어 냈다. 손바닥에 놓으니 따뜻하다… 이게 잘한 걸까. 뱁새 알 넷은 무사하다.")
        self.chr_add(f"{p.name}이(가) 뱁새 둥지에서 뻐꾸기 알을 꺼냈다")
        return True

    def ppk_view(self, p):
        """[x, y, 모습 0~5, 곁인가, 오늘 봤나, 알 꺼냈나, 본 모습 수] — 둥지 B["ppk.show"]m 안, 둥지 있는 철."""
        if p.bot:
            return None
        st = self.ppk_stage()
        if not st:
            return None
        x, y = self.ppk_spot()
        if dist(x, y, p.x, p.y) > B["ppk.show"]:
            return None
        seen = getattr(p, "ppk_seen", 0)
        return [x, y, st, 1 if self._ppk_near(p) else 0, 1 if getattr(p, "ppk_look_day", None) == self.day_no else 0,
                1 if self.ppk_removed() else 0, sum(1 for k in range(2, 6) if seen >> k & 1)]
