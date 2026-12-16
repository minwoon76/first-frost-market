"""장별 자동 플레이 시험용 세계 저장 파일을 만든다 (로컬 서버 SEONSA_SAVE 로 켠다).

쓰기: python3 seonsa/dev/play/prep.py OUT.json
환경변수
  DAY=7        시작 날 (6일마다 계절: 1~6 여름, 7~12 가을, 13~18 겨울, 19~24 봄)
  TOD=0.15     하루 중 때 (0=해 뜰 녘, 0.6쯤 해질녘)
  INV='{"씨앗":6}'   시험하는 사람(TESTTOK, 요리사) 가방에 더할 것
  KNOWS='돌괭이,토기'   아는 발명
  FIELD='[{"씨앗":4,"자람":80}]'  집 곁에 둘 밭들의 짐 (빈 밭은 {})
  STORE='{"열매":10}'   창고 짐
  ATTR='{"iron_made":1}'  시험하는 사람 기록 값
  ROOF=20      집 지붕 (이엉 잇기)
  SNOW=80      집 지붕에 쌓인 눈 (폭설)
  BOTS=1       주민을 미리 집 곁에
  PLAGUE=1     주민 하나가 돌림병 (집 곁)
  NOSTRUCT=1   집·창고·밭·불 없이
  NOHOME=1     집·창고·밭 없이 (불 자리는 둔다)
  DOG=1        길든 개 한 마리를 곁에
  GRAVE=1      집 곁에 먼저 간 사람의 무덤
  HURT=1       다친 주민 하나를 집 곁에
  HOME_KIND=나무집  집 종류 (기본 흙집)
  LOCUST=1     집 곁 밭으로 메뚜기 떼
  HWANGSA=600  황사가 그 초만큼 머문다
  FOG=600  안개가 그 초만큼 머문다
  CAT=1        창고 곁에 들고양이
  DOKKAEBI=1   (밤에) 도깨비불이 곁에 (홀리지 않는 것)
  NEWBOT=1     첫 주민을 갓 온 사람으로 (BOTS=1과 함께, 271장 마중)
  THIEF=1      수배된 떠돌이 도둑 하나를 집 곁에 (BOTS=1과 함께)
  EXTRA='[{"kind":"가마","dx":-6,"dy":-4},{"kind":"다리","dy":0,"river":1}]'   더 지어 둘 것 (river=1 이면 강 한가운데)
  GRUDGE=3     첫 주민이 시험하는 사람에게 앙금 (289장 화해)
  OTHER_FIELD='{"dx":-30,"dy":-4,"inv":{"콩":6,"자람":80}}'   첫 주민(BOTS=1) 것인 밭 하나 (282장 콩서리)
"""
import json
import os
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2]))
os.environ.setdefault("SEONSA_BALANCE", "")
import world as W  # noqa: E402
from game.entities import Struct, Fire  # noqa: E402

out = sys.argv[1]
w = W.World(int(os.environ.get("SEONSA_SEED", "20261126")))
p = w.create_person("시험", "요리사", token="TESTTOK")
w.next_train = w.t
for _ in range(50):
    w.step()
    if not p.waiting_train:
        break
day = int(os.environ.get("DAY", "1"))
w.t = (day - 1) * W.CYCLE + W.CYCLE * float(os.environ.get("TOD", "0.15"))
w.next_train = w.t + 30
p.hunger, p.warmth = 90.0, 90.0
p.inv.update(json.loads(os.environ.get("INV", "{}")))
for k, v in json.loads(os.environ.get("ATTR", "{}")).items():   # ATTR='{"iron_made":1}': 기록 값
    setattr(p, k, set(v) if k in ("mastered", "knows") else v)   # ATTR='{"mastered":["손전등"]}': 손에 익힌 발명
for k in filter(None, os.environ.get("KNOWS", "돌괭이,토기").split(",")):
    p.knows.add(k)
    p.mastered.add(k)
hx, hy = W.CAMP[0] + 22, W.CAMP[1] + 6
p.x, p.y = hx + 2, hy + 3
if os.environ.get("NOSTRUCT") != "1":
    def put(kind, x, y, inv=None):
        s = Struct(w.nid(), kind, x, y, p.id)
        s.inv = dict(inv or {})
        w.structs[s.id] = s
        return s
    home = put(os.environ.get("HOME_KIND", "흙집"), hx, hy)
    if os.environ.get("SNOW"):   # SNOW=80: 지붕에 쌓인 눈
        home.inv["눈"] = float(os.environ["SNOW"])
    if os.environ.get("ROOF"):   # ROOF=20: 삭은 지붕
        home.inv["지붕"] = float(os.environ["ROOF"])
    put("창고", hx - 5, hy + 1, json.loads(os.environ.get("STORE", "{}")))
    for i, fd in enumerate(json.loads(os.environ.get("FIELD", "[{}]"))):
        put("밭", hx + 5 + i * 5, hy + 1, fd)
    f = Fire(w.nid(), hx, hy + 6, p.id)
    f.lit, f.fuel, f.pile = True, 900, {"장작": 6}
    w.fires[f.id] = f
    if os.environ.get("FIRE_LOW"):   # FIRE_LOW=300: 집 곁 불이 사위어 간다 (장작더미도 비었다)
        f.fuel, f.pile = float(os.environ["FIRE_LOW"]), {}
    if os.environ.get("FIRE_FAR"):   # FIRE_FAR=26: 타는 불이 집에서 그만큼 떨어져 있다
        f.x = hx + float(os.environ["FIRE_FAR"])
    if os.environ.get("FIRE_OUT"):   # FIRE_OUT=1: 집 곁 불이 다 타서 꺼졌다 (땔감도 없다)
        f.lit, f.fuel, f.pile = False, 0, {}
        if os.environ["FIRE_OUT"] == "far":   # 꺼진 불이 어둠 건너 20m
            f.x = hx + 20
    if os.environ.get("FIRE_UNLIT"):   # FIRE_UNLIT=1: 꺼진 불 자리 하나 더 (땔감은 있다)
        f2 = Fire(w.nid(), hx + 14, hy + 6, p.id)
        f2.fuel = 60
        w.fires[f2.id] = f2
    if os.environ.get("VILLAGE"):   # VILLAGE=1: 집 곁에 마을 깃발, 시험하는 사람이 세운 마을 (424장 이장 선거)
        fl = put("마을 깃발", hx - 8, hy - 6, None)
        w.villages[fl.id] = {"id": fl.id, "name": "시험 마을", "founder": p.id, "founder_name": p.name, "members": {p.id}, "banned": set(), "x": fl.x, "y": fl.y, "day": w.day_no}
        fl.village, p.village = fl.id, fl.id
    for e in json.loads(os.environ.get("EXTRA", "[]")):
        ey = hy + e.get("dy", 0)
        put(e["kind"], W.river_x(ey) if e.get("river") else hx + e.get("dx", 0), ey, e.get("inv"))
if os.environ.get("NOHOME"):   # NOHOME=1: 집·창고·밭 없이 (불 자리만)
    w.structs.clear()
if os.environ.get("POS"):   # POS='10,-8': 집에서 그만큼 떨어진 곳에서 시작
    dx, dy = map(float, os.environ["POS"].split(","))
    p.x, p.y, p.waiting_train = hx + dx, hy + dy, False
if os.environ.get("WILDFIRE"):   # WILDFIRE=3: 사람에게서 가까운 나무 셋이 탄다 (373장 소화기)
    w.weather, w.weather_until = "clear", w.t + 3000
    trees = sorted((r for r in w.res.values() if r.kind == "tree" and r.amt > 0 and math.hypot(r.x - p.x, r.y - p.y) > 12), key=lambda r: math.hypot(r.x - p.x, r.y - p.y))
    for r in trees[:int(os.environ["WILDFIRE"])]:
        w.wildfire_ignite(r)
if os.environ.get("BOTS"):   # BOTS=1: 주민을 미리 만들어 집 곁에 둔다 (VILLAGE 와 함께면 마을 사람)
    from bots import spawn_bots
    spawn_bots(w)
    for i, o in enumerate(o for o in w.people.values() if o.bot and o.bot.role != "thief"):
        o.x, o.y, o.waiting_train = hx - 6 + i * 3, hy + 9, False
        if os.environ.get("NEWBOT") and i == 0:   # NEWBOT=1: 첫 주민을 갓 온 사람으로 (271장 마중)
            o.newcomer_until = w.t + 900.0
    if os.environ.get("KNOWN"):   # KNOWN=1: 주민 이름을 다 안다 (330장 편지)
        p.known.update(o.id for o in w.people.values() if o.bot and o.bot.role != "thief")
if os.environ.get("GRUDGE"):   # GRUDGE=3: 첫 주민의 앙금 (289장 화해)
    o = next(o for o in w.people.values() if o.bot and o.bot.role != "thief")
    o.bot.memory_bad[p.id] = int(os.environ["GRUDGE"])
if os.environ.get("OTHER_FIELD"):   # OTHER_FIELD: 남(첫 주민)의 밭 (282장 콩서리)
    e = json.loads(os.environ["OTHER_FIELD"])
    o = next(o for o in w.people.values() if o is not p)
    s = Struct(w.nid(), "밭", hx + e.get("dx", 0), hy + e.get("dy", 0), o.id)
    s.inv = dict(e.get("inv") or {})
    w.structs[s.id] = s
if os.environ.get("VILLAGE"):   # VILLAGE=1: 집에 마을을 세우고 지금 있는 주민을 모두 마을 사람으로
    vid = w.nid()
    w.villages[vid] = {"id": vid, "name": "시험마을", "founder": p.id, "founder_name": p.name, "members": {p.id}, "banned": set(), "x": hx, "y": hy, "day": w.day_no}
    p.village = vid
    for o in w.people.values():
        if o is not p:
            w.villages[vid]["members"].add(o.id)
            o.village = vid
if os.environ.get("DOG"):   # DOG=1: 길든 개 한 마리를 곁에
    from game.systems.dogs import Dog
    d = Dog(w.nid(), p.x + 2, p.y)
    d.owner, d.trust, d.fed_at, d.name = p.id, 100.0, w.t, "누렁이"
    w.dogs[d.id] = d
if os.environ.get("HURT"):   # HURT=1: 주민 하나가 다쳐 집 곁에 (침술)
    from bots import spawn_bots
    if not any(o.bot for o in w.people.values()):
        spawn_bots(w)
    o = next(o for o in w.people.values() if o.bot and o.bot.role != "thief")
    o.hp, o.x, o.y, o.waiting_train = 45.0, hx + 4, hy + 5, False
if os.environ.get("GRAVE"):   # GRAVE=1: 집 곁에 먼저 간 사람의 무덤 (풀이 덮였다)
    from game.entities import Grave
    o = w.create_person("먼저 간 이", "농부")
    o.x, o.y, o.born = hx - 8, hy + 10, 0.0
    o.knows = set()
    gr = Grave(w.nid(), o, "추위", 0.0)
    gr.inv = {}
    w.graves[gr.id] = gr
    del w.people[o.id]
if os.environ.get("LOCUST"):   # LOCUST=1: 집 곁 밭으로 메뚜기 떼가 온다
    w._locust_day = w.day_no
    fl = next(s for s in w.structs.values() if s.kind == "밭")
    if not fl.inv.get("씨앗") and not fl.inv.get("콩"):
        fl.inv.update({"씨앗": 6, "자람": 40})
    w._locust_spawn(force=fl)
w.weather, w.weather_until = os.environ.get("WEATHER", "clear"), w.t + float(os.environ.get("WEATHER_SECS", 3000))   # WEATHER=rain: 비 오는 날 시험
if os.environ.get("THIEF"):   # THIEF=1: 장작을 훔치다 들킨 떠돌이 도둑
    th = next((q for q in w.people.values() if q.bot and q.bot.role == "thief"), None)
    if th:
        hm = next(s for s in w.structs.values() if s.kind in ("흙집", "움막", "풀 천막", "나무집"))
        th.x, th.y, th.waiting_train = hm.x + 8, hm.y + 3, False
        th.inv["장작"] = th.inv.get("장작", 0) + 2
        w.rope_mark(th, "장작", True)
        w.rope_mark(th, "장작", True)
if os.environ.get("DOKKAEBI"):   # DOKKAEBI=1: 도깨비불 (TOD=0.7 과 함께)
    w.dk_spawn(p)
    w.wisps[p.id]["trick"] = False
if os.environ.get("JIJIN"):   # JIJIN=초: 그 초 뒤 지진 (사람은 집 안에서 시작)
    w.init_jijin()
    w.quake_start(float(os.environ["JIJIN"]))
    p.x, p.y = hx, hy + 1
if os.environ.get("TAEPUNG"):   # TAEPUNG=초: 그 초 뒤 태풍 (징조부터)
    w.init_taepung()
    w.taepung_at = w.t + float(os.environ["TAEPUNG"])
if os.environ.get("CAT"):   # CAT=1: 창고 곁에 들고양이
    st = next(s for s in w.structs.values() if s.kind == "창고")
    w.cat_spawn(st)
if os.environ.get("HEAT"):   # HEAT=초: 불볕더위가 와 있다 (날씨는 맑게)
    w.heat_until = w.t + float(os.environ["HEAT"])
    w.weather = "clear"
if os.environ.get("GGOT"):   # GGOT=초: 꽃샘추위가 와 있다 (봄 DAY 와 함께)
    w.ggot_until = w.t + float(os.environ["GGOT"])
if os.environ.get("FOG"):   # FOG=초: 안개가 끼어 있다 (날씨는 맑게)
    w.fog_until = w.t + float(os.environ["FOG"])
    w.weather = "clear"
if os.environ.get("HWANGSA"):   # HWANGSA=초: 황사가 와 있다
    w.hwangsa_until = w.t + float(os.environ["HWANGSA"])
if os.environ.get("PLAGUE"):   # PLAGUE=1: 주민 하나가 돌림병 (집 곁으로 데려온다)
    from bots import spawn_bots
    if not any(o.bot for o in w.people.values()):
        spawn_bots(w)
    for o in [o for o in w.people.values() if o.bot and o.bot.role != "thief"][:int(os.environ.get("PLAGUE"))]:
        o.ill = ""
        w.fall_ill(o, "돌림병", 900)
        o.x, o.y = hx + 5, hy + 4
        o.waiting_train = False
    w._plague_day = w.day_no
if os.environ.get("WILDFIRE"):   # WILDFIRE=1: 집 곁 숲에 산불 (가문 날)
    w.last_rain = w.t - 99999
    tr = sorted((r for r in w.res.values() if r.kind == "tree" and r.amt > 0 and 10 < W.dist(r.x, r.y, hx, hy) < 40), key=lambda r: W.dist(r.x, r.y, hx, hy))
    for r in tr[:int(os.environ.get("WILDFIRE"))]:
        w.wildfire_ignite(r)
newbot_t = {o.id: o.newcomer_until for o in w.people.values() if os.environ.get("NEWBOT") and o.bot and getattr(o, "newcomer_until", 0) > w.t}
for o in w.people.values():   # 시험 세상 사람은 먼저 와 살던 사람 (271장 마중). NEWBOT 하나만 갓 온 사람
    o.newcomer_until = newbot_t.get(o.id, 0.0)
    o.majung_seen = True
w.save(out)
print("saved", out, "day", w.day_no, "season", w.season, "person", p.id)
