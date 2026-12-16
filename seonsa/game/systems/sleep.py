"""잠과 꿈: 밤에 불 곁·움막·열차 칸 안에서 잠들면 기력과 몸이 회복되고,
꿈속에서 예전 세상의 기억이 떠올라 아직 모르는 발명을 하나씩 알게 된다.
잠든 사람은 움직이지 않으니 불을 지켜 줄 사람이 필요하다.
"""
from ..config import B, RECIPES, WORLD
from .village import home_of


class SleepSystem:
    COMMANDS = {
        "sleep": ("_cmd_sleep", True),
        "dream_want": ("_cmd_dream_want", True),
    }

    def _cmd_dream_want(self, p, msg):
        """배우려고 애쓰는 발명 (안내판이 알려 준다): 아무도 모르는 것이어도 꿈에 잘 나오게."""
        name = str(msg.get("r", ""))
        if (RECIPES.get(name) or {}).get("invent") and name not in p.knows:
            p.dream_want = name
        return True

    def _sleep_place_ok(self, p):
        return self.bag_sleep_place(p, self.is_safe(p) in ("fire", "shelter", "wreck", "fence"))   # 침낭이면 바깥도 (chimnang.py)

    def _cmd_sleep(self, p, msg):
        # 재미 시험: E·단추를 두 번 누르면(응답 오기 전) 잠들자마자 깨어 "눈을 감았다"↔"눈을 떴다"가 밤새 (r34 185일째 23번)
        # → 클라이언트가 on(자기 true / 깨기 false)을 보내면 그 뜻대로만 한다. 없으면 예전처럼 맞바꾸기
        on = msg.get("on")
        asleep = bool(p.action and p.action["kind"] == "sleep")
        if on is True and asleep:
            return
        if on is False and not asleep:
            return
        if asleep:
            p.action = None
            return p.say("눈을 떴다.")
        if self.dark < B["sleep.min_dark"]:
            return p.say("아직 밝아서 잠이 오지 않는다. 해가 지면 눈을 붙이자.")
        if self.cof_awake(p):
            return p.say("보리 커피 탓에 눈이 말똥말똥하다. 잠이 안 온다. 불침번이나 서자.")
        if not self._sleep_place_ok(p):
            if p.inv.get("침낭") and self.cell(p.x, p.y) != "w":
                return p.say("호랑이 기척이 가깝다. 침낭이 있어도 여기선 눈을 붙일 수 없다.")
            return p.say("여기선 무서워서 잠들 수 없다. 불 곁이나 움막, 열차 칸 안이라면...")
        self._set_action(p, "sleep", 1e9, {})
        if p.inv.get("침낭") and self.is_safe(p) not in ("fire", "shelter", "wreck", "fence"):
            p.say("침낭을 펴고 하늘을 이불 삼아 누웠다. 별이 쏟아진다...", "info")
        else:
            p.say("눈을 감았다. 장작 타는 소리가 멀어진다...", "info")

    def sleep_skip(self):
        """밤에 접속한 사람이 모두 잠들었으면 세계 시계를 B["time.sleep_skip"]배로 (혼자 하는 사람이 20분 밤을 멍하니 보내지 않게).
        한 사람이라도 깨어 있으면 1. 호랑이·불·배고픔은 그대로 흐른다 (빨리 감을 뿐)."""
        mult = B["time.sleep_skip"]
        if mult <= 1 or not self.is_night:
            return 1.0
        awake = asleep = 0
        for p in self.people.values():
            if p.bot is not None or not p.active:
                continue
            if p.action and p.action["kind"] == "sleep":
                asleep += 1
            else:
                awake += 1
                break
        if awake or not asleep:
            return 1.0
        if getattr(self, "_skip_day", None) != self.day_no:
            self._skip_day = self.day_no
            self.broadcast("모두 잠들었다. 밤이 꿈결처럼 빨리 흐른다...", "info")
        return float(mult)

    def _step_sleep(self, dt):
        for p in self.people.values():
            a = p.action
            if not a or a["kind"] != "sleep" or not p.active:
                continue
            if self.dark < B["sleep.min_dark"] * 0.5:
                p.action = None
                p.say("아침 햇살에 눈을 떴다. 몸이 한결 가볍다.", "good")
                self.jb_wake(p)   # 짚방석 (jipbang.py)
                self.bag_wake(p)   # 침낭 (chimnang.py)
                self.kgl_wake(p)   # 코골이 (kogol.py)
                continue
            if not self._sleep_place_ok(p):   # 불이 꺼졌다: 자는 사이 위험해지면 깬다
                p.action = None
                if p.inv.get("침낭") and self.cell(p.x, p.y) != "w":
                    continue   # 침낭 바깥잠: 호랑이 기척에 깼다 (chimnang.py가 말한다)
                p.say("으슬으슬 추워서 눈을 떴다. 불이 꺼졌다!", "warn")
                continue
            if p.warmth < B["sleep.wake_cold"]:
                p.action = None
                p.say("몸이 꽁꽁 얼어 잠이 깼다. 이대로 자면 얼어 죽는다. 불을 피우자!", "warn")
                continue
            if self.coal_gas(p):   # 지붕 아래 석탄불: 연탄가스 (seoktan.py)
                p.action = None
                continue
            self.bag_note(p)   # 침낭 (chimnang.py)
            if self.clk_sleep(p):   # 자명종: 불이 사그라들거나 동틀 녘 (jamyeong.py)
                continue
            self.jm_night(p)   # 머리맡 주먹밥: 배가 꺼지면 깨기 전에 먹는다 (jumeok.py)
            if p.hunger < B["sleep.wake_hunger"] and self.t - getattr(p, "_hunger_woke", -1e9) > 300:   # 재미 시험 86: 먹을 것 없는 밤에 눕자마자 또 깨기를 열두 번 → 한 번 깨면 두 시간(300초)은 다시 누워 잘 수 있다
                p.action = None
                p._hunger_woke = self.t
                p.say("배가 너무 고파 잠이 깼다. 뭘 좀 먹자.", "warn")
                continue
            sh = self.in_shelter(p.x, p.y)
            rest = home_of(sh.kind)["sleep"] if sh else 1.0   # 좋은 집일수록 푹 잔다
            if sh and self.ondol_warm(p.x, p.y):
                rest *= B["ondol.sleep"]   # 뜨끈한 구들방
            rest *= self.ibul_rest(p, sh)   # 깃털 이불 (ibul.py)
            rest *= self.ipchun_rest(p, sh)   # 입춘첩 (ipchun.py)
            rest *= self.mosi_rest(p)   # 죽부인 (mosi.py)
            rest *= self.org_rest(p)   # 오르골 (orgol.py)
            rest *= self.lull_rest(p)   # 자장가 (jajangga.py)
            rest *= self.lice_rest(p)   # 이가 들끓으면 잠을 설친다 (chambit.py)
            rest *= self.lonely_rest(p)   # 외로우면 잠이 얕다 (oeroum.py)
            rest *= self.kgl_rest(p)   # 코골이 (kogol.py)
            rest *= self.gtr_rest(p)   # 머리맡 귀뚜라미 (gwitturami.py)
            rest *= self.pil_rest(p)   # 메밀 베개 (begae.py)
            rest *= self.gjc_rest(p)   # 구절초 차 (gujeolcho.py)
            rest *= self.yci_rest(p)   # 여치집 (yeochi.py)
            rest *= self.mgw_rest(p, sh)   # 머리맡 모과 (mogwa.py)
            rest *= self.bdd_rest(p, sh)   # 빈대 (bindae.py)
            rest *= self.gch_rest(p, sh)   # 경칩 흙벽 (gyeongchip.py)
            rest *= self.nrg_rest(p, sh)   # 노래기 (noraegi.py)
            self.gwaro_sleep(p, rest, dt)   # 자면 고단함이 풀린다 (gwaro.py)
            self.yot_sleep(p, rest, dt)   # 삐끗한 허리도 잠에 낫는다 (heori.py)
            p.stamina = min(100.0, p.stamina + B["sleep.stamina_regen"] * rest * dt)
            p.hunger = min(100.0, p.hunger + dt * 100.0 / B["person.hunger_drain_secs"] * B["sleep.hunger_save"])
            if p.hunger > 30 and p.warmth > 30:
                p.hp = min(100.0, p.hp + B["sleep.heal"] * rest * dt)
            p.dream = getattr(p, "dream", 0.0) + dt * self.ibul_slept(p, sh, dt)
            if p.dream >= B["sleep.dream_secs"]:
                p.dream = 0.0
                self.kkum_dreamt(p)   # 꿈 하나가 기억에 남는다 (haemong.py)
                self._dream(p)

    DREAM_BASE = frozenset(("마른풀", "나뭇가지", "돌", "열매", "진흙", "조가비", "부싯돌", "장작", "생고기", "가죽", "뼈", "씨앗", "콩", "조", "물고기", "깃털"))

    def _dream_near(self, p, name):
        """재료·도구가 다 손에 닿는 발명인가: 흔한 재료이거나, 가방에 있거나, 만드는 법을 아는 것."""
        r = RECIPES[name]
        for it in list((r.get("need") or {}).keys()) + list(r.get("tools") or []):
            if it in self.DREAM_BASE or p.inv.get(it) or (it in RECIPES and (it in p.knows or not RECIPES[it].get("invent"))):
                continue
            return False
        return True

    def _dream(self, p):
        unknown = [n for n, r in RECIPES.items() if r.get("invent") and n not in p.knows]
        want = getattr(p, "dream_want", None)   # 애타게 배우려던 것이 꿈에 잘 나온다
        near = [n for n in unknown if n == want or self._dream_near(p, n)]   # 지금 손에 닿는 것만 (재미 시험: 사흘째 밤에 라디오·전기 오븐이 떠올랐다)
        night = getattr(p, "nights", 0)   # 재미 시험 10: 첫날 밤 한 번 자며 도르래·수레·찜질방·움막이 줄줄이 떠올라 하나하나가 시시했다
        spent = getattr(p, "dream_inv", (None, 0))
        left = spent[1] < B["sleep.invent_per_night"] if spent[0] == night else True
        if near and left and self.rng.random() < B["sleep.invent_chance"]:
            p.dream_inv = (night, (spent[1] if spent[0] == night else 0) + 1)
            name = want if want in near and self.rng.random() < B["sleep.dream_want_chance"] else self.rng.choice(near)
            p.knows.add(name)
            if not hasattr(p, "dreamed"):
                p.dreamed = set()
            p.dreamed.add(name)
            hint = RECIPES[name].get("hint", "")
            p.out.append({"k": "dream", "m": f"꿈을 꿨다. {hint} 눈을 뜨니 '{name}' 만드는 법이 또렷하다.", "item": name})
        else:
            # 재미 시험: 한 밤에 '편의점 호랑이' 꿈만 네 번 → 그냥 꿈은 밤에 한 번, 최근 꾼 꿈은 다시 안 꾼다
            if getattr(p, "dream_plain_night", None) == night:
                return
            lines = WORLD.get("dreams") or ["회사였다. 결재 서류가 끝도 없이 쌓였다."]
            seen = getattr(p, "dream_seen", [])
            fresh = [ln for ln in lines if ln not in seen] or lines
            line = self.rng.choice(fresh)
            p.dream_plain_night = night
            p.dream_seen = (seen + [line])[-max(1, len(lines) // 2):]
            p.out.append({"k": "dream", "m": "꿈을 꿨다. " + line})
