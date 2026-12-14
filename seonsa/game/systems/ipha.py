"""입하 이팝나무 (칠백서른넷째 장 "입하").

- 마을 곁 풀밭에 이팝나무 한 그루가 선다 (ipb_tree, 불터에서 B["ipb.near"]m 쯤, 강 건너 아님).
- 봄 (보릿고개 무렵): 이팝나무 곁(B["ipb.reach"]m)에서 물 토기로 뿌리에 물을 준다 (ipb_water, 하루 한 번, 사람마다).
  물 준 날 수는 오는 여름 꽃에 쌓인다 (세계 키 "ipb_wet" {"y": 꽃 필 해, "n": 날 수}).
- 입하 (여름 1~B["ipb.days"]째 날): 이팝나무에 하얀 꽃이 쌀밥처럼 핀다.
  꽃 소복함 = B["ipb.base"] + 물 준 날 × B["ipb.per"] (많아야 1). 봄비 온 날도 한몫 (봄 비 내린 날마다 B["ipb.rain"]).
- 꽃 보기 (ipb_look): 곁 B["ipb.look"]m 안. 어르신들 말: "이팝꽃이 소복하면 풍년이 든다."
  소복함이 B["ipb.full"] 넘으면 그해(여름~봄) 마을 밭 거두기가 B["ipb.bonus"]배 (farming → ipb_yield, 세계 키 "ipb_good").
  — 이팝나무가 목마르지 않은 봄이면 논밭도 목마르지 않았다는 뜻이고, 봄에 물 길어 나무를 돌본 정성이 마을에 돈다.
- 기록: ipb_waters, ipb_looks, ipb_good_seen.
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, GRAVEL, MEADOW, dist, in_wreck, river_w, river_x


class IphaSystem:
    COMMANDS = {"ipb_water": ("_cmd_ipb_water", True), "ipb_look": ("_cmd_ipb_look", True)}

    def ipb_tree(self):
        c = getattr(self, "_ipb_cache", None)
        if c is not None:
            return c
        side = 1 if CAMP[0] >= river_x(CAMP[1]) else -1
        out = None
        for k in range(400):
            h = zlib.crc32(f"ipb:{k}".encode())
            a = math.radians(h % 360)
            r = B["ipb.near"] + (h >> 9) % 15
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if (all(self.cell(x + dx, y + dy) in (MEADOW, GRAVEL) for dx in (-2, 0, 2) for dy in (-2, 0, 2))
                    and not in_wreck(x, y) and not self.in_shelter(x, y)
                    and (x - river_x(y)) * side > river_w(y) / 2 + 6):
                out = (round(x, 1), round(y, 1))
                break
        if out is None:
            out = (round(CAMP[0] + B["ipb.near"], 1), round(CAMP[1], 1))
        self._ipb_cache = out
        return out

    def _ipb_year(self):
        return (self.day_no - 1) // 24

    def ipb_bloom_on(self):
        return self.season == "여름" and self.season_day()[0] <= int(B["ipb.days"])

    def _ipb_wet(self):
        w = getattr(self, "ipb_wet", None)
        if not isinstance(w, dict):
            w = self.ipb_wet = {"y": -1, "n": 0, "rain": 0}
        return w

    def ipb_full(self):
        """올여름 꽃 소복함 0~1."""
        w = self._ipb_wet()
        n, rain = (w.get("n", 0), w.get("rain", 0)) if w.get("y") == self._ipb_year() else (0, 0)
        return round(min(1.0, B["ipb.base"] + n * B["ipb.per"] + rain * B["ipb.rain"]), 2)

    def _step_ipha(self, dt):
        """봄비 온 날을 센다 (오는 여름 꽃에)."""
        if self.season != "봄" or self.weather not in ("rain", "storm"):
            return
        if getattr(self, "_ipb_rain_day", None) == self.day_no:
            return
        self._ipb_rain_day = self.day_no
        w = self._ipb_wet()
        y = self._ipb_year() + 1
        if w.get("y") != y:
            w.update({"y": y, "n": 0, "rain": 0})
        w["rain"] = w.get("rain", 0) + 1

    def _cmd_ipb_water(self, p, msg):
        tx, ty = self.ipb_tree()
        if dist(tx, ty, p.x, p.y) > B["ipb.reach"]:
            return p.say("이팝나무 곁으로 가자.") or True
        if self.season != "봄":
            return p.say("이팝나무 물 주기는 봄 가뭄 때 한다. 꽃은 입하 무렵 핀다.") or True
        if not p.has("물 토기"):
            return p.say("물 토기가 있어야 뿌리에 물을 준다. 강이나 우물에서 길어 오자.") or True
        if getattr(p, "_ipb_wday", None) == self.day_no:
            return p.say("오늘은 벌써 흠뻑 줬다. 내일 또 주자.") or True
        p._ipb_wday = self.day_no
        p.take("물 토기")
        p.add("토기", 1)
        w = self._ipb_wet()
        y = self._ipb_year() + 1
        if w.get("y") != y:
            w.update({"y": y, "n": 0, "rain": 0})
        w["n"] = w.get("n", 0) + 1
        p.ipb_waters = getattr(p, "ipb_waters", 0) + 1
        f = round(min(1.0, B["ipb.base"] + w["n"] * B["ipb.per"] + w.get("rain", 0) * B["ipb.rain"]) * 100)
        p.say(f"이팝나무 뿌리에 물을 흠뻑 부었다. 마른 흙이 쭉 빨아들인다. (올 입하 꽃 {f}% — 소복하면 풍년이라 했다)", "good")
        return True

    def _cmd_ipb_look(self, p, msg):
        tx, ty = self.ipb_tree()
        if dist(tx, ty, p.x, p.y) > B["ipb.look"]:
            return p.say("이팝나무가 잘 보이는 데로 가자.") or True
        if not self.ipb_bloom_on():
            return p.say("아직 꽃 필 때가 아니다. 입하(여름 첫머리)에 하얗게 핀다.") or True
        y = self._ipb_year()
        if getattr(p, "_ipb_look_y", None) == y:
            return p.say("올해 이팝꽃은 벌써 봤다.") or True
        p._ipb_look_y = y
        p.ipb_looks = getattr(p, "ipb_looks", 0) + 1
        f = self.ipb_full()
        if f >= B["ipb.full"]:
            first = getattr(self, "ipb_good", -1) != y
            self.ipb_good = y
            p.ipb_good_seen = getattr(p, "ipb_good_seen", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["ipb.joy"])
            p.say("이팝나무 가지마다 흰 꽃이 고봉밥처럼 소복하다! \"이팝꽃이 이리 흐드러지면 그해는 풍년이여.\" "
                  "올해 거두는 곡식이 넉넉하겠다.", "good")
            if first:
                for q in self.people.values():
                    if q is not p and q.alive and dist(q.x, q.y, tx, ty) <= B["ipb.look"] * 2:
                        q.joy = max(getattr(q, "joy", 0.0), B["ipb.joy"] * 0.5)
                self.chr_add(f"{p.name}이(가) 소복한 이팝꽃을 보고 풍년을 점쳤다")
        elif f >= 0.5:
            p.say("이팝꽃이 드문드문 피었다. 평년작은 하겠다. 봄에 물을 더 줬으면 소복했을 텐데.", "info")
        else:
            p.say("이팝나무 꽃이 듬성듬성, 잎만 푸르다. \"꽃이 박하면 흉년 든다던데…\" 봄 가뭄에 나무도 목이 탔나 보다.", "warn")
        return True

    def ipb_yield(self, p, n):
        """farming 거두기: 이팝꽃 소복했던 해."""
        if getattr(self, "ipb_good", -1) != self._ipb_year() or n <= 0:
            return n, ""
        m = max(n + 1, int(round(n * B["ipb.bonus"])))
        return m, " 이팝꽃 소복하던 해라 그런지 알곡이 넉넉하다."

    def ipb_view(self, p):
        """[나무 x, y, 꽃 소복함 0~1 또는 −1(꽃 없음), 올해 봤나, 오늘 물 줬나, 풍년 해인가]."""
        if p.bot:
            return None
        tx, ty = self.ipb_tree()
        if dist(tx, ty, p.x, p.y) > 90:
            return None
        y = self._ipb_year()
        return [tx, ty, self.ipb_full() if self.ipb_bloom_on() else -1, int(getattr(p, "_ipb_look_y", None) == y),
                int(getattr(p, "_ipb_wday", None) == self.day_no), int(getattr(self, "ipb_good", -1) == y)]
