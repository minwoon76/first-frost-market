"""물건 쓰기: 먹기, 치료, 휴대폰 손전등, 호루라기, 건네기 전용 상태(라이터 가스 등).

음식·치료 효과는 data/items.json 의 food / heal 값으로 정해진다.
"""
from ..config import B, ITEMS
from ..terrain import dist


class ItemSystem:
    COMMANDS = {
        "use": ("_cmd_use", True),
    }

    def _cmd_use(self, p, msg):
        return self._use(p, msg.get("item"))

    def _use(self, p, item):
        if not p.has(item):
            return
        spec = ITEMS.get(item, {})
        food = spec.get("food")
        if item == "분" and self.bmj_use(p, item):   # 방물장수 분 (bangmul.py)
            return True
        if item == "족보":
            return self.jbo_read(p)   # 족보 (jokbo.py)
        if item == "수박" and self.sbk_use(p):   # 수박 (subak.py): 찬물 곁이면 담근다, 아니면 먹는다
            return True
        if food:
            if self.che_block(p, item):   # 체했다 (chehada.py)
                return
            return self._eat(p, item, food)
        if spec.get("dye"):
            return self.dye_with(p, item)
        if item in ("하늘소", "하늘소 줄"):
            return self.hns_use(p, item)   # 하늘소 (haneulso.py)
        if item == "이슬물":
            return self.dew_drink(p)   # 이슬 (iseul.py)
        if item == "잣송이":
            return self.jat_open(p)   # 잣 (jat.py)
        if item == "쪽지":
            return self.ssk_read(p)   # 쪽지 (jjokji.py)
        if item == "쇠뜨기":
            return self.sdu_scrub(p)   # 쇠뜨기 (soetteugi.py)
        if item == "용알 물":
            return self.yal_drink(p)   # 용알 뜨기 (yongal.py)
        if item == "식초":
            return self.cho_drink(p)   # 식초 (sikcho.py)
        if item == "동백기름":
            return self.dbk_use(p)   # 동백 (dongbaek.py)
        if item == "엉겅퀴 잎":
            return self.ekg_use(p)   # 엉겅퀴 (eonggeongkwi.py)
        if item == "오소리 기름":
            return self.osr_oil_use(p)   # 오소리 (osori.py)
        if item == "효자손":
            return self.dgk_use_hand(p)   # 등 긁기 (deunggeuk.py)
        if item == "쑥물":
            return self.dong_soak(p)   # 동상 (dongsang.py)
        if item == "고약":
            return self.goyak_use(p)   # 고약 (goyak.py)
        if item == "폭죽":
            return self.hy_bang(p)   # 폭죽 (hwayak.py)
        if item == "풍등":
            return self.pd_fly(p)   # 풍등 (pungdeung.py)
        if item == "저울":
            return self.scale_weigh(p)   # 저울 (jeoul.py)
        if item == "연탄재":
            return self.ytn_spread(p)   # 연탄재 (yeontan.py)
        if item == "진주":
            return self.pearl_give(p)   # 진주 (mulangyeong.py)
        if item == "죽마":
            return self.stilt_use(p)   # 죽마 (jukma.py)
        if item == "마이크":
            return self.sing_open(p)   # 노래자랑 (noraejarang.py)
        if item == "종이학":
            return self.crane_use(p)   # 종이학 (jongihak.py)
        if item == "오르골":
            return self.org_wind(p)   # 오르골 (orgol.py)
        if item == "손난로":
            return self.hand_use(p)   # 손난로 (sonnallo.py)
        if item == "모기향":
            return self.coil_light(p)   # 모기향 (mogihyang.py)
        if item == "명함":
            return self.card_use(p)   # 명함 (myeongham.py)
        if item == "보리 커피":
            return self.cof_drink(p)   # 보리 커피 (keopi.py)
        if item == "돗자리":
            return self.mat_spread(p)   # 돗자리 (dotjari.py)
        if item == "쌍가락지":
            return self.ring_use(p)   # 쌍가락지 (garakji.py)
        if item == "화분":
            return self.hwa_use(p)   # 화분 (hwabun.py)
        if item == "수박씨":
            return self.sbk_plant(p)   # 수박 (subak.py)
        if item == "수세미씨":
            return self.sse_plant(p)   # 수세미 (susemi.py)
        if item == "수세미":
            return self.sse_scrub(p)
        if item == "해바라기씨":
            return self.sfl_plant(p)   # 해바라기 (haebaragi.py)
        if item == "도감":
            return self.dgm_read(p)   # 도감 (dogam.py)
        if item == "가죽 공":
            return self.ball_use(p)   # 공차기 (gongchagi.py)
        if item == "민들레 홀씨":
            return self.mdl_blow(p)   # 민들레 (mindeulle.py)
        if item == "네잎클로버":
            return self.tkp_use(p)   # 토끼풀 (tokkipul.py)
        if item == "참빗":
            return self.lice_use(p)   # 참빗 (chambit.py)
        if item == "종이배":
            return self.pb_launch(p)   # 종이배 (jongibae.py)
        if item == "비눗물":
            return self.bub_blow(p)   # 비눗방울 (binutbang.py)
        if item == "풍경":
            return self.pg_use(p)   # 풍경 (punggyeong.py)
        if item == "선물 꾸러미":
            return self.gift_open(p)   # 성탄절 (seongtan.py)
        if item == "보물쪽지":
            return self.bmul_use(p)   # 보물찾기 (bomul.py)
        if item == "줄넘기":
            return self.jr_jump(p)   # 줄넘기 (julneomgi.py)
        if item == "엽총":
            return self.gun_fire(p)   # 엽총 (yeopchong.py)
        if item == "버킷리스트":
            return self.bucket_use(p)   # 버킷리스트 (beokit.py)
        if item == "일기장":
            return self.diary_use(p)   # 일기장 (ilgi.py)
        if item == "스키":
            return self.ski_use(p)   # 스키 (seuki.py)
        if item == "부목":
            return self.bone_splint_use(p)   # 부목 (bumok.py)
        if item == "칫솔":
            return self.teeth_brush(p)   # 칫솔 (chisol.py)
        if item == "다리미":
            return self.irn_use(p)   # 다리미 (darimi.py)
        if item == "탕파":
            return self.tp_fill(p)   # 탕파 (tangpa.py)
        if item == "방독면":
            return self.mask_use(p)   # 방독면 (bangdok.py)
        if item == "신호탄":
            return self.flare_fire(p)   # 신호탄 (sinhotan.py)
        if item == "신문":
            return self.news_read(p)   # 신문 (sinmun.py)
        if item == "자명종":
            return self.clk_use(p)   # 자명종 (jamyeong.py)
        if item == "구급상자":
            return self.kit_use(p)   # 구급상자 (gugeup.py)
        if item == "손전등":
            return self.flash_use(p)   # 손전등 (sonjeon.py)
        if item == "소화기":
            return self.shk_use(p)   # 소화기 (sohwa.py)
        if item == "들것":
            return self.deul_use(p)   # 들것 (deulgeot.py)
        if item == "백신":
            return self.vax_use(p)   # 백신 (baeksin.py)
        if item == "페니실린":
            return self.pen_use(p)   # 페니실린 (penicillin.py)
        if item == "현미경":
            return self.germ_look(p)   # 현미경 (hyeonmi.py)
        if item == "건조기":
            return self.dry_fit(p)   # 전기 건조기 (geonjo.py)
        if item == "전기 풀무":
            return self.bf_fit(p)   # 전기 풀무 (pulmu.py)
        if item == "탐조등":
            return self.sl_fit(p)   # 탐조등 (tamjo.py)
        if item == "전동기":
            return self.motor_fit(p)   # 전동기 (jeondong.py)
        if item == "텐트":
            return self.tent_pitch(p)   # 텐트 (tent.py)
        if item == "보온병":
            return self.flask_use(p)   # 보온병 (boonbyeong.py)
        if item == "굴뚝":
            return self.gul_install(p)   # 굴뚝 (gulttuk.py)
        if item == "확성기":
            return self.mega_use(p)   # 확성기 (hwakseong.py)
        if item == "감꽃 목걸이":
            return self.gkt_bite(p)   # 감꽃 (gamkkot.py)
        if item == "뱀딸기 즙":
            return self.bmd_salve(p)   # 뱀딸기 (baemttalgi.py)
        if item == "전지":
            return self.jj2_use(p)   # 전지 (jeonji.py)
        if spec.get("heal"):
            p.take(item)
            p.hp = min(100.0, p.hp + spec["heal"])
            return p.say("상처에 반창고를 붙였다." if item == "반창고" else f"{item}을(를) 썼다. 몸이 조금 낫다.", "good")
        if item == "휴대폰":
            if p.phone_batt <= 0:
                return p.say("배터리가 다 됐다. 이제 그냥 돌이다.")
            p.phone_on = not p.phone_on
        elif item == "호루라기":
            if p.whistle <= 0:
                return p.say("호루라기가 갈라져 소리가 안 난다.")
            p.whistle -= 1
            self.broadcast("삐익-! 날카로운 호루라기 소리가 골짜기에 울린다.", "sound", p.x, p.y, 120, snd="whistle")
            for tg in self.tigers.values():
                if dist(tg.x, tg.y, p.x, p.y) < B["tools.whistle_range"]:
                    self._tiger_flee(tg, p, B["tools.whistle_flee"])
            if p.whistle == 0:
                p.take("호루라기")
        elif item == "물 토기":
            self.heat_drink(p)   # 불볕더위 (heat.py)
        elif item == "횃불" and p.torch > 0:
            p.say("이미 횃불을 들고 있다.")
        else:
            p.say(spec.get("desc", "쓸 데를 모르겠다."))

    def _eat(self, p, item, food):
        p.take(item)
        hunger_before = p.hunger
        gain = (food.get("hunger", 0) + p.perk_food(item) + self.jeot_side(p, item) + self.mwi_side(p, item) + self.jaj_side(p, item) + self.chp_side(p, item) + self.ayk_side(p, item) + self.gcu_side(p, item)) * self.teeth_chew(p, item) * self.mat_food_mult(p)   # 돗자리 위 소풍밥 (dotjari.py). 밥에 젓갈 한 숟갈 (jeotgal.py). 치통이면 덜 찬다 (chisol.py)
        p.hunger = min(100.0, p.hunger + gain)
        self.kgs_ate(p, item)   # 콩국수 (kongguksu.py)
        self.sjg_ate(p, item)   # 수정과 (sujeonggwa.py): 체 내림·막기, che_ate 보다 먼저
        self.hic_ate(p, hunger_before)   # 딸꾹질 (ttalkkuk.py)
        self.che_ate(p, hunger_before)   # 체했다 (chehada.py)
        self.chi_ate(p, item)   # 이앓이 (chitong.py)
        self.pari_ate(p, item)   # 파리 (pari.py)
        self.sbk_ate(p, item)   # 수박씨 (subak.py)
        self.ygn_ate(p, item)   # 요강: 물기 많은 것은 오줌이 찬다 (yogang.py)
        if item == "꿀":
            self.jcg_honey(p)   # 재채기 (jaechaegi.py)
        self.mdl_ate(p, item)   # 민들레 (mindeulle.py)
        self.jjr_ate(p, item)   # 찔레 (jjille.py)
        self.mwi_ate(p, item)   # 머위 (meowi.py)
        self.sgi_ate(p, item)   # 송기떡 (songgi.py)
        self.sch_ate(p, item)   # 석청 (seokcheong.py)
        self.jcp_ate(p, item)   # 재첩국 (jaecheop.py)
        self.gdb_ate(p, item)   # 고들빼기 (godeulppaegi.py)
        self.drn_ate(p, item)   # 도롱뇽 알 (dorongnyong.py)
        self.ykj_ate(p, item)   # 약장수 (yakjangsu.py)
        self.bgw_ate(p, item)   # 방귀 (banggwi.py)
        self.pch_ate(p, item)   # 복숭아 (boksunga.py)
        self.knm_ate(p, item)   # 콩나물국 (kongnamul.py)
        self.mnr_ate(p, item)   # 미나리 (minari.py)
        self.drp_ate(p, item)   # 두릅 숙회 (durup.py)
        self.bje_ate(p, item)   # 장어구이 (baemjangeo.py)
        self.mso_ate(p, item)   # 미숫가루 (misutgaru.py)
        self.gjc_ate(p, item)   # 구절초 차 (gujeolcho.py)
        self.ppb_ate(p, item)   # 삐비 (ppibi.py)
        self.dgr_ate(p, item)   # 둥굴레 차 (dunggulle.py)
        self.kmj_ate(p, item)   # 까마중 (kamajung.py)
        self.ayk_ate(p, item)   # 아욱국 (auk.py)
        self.ggj_ate(p, item)   # 구기자차 (gugija.py)
        self.ckk_ate(p, item)   # 칡꽃 차 (chikkot.py)
        self.sso_ate(p, item)   # 산수유 (sansuyu.py)
        self.mgw_ate(p, item)   # 모과 (mogwa.py)
        self.omj_ate(p, item)   # 오미자 화채 (omija.py)
        self.dnm_ate(p, item)   # 돌나물 물김치 (dolnamul.py)
        self.wcr_ate(p, item)   # 원추리 나물 (wonchuri.py)
        self.bmd_ate(p, item)   # 뱀딸기 (baemttalgi.py)
        self.chp_ate(p, item)   # 초피 가루 (chopi.py)
        if food.get("warmth"):
            p.warmth = min(100.0, p.warmth + food["warmth"])
        if food.get("joy"):
            p.joy = max(getattr(p, "joy", 0.0), food["joy"])
        self.gwaro_eat(p, item, food)   # 따끈한 것·꿀은 고단함을 풀어 준다 (gwaro.py)
        if food.get("sick_chance"):
            roll = self.rng.random()
            k0 = self.soap_sick(p) * self.germ_sick(p)   # 비누 (soap.py), 현미경으로 안 세균 (hyeonmi.py)
            k = k0 * self.sdu_sick(p)   # 쇠뜨기로 닦은 그릇 (soetteugi.py)
            if food["sick_chance"] * k <= roll < food["sick_chance"]:
                if food["sick_chance"] * k0 <= roll:
                    self.sdu_saved(p)
                elif food["sick_chance"] * self.soap_sick(p) <= roll:
                    self.germ_saved(p)
                else:
                    self.soap_saved(p)   # 비누로 씻은 손 (soap.py)
            if roll < food["sick_chance"] * k:
                p.hp -= food.get("sick_damage", 0)
                p.cause = food.get("sick_cause", "배탈")
                self.fall_ill(p, "배탈", B["ill.time"] * B["ill.food_time"])
                return p.say(food.get("sick_msg", "배탈이 났다."), "warn")
        if food.get("tipsy"):
            self.sul_drink(p)
        if food.get("ddj"):   # 동동주 (dongdongju.py)
            self.ddj_drunk(p)
        if food.get("msil_raw"):   # 풋매실 (maesil.py)
            self.msil_raw(p)
        if food.get("msil"):   # 매실청 (maesil.py)
            self.msil_drink(p)
        if food.get("sng"):   # 송이 (songi.py)
            self.sng_ate(p)
        if food.get("pupa"):   # 번데기 (beondegi.py)
            self.pupa_ate(p)
        if food.get("can"):   # 통조림 (tongjorim.py)
            self.can_eat(p, hunger_before)
        if food.get("jjigae"):   # 김치찌개 (jjigae.py)
            self.jjigae_eat(p)
        if food.get("hotteok"):   # 호떡 (hotteok.py)
            self.hotteok_eat(p)
        if food.get("geonppang"):   # 건빵 (geonppang.py)
            self.gp_eat(p)
        if food.get("mandu"):   # 만두 (mandu.py)
            self.mandu_eat(p)
        if food.get("naengmyeon"):   # 냉면 (mandu.py)
            self.naengmyeon_eat(p)
        if food.get("dosi"):   # 도시락 (dosirak.py)
            self.dosi_eat(p)
        if food.get("bday"):   # 생일 케이크 (saengil.py)
            self.bday_eat(p)
        if food.get("bingsu"):   # 팥빙수 (bingsu.py)
            self.bingsu_eat(p)
        if food.get("ramyeon"):   # 라면 (ramyeon.py)
            self.ramyeon_eat(p)
        if food.get("sujebi"):   # 수제비 (sujebi.py)
            self.sujebi_eat(p)
        if food.get("soju"):   # 소주 (soju.py)
            self.soju_drink(p)
        if food.get("gangjeong"):   # 강정 (gangjeong.py)
            self.gang_eat(p)
        if food.get("bibim"):   # 비빔밥 (bibimbap.py)
            self.bbm_eat(p)
        if food.get("gochu"):   # 풋고추 (gochu.py)
            self.gcu_eat(p)
        if food.get("chamoe"):   # 참외 (chamoe.py)
            self.melon_eat(p)
        if food.get("sikhye"):   # 식혜 (sikhye.py)
            self.sikhye_drink(p)
        if food.get("doraji"):   # 도라지 (doraji.py)
            self.doraji_eat(p, food["doraji"])
        if food.get("gamja"):   # 감자 (gamja.py)
            self.gamja_eat(p, food["gamja"] == 2)
        if food.get("goguma"):   # 고구마 (goguma.py)
            self.goguma_eat(p, food["goguma"] == 2)
        if food.get("gukhwa_tea"):   # 국화차 (gukhwa.py)
            self.gh_tea(p)
        if food.get("gukhwa"):   # 국화전
            self.gh_jeon(p)
        if food.get("eunhaeng"):   # 구운 은행 (eunhaeng.py)
            self.eh_eat(p)
        if food.get("larva"):   # 벌 애벌레 (malbeol.py)
            self.larva_eat(p)
        if food.get("chueo"):   # 추어탕 (mikkuraji.py)
            self.chueo_eat(p)
        if food.get("sungnyung"):   # 숭늉 (nurungji.py)
            self.sungnyung_drink(p)
        if food.get("oksusu"):   # 옥수수 (oksusu.py)
            self.oksusu_eat(p)
        if food.get("pyogo"):   # 표고 (pyogo.py)
            self.pyogo_eat(p)
        if food.get("ddalgi"):   # 산딸기 (ddalgi.py)
            self.ddalgi_eat(p)
        if food.get("mu"):   # 무 (mu.py)
            self.mu_eat(p)
        if food.get("dongchimi"):
            self.dongchimi_drink(p)
        if food.get("dasik"):   # 다식 (songhwa.py)
            self.dasik_eat(p)
        if food.get("saecham"):   # 새참 (saecham.py)
            self.sc_eat(p)
        if food.get("daechu"):   # 대추 (daechu.py)
            self.daechu_eat(p)
        if food.get("daechu_cha"):
            self.daechu_cha(p)
        if food.get("gaeam"):   # 개암 (gaeam.py)
            self.gaeam_eat(p)
        if food.get("yakgwa"):   # 약과 (yakgwa.py)
            self.yg_eat(p)
        if food.get("otdak"):   # 옻닭 (otchil.py)
            self.ot_dak(p)
        if food.get("cg"):   # 청국장 (cheongguk.py)
            self.cg_eat(p)
        if food.get("cg_jjigae"):   # 청국장찌개
            self.cg_jjigae(p)
        if food.get("ssuk"):   # 쑥떡 (ssuk.py)
            self.ssuk_tteok_eat(p)
        if food.get("bingeo"):   # 빙어 (bingeo.py)
            self.bingeo_eat(p)
        if food.get("bingeo_gui"):
            self.bingeo_gui_eat(p)
        if food.get("siraegi"):   # 시래깃국 (siraegi.py)
            self.siraegi_eat(p)
        if food.get("htae"):   # 황탯국 (hwangtae.py)
            self.htae_ate(p)
        if food.get("kongseori"):   # 구운 콩 (kongseori.py)
            self.kongseori_eat(p)
        if food.get("ogok"):   # 오곡밥 (ogok.py)
            self.ogok_eat(p)
        if food.get("ang"):   # 앵두 (aengdu.py)
            self.ang_eat(p)
        if food.get("odi"):   # 오디 (odi.py)
            self.odi_eat(p)
        if food.get("odi_cheong"):   # 오디청
            self.odi_cheong_drink(p)
        if food.get("nokgak"):   # 녹각탕 (nokgak.py)
            self.nok_eat(p)
        if food.get("ssuk_tteum"):   # 뜸쑥
            self.ssuk_tteum(p)
        if food.get("gosari"):   # 고사리나물 (gosari.py)
            self.gosari_eat(p)
        if food.get("darae_raw"):   # 풋다래 (darae.py)
            self.darae_raw_eat(p)
        if food.get("darae"):
            self.darae_eat(p)
        if food.get("meoru"):
            self.meoru_eat(p)
        if food.get("meoru_ju"):
            self.meoru_drink(p)
        if food.get("ddalgi_cheong"):
            self.ddalgi_drink(p)
        if food.get("gorosoe"):   # 고로쇠물 (gorosoe.py)
            self.gorosoe_drink(p)
        if food.get("bori"):   # 보리밥 (bori.py)
            self.bori_eat(p)
        if food.get("ttok"):   # 인절미 (ttokme.py)
            self.ttok_eat(p)
        if food.get("hobak"):   # 호박죽 (hobak.py)
            self.hobak_eat(p)
        if food.get("boknal"):   # 삼계탕 (boknal.py)
            self.boknal_eat(p)
        if food.get("maemi"):   # 매미 허물 (maemi.py)
            return self.maemi_shell_eat(p)
        if food.get("cheol"):   # 철쭉 (hwajeon.py)
            self.cheol_eat(p)
        if food.get("hwajeon"):   # 화전 (hwajeon.py)
            self.hwajeon_eat(p)
        if food.get("patjuk"):   # 동지 팥죽 (patjuk.py)
            self.patjuk_eat(p)
        if food.get("songpyeon"):   # 송편 (songpyeon.py)
            self.song_eat(p)
        if food.get("daetong"):   # 대통밥 (daenamu.py)
            self.daetong_eat(p)
        if food.get("chik"):   # 칡뿌리 (chik.py)
            self.chik_eat(p)
        if food.get("daseul"):   # 다슬기국 (daseulgi.py)
            self.daseul_eat(p)
        if food.get("seol"):   # 설날 떡국 (seol.py)
            self.seol_eat(p)
        if food.get("namul"):   # 봄나물 (namul.py)
            self.namul_eat(p, B["namul.dish_days"] if food["namul"] == 2 else B["namul.days"])
        if food.get("kimchi"):   # 김치 (kimchi.py)
            self.kimchi_eat(p)
        if food.get("ginseng"):   # 산삼 (ginseng.py)
            return self.ginseng_eat(p)
        if food.get("cure"):
            if food.get("heal"):
                p.hp = min(100.0, p.hp + food["heal"])
            if not self.cure(p):
                p.say("쌉싸름한 약탕을 마셨다. 몸이 훈훈해진다.", "good")
            return
        p.out.append({"k": "eat", "m": food.get("msg", "{item}을(를) 먹었다.").format(item=item)})
