"""농사: 강아지풀 씨앗으로 조를, 덤불에서 찾은 콩을 밭에 심어 거둔다 (일곱째 장 "첫 농사", 여덟째 장 "한여름 밭").

밭은 돌괭이로 가는 땅(Struct kind "밭", recipes.json place "field")이다. 밭의 상태는 짐(inv)에 숫자로 적는다:
  "씨앗": 심은 조 포기 수 · "콩": 심은 콩 포기 수 (둘 중 하나만) · "자람": 0~100
  "물": 땅의 물기 0~100 · "땅심": 땅의 기운 0~100 · "마름": 물기가 바닥난 채 지난 초
- 봄·여름·가을에 자라고 겨울엔 멈춘다. 비가 오면 더 빨리 자라고 땅이 젖는다.
- 땅은 마른다. 한여름엔 훨씬 빨리 (farm.summer_dry). 물기가 적으면 더디 자라고, 바닥나면 포기가 시든다.
  토기에 강물을 길어 붓거나, 밭 곁에 물독을 놓으면 빗물을 모아 두었다가 마른 밭에 스스로 댄다.
- 조를 거두면 땅심이 준다. 땅심이 낮으면 덜 거둔다. 콩을 심어 거두면 땅심이 되살아난다 (돌려짓기).
- 울타리 밖 밭에는 토끼가 꼬여 싹을 갉아먹는다. 곁에 사람이 있으면 다가오지 않는다.
"""
from ..config import B
from ..entities import Grave
from ..terrain import dist, river_x, river_w
from .village import struct_role

CROPS = ("씨앗", "콩", "볍씨", "배추씨", "목화씨", "참외씨", "호박씨", "메밀", "보리", "옥수수씨", "감자", "들깨", "무씨", "고구마")          # 밭·논 짐에 적는 심은 것의 열쇠
CROP_NAME = {"씨앗": "조", "콩": "콩", "볍씨": "벼", "배추씨": "배추", "목화씨": "목화", "참외씨": "참외", "호박씨": "호박", "메밀": "메밀", "보리": "보리", "옥수수씨": "옥수수", "감자": "감자", "들깨": "들깨", "무씨": "무", "고구마": "고구마"}
FIELD_KINDS = ("밭", "논")      # 논: 강가에 둑을 쌓은 물 댄 밭. 볍씨만 자란다 (열일곱째 장 "물 대는 논")


def planted(s):
    """밭에 심은 것: (열쇠, 포기 수). 비었으면 (None, 0)."""
    for k in CROPS:
        n = s.inv.get(k, 0)
        if n:
            return k, n
    return None, 0


def soil(s):
    return s.inv.get("땅심", 100.0)


def water(s):
    return s.inv.get("물", B["farm.start_water"])


class FarmingSystem:
    COMMANDS = {
        "sow": ("_cmd_sow", True),
        "harvest": ("_cmd_harvest", True),
        "draw": ("_cmd_draw", True),
        "water": ("_cmd_water", True),
        "sluice": ("_cmd_sluice", True),
    }

    def init_farming(self):
        self._farm_acc = 0.0

    def fields(self):
        return [s for s in self.structs.values() if s.kind in FIELD_KINDS]

    def paddy_check_place(self, p):
        edge = abs(p.x - river_x(p.y)) - river_w(p.y) / 2
        if edge > B["farm.paddy_reach"]:
            return f"논은 강물을 끌어 댈 수 있는 강가({int(B['farm.paddy_reach'])}m 안)에 지어야 한다."
        return None

    def _cmd_sluice(self, p, msg):
        """논의 물꼬를 트거나 막는다. 트면 강물이 들어와 늘 물이 찬다 (큰물 때 트여 있으면 벼가 쓸려 간다)."""
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != "논":
            return p.say("논 곁에서 물꼬를 다룰 수 있다.")
        if not self.may_use(p, s):
            return p.say("남의 논이다.")
        if s.inv.get("물꼬"):
            s.inv.pop("물꼬")
            p.say("물꼬를 흙으로 막았다. 큰물이 와도 논이 넘치지 않는다.", "good")
        else:
            s.inv["물꼬"] = 1
            s.inv["물"] = 100.0
            p.sluices = getattr(p, "sluices", 0) + 1
            p.say("물꼬를 텄다. 강물이 졸졸 논으로 흘러든다. 폭우가 오면 막아야 한다.", "good")
        self.structs_changed = True
        return True

    def paddy_flood(self, s):
        """큰물(폭우)이 논을 덮쳤다: 논둑은 남고, 물꼬가 트여 있으면 벼가 쓸려 간다"""
        if not s.inv.get("물꼬") or not planted(s)[0]:
            return
        if self.drk_hold(s):   # 두렁콩 뿌리가 논두렁을 붙든다 (durengkong.py)
            return
        n = planted(s)[1]
        self._clear_field(s)
        self.structs_changed = True
        o = self.people.get(s.owner)
        if o and o.active:
            o.out.append({"k": "warn", "m": f"큰물이 트인 물꼬로 밀려들어 논의 벼 {n}포기가 쓸려 갔다... 폭우가 오면 물꼬를 막자."})

    def jars(self):
        return [s for s in self.structs.values() if s.kind == "물독"]

    def near_river(self, x, y, pad=None):
        pad = B["farm.river_reach"] if pad is None else pad
        return abs(x - river_x(y)) < river_w(y) / 2 + pad

    def _clear_field(self, s):
        """거둔 뒤나 다 먹힌 뒤: 심은 것만 지우고 물기·땅심은 남긴다."""
        keep = {k: s.inv[k] for k in ("물", "땅심", "물꼬", "덮개", "온실", "바람개비", "우렁이", "오리", "알", "고슴도치", "고슴도치집", "부추포기", "부추벤날", "탱자울") if k in s.inv}   # 탱자울: 밭 둘레 탱자 울타리 (tangja.py)
        s.inv = keep

    # ── 씨 뿌리기 ──
    def _cmd_sow(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind not in FIELD_KINDS:
            return p.say("밭 곁에서 씨를 뿌릴 수 있다.")
        if not self.may_use(p, s):
            return p.say("남의 밭이다.")
        if planted(s)[0]:
            return p.say("이미 무언가 심은 밭이다.")
        crop = msg.get("crop")
        if s.kind == "논":
            crop = "볍씨"
            if not s.inv.get("물꼬") and water(s) < B["farm.paddy_wet"]:
                return p.say("마른 논에는 모가 서지 않는다. 물꼬를 터서 물부터 대자.")
        elif crop == "볍씨":
            return p.say("볍씨는 물이 찰랑이는 논에 심어야 한다. 강가에 논을 일구자.")
        elif crop == "보리" and self.season not in ("가을", "겨울"):
            return p.say("보리는 가을에 뿌려 겨울을 나는 곡식이다. 가을이 오면 뿌리자.")
        elif crop == "옥수수씨" and self.season not in ("봄", "여름"):
            return p.say("옥수수는 봄·여름에 심어야 가을 전에 여문다.")
        elif crop == "고구마" and self.season not in ("봄", "여름"):
            return p.say("고구마는 봄·여름에 묻어야 덩굴이 뻗고 가을에 알이 든다.")
        elif crop == "감자" and self.season not in ("봄", "가을"):
            return p.say("감자는 봄이나 가을에 심는다. 한여름엔 썩고 겨울엔 언다.")
        elif crop == "들깨" and self.season not in ("봄", "여름"):
            return p.say("들깨는 봄·여름에 뿌려야 가을 전에 여문다.")
        elif crop == "무씨" and self.season not in ("여름", "가을"):
            return p.say("무씨는 늦여름·가을에 뿌려야 서리 전에 굵어진다.")
        if crop not in CROPS:   # 고르지 않았으면: 땅이 지쳤고 콩이 있으면 콩, 아니면 조
            crop = "콩" if p.inv.get("콩") and (soil(s) < B["farm.soil_tired"] or not p.inv.get("씨앗")) else "씨앗"
        n = min(p.inv.get(crop, 0), int(B["farm.max_seeds"]))
        if n <= 0:
            return p.say("뿌릴 씨앗이 없다. 마른풀을 털어 강아지풀 씨앗을 모으자." if crop == "씨앗"
                         else "심을 볍씨가 없다. 강 하류 습지의 들벼에서 이삭을 훑어 오자." if crop == "볍씨"
                         else "배추씨가 없다. 봄·가을 풀숲에서 들배추 씨를 털자." if crop == "배추씨"
                         else "목화씨가 없다. 여름·가을 열매 덤불에서 들목화를 찾자." if crop == "목화씨"
                         else "참외씨가 없다. 여름 풀숲에서 개똥참외를 찾자." if crop == "참외씨"
                         else "호박씨가 없다. 여름·가을 열매 덤불을 타고 오른 호박 넝쿨을 찾자." if crop == "호박씨"
                         else "메밀이 없다. 여름·가을 풀숲에서 들메밀을 훑자." if crop == "메밀"
                         else "보리가 없다. 가을·봄 풀숲에서 들보리를 훑자." if crop == "보리"
                         else "옥수수씨가 없다. 봄·여름 풀숲에서 들옥수수를 찾자." if crop == "옥수수씨"
                         else "감자가 없다. 봄·가을 풀숲 땅을 헤집어 들감자를 캐자." if crop == "감자"
                         else "고구마가 없다. 장날 보부상에게 사자." if crop == "고구마"
                         else "들깨가 없다. 봄·여름 풀숲에서 들깨 송이를 털자." if crop == "들깨"
                         else "무씨가 없다. 여름·가을 풀숲에서 들무 꼬투리를 털자." if crop == "무씨"
                         else "심을 콩이 없다. 여름 덤불 덩굴에서 콩 꼬투리를 찾자.")
        for _ in range(n):
            p.take(crop)
        s.inv[crop] = n
        s.inv["자람"] = 0
        s.inv["마름"] = 0
        s.inv.setdefault("물", B["farm.start_water"])
        self.structs_changed = True
        name = CROP_NAME[crop]
        plow_note = self.plow_sow_note(p, s) + self.sundial_sow(p, s) + self.ipc_sow(p, s, crop) + self.hji_sow(p, s, crop)
        tip = " 겨울엔 땅이 얼어 자라지 않는다." if self.season == "겨울" else \
            " 땅이 마르면 물을 대자." if water(s) < 40 else " 싹이 날 때까지 토끼를 쫓자."
        if crop == "볍씨":
            p.say(f"논에 볍씨 {n}줌을 뿌렸다. 물이 마르지 않게 물꼬를 지키자.{plow_note}", "good")
        elif crop == "배추씨":
            p.say(f"밭에 배추씨 {n}줌을 뿌렸다. 찬바람 불 때 김장할 배추가 된다.{plow_note}{tip}", "good")
        elif crop == "참외씨":
            p.say(f"밭에 참외씨 {n}알을 심었다. 넝쿨이 뻗고 노란 참외가 열린다. 익으면 밤에 너구리가 노린다.{plow_note}{tip}", "good")
        elif crop == "호박씨":
            p.say(f"밭에 호박씨 {n}알을 심었다. 넝쿨이 밭을 덮고 노란 꽃 진 자리에 호박이 열린다. 겨우내 썩지 않는다.{plow_note}{tip}", "good")
        elif crop == "보리":
            p.say(f"밭에 보리 {n}줌을 뿌렸다. 눈 속에서도 파랗게 겨울을 난다. 언 땅이 들뜨면 꾹꾹 밟아 주자.{plow_note}", "good")
        elif crop == "옥수수씨":
            p.say(f"밭에 옥수수씨 {n}알을 심었다. 키 큰 대가 서고 수염 난 이삭이 여문다. 여물 무렵엔 밤에 멧돼지가 내려오니 불을 켜 두자.{plow_note}{tip}", "good")
        elif crop == "무씨":
            p.say(f"밭에 무씨 {n}줌을 줄지어 뿌렸다. 푸른 무청이 돋고 땅속에서 하얀 무가 굵어진다.{plow_note}{tip}", "good")
        elif crop == "들깨":
            p.say(f"밭에 들깨 {n}줌을 흩뿌렸다. 깻잎이 무성해지고 송이가 여물면 털어서 기름을 짜자.{plow_note}{tip}", "good")
        elif crop == "고구마":
            p.say(f"고구마 {n}개를 순이 나게 묻었다. 덩굴이 밭을 덮으며 뻗고, 땅속에서 붉은 알이 든다.{plow_note}{tip}", "good")
        elif crop == "감자":
            p.say(f"감자 {n}알을 눈이 붙게 잘라 재를 묻혀 밭에 묻었다. 땅속에서 알이 굵어진다. 장마 전에 캐자.{plow_note}{tip}", "good")
        elif crop == "메밀":
            p.say(f"밭에 메밀 {n}줌을 흩뿌렸다. 빨리 자라 하얀 꽃이 피고, 척박한 땅에서도 잘 여문다.{plow_note}{tip}", "good")
        elif crop == "목화씨":
            p.say(f"밭에 목화씨 {n}알을 심었다. 다래가 터지면 하얀 솜이 나온다.{plow_note}{tip}", "good")
        elif crop == "콩":
            p.say(f"밭에 콩 {n}알을 심었다. 콩은 지친 땅을 살린다.{plow_note}{tip}", "good")
        else:
            p.say(f"밭에 씨앗 {n}개를 뿌렸다.{plow_note}{tip}", "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 밭에 {name}을(를) 심었다.", p.x, p.y)
        return True

    # ── 거두기 ──
    def _cmd_harvest(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind not in FIELD_KINDS:
            return p.say("밭 곁에서 거둘 수 있다.")
        if not self.may_use(p, s):
            return p.say("남의 밭이다.")
        crop, k = planted(s)
        if not crop or s.inv.get("자람", 0) < 100:
            return p.say("아직 덜 여물었다.")
        sl = soil(s)
        seed_back = 0
        if crop == "볍씨":   # 논은 물이 흙을 실어 와 땅심이 줄지 않는다. 볍씨도 조금 남긴다
            item, n = "쌀", k * int(B["farm.rice_yield"])
            seed_back = k
            note = f" 볍씨 {k}줌은 내년에 뿌리자."
            p.rice_harvests = getattr(p, "rice_harvests", 0) + 1
        elif crop == "배추씨":   # 배추: 땅심 따라 포기가 크고, 꽃대 씨를 반쯤 받아 둔다
            item, n = "배추", max(k, round(k * B["kimchi.yield"] * (0.5 + 0.5 * sl / 100.0)))
            if self.seori_baechu(s):   # 서리 맞은 배추 (seori.py)
                n += self.seori_baechu(s)
                p.seori_sweet = getattr(p, "seori_sweet", 0) + 1
            s.inv["땅심"] = round(max(0.0, sl - B["farm.soil_millet"] * 0.5), 1)
            seed_back = max(1, k // 2)
            note = f" 배추씨 {seed_back}줌도 받아 두었다."
            p.baechu_harvests = getattr(p, "baechu_harvests", 0) + 1
        elif crop == "목화씨":   # 목화 (mokhwa.py): 솜이 될 목화, 씨는 반쯤 돌려받는다
            item, n = "목화", max(k, round(k * B["cotton.yield"] * (0.5 + 0.5 * sl / 100.0)))
            s.inv["땅심"] = round(max(0.0, sl - B["farm.soil_millet"] * 0.5), 1)
            seed_back = max(1, k // 2)
            note = f" 목화씨 {seed_back}알도 받아 두었다. 씨아로 씨를 빼고 솜을 틀자."
            p.cotton_harvests = getattr(p, "cotton_harvests", 0) + 1
        elif crop == "참외씨":   # 참외 (chamoe.py)
            item, n = "참외", max(k, round(k * B["chamoe.yield"] * (0.5 + 0.5 * sl / 100.0)))
            s.inv["땅심"] = round(max(0.0, sl - B["farm.soil_millet"] * 0.5), 1)
            seed_back = max(1, k // 2)
            note = f" 참외씨 {seed_back}알도 받아 두었다."
            p.melon_harvests = getattr(p, "melon_harvests", 0) + 1
        elif crop == "호박씨":   # 호박 (hobak.py)
            item, n = "호박", max(k, round(k * B["hobak.yield"] * (0.5 + 0.5 * sl / 100.0)))
            s.inv["땅심"] = round(max(0.0, sl - B["farm.soil_millet"] * 0.5), 1)
            seed_back = max(1, k // 2)
            note = f" 호박씨 {seed_back}알도 받아 두었다. 호박은 겨우내 썩지 않는다."
            p.hobak_harvests = getattr(p, "hobak_harvests", 0) + 1
        elif crop == "옥수수씨":   # 옥수수 (oksusu.py)
            item, n = "옥수수", max(k, round(k * B["oksusu.yield"] * (0.5 + 0.5 * sl / 100.0)))
            s.inv["땅심"] = round(max(0.0, sl - B["oksusu.soil"]), 1)
            seed_back = max(1, k // 2)
            note = f" 옥수수씨 {seed_back}알도 받아 두었다. 불에 구우면 구운 옥수수."
            p.oksusu_harvests = getattr(p, "oksusu_harvests", 0) + 1
        elif crop == "무씨":   # 무 (mu.py)
            item, n = "무", max(k, round(k * B["mu.yield"] * (0.5 + 0.5 * sl / 100.0)))
            s.inv["땅심"] = round(max(0.0, sl - B["mu.soil"]), 1)
            seed_back = max(1, k // 2)
            note = f" 무청을 잡아당기니 하얗고 굵은 무가 쑥 뽑힌다! 무씨 {seed_back}줌도 받아 두었다. 소금물에 담그면 동치미." + self.siraegi_tops(p, n)   # 시래기 (siraegi.py)
            p.mu_harvests = getattr(p, "mu_harvests", 0) + 1
        elif crop == "들깨":   # 들깨 (deulkkae.py): 낟알이 그대로 씨
            item, n = "들깨", max(k, round(k * B["deul.yield"] * (0.5 + 0.5 * sl / 100.0)))
            s.inv["땅심"] = round(max(0.0, sl - B["deul.soil"]), 1)
            note = " 들깨 송이를 털어 말렸다. 낟알이 그대로 씨가 된다. 기름틀에 짜면 들기름."
            p.deul_harvests = getattr(p, "deul_harvests", 0) + 1
        elif crop == "고구마":   # 고구마 (goguma.py): 알이 그대로 씨, 메마른 땅에서도 잘 든다
            item, n = "고구마", max(k, round(k * B["gg.yield"] * (0.8 + 0.2 * sl / 100.0)))
            s.inv["땅심"] = round(max(0.0, sl - B["gg.soil"]), 1)
            note = self.goguma_harvest_note(p, k)
        elif crop == "감자":   # 감자 (gamja.py): 알이 그대로 씨
            item, n = "감자", max(k, round(k * B["gamja.yield"] * (0.5 + 0.5 * sl / 100.0)))
            s.inv["땅심"] = round(max(0.0, sl - B["gamja.soil"]), 1)
            note = " 줄기를 당기니 주렁주렁 감자가 딸려 나온다! 감자는 오래 두어도 안 썩는다. 몇 알은 다음 철 씨감자로 남기자."
            p.gamja_harvests = getattr(p, "gamja_harvests", 0) + 1
        elif crop == "보리":   # 보리 (bori.py): 낟알이 그대로 씨
            item, n = "보리", max(k, round(k * B["bori.yield"] * (0.6 + 0.4 * sl / 100.0)))
            s.inv["땅심"] = round(max(0.0, sl - B["bori.soil"]), 1)
            note = " 까끄라기 긴 보리 이삭. 낟알이 그대로 씨가 된다. 보리밥을 짓자." + self.jdl_nest(p, s)   # 종달새 (jongdalsae.py)
            p.bori_harvests = getattr(p, "bori_harvests", 0) + 1
        elif crop == "메밀":   # 메밀 (memil.py): 낟알이 그대로 씨
            item, n = "메밀", max(k, round(k * B["memil.yield"] * (0.7 + 0.3 * sl / 100.0)))
            s.inv["땅심"] = round(max(0.0, sl - B["memil.soil"]), 1)
            note = " 세모난 까만 낟알이 그대로 씨가 된다. 맷돌에 갈면 메밀가루."
            p.memil_harvests = getattr(p, "memil_harvests", 0) + 1
        elif crop == "콩":
            item, n = "콩", k * int(B["farm.bean_yield"])
            s.inv["땅심"] = round(min(100.0, sl + B["farm.soil_bean"]), 1)
            note = f" 콩 뿌리가 땅을 살렸다 (땅심 {int(s.inv['땅심'])})."
            p.bean_harvests = getattr(p, "bean_harvests", 0) + 1
        else:
            item = "조"
            n = max(k, round(k * B["farm.yield"] * (0.4 + 0.6 * sl / 100.0)))
            s.inv["땅심"] = round(max(0.0, sl - B["farm.soil_millet"]), 1)
            note = " 땅이 지쳤다. 다음엔 콩을 심어 땅심을 되살리자." if s.inv["땅심"] < B["farm.soil_tired"] else ""
            if sl < B["farm.soil_tired"]:
                note = " 지친 땅이라 이삭이 가늘었다." + note
        n, pn = self.plow_yield(p, s, n)
        n, sn = self.sickle_harvest(p, n)
        n, tn = self.sundial_yield(p, s, n)
        n, jn = self.jul_yield(p, s, n)
        n, mn = self.mo_yield(p, s, n)   # 모내기 (monae.py)
        n, sjn = self.sj_yield(p, s, n)   # 소쩍새 (sojjeok.py)
        n, dn = self.dori_yield(p, crop, n)   # 도리깨 (dorikkae.py)
        n, kin = self.kii_yield(p, crop, n)   # 키질 (kii.py)
        n, pgn = self.pgu_yield(p, s, crop, n)   # 풍구 (punggu.py)
        n, jrn = self.jori_yield(p, n)   # 복조리 (jori.py)
        n, ogn = self.ogok_yield(p, n)   # 대보름 오곡밥 (ogok.py)
        n, hwn = self.hwn_yield(p, s, n)   # 황새 둥지 (hwangsae.py)
        n, nrn = self.nrj_yield(p, s, crop, n)   # 노린재 (noringjae.py)
        n, mjn = self.mjg_yield(p, s, crop, n)   # 망종 (mangjong.py)
        n, ipn = self.ipb_yield(p, n)   # 입하 이팝꽃 (ipha.py)
        n, icn = self.ipc_yield(p, s, crop, n)   # 입추 김장 씨 (ipchu.py)
        n, hjn = self.hji_yield(p, s, crop, n)   # 하지 감자 (haji.py)
        n, bton = self.bto_yield(p, n)   # 복토 (bokto.py)
        n, tjbn = self.tjb_yield(p, n)   # 토정비결 (tojeong.py)
        n, usun = self.usu_yield(p, s, n)   # 우수 거름 (usu.py)
        note = pn + sn + tn + jn + mn + sjn + dn + kin + pgn + jrn + ogn + hwn + nrn + mjn + ipn + icn + hjn + bton + tjbn + usun + note + self.onsil_harvest(p, s)
        self._clear_field(s)
        self.structs_changed = True
        self.isk_left(p, s, item)   # 흘린 이삭 (isak.py)
        got = p.add(item, n)
        seed_item = crop if crop in ("배추씨", "목화씨", "참외씨", "호박씨", "옥수수씨", "무씨") else "볍씨"
        sb = p.add(seed_item, seed_back) if seed_back else 0
        left = {item: n - got} if got < n else {}
        if sb < seed_back:
            left[seed_item] = seed_back - sb
        if left:   # 가방이 차면 나머지는 밭 곁에 둔다
            g = Grave.bundle(self.nid(), s.x, s.y + 1.5, left)
            self.graves[g.id] = g
            self.graves_changed = True
        p.out.append({"k": "got", "m": f"+{item} {got}", "item": item})
        p.harvests = getattr(p, "harvests", 0) + 1
        if self.season == "가을":
            p.autumn_harvests = getattr(p, "autumn_harvests", 0) + 1
        p.say(f"{item} {n}개를 거뒀다!" + note + (" 가방에 다 안 들어가 나머지는 밭 곁에 두었다." if got < n else ""), "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 밭에서 {item}을(를) 거뒀다.", p.x, p.y)
        return True

    # ── 물 긷기와 물 주기 ──
    def _cmd_draw(self, p, msg):
        """빈 토기에 물을 긷는다: 강가에서, 또는 물이 든 물독 곁에서."""
        if not p.has("토기"):
            return p.say("물을 담을 빈 토기가 없다.")
        jar = self._struct_near(p, msg.get("id"), 3.5) if msg.get("id") is not None else None
        if jar and jar.kind == "우물":   # 우물: 마르지 않고, 겨울에도 얼지 않는다
            p.well_draws = getattr(p, "well_draws", 0) + 1
            self.well_used(jar, p)
        elif jar and jar.kind == "수도":   # 수도 (sudo.py)
            if not self.tap_draw(p, jar):
                return False
        elif jar and jar.kind == "물독":
            if jar.inv.get("물", 0) < B["farm.pot_water"]:
                return p.say("물독이 거의 비었다. 비를 기다리거나 강물을 길어 채우자.")
            jar.inv["물"] = round(jar.inv["물"] - B["farm.pot_water"], 1)
            self.structs_changed = True
        elif not self.near_river(p.x, p.y):
            return p.say("강가에서 물을 길을 수 있다.")
        p.take("토기")
        p.add("물 토기")
        more = self.mulji_draw(p, jar)   # 물지게 (mulji.py)
        p.out.append({"k": "got", "m": f"+물 토기 {1 + more}" if more else "+물 토기", "item": "물 토기"})
        if jar and jar.kind == "수도":
            p.say("꼭지를 비트니 콸콸- 맑은 물이 토기에 가득 찼다." + (" 한겨울에도 집 앞에서 물을 받는다." if self.season == "겨울" else ""), "good")
        else:
            p.say(f"물지게에 토기 {1 + more}개를 걸어 물을 가득 길었다. 마른 밭에 부어 주자." if more else "토기에 물을 가득 길었다. 마른 밭에 부어 주자.", "good")
        return True

    def _cmd_water(self, p, msg):
        """물 토기를 밭에 붓거나 물독에 채운다. 남의 밭에 물을 줘도 된다 (이웃 돕기)."""
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind not in ("밭", "물독"):
            return p.say("밭이나 물독 곁에서 부을 수 있다.")
        if not p.has("물 토기"):
            return p.say("물 토기가 없다. 빈 토기를 들고 강가에서 길어 오자.")
        p.take("물 토기")
        p.add("토기")
        if s.kind == "물독":
            s.inv["물"] = round(min(B["farm.jar_cap"], s.inv.get("물", 0) + B["farm.pot_water"]), 1)
            p.say(f"물독에 물을 부었다 ({int(s.inv['물'])}/{int(B['farm.jar_cap'])}).", "good")
        else:
            s.inv["물"] = round(min(100.0, water(s) + B["farm.pot_water"] * 1.5 * self.bagaji_k(p)), 1)   # 바가지로 고루 퍼 주면 더 (jebi.py)
            s.inv["마름"] = 0
            p.waterings = getattr(p, "waterings", 0) + 1
            p.say(f"밭에 물을 듬뿍 주었다. 흙이 촉촉해졌다 (물기 {int(s.inv['물'])}).", "good")
            if s.owner != p.id:
                o = self.people.get(s.owner)
                if o and o.active:
                    o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 내 밭에 물을 주었다."})
        self.structs_changed = True
        return True

    # ── 시간이 흐르며: 마르기, 비, 물독, 자라기, 토끼 ──
    def _step_farming(self, dt):
        self._farm_acc += dt
        if self._farm_acc < 5.0:
            return
        step, self._farm_acc = self._farm_acc, 0.0
        mins = step / 60.0
        self._step_spoil(mins)
        wet = self.weather in ("rain", "storm")
        winter = self.season == "겨울"
        dry = B["farm.dry_per_min"] * (B["farm.summer_dry"] if self.season == "여름" else 1.0) * mins
        if winter:
            dry *= 0.2
        elif self.dark > 0.5:   # 밤엔 해가 없어 덜 마른다
            dry *= 0.5
        for j in self.jars():   # 물독: 빗물을 받는다
            if wet and not winter and j.inv.get("물", 0) < B["farm.jar_cap"]:
                before = int(j.inv.get("물", 0)) // 10
                j.inv["물"] = round(min(B["farm.jar_cap"], j.inv.get("물", 0) + B["farm.jar_rain"] * mins), 1)
                if int(j.inv["물"]) // 10 != before:
                    self.structs_changed = True
        if self.flood > 0.5:
            self.ditch_flood()
        self.ditch_relink()
        winter_all = winter
        for s in self.fields():
            crop, n = planted(s)
            winter = winter_all and not s.inv.get("온실")   # 유리 온실 밭은 겨울에도 자란다 (onsil.py)
            w0 = water(s)
            w = min(100.0, w0 + B["farm.rain_water"] * mins) if wet else max(0.0, w0 - dry)
            if s.kind == "논" and s.inv.get("물꼬") and not winter:   # 트인 물꼬로 강물이 늘 들어온다
                w = 100.0
            if s.kind == "밭":
                w = self.ditch_topup(s, w, winter)   # 도랑 물길이 닿은 밭 (ditch.py)
                w = self.pump_topup(s, w, winter)   # 도는 양수기 곁 밭 (yangsu.py)
                w = self.dbg_topup(s, w, winter)   # 둠벙 (dumbeong.py)
            if w < B["farm.jar_give_below"] and not winter:   # 곁의 물독이 마른 밭에 물을 댄다
                for j in self.jars():
                    if j.inv.get("물", 0) >= 1 and dist(j.x, j.y, s.x, s.y) <= B["farm.jar_range"]:
                        give = min(j.inv["물"], 100.0 - w)
                        j.inv["물"] = round(j.inv["물"] - give, 1)
                        w += give
                        self.structs_changed = True
                        break
            s.inv["물"] = round(w, 1)
            if int(w) // 10 != int(w0) // 10:
                self.structs_changed = True
            if not crop or s.inv.get("자람", 0) >= 100:
                continue
            wk = self.bori_winter_grow(s) if winter else None   # 보리는 겨울에도 자란다 (bori.py)
            if winter and wk is None:
                continue
            grow = 100.0 * step / max(1.0, B["farm.grow_time"])
            if crop == "보리":
                grow /= max(0.1, B["bori.time_mult"])
                grow *= self.bori_grow(s)   # 들뜬 보리는 더디다
                if wk:
                    grow *= wk
            if crop == "콩":
                grow /= max(0.1, B["farm.bean_time_mult"])
            elif crop == "메밀":
                grow /= max(0.1, B["memil.time_mult"])   # 메밀은 빨리 여문다 (memil.py)
            elif crop == "옥수수씨":
                grow /= max(0.1, B["oksusu.time_mult"])   # 옥수수 (oksusu.py)
            elif crop == "고구마":
                grow /= max(0.1, B["gg.time_mult"])   # 고구마 (goguma.py)
            elif crop == "감자":
                grow /= max(0.1, B["gamja.time_mult"])   # 감자 (gamja.py)
            elif crop == "들깨":
                grow /= max(0.1, B["deul.time_mult"])   # 들깨 (deulkkae.py)
            elif crop == "무씨":
                grow /= max(0.1, B["mu.time_mult"])   # 무 (mu.py)
            elif crop == "볍씨":
                grow /= max(0.1, B["farm.rice_time_mult"])
                if w < B["farm.paddy_wet"]:   # 벼는 물에 잠겨야 자란다
                    grow *= B["farm.thirsty_mult"]
            grow *= self.hail_cover_grow(s)
            grow *= self.mole_grow(s)   # 두더지 (dudeoji.py)
            grow *= self.aphid_grow(s)   # 진딧물 (mudang.py)
            grow *= self.kim_grow(s)   # 김 (kimmae.py)
            grow *= self.gkb_grow(s)   # 개구리밥 (gaeguribap.py)
            grow *= self.srr_grow(s)   # 써레질 (sseore.py)
            grow *= self.chuk_grow(s)   # 측우기 (chukugi.py)
            grow *= self.her_grow(s)   # 왜가리 풍년 (waegari.py)
            grow *= self.nab_grow(s)   # 나비 꽃가루 (nabi.py)
            grow *= self.dbg_grow(s)   # 둠벙 개구리 (dumbeong.py)
            grow *= self.tgj_grow(s)   # 땅강아지 (ttanggangaji.py)
            if winter_all and s.inv.get("온실"):
                grow *= B["onsil.winter_grow"]
            if wet:
                grow *= B["farm.rain_mult"]
            if w <= 0 and not (wk and crop == "보리"):   # 겨울 보리는 눈 녹은 물로 버틴다
                grow = 0.0
                self._field_wilt(s, step)
                if not planted(s)[0]:
                    continue
            elif w < B["farm.thirsty"]:
                grow *= B["farm.thirsty_mult"]
                s.inv["마름"] = 0
            else:
                s.inv["마름"] = 0
            before = int(s.inv.get("자람", 0))
            s.inv["자람"] = round(min(100.0, s.inv.get("자람", 0) + grow), 2)
            if int(s.inv["자람"]) // 5 != before // 5 or s.inv["자람"] >= 100:
                s.inv["자람"] = round(s.inv["자람"], 1)
                self.structs_changed = True
                if s.inv["자람"] >= 100:
                    self.mjg_ripe(s, crop)   # 망종 (mangjong.py)
                    o = self.people.get(s.owner)
                    if o and o.active:
                        what = "콩 꼬투리가 통통하게 여물었다" if crop == "콩" else "보리 이삭이 누렇게 고개를 숙였다" if crop == "보리" else "논의 벼가 고개를 숙였다" if crop == "볍씨" else "조가 누렇게 여물었다"
                        o.out.append({"k": "good", "m": f"밭의 {what}! 밭 곁에서 거두자."})
            self._field_pests(s, step)
            if planted(s)[0]:
                self.mole_roll(s, step)
                self.aphid_roll(s, step)   # 진딧물 (mudang.py)
                self.tgj_roll(s, step)   # 땅강아지 (ttanggangaji.py)
            if planted(s)[0]:
                self.kim_roll(s, step)
                self.gkb_roll(s, step)   # 개구리밥 (gaeguribap.py)

    def first_frost(self):
        """겨울이 오면 첫서리: 덜 여문 밭은 얼어 죽는다 (다 여문 것은 남는다). 가을걷이를 서두르게."""
        lost = {}
        for s in self.fields():
            crop, n = planted(s)
            if crop and crop != "보리" and s.inv.get("자람", 0) < 100 and not s.inv.get("온실"):   # 보리는 겨울을 난다 (bori.py)
                self._clear_field(s)
                self.structs_changed = True
                lost[s.owner] = lost.get(s.owner, 0) + n
        for pid, n in lost.items():
            o = self.people.get(pid)
            if o and o.active:
                o.out.append({"k": "warn", "m": f"된서리가 내렸다. 덜 여문 밭의 포기 {n}개가 얼어 죽었다... 다음 가을엔 서리 전에 거두자."})

    def _step_spoil(self, mins):
        """생고기는 상한다: 가방 속(몸이 따뜻하다)은 빨리, 창고는 덜. 여름에 가장 빠르고 겨울엔 얼어서 멀쩡하다.
        불에 말린 육포, 구운 고기, 곡식은 상하지 않는다."""
        mult = {"여름": 1.0, "가을": 0.5, "봄": 0.5}.get(self.season, 0.0)
        rate = B["food.meat_rot"] * mult * mins
        if rate <= 0:
            return
        tip = {"생고기": "불에 말려 육포로 만들면 오래 간다.", "물고기": "불에 구워 먹자."}
        for raw in ("생고기", "물고기"):
            for p in self.people.values():
                n = p.inv.get(raw, 0)
                if n and not p.bot and 0 <= self.t - getattr(p, "born", -1e18) < B["food.rot_newbie_days"] * (B["time.day_len"] + B["time.night_len"]):
                    continue   # 재미 시험: 처음 온 사람이 첫날 잡은 토끼 고기가 2분 만에 상했다 (육포는 한참 뒤에 배운다) → 첫날은 안 상한다
                if n and p.alive and self.rng.random() < rate * n:
                    p.take(raw)
                    if p.active:
                        p.say(f"가방 속 {raw} 하나가 상해 버렸다. {tip[raw]}", "warn")
            for s in self.structs.values():
                n = s.inv.get(raw, 0) if struct_role(s.kind) == "store" else 0
                if n and self.rng.random() < rate * n * B["food.store_rot_mult"]:
                    s.inv[raw] = n - 1
                    if s.inv[raw] <= 0:
                        del s.inv[raw]
                    self.structs_changed = True
                    o = self.people.get(s.owner)
                    if o and o.active:
                        o.out.append({"k": "warn", "m": f"창고의 {raw} 하나가 상했다. " + ("말려서 육포로 쌓아 두자." if raw == "생고기" else "겨울이 아니면 물고기는 금방 상한다.")})

    def _field_wilt(self, s, step):
        """물기가 바닥난 채 오래 두면 포기가 하나씩 시든다."""
        s.inv["마름"] = s.inv.get("마름", 0) + step
        o = self.people.get(s.owner)
        if s.inv["마름"] < B["farm.wilt_time"]:
            if s.inv["마름"] - step < B["farm.wilt_time"] / 2 <= s.inv["마름"] and o and o.active:
                o.out.append({"k": "warn", "m": "밭이 바싹 말라 싹이 축 늘어졌다! 물을 주자."})
            return
        s.inv["마름"] = 0
        crop, n = planted(s)
        s.inv[crop] = n - 1
        self.structs_changed = True
        if n - 1 <= 0:
            self._clear_field(s)
            if o and o.active:
                o.out.append({"k": "warn", "m": "밭의 싹이 모두 말라 죽었다... 한여름엔 물을 대야 한다."})
        elif o and o.active:
            o.out.append({"k": "warn", "m": f"가뭄에 밭의 포기 하나가 말라 죽었다 (남은 포기 {n - 1}). 물을 주자!"})

    def _field_pests(self, s, step):
        """울타리 밖 밭의 싹은 토끼가 갉아먹는다. 사람이 곁에 있으면 오지 않는다."""
        if self.in_fence(s.x, s.y) or self.tjj_hedge(s) or s.inv.get("자람", 0) < 10 or s.kind == "논":   # 물 찬 논엔 토끼가 들어가지 않는다. 탱자 울타리 (tangja.py)
            return
        if any(p.active and dist(p.x, p.y, s.x, s.y) < B["farm.guard_range"] for p in self.people.values()):
            return
        r = B["farm.pest_range"]
        for a in self.animals.values():
            if a.kind != "rabbit":
                continue
            d = dist(a.x, a.y, s.x, s.y)
            if d > r:
                continue
            if d > 2.0 and self.t >= a.flee_until:   # 싹 냄새를 맡고 밭으로 온다
                a.wander = (s.x + self.rng.uniform(-1.5, 1.5), s.y + self.rng.uniform(-1.5, 1.5))
                continue
            if self.rng.random() < B["farm.pest_chance"] * step / 60.0 * self.scarecrow_rabbit(s):   # 허수아비 곁엔 토끼도 덜 온다
                if self.ef_guard(s, "토끼"):   # 전기 울타리 (jeongi.py): 파직! 달아난다
                    a.flee_until = self.t + 30.0
                    a.wander = (a.x + (a.x - s.x) * 4 + self.rng.uniform(-3, 3), a.y + (a.y - s.y) * 4 + self.rng.uniform(-3, 3))
                    return
                crop, n = planted(s)
                s.inv[crop] = n - 1
                self.structs_changed = True
                o = self.people.get(s.owner)
                if n - 1 <= 0:
                    self._clear_field(s)
                    if o and o.active:
                        o.out.append({"k": "warn", "m": "토끼가 밭의 싹을 모두 갉아먹었다... 울타리를 두르거나 곁을 지키자."})
                elif o and o.active:
                    o.out.append({"k": "warn", "m": f"토끼가 밭의 싹을 갉아먹는다! (남은 포기 {n - 1})"})
                return
