"""불: 땔감 넣기, 장작더미, 불 붙이기(라이터·횃불·활비비·부싯돌), 횃불 옮기기, 땔감 소모와 꺼짐."""
from ..config import B, ITEMS
from ..terrain import dist


class FireSystem:
    COMMANDS = {
        "fuel": ("_cmd_fuel", True),
        "pile_put": ("_cmd_pile_put", True),
        "pile_take": ("_cmd_pile_take", True),
        "light": ("_cmd_light", True),
        "torch": ("_cmd_torch", True),
    }

    def _cmd_fuel(self, p, msg):
        return self._fuel(p, msg.get("id"), msg.get("item"))

    def _cmd_pile_put(self, p, msg):
        return self._pile_put(p, msg.get("id"), msg.get("item"), int(msg.get("n", 1) or 1))

    def _cmd_pile_take(self, p, msg):
        return self._pile_take(p, msg.get("id"), msg.get("item"), int(msg.get("n", 1) or 1))

    def _cmd_light(self, p, msg):
        return self._start_light(p, msg.get("id"))

    def _cmd_torch(self, p, msg):
        return self._light_torch(p, msg.get("id"))

    # ── 조회 ──
    def light_fires(self):
        return [f for f in self.fires.values() if f.lit and f.fuel > 0]

    def fire_at(self, x, y, extra=0.0):
        for f in self.fires.values():
            if f.lit and f.fuel > 0 and dist(x, y, f.x, f.y) < f.radius + extra:
                return f
        return None

    def _fire_near(self, p, fid, rng=3.5):
        f = self.fires.get(fid)
        if not f or dist(p.x, p.y, f.x, f.y) > rng:
            return None
        return f

    def _bots_thank_fire(self, p, f, r, big=False):
        for o in self.people.values():
            if o.bot and o is not p and dist(o.x, o.y, f.x, f.y) < r:
                if big:
                    o.bot.on_helped_fire(p, big=True)
                else:
                    o.bot.on_helped_fire(p)

    # ── 땔감 ──
    def _fuel(self, p, fid, item):
        f = self._fire_near(p, fid)
        burn = ITEMS.get(item, {}).get("fuel") if item else None
        if not f or not burn or not p.take(item):
            return
        f.fuel = min(B["fire.max_fuel"], f.fuel + burn)
        self.coal_burned(p, item)
        self.coal_lit(p, f, item)   # 석탄 연기 (seoktan.py)
        self.ytn_fed(p, f, item)   # 연탄 (yeontan.py)
        p.out.append({"k": "fuel", "m": f"불에 {item}을(를) 넣었다."})
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 불에 {item}을(를) 넣었다.", f.x, f.y)
        if f.lit:
            self._bots_thank_fire(p, f, 20)

    def _pile_put(self, p, fid, item, n):
        f = self._fire_near(p, fid)
        if not f or not item:
            return
        n = max(1, min(n, p.inv.get(item, 0)))
        if not p.take(item, n):
            return
        f.pile[item] = f.pile.get(item, 0) + n
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 장작더미에 {item} {n}개를 보탰다.", f.x, f.y)
        self._bots_thank_fire(p, f, 20)

    def _pile_take(self, p, fid, item, n):
        f = self._fire_near(p, fid)
        if not f or f.pile.get(item, 0) <= 0:
            return
        n = min(max(1, n), f.pile[item], p.inv_cap() - p.count())
        if n <= 0:
            return p.say("더 들 수 없다.")
        f.pile[item] -= n
        if f.pile[item] <= 0:
            del f.pile[item]
        p.add(item, n)
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 장작더미에서 {item} {n}개를 가져갔다.", f.x, f.y)

    # ── 불 붙이기 ──
    def _start_light(self, p, fid):
        f = self._fire_near(p, fid)
        if not f:
            return
        if f.lit:
            return p.say("이미 타고 있다.")
        if f.fuel <= 0:
            return p.say("탈 것이 없다. 가지를 먼저 넣자.")
        if p.torch > 0 and not self.flash_lit(p):   # 손전등은 불씨가 아니다 (sonjeon.py)
            return self._ignite(p, f, "횃불")
        if self.hwaro_ember(p):   # 화로 숯불에서 불씨를 옮긴다 (hwaro.py)
            p.hwaro_embers = getattr(p, "hwaro_embers", 0) + 1
            return self._ignite(p, f, "화롯불 불씨")
        if self.glass_light(p, f.id):   # 돋보기로 볕을 모은다: 라이터 가스를 아낀다 (glass.py)
            return
        if self.lighter_ok(p):
            p.lighter -= 1
            if p.lighter == 0:
                p.take("라이터")
                p.say("라이터 가스가 다 됐다.")
            return self._ignite(p, f, "라이터")
        if self.sn_strike(p):   # 성냥 (seongnyang.py)
            return self._ignite(p, f, "성냥")
        if not self.pine_tinder(p):
            return p.say("불쏘시개(마른풀·솔방울·솔가리)가 있어야 불씨가 옮겨 붙는다.")
        if p.has("활비비"):
            return self._set_action(p, "light", B["fire.bowdrill_time"],
                                    {"id": fid, "tool": "활비비", "chance": B["fire.bowdrill_chance"]})
        if p.has("부싯돌") and (p.has("돌날") or p.has("돌") or p.has("돌도끼")):   # 돌도끼 날도 부싯돌을 친다 (run34 68일째: 돌이 없어 꺼진 불을 못 붙이고 밤길에 호랑이)
            return self._set_action(p, "light", B["fire.flint_time"],
                                    {"id": fid, "tool": "부싯돌", "chance": B["fire.flint_chance"]})
        p.say("불을 붙일 도구가 없다. 부싯돌과 돌날, 또는 활비비가 필요하다.")

    def _finish_light(self, p, a):
        f = self.fires.get(a["id"])
        if not f or f.lit or not self.pine_tinder(p):
            return
        fails = getattr(p, "light_fails", 0)   # 재미 시험 92: 부싯돌(40%)로 아홉 번 연달아 헛불 → 헛불마다 손에 익어 조금씩 잘 붙는다
        if self.rng.random() < min(0.95, self.pine_chance(p, a["chance"]) + B["fire.light_pity"] * fails):
            p.light_fails = 0
            self.pine_use(p)   # 솔방울이 있으면 솔방울, 없으면 마른풀 (solbang.py)
            self._ignite(p, f, a["tool"])
            self.glass_lit(p, a["tool"])
        else:
            p.light_fails = fails + 1
            p.say("불똥이 튀었지만 붙지 않았다. 다시 해보자." + (" 손에 조금 익었다." if fails >= 1 else ""), "warn")
            self.brn_burn(p, "spark")   # 화상 (hwasang.py)
            p.out.append({"k": "fx", "fx": "spark", "x": f.x, "y": f.y})

    def lighter_ok(self, p):
        """라이터에 가스가 남았나. 무덤에서 주운 남의 라이터는 가스가 조금(B["tools.found_lighter"]번) 남아 있다
        (run34 296일째: 주운 라이터 셋을 들고도 "라이터도 부싯돌도 없다").
        """
        if p.lighter <= 0 and p.has("라이터"):
            p.lighter = int(B["tools.found_lighter"])
        return p.lighter > 0

    def _ignite(self, p, f, how):
        f.lit = True
        p.say(f"{how}(으)로 불을 붙였다! 불길이 살아난다.", "good")
        for o in self.people.values():   # 재미 시험: 겨울 마을에선 주민들이 번갈아 불을 붙여 하루 열다섯 번 떴다 → 사람마다 fire.glow_gap 에 한 번, 붙인 사람은 빼고
            if o is p or o.bot or not o.alive or o.waiting_train or dist(o.x, o.y, f.x, f.y) > 200 or self.t - getattr(o, "_glow_told", -1e9) < B["fire.glow_gap"]:
                continue
            o._glow_told = self.t
            o.out.append({"k": "fire", "m": "어딘가에서 불빛이 피어오른다.", "x2": f.x, "y2": f.y})
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 모닥불을 피웠다.", f.x, f.y)
        self._bots_thank_fire(p, f, 60, big=True)

    def _light_torch(self, p, fid):
        f = self._fire_near(p, fid)
        if (not f or not f.lit) and p.has("횃불") and self.lighter_ok(p) and p.torch <= 0:   # 곁에 불이 없으면 라이터로 (가스 한 번)
            p.lighter -= 1
            p.take("횃불")
            p.torch = B["tools.torch_time"]
            note = self.songjin_torch(p)
            p.say(f"라이터를 딸깍, 횃불 끝 마른풀에 불이 붙었다.{note} {round(p.torch / 60)}분쯤 탈 것 같다.", "good")
            if p.lighter == 0:
                p.take("라이터")
                p.say("라이터 가스가 다 됐다.")
            return True
        if (not f or not f.lit) and p.has("횃불") and p.torch <= 0 and p.has("성냥"):   # 성냥으로 (seongnyang.py)
            self.sn_strike(p)
            p.take("횃불")
            p.torch = B["tools.torch_time"]
            note = self.songjin_torch(p)
            p.say(f"성냥을 치익 그어 횃불에 불을 붙였다.{note} {round(p.torch / 60)}분쯤 탈 것 같다.", "good")
            return True
        if not f or not f.lit:
            return p.say("불이 붙어 있는 곳에서만 횃불을 붙일 수 있다.")
        if p.has("밀초") and not p.has("횃불"):   # 밀초: 밀랍으로 빚은 초, 오래 탄다
            p.take("밀초")
            p.torch = B["tools.candle_time"]
            p.candles_lit = getattr(p, "candles_lit", 0) + 1
            return p.say(f"밀초 심지에 불을 붙였다. 은은한 꿀 냄새. {round(p.torch / 60)}분은 탈 것 같다.", "good")
        if self.deul_lamp(p):   # 들기름 등잔 (deulkkae.py): 등잔은 남고 기름만 닳는다
            return
        if p.has("등잔") and not p.has("횃불"):
            p.take("등잔")
            p.torch = B["tools.lamp_time"]
            return p.say(f"등잔 심지에 불을 붙였다. 기름이 {round(p.torch / 60)}분은 버틸 것 같다.", "good")
        if not p.has("횃불"):
            return p.say("횃불이 없다. 나뭇가지와 마른풀로 만들 수 있다.")
        p.take("횃불")
        p.torch = B["tools.torch_time"]
        note = self.songjin_torch(p)   # 송진 관솔불 (songjin.py)
        p.say(f"횃불에 불을 옮겼다.{note} {round(p.torch / 60)}분쯤 탈 것 같다.", "good")

    # ── 매 틱 ──
    def _step_fires(self, dt):
        for f in self.fires.values():
            if not f.lit:
                continue
            f.fuel -= dt * self.fire_burn_rate(f)   # 밤바람·비에 더 빨리 탄다
            if f.fuel < B["fire.pile_feed_below"] and f.pile:   # 곁에 쌓아 둔 장작더미에서 한 개씩 무너져 들어간다 (잠든 사이 불이 꺼지지 않게)
                for item in ("장작", "나뭇가지", "석탄", "연탄"):
                    if f.pile.get(item, 0) > 0:
                        f.pile[item] -= 1
                        if f.pile[item] <= 0:
                            del f.pile[item]
                        f.fuel = min(B["fire.max_fuel"], f.fuel + ITEMS.get(item, {}).get("fuel", 0))
                        if item == "석탄":
                            self.coal_lit(self.people.get(f.builder), f, item)   # 석탄 (seoktan.py)
                        self.ytn_fed(None, f, item)   # 연탄 (yeontan.py)
                        break
            if f.fuel <= 0:
                f.fuel = 0
                f.lit = False
                # 재미 시험: r34 327일째 마을 주민 불이 꺼질 때마다 60m 안 모두에게 알려 "모닥불이 꺼졌다." 18번 → 내 불이거나 곁(fire.out_near)에 있을 때만
                # 재미 시험: r34 385일째 비 오는 밤 — 주민이 곁 불을 가지 하나로 붙였다 꺼지기를 되풀이해 자는 동안 "모닥불이 꺼졌다." 11번
                # → 남의 불은 같은 불을 fire.out_gap 초에 한 번만 알린다
                for o in self.people.values():
                    if o.alive and not o.bot and not o.waiting_train and (dist(o.x, o.y, f.x, f.y) <= B["fire.out_near"] or (f.builder == o.id and dist(o.x, o.y, f.x, f.y) <= 60)):
                        if f.builder != o.id:
                            seen = o.__dict__.setdefault("_fireout_seen", {})
                            if self.t - seen.get(f.id, -1e9) < B["fire.out_gap"]:
                                continue
                            seen[f.id] = self.t
                        o.out.append({"k": "fireout", "m": "모닥불이 꺼졌다." if f.builder != o.id else "내 모닥불이 꺼졌다."})

    def fire_burn_rate(self, f):
        k = B["fire.night_burn"] if self.is_night else 1.0
        if self.weather == "rain" and not self.in_shelter(f.x, f.y):
            k *= B["fire.rain_burn"]
        elif self.weather == "storm" and not self.in_shelter(f.x, f.y):
            k *= B["fire.storm_burn"]
        return k * self.gul_burn(f) * self.hanpa_burn(f) * self.jwg_burn(f) * self.tjb_fire(f)   # 굴뚝 (gulttuk.py), 한파 (hanpa.py), 조왕신 (jowang.py), 토정비결 (tojeong.py)
