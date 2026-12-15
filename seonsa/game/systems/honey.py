"""벌꿀 (스물아홉째 장 "벌꿀 따기").

- 숲의 큰 나무에 **벌집**(자원 "hive")이 달려 있다 (core._gen_hive, HIVE_ID0).
- 그냥 따면 벌떼가 쏟아져 나와 쏘인다 (체력 B["hive.sting"], hive_stings). 꿀은 B["hive.raw_chance"] 로만 조금 얻는다.
  불 붙은 횃불·등잔·밀초(p.torch > 0)를 들었거나 타는 불 곁이면 연기에 벌이 얌전해져 꿀을 딴다 (honey_takes),
  B["hive.wax_chance"] 로 밀랍이 함께 나온다.
- 밀랍 2와 끈 1로 **밀초**를 만든다: 불에 붙이면 B["tools.candle_time"] 초 동안 탄다 (fire._light_torch).
- 꿀은 먹으면 기분이 좋아진다(items food joy). 이웃에게 건네면 honey_gifts (social._give → honey_gift).
"""
from ..config import B, RESOURCES
from ..terrain import dist


class HoneySystem:
    COMMANDS = {}

    def hive_smoked(self, p):
        return (p.torch > 0 and not self.flash_lit(p)) or any(f.lit and dist(f.x, f.y, p.x, p.y) < 5 for f in self.fires.values())

    def hive_gather(self, p, r):
        """벌집에서 꿀을 딴다 (gathering._finish_gather 가 부른다). 끝까지 처리했으면 True."""
        r.amt -= 1
        if r.regrow_at is None:
            r.regrow_at = self.t + self.regrow_secs(r.kind)
        self.res_changed.add(r.id)
        if not self.hive_smoked(p):
            p.hp = max(1.0, p.hp - B["hive.sting"])
            p.hive_stings = getattr(p, "hive_stings", 0) + 1
            got = self.rng.random() < B["hive.raw_chance"] and p.add("꿀")
            p.say("앗, 따가워! 벌떼가 쏟아져 나와 마구 쏘았다! " + ("꿀 한 덩이는 겨우 건졌다." if got else "빈손으로 달아났다.") + " 연기를 피우면 벌이 얌전해질 텐데...", "danger")
            if got:
                p.out.append({"k": "got", "m": "+꿀", "item": "꿀"})
            p.out.append({"k": "fx", "fx": "hurt", "x": p.x, "y": p.y})
            self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 벌에 쏘여 펄쩍 뛰었다.", p.x, p.y)
            return True
        # 밀랍을 먼저 담는다: 가방이 거의 찼을 때 꿀에 자리를 다 내주면 밀랍이 버려져 밀초(29장) 벌집을 넷이나 돌았다 (재미 시험 r34 442일째)
        wax = self.rng.random() < B["hive.wax_chance"] and p.add("밀랍")
        if wax:
            p.out.append({"k": "got", "m": "+밀랍", "item": "밀랍"})
        n = 0
        for _ in range(int(B["hive.honey"])):
            n += 1 if p.add("꿀") else 0
        if n:
            p.out.append({"k": "got", "m": f"+꿀 {n}", "item": "꿀"})
        p.honey_takes = getattr(p, "honey_takes", 0) + 1
        if not n and not wax:
            p.say("벌집을 떼어 냈지만 가방이 꽉 차 담을 데가 없다. 꿀이 땅에 뚝뚝 흘러 버렸다. 짐부터 덜고 오자.", "warn")
        else:
            p.say("연기를 쐬자 벌들이 얌전해졌다. 벌집을 조심스레 떼어 냈다. 꿀이 뚝뚝 흐른다!" + ("" if n >= int(B["hive.honey"]) else " (가방이 차 다 못 담았다)"), "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 연기를 피워 벌집에서 꿀을 땄다.", p.x, p.y)
        return True

    def honey_gift(self, p, o, item):
        if item not in ("꿀", "꿀떡"):
            return
        p.honey_gifts = getattr(p, "honey_gifts", 0) + 1
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 2
