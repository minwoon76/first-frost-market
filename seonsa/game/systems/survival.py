"""생존: 이동 속도, 배고픔·체온·체력, 쓰러짐·죽음, 다음 열차(새 캐릭터)."""
import math

from ..config import B
from ..entities import Grave
from ..terrain import WATER, FOREST, CLIFF, WRECK, WRECK_ANGLE, in_wreck, dist


class SurvivalSystem:
    COMMANDS = {
        "input": ("_cmd_input", False),
        "respawn": ("_cmd_respawn", False),
        "cancel": ("_cmd_cancel", True),
    }

    def _cmd_input(self, p, msg):
        try:
            mx, my = float(msg.get("x", 0) or 0), float(msg.get("y", 0) or 0)
        except (TypeError, ValueError):
            mx = my = 0.0
        if not (math.isfinite(mx) and math.isfinite(my)):
            mx = my = 0.0
        l = math.hypot(mx, my)
        if l > 1:
            mx, my = mx / l, my / l
        p.mx, p.my = mx, my
        p.run = bool(msg.get("run"))
        q = msg.get("q")
        p.in_q = q if isinstance(q, int) else 0   # 화면이 보낸 입력 번호: 되돌려 주면 화면이 왕복 시간을 잰다
        st = msg.get("stop")   # 그 점에 닿으면 서버가 바로 멈춘다 (느린 화면·빠른 배속에서 지나치지 않게: 구덩이 호랑이 창 끝 거리)
        try:
            p.stop_at = (float(st[0]), float(st[1])) if st and (mx or my) else None
        except (TypeError, ValueError, IndexError):
            p.stop_at = None

    def _cmd_respawn(self, p, msg):
        if not p.alive:
            p.waiting_train = True

    def _cmd_cancel(self, p, msg):
        p.action = None

    # 행동 진행 (채집·제작·불 붙이기...): 시간이 다 되면 그 시스템의 _finish_<종류> 를 부른다
    FINISH = {"gather": "_finish_gather", "craft": "_finish_craft", "light": "_finish_light",
              "steal": "_finish_steal", "revive": "_finish_revive", "teach": "_finish_teach", "story": "_finish_story",
              "fish": "_finish_fish", "jokdae": "_finish_jokdae", "ice": "_finish_ice", "haul": "_finish_haul", "geune": "_finish_swing", "locust": "_finish_locust", "chim": "_finish_chim", "hawk": "_finish_hawk", "naru": "_finish_naru", "neol": "_finish_neol", "snowsweep": "_finish_snowsweep", "onsen": "_finish_onsen", "ebath": "_finish_ebath", "ropebind": "_finish_ropebind", "bookwrite": "_finish_bookwrite", "bookread": "_finish_bookread", "cave": "_finish_cave", "stargaze": "_finish_stargaze", "flycatch": "_finish_flycatch", "jegi": "_finish_jegi", "godrum": "_finish_godrum", "sebae": "_finish_sebae", "mukgam": "_finish_mukgam", "mole": "_finish_mole", "mulsu": "_finish_mulsu", "daseul": "_finish_daseul", "bureom": "_finish_bureom", "frog": "_finish_frog", "paengi": "_finish_paengi", "changpo": "_finish_changpo", "maemi": "_finish_maemi", "snowroll": "_finish_snowroll", "yeoneo": "_finish_yeoneo", "kim": "_finish_kim", "srr": "_finish_srr", "uey": "_finish_uey", "ddk": "_finish_ddk", "urung": "_finish_urung", "ttok": "_finish_ttok", "mo": "_finish_mo", "bori": "_finish_bori", "miku": "_finish_miku", "bongsua": "_finish_bongsua", "eunhaeng": "_finish_eunhaeng", "toadsand": "_finish_toadsand", "doraji": "_finish_doraji", "crab": "_finish_crab", "oil": "_finish_oil", "tuho": "_finish_tuho", "gonggi": "_finish_gonggi", "uchi": "_finish_uchi", "jachi": "_finish_jachi", "ppallae": "_finish_ppallae", "gamau": "_finish_gamau", "gmfish": "_finish_gmfish", "solgari": "_finish_solgari", "biseok": "_finish_biseok", "jeolgu": "_finish_jeolgu", "yongdure": "_finish_yongdure", "class": "_finish_class", "balloon": "_finish_balloon", "glide": "_finish_glide", "plane": "_finish_plane", "rail": "_finish_rail", "dive": "_finish_dive", "climb": "_finish_climb"}

    def _busy(self, p):
        return p.action is not None

    def _set_action(self, p, kind, dur, data):
        a = p.action
        if a and a["kind"] in ("balloon", "glide", "rail", "plane") and kind != a["kind"] and self.t < a["end"]:
            return   # 열기구 위에서는 다른 일을 못 한다 (yeolgi.py)
        if a and a["kind"] == kind and all(a.get(k) == v for k, v in data.items()) and self.t < a["end"]:
            return   # 같은 일을 또 눌렀다: 하던 것을 처음부터 다시 하지 않는다
        dur *= self.dong_work(p)   # 동상 걸린 손은 굼뜨다 (dongsang.py)
        dur *= self.suse_work(p)   # 그믐밤을 새운 새해 복: 설날 일이 빠르다 (suse.py)
        dur *= self.nong_work(p, kind)   # 농악 장단 (nongak.py)
        dur *= self.dor_work(p, kind)   # 도르래 (doreurae.py)
        dur *= self.clk_work(p)   # 자명종에 일찍 깬 아침 (jamyeong.py)
        dur *= self.brn_work(p)   # 덴 손 (hwasang.py)
        dur *= self.sbs_work(p)   # 샛별 보고 일어난 아침 (saetbyeol.py)
        p.action = {"kind": kind, "end": self.t + dur, "dur": dur, "x": p.x, "y": p.y, **data}
        p.mx = p.my = 0.0

    # ── 열차 ──
    def _step_train(self, dt):
        # 처음 온 사람은 오래 기다리지 않게: 다음 열차를 당겨 온다 (죽어서 다시 오는 사람은 제 간격대로)
        wait = B["time.train_new_wait"]
        if self.next_train - self.t > wait and any(p.waiting_train and p.alive and p.connected and not p.bot
                                                   for p in self.people.values()):
            self.next_train = self.t + wait
        if self.t >= self.next_train:
            self._train()

    def _train(self):
        self.next_train = self.t + B["time.train_every"]
        riders = [p for p in self.people.values() if p.waiting_train and (p.connected or p.bot) and p.alive]
        dead_waiting = [p for p in self.people.values() if not p.alive and p.waiting_train and (p.connected or p.bot)]
        for old in dead_waiting:
            riders.append(self._reincarnate(old))
        if not riders:
            return
        self.train_count += 1
        for i, p in enumerate(riders):
            a = -0.6 + i * 0.55
            p.x = WRECK[0] + math.cos(WRECK_ANGLE) * (i * 3 - 4) + 4 * math.cos(a + 1.2)
            p.y = WRECK[1] + math.sin(WRECK_ANGLE) * (i * 3 - 4) + 5 + i * 0.8
            prowl = any(dist(tg.x, tg.y, WRECK[0], WRECK[1]) < 45 for tg in self.tigers.values())   # 호랑이가 곁을 어슬렁거리면 낮이라도 (run34 125일째 새벽: 내리자마자 1분 만에 호랑이)
            if self.dark > 0.2 or prowl:   # 밤·새벽에 온 사람은 열차 칸 안에서 눈을 뜬다 (눈 뜨자마자 호랑이에게 죽지 않게)
                k = ((i % 6) - 2.5) * 3.0
                p.x, p.y = WRECK[0] + math.cos(WRECK_ANGLE) * k, WRECK[1] + math.sin(WRECK_ANGLE) * k
            p.waiting_train = False
            p.born = self.t
            self.majung_arrive(p)   # 갓 온 사람 (majung.py)
            p.facing = 0.3
            p.out.append({"k": "arrive", "m": "...눈을 떴다.", "train": self.train_count})
        self.broadcast(f"멀리서 쇳소리가 울린다. 강가에 열차 칸이 하나 더 처박혔다. ({len(riders)}명)",
                       "train", snd="train", x2=WRECK[0], y2=WRECK[1], n=len(riders))
        self.hyang_train()   # 고향 생각 (gohyang.py)

    def _reincarnate(self, old):
        """죽은 사람이 다음 열차로 새 캐릭터가 되어 온다. 같은 접속(토큰)과 AI 성격을 이어받는다."""
        job = old.next_job if getattr(old, "next_job", None) else old.job
        name = getattr(old, "next_name", None)
        p = self.create_person(name, job, old.token)
        p.connected, p.bot = old.connected, old.bot
        if p.bot:
            p.bot.person = p
            p.bot.reset()
        p.lives = getattr(old, "lives", 1) + 1
        p.ws = getattr(old, "ws", None)
        old.token = None
        old.bot = None
        old.connected = False
        old.waiting_train = False
        old.replaced_by = p.id
        del self.people[old.id]
        return p

    # ── 몸 ──
    def _speed(self, p):
        base = B["person.walk_speed"]
        if p.run and p.stamina > 1:
            base = p.perk("person.run_speed")
        c = self.cell(p.x, p.y)
        if c == WATER and self.on_bridge(p.x, p.y):   # 다리 위는 뭍처럼 (징검돌은 깡충깡충)
            base *= self.jing_speed(self.on_bridge(p.x, p.y))
            c = None
        if c == WATER and self.season == "겨울":   # 겨울엔 강이 얼어 걸어서 건넌다
            base *= B["fish.ice_walk"]
        elif c == WATER:
            base *= B["canoe.mult"] if p.has("통나무배") else B["move.raft_mult"] if p.has("떼배") else B["move.water_mult"]
        elif c == FOREST:
            base *= B["move.forest_mult"]
        if getattr(p, "sled_on", False) and self.season == "겨울":   # 개썰매: 눈밭·언 강을 미끄러진다
            base *= B["sled.speed"]
        base *= self.boat_speed(p)   # 모터배 (moteo.py)
        base *= self.deul_speed(p)   # 들것 (deulgeot.py)
        base *= self.sk_speed(p)   # 뼈 스케이트로 언 강 지치기 (eolgeum.py)
        if c != WATER and self.mtr_on(p):   # 미투리: 짚신보다 먼저 신는다 (mituri.py)
            base *= B["mtr.speed"]
        elif c != WATER and p.has("짚신"):   # 짚신: 발이 편해 걸음이 가볍다 (닳는다, _wear_shoes)
            base *= B["shoe.speed"]
        base *= self.sul_speed(p)
        base *= self.armor_speed(p)   # 가죽 갑옷은 무겁다 (armor.py)
        if c != WATER:
            base *= self.road_speed(p)   # 돌길 위는 걸음이 가볍다 (road.py)
            base *= self.jin_speed(p)   # 비 온 뒤 진창 (jinchang.py)
            base *= self.seolpi_speed(p)   # 깊은 눈 (seolpi.py)
            base *= self.dap_speed(p)   # 대보름 다리밟기 한 해 (dapgyo.py)
            base *= self.dong_speed(p)   # 동상 (dongsang.py)
        base *= self.compass_speed(p)
        base *= self.snake_slow(p)   # 뱀독에 다리가 부었다 (snake.py)
        base *= self.bone_speed(p)   # 부러진 다리 (bumok.py)
        base *= self.stilt_speed(p)   # 죽마 (jukma.py)
        base *= self.gwaro_walk(p)   # 몸살 (gwaro.py)
        base *= self.yot_walk(p)   # 삐끗한 허리 (heori.py)
        base *= self.jwr_speed(p)   # 다리에 쥐 (darijwi.py)
        base *= self.bgw_speed(p)   # 방귀 참기 (banggwi.py)
        base *= self.srg_speed(p)   # 수렁 (surung.py)
        base *= self.ski_speed(p)   # 스키 (seuki.py)
        base *= self.ava_speed(p)   # 눈사태에 파묻힘 (nunsatae.py)
        base *= self.rope_speed(p)   # 포승줄에 묶이면 꼼짝 못 한다 (rope.py)   # 황사·눈보라엔 길을 잃는다 (compass.py)
        base *= self.gr_speed(p)   # 굴렁쇠 (gulleong.py)
        base *= self.bike_speed(p) * self.car_speed(p)   # 자전거 (jajeongeo.py), 증기 자동차 (jadongcha.py)
        base *= self.horse_speed(p) * self.sdj_speed(p) * self.srd_speed(p)   # 말을 타면 빠르다 (horse.py), 소달구지는 느리다 (sodalguji.py)   # 취하면 갈지자 걸음 (brew.py)
        if p.hunger < B["move.hungry_below"]:
            base *= B["move.hungry_mult"]
        if p.warmth < B["move.cold_below"]:
            base *= B["move.cold_mult"]
        if p.hp < B["move.hurt_below"]:
            base *= B["move.hurt_mult"]
        return base

    def _wear_shoes(self, p, d):
        """짚신은 걸은 만큼 닳는다 (B["shoe.life"] m). 다 닳으면 하나가 해져 없어진다."""
        if self.mtr_on(p):   # 미투리를 먼저 신는다 (mituri.py)
            return self.mtr_wear(p, d)
        left = getattr(p, "shoe_left", 0.0)
        if left <= 0:
            left = B["shoe.life"]
        left -= d
        p.shoe_walk = getattr(p, "shoe_walk", 0.0) + d
        if left <= 0:
            p.take("짚신")
            p.shoes_worn = getattr(p, "shoes_worn", 0) + 1
            left = 0.0
            if not p.bot:
                p.say("짚신 바닥이 다 해져 너덜너덜하다. 벗어 버렸다. 마른풀과 끈으로 새로 삼자.", "warn")
        p.shoe_left = left

    def _step_people(self, dt):
        for p in list(self.people.values()):
            self._step_person(p, dt)

    def _step_person(self, p, dt):
        if not p.present:
            return
        self.note_held(p)
        if p.downed:
            p.downed_left -= self.deul_bleed(p, dt)   # 들것·진료소 (deulgeot.py)
            if not p.downed:
                return
            if self.band_self(p):   # 붕대로 스스로 지혈 (bungdae.py)
                return
            if p.downed_left <= 0:
                self._die(p, p.cause or "상처")
            return
        moving = abs(p.mx) + abs(p.my) > 0.01
        if moving and (self.bal_flying(p) or self.gl_flying(p) or self.rail_riding(p) or self.plane_flying(p)):   # 열기구 위·행글라이더 (geullaideo.py): 걸어도 소쿠리 안 (yeolgi.py)
            p.mx = p.my = 0.0
            moving = False
        if moving:
            if p.action and p.action["kind"] != "swing":
                p.action = None
            sp = self._speed(p)
            stop = getattr(p, "stop_at", None)
            if stop:   # 눌러 가는 점이 있으면 서버가 그 점 쪽으로 곧게 몬다 (화면이 늦으면 늦은 방향으로 불가 둘레를 빙빙 돌았다: run34 186일째)
                sd, ml = math.hypot(stop[0] - p.x, stop[1] - p.y), math.hypot(p.mx, p.my)
                if sd > 0.01:
                    p.mx, p.my = (stop[0] - p.x) / sd * ml, (stop[1] - p.y) / sd * ml
            nx, ny = p.x + p.mx * sp * dt, p.y + p.my * sp * dt
            if stop and math.hypot(stop[0] - p.x, stop[1] - p.y) <= math.hypot(p.mx, p.my) * sp * dt + 0.05:
                nx, ny = stop
                p.mx = p.my = 0.0
                p.stop_at = None
            if p.inv.get("통나무배") and self.cell(p.x, p.y) == WATER and not self.river_frozen:   # 노 저어 간 물길
                p.canoe_walk = getattr(p, "canoe_walk", 0.0) + math.hypot(p.mx, p.my) * sp * dt
            self.boat_moved(p, math.hypot(p.mx, p.my) * sp * dt, dt)   # 모터배 (moteo.py)
            if self.riding(p):
                p.horse_walk = getattr(p, "horse_walk", 0.0) + math.hypot(p.mx, p.my) * sp * dt
            self.road_walked(p, math.hypot(p.mx, p.my) * sp * dt)
            self.gr_walked(p, math.hypot(p.mx, p.my) * sp * dt)   # 굴렁쇠 (gulleong.py)
            self.binpan_walked(p, math.hypot(p.mx, p.my) * sp * dt)   # 빙판 (binpan.py)
            self.stilt_walked(p, math.hypot(p.mx, p.my) * sp * dt)   # 죽마 (jukma.py)
            self.ski_walked(p, math.hypot(p.mx, p.my) * sp * dt)   # 스키 (seuki.py)
            self.sk_walked(p, math.hypot(p.mx, p.my) * sp * dt)   # 얼음 지치기 (eolgeum.py)
            self.bike_walked(p, math.hypot(p.mx, p.my) * sp * dt)   # 자전거 (jajeongeo.py)
            self.car_walked(p, math.hypot(p.mx, p.my) * sp * dt)   # 증기 자동차 (jadongcha.py)
            if getattr(p, "sled_on", False):
                p.sled_walk = getattr(p, "sled_walk", 0.0) + math.hypot(p.mx, p.my) * sp * dt
            if self.cell(p.x, p.y) != WATER:
                self.jin_walked(p, math.hypot(p.mx, p.my) * sp * dt)   # 진창 (jinchang.py)
            if (p.inv.get("짚신") or self.mtr_on(p)) and self.cell(p.x, p.y) != WATER:
                self._wear_shoes(p, self.jin_shoe_wear(p, math.hypot(p.mx, p.my) * sp * dt))
                self.compass_walked(p, math.hypot(p.mx, p.my) * sp * dt)
            if self.cell(nx, p.y) != CLIFF:
                p.x = nx
            if self.cell(p.x, ny) != CLIFF:
                p.y = ny
            # 모닥불 돌무더기 위로는 못 지나간다 (밀려난다)
            for f in self.fires.values():
                dx, dy = p.x - f.x, p.y - f.y
                d = math.hypot(dx, dy)
                if d < 0.85:
                    if d < 0.01:
                        dx, dy, d = 0.0, 1.0, 1.0
                    ux, uy = dx / d, dy / d
                    tx, ty = -uy, ux   # 재미 시험 16: 불 바로 건너 창고로 곧게 걷다 돌무더기에 막혀 굶주렸다 → 둘레를 따라 미끄러져 돈다
                    tm = p.mx * tx + p.my * ty
                    sgn = 1.0 if tm >= 0 else -1.0
                    slide = sp * dt * max(0.5, min(1.0, abs(tm) + 0.5))
                    a2 = math.atan2(uy, ux) + sgn * slide / 0.85
                    p.x, p.y = f.x + math.cos(a2) * 0.85, f.y + math.sin(a2) * 0.85
            p.facing = math.atan2(p.my, p.mx)
            p.last_move = self.t
            if p.run:
                drain = p.perk("person.stamina_drain") * self.straw_sun(p) * self.ginseng_drain(p) * self.bike_stamina(p) * self.car_stamina(p) * self.race_fit(p)   # 운동회 (undonghoe.py), 자전거 (jajeongeo.py), 증기 자동차
                p.stamina = max(0.0, p.stamina - drain * dt)
                if p.stamina <= 0:
                    p.run = False
        if not (moving and p.run):
            p.stamina = min(100.0, p.stamina + B["person.stamina_regen"] * dt)

        a = p.action
        if a and self.t >= a["end"]:
            p.action = None
            fin = self.FINISH.get(a["kind"])
            if fin:
                getattr(self, fin)(p, a)

        # 몸 상태
        p.hunger = max(0.0, p.hunger - dt * 100.0 / B["person.hunger_drain_secs"] * self.chik_hunger(p) * self.majung_hunger(p) * self.sir_hunger(p) * self.sgi_hunger(p) * self.jaj_hunger(p) * self.gdb_hunger(p))   # 칡뿌리 (chik.py), 마중 (majung.py)
        fire = self.fire_at(p.x, p.y, 1.0)
        c = self.cell(p.x, p.y)
        if fire:
            p.warmth = min(100.0, p.warmth + B["person.fire_warm"] * dt)
        elif self.ondol_warm(p.x, p.y):   # 데운 구들방: 불 곁처럼 데워진다
            p.warmth = min(100.0, p.warmth + B["person.fire_warm"] * B["ondol.warm"] * dt)
        elif self.heater_warm(p, dt):   # 켜진 전기난로 곁 (nanro.py)
            p.warmth = min(100.0, p.warmth + B["person.fire_warm"] * B["heater.warm"] * dt)
        elif self.rad_warm(p, dt):   # 달아오른 라디에이터 곁 (radiator.py)
            p.warmth = min(100.0, p.warmth + B["person.fire_warm"] * B["rad.warm"] * dt)
        elif self.sauna_warm_at(p.x, p.y):   # 데운 찜질방 (jjimjil.py)
            p.warmth = min(100.0, p.warmth + B["person.fire_warm"] * dt)
        elif self.stm_warm_at(p.x, p.y):   # 도는 증기기관 곁 (jeunggi.py)
            p.warmth = min(100.0, p.warmth + B["person.fire_warm"] * B["stm.heat"] * dt)
        elif self.dark > 0.5:
            loss = B["person.night_cold"]
            if in_wreck(p.x, p.y):
                loss = B["person.night_cold_wreck"]
            elif p.torch > 0 and not self.flash_lit(p):   # 손전등은 몸을 데우지 않는다 (sonjeon.py)
                loss = B["person.night_cold_torch"]
            loss *= p.perk("person.cold_mult")
            loss *= self.jb_cold(p)   # 짚방석 깔고 자면 (jipbang.py)
            loss *= self.pad_cold(p)   # 전기장판 (jangpan.py)
            loss *= self.bag_cold(p)   # 침낭 (chimnang.py)
            loss *= self.tp_cold(p)   # 탕파 (tangpa.py)
            loss *= self.irn_cold(p)   # 다리미 (darimi.py)
            loss *= self.hcut_cold(p)   # 덥수룩한 머리 (meori.py)
            loss *= self.pf_cold(p)   # 폭포 수련 (pokpo.py)
            p.warmth = max(0.0, p.warmth - loss * self.weather_cold(p) * dt)
        else:
            cold = self.weather_cold(p)
            if cold > B["person.day_cold_threshold"]:   # 한겨울 낮이나 비 맞을 때는 낮에도 식는다
                p.warmth = max(0.0, p.warmth - B["person.day_cold"] * cold * self.bag_cold(p) * self.tp_cold(p) * self.irn_cold(p) * dt)   # 침낭 (chimnang.py)
            elif p.warmth < B["person.day_warm_cap"]:
                p.warmth = min(B["person.day_warm_cap"], p.warmth + B["person.day_warm"] * dt)
        if c == WATER and self.on_bridge(p.x, p.y):
            c = None
        if c == WATER and not p.has("떼배") and not p.has("통나무배") and self.season != "겨울":
            p.warmth = max(0.0, p.warmth - B["person.water_cold"] * dt)
        if p.torch > 0:
            self.flash_tick(p, dt)
            p.torch -= dt
            if c == WATER and self.season != "겨울" and not self.flash_lit(p) and self.rng.random() < dt * B["tools.torch_water_out"]:
                p.torch = 0
            if p.torch <= 0:
                p.torch = 0
                if not self.flash_out(p):   # 손전등 (sonjeon.py)
                    p.say("횃불이 꺼졌다.", "warn")
        if p.phone_on:
            p.phone_batt -= dt
            if p.phone_batt <= 0:
                p.phone_batt = 0
                p.phone_on = False
                p.say("휴대폰 화면이 꺼졌다. 배터리 0%.", "warn")
        if p.hunger <= 0:
            p.hp -= B["person.starve_damage"] * dt
            p.cause = "굶주림"
        if p.warmth <= 0:
            p.hp -= B["person.freeze_damage"] * dt
            p.cause = "추위"
        if p.hunger > 40 and p.warmth > 40 and p.hp < 100:
            p.hp = min(100.0, p.hp + B["person.regen"] * dt * self.goyak_regen(p) * self.kit_regen(p))   # 고약 (goyak.py)
        if p.hp <= 0:
            self._down(p, p.cause or "상처")

    def _down(self, p, cause):
        p.hp = 0
        p.downed = True
        p.downed_left = B["person.downed_time"]
        p.cause = cause
        p.action = None
        p.mx = p.my = 0
        p.torch = 0
        p.phone_on = False
        p.say(f"쓰러졌다... ({cause}) 누군가 일으켜 주지 않으면 {int(p.downed_left)}초 뒤 숨이 멎는다.", "danger")
        self.broadcast("누군가 비명을 지르며 쓰러졌다!", "scream", p.x, p.y, 60, snd="scream", who=p.id)
        for o in self.bots_near(p.x, p.y, 60, exclude=p):
            o.bot.on_downed(p)
        self.radio_sos(p)   # 무전기 구조 신호 (mujeon.py)

    def _die(self, p, cause):
        p.alive = False
        p.downed = False
        g = Grave(self.nid(), p, cause, self.t)
        p.inv = {}
        self.graves[g.id] = g
        self.will_on_death(p, g)   # 유언장 (yueon.py)
        self.diary_on_death(p, g)   # 일기장 (ilgi.py)
        self.vault_on_death(p, g)   # 금고 (geumgo.py)
        self.graves_changed = True
        lived = g.lived
        self.record_life(p, cause)
        self.chr_death(p, cause, lived)   # 마을 연대기 (yeondaegi.py)
        if self.on_life_end and not p.bot:
            self.on_life_end(p, cause)
        p.out.append({"k": "dead", "m": cause, "lived": lived, "name": p.name, "job": p.job, "nights": p.nights,
                      "left": g.inv, "notes": g.notes})
        self.broadcast(f"{p.name}({p.job})이(가) 숨을 거뒀다. 사인: {cause}.", "death", who=p.id)
        if p.bot:
            p.waiting_train = True
            p.bot.on_dead()
