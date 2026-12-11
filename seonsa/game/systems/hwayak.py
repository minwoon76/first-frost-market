"""화약과 폭죽 (삼백열여섯째 장 "화약").

- 유황: 온천 곁(B["onsen.reach"]m)에서 바위에 핀 노란 유황을 긁는다 (명령 hy_sulfur, 사람마다 하루 한 번, B["hy.sulfur"]개).
- 초석(레시피): 박쥐똥 2 + 재 1을 토기에 넣어 불에 달여 걸러 굳힌 하얀 결정.
- 화약(발명, invent): 숯 2 + 유황 1 + 초석 1 → 2. 학교 과학실에서 배운 "흑색 화약"을 떠올린다.
- 폭죽(레시피): 화약 1 + 대나무 1 → 2. 대통에 화약을 다져 넣은 것.
- 폭죽 쓰기(use): 곁에 불(3m)이 있거나 횃불을 들었거나 라이터 기름이 있어야 붙인다.
  펑! 둘레 B["hy.r"]m 안 호랑이는 B["hy.flee"]초 달아나고, 짐승들도 놀라 흩어진다. 곁 이웃은 깜짝 놀란다 (설날·대보름이면 기쁨).
- 기록: hy_sulfur_got, hy_made (화약), hy_bangs, hy_tigers (쫓은 호랑이).
"""
import math

from ..config import B
from ..terrain import dist

CRACKER = "폭죽"


class HwayakSystem:
    COMMANDS = {"hy_sulfur": ("_cmd_hy_sulfur", True)}

    def _cmd_hy_sulfur(self, p, msg):
        if self.onsen_near(p.x, p.y, B["onsen.reach"] + 1) is None:
            return p.say("유황은 뜨거운 샘 곁 바위에 핀다. 온천을 찾아가자.")
        if getattr(p, "hy_sulfur_day", -1) == self.day_no:
            return p.say("오늘 긁을 만한 유황은 다 긁었다. 내일 다시 피어난다.")
        n = int(B["hy.sulfur"])
        got = p.add("유황", n)
        if not got:
            return p.say("가방이 꽉 찼다.", "warn")
        p.hy_sulfur_day = self.day_no
        p.hy_sulfur_got = getattr(p, "hy_sulfur_got", 0) + got
        p.say(f"김이 피어오르는 바위에서 노란 유황을 긁었다 (+{got}). 달걀 썩는 냄새가 코를 찌른다.", "good")
        return True

    def hy_made(self, p, name):
        if name != "화약":
            return
        p.hy_made = getattr(p, "hy_made", 0) + 1
        if p.hy_made <= 1 and not p.bot:
            p.say("숯과 유황과 초석을 곱게 빻아 섞었다. 까만 가루에 불티가 닿자 치익- 번쩍! 과학실에서 배운 흑색 화약이다.", "good")

    def _hy_can_light(self, p):
        return bool(self.fire_at(p.x, p.y, 3.0)) or (p.torch > 0 and not self.flash_lit(p)) or self.lighter_ok(p)

    def hy_bang(self, p):
        """items._use: 폭죽 터뜨리기."""
        if not p.has(CRACKER):
            return
        if not self._hy_can_light(p):
            return p.say("심지에 붙일 불이 없다. 불 곁이나 횃불을 들고 터뜨리자.")
        p.take(CRACKER)
        p.hy_bangs = getattr(p, "hy_bangs", 0) + 1
        r = B["hy.r"]
        self.broadcast("펑-! 귀청이 찢어질 듯한 폭죽 소리가 골짜기를 울린다.", "sound", p.x, p.y, r * 3, snd="thunder")
        n = 0
        for tg in self.tigers.values():
            if tg.state != "trapped" and dist(tg.x, tg.y, p.x, p.y) < r:
                self._tiger_flee(tg, p, B["hy.flee"])
                n += 1
        for a in self.animals.values():
            if dist(a.x, a.y, p.x, p.y) < r:
                a.flee_until = self.t + B["hy.flee"] * 0.5
                a.flee_dir = math.atan2(a.y - p.y, a.x - p.x)
        if n:
            p.hy_tigers = getattr(p, "hy_tigers", 0) + n
        festive = self.is_seol() or self.bureom_day()
        for o in self.people.values():
            if o is p or not o.active or dist(o.x, o.y, p.x, p.y) > B["hy.r"] * 0.5:
                continue
            if festive:
                o.joy = max(getattr(o, "joy", 0.0), B["hy.joy"])
        if festive:
            p.joy = max(getattr(p, "joy", 0.0), B["hy.joy"])
        if n:
            return p.say(f"펑-!! 불꽃이 튀고 연기가 자욱하다. 어둠 속 호랑이{'들' if n > 1 else ''}이 놀라 꽁무니를 뺐다!", "good")
        return p.say("펑-! 불꽃이 하늘로 튀었다. 귀가 멍하다." + (" 명절 밤하늘이 환하다!" if festive else ""), "good")
