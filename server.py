"""Local multiplayer test server for First Frost Market."""
import ipaddress
import json
import os
import secrets
import sqlite3
import sys
import tempfile
import time
import webbrowser
from collections import deque
from contextlib import closing
from functools import lru_cache
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DB = os.environ.get("FROST_DB", str(ROOT / "village.sqlite3"))
PLACES = {"집": (0, 0), "숲": (1, 0), "물가": (2, 0), "모닥불": (1, 1), "장터": (2, 1),
          "가죽집": (3, 0), "재봉 작업대": (3, 1), "산길 어귀": (4, 0), "능선": (5, 0),
          "밤나무 골짜기": (5, 1), "산속 쉼터": (6, 0),
          "갈대 둑": (1, 2), "갯벌": (1, 3), "곡식밭": (0, 1), "산기슭 고목": (6, 1),
          "서쪽 오솔길": (-1, 0), "소나무 숲": (-2, 0), "서쪽 바람막이": (-2, 1), "마른 가지터": (-3, 1), "서쪽 돌길": (-3, 0), "바람 고개": (-4, 0),
          "돌굴 쉼터": (-5, 0), "바위 내리막": (-5, 1), "골짜기 샛길": (-4, 1),
          "북쪽 강둑": (2, -1), "진흙터": (2, -2), "가마": (3, -1), "목공 작업대": (-1, 1), "공동 창고": (2, 2),
          "북쪽 강다리": (3, -2), "언덕 마을": (3, -3), "언덕 향풀밭": (3, -4), "언덕 교역소": (4, -3),
          "고지대 돌계단": (5, -3), "서리 전망대": (6, -3),
          "고지대 굽잇길": (5, -4), "고지대 쉼터": (6, -4),
          "얼음 골짜기 어귀": (7, -4), "얼음 협곡": (8, -4),
          "눈길 우회로": (7, -5), "얼음 골짜기 쉼터": (8, -5), "눈그늘 열매터": (9, -5),
          "해빙 물길": (10, -5), "돌여울 둔덕": (11, -5), "물길 바람막이": (10, -6), "자갈 물굽이": (12, -5), "오리나무 둔치": (13, -5),
          "동쪽 바위 쉼터": (14, -5), "동쪽 샘터": (15, -5),
          "자작나무 귀환길": (14, -6), "동쪽 자작나무 숲": (15, -6),
          "동쪽 돌턱": (15, -7), "돌턱 내리막": (14, -7),
          "동쪽 고갯마루": (14, -4), "동쪽 돌담 쉼터": (14, -3), "돌담 잔가지터": (15, -3), "동쪽 서리 덤불": (16, -3),
          "돌담 바람길": (13, -3), "눈바람 전망턱": (12, -3),
          "눈골 오솔길": (11, -3), "눈골 바람막이": (10, -3), "눈골 산밤터": (9, -3),
          "눈골 돌계단": (10, -2), "북쪽 눈골 쉼터": (10, -1),
          "눈골 소나무터": (11, -1),
          "해안 둑": (2, 3), "소금 웅덩이": (2, 4), "해안 쉼터": (3, 3), "해안 교역소": (4, 3)}
ADJACENT = {
    place: tuple(other for other, (ox, oy) in PLACES.items() if abs(x-ox) + abs(y-oy) == 1)
    for place, (x, y) in PLACES.items()
}
THAW_HARVEST_SITES = {"돌여울 둔덕", "오리나무 둔치"}
EASTERN_HARVEST_RETREATS = {
    "동쪽 샘터": "동쪽 바위 쉼터",
    "동쪽 자작나무 숲": "동쪽 바위 쉼터",
    "동쪽 돌턱": "동쪽 바위 쉼터",
    "돌담 잔가지터": "동쪽 돌담 쉼터",
    "동쪽 서리 덤불": "동쪽 돌담 쉼터",
    "눈바람 전망턱": "동쪽 돌담 쉼터",
    "눈골 산밤터": "눈골 바람막이",
    "눈골 소나무터": "북쪽 눈골 쉼터",
}
THAW_INTERIOR = THAW_HARVEST_SITES | EASTERN_HARVEST_RETREATS.keys() | {"해빙 물길", "물길 바람막이", "자갈 물굽이", "동쪽 바위 쉼터",
                                    "자작나무 귀환길", "돌턱 내리막",
                                    "동쪽 고갯마루", "동쪽 돌담 쉼터", "돌담 바람길",
                                    "눈골 오솔길", "눈골 바람막이", "눈골 돌계단", "북쪽 눈골 쉼터"}
ICE_VALLEY = THAW_INTERIOR | {"얼음 골짜기 어귀", "얼음 협곡", "눈길 우회로", "얼음 골짜기 쉼터", "눈그늘 열매터"}
MOUNTAIN = ICE_VALLEY | {"산길 어귀", "능선", "밤나무 골짜기", "산속 쉼터", "산기슭 고목", "바람 고개", "돌굴 쉼터", "바위 내리막",
            "고지대 돌계단", "서리 전망대", "고지대 굽잇길", "고지대 쉼터"}
LOWLAND = {"갈대 둑", "갯벌", "북쪽 강둑", "진흙터", "북쪽 강다리", "해안 둑", "소금 웅덩이", "해안 쉼터"}
WEST_WOODS = {"서쪽 오솔길", "소나무 숲", "서쪽 바람막이", "마른 가지터", "서쪽 돌길", "바람 고개", "돌굴 쉼터", "바위 내리막", "골짜기 샛길"}
HIGHLANDS = {"언덕 교역소", "고지대 돌계단", "서리 전망대", "고지대 굽잇길", "고지대 쉼터"}
SHELTERS = {"집", "모닥불", "산속 쉼터", "언덕 마을", "해안 쉼터", "서쪽 바람막이", "돌굴 쉼터", "고지대 쉼터", "얼음 골짜기 쉼터", "물길 바람막이", "동쪽 바위 쉼터", "동쪽 돌담 쉼터", "눈골 바람막이", "북쪽 눈골 쉼터"}
RESOURCES = {"숲": "나무", "물가": "생선", "가죽집": "가죽", "밤나무 골짜기": "산밤", "갯벌": "조개", "곡식밭": "곡식", "산기슭 고목": "나무", "소나무 숲": "송진", "진흙터": "점토", "언덕 향풀밭": "향풀", "소금 웅덩이": "소금", "마른 가지터": "나무", "바람 고개": "부싯돌", "서리 전망대": "서리 열매", "눈길 우회로": "나무", "얼음 협곡": "부싯돌", "눈그늘 열매터": "서리 열매", "돌여울 둔덕": "점토", "오리나무 둔치": "나무", "동쪽 샘터": "생선", "동쪽 자작나무 숲": "나무", "동쪽 돌턱": "부싯돌", "돌담 잔가지터": "나무", "동쪽 서리 덤불": "서리 열매", "눈바람 전망턱": "나무", "눈골 산밤터": "산밤", "눈골 소나무터": "송진"}
RESOURCE_CAPACITY = {"숲": 8, "물가": 8, "가죽집": 8, "밤나무 골짜기": 2, "갯벌": 4, "곡식밭": 6, "산기슭 고목": 2, "소나무 숲": 3, "진흙터": 4, "언덕 향풀밭": 3, "소금 웅덩이": 3, "마른 가지터": 3, "바람 고개": 3, "서리 전망대": 2, "눈길 우회로": 2, "얼음 협곡": 2, "눈그늘 열매터": 2, "돌여울 둔덕": 2, "오리나무 둔치": 2, "동쪽 샘터": 3, "동쪽 자작나무 숲": 2, "동쪽 돌턱": 2, "돌담 잔가지터": 2, "동쪽 서리 덤불": 2, "눈바람 전망턱": 2, "눈골 산밤터": 2, "눈골 소나무터": 2}
REGROW_SECONDS = 30
RESOURCE_REGROW_SECONDS = {"산기슭 고목": 90, "소나무 숲": 60, "진흙터": 45, "언덕 향풀밭": 45, "소금 웅덩이": 60, "마른 가지터": 75, "바람 고개": 90, "서리 전망대": 120, "눈길 우회로": 90, "얼음 협곡": 150, "눈그늘 열매터": 150, "돌여울 둔덕": 120, "오리나무 둔치": 90, "동쪽 샘터": 120, "동쪽 자작나무 숲": 120, "동쪽 돌턱": 150, "돌담 잔가지터": 105, "동쪽 서리 덤불": 135, "눈바람 전망턱": 150, "눈골 산밤터": 165, "눈골 소나무터": 180}
TRADE_POSTS = ("장터", "언덕 교역소", "해안 교역소")
HISTORY_PAGE_SIZE = 20
REPAIR_PAGE_SIZE = 20
REPAIR_REWARD_MAX = 5
BOARD_CATEGORIES = ("교역", "공동 작업")
BOARD_DEFAULT_SLOTS = 3
BOARD_MAX_SLOTS = 8
SHELTER_GOAL = "산속 쉼터 땔감"
SHELTER_GOAL_WOOD = 4
SHELTER_WOOD_CAPACITY = 12
BOARD_REPORT_REASONS = ("도배", "괴롭힘", "부적절한 내용")
WAREHOUSE_ITEM_CAPACITY = 40
WAREHOUSE_TRANSFER_MAX = 10
BASKET_RESOURCES = {"산밤", "조개", "곡식", "송진", "점토", "향풀"}
BASKET_WOOD_SITES = {"산기슭 고목", "마른 가지터", "오리나무 둔치"}
BASKET_CAPACITY = 2
EXPEDITION_SITES = BASKET_WOOD_SITES | {"밤나무 골짜기", "갯벌", "소나무 숲", "언덕 향풀밭", "소금 웅덩이", "바람 고개"}
EXPEDITION_CAPACITY = 3
MEAL_CAPACITY = 12
MEAL_CONTRIBUTIONS = {"마을 스튜": 2, "토기 스튜": 3}
MEAL_HUNGER_RECOVERY = 30
FIREWOOD_CAPACITY = 6
EMBER_KIT_RECOVERY = 20
SHARED_FIRE_RECOVERY = 35
WOOD_WARMTH_RECOVERY = 40
SHARED_FIRE_PLACES = {"모닥불", "서쪽 바람막이", "고지대 쉼터", "얼음 골짜기 쉼터", "물길 바람막이", "동쪽 바위 쉼터", "동쪽 돌담 쉼터", "눈골 바람막이", "북쪽 눈골 쉼터"}
SHARED_FIRE_WEATHER = {"첫서리", "폭설"}
STARTER_GATHER, STARTER_COOK, STARTER_TRADE = 1, 2, 4
WILDLIFE_ROUTES = {
    "산새": (("숲", "소나무 숲", "언덕 향풀밭"), 60, frozenset({"폭설"})),
    "물새": (("물가", "북쪽 강둑", "갯벌"), 45, frozenset({"폭설"})),
    "노루": (("서쪽 오솔길", "소나무 숲", "서쪽 바람막이", "마른 가지터", "서쪽 바람막이", "소나무 숲"),
           90, frozenset({"찬비", "폭설"})),
}
WILDLIFE_SITES = frozenset(site for route, _, _ in WILDLIFE_ROUTES.values() for site in route)
ITEMS = {"나무", "생선", "원정 보존식", "정성 보존식", "가죽", "방한화", "갯벌화", "덧댄 방한화", "산밤", "산밤 보존식", "조개", "조개탕", "곡식", "마을 스튜", "곡식죽", "산밤 조개찜", "송진", "방수 갯벌화", "점토", "토기 냄비", "토기 스튜", "나무 바구니", "가죽 원정 가방", "향풀", "향풀차", "소금", "소금 보존식", "부싯돌", "원정 불씨통", "돌굴 생선구이", "서리 열매", "서리 열매차"}
MATERIALS = ("나무", "생선", "가죽", "산밤", "조개", "곡식", "송진", "점토", "향풀", "소금", "부싯돌", "서리 열매")
QUALITY_ITEMS = {"원정 보존식", "정성 보존식", "갯벌화", "산밤 보존식", "조개탕", "마을 스튜", "곡식죽", "산밤 조개찜", "방수 갯벌화", "토기 냄비", "토기 스튜", "나무 바구니", "가죽 원정 가방", "향풀차", "소금 보존식", "원정 불씨통", "돌굴 생선구이", "서리 열매차"}
POTTERY = {
    "clay_pot": ("토기 냄비", {"점토": 2, "나무": 1}, 0, 80),
    "ember_kit": ("원정 불씨통", {"점토": 1, "부싯돌": 1, "나무": 1}, 0, 80),
}
SEWING = {
    "expedition_pack": ("가죽 원정 가방", {"가죽": 2, "송진": 1}, 2, 85),
    "waterproof": ("방수 갯벌화", {"갯벌화": 1, "송진": 1}, 2, 90),
    "boots": ("방한화", {"가죽": 2}, 0, None),
    "closed": ("갯벌화", {"가죽": 1, "나무": 1}, 0, 55),
    "draining": ("갯벌화", {"가죽": 1, "나무": 1}, 0, 90),
    "lined": ("덧댄 방한화", {"가죽": 2, "방한화": 1}, 3, None),
}
WOODWORK = {"wood_basket": ("나무 바구니", {"나무": 2}, 0, 80)}
STATION_CRAFTS = (
    ("재봉 작업대", "sew_xp", "재봉", SEWING),
    ("가마", "pottery_xp", "도공", POTTERY),
    ("목공 작업대", "woodwork_xp", "목공", WOODWORK),
)
STATION_METHODS = {
    method: (station, field, profession, recipe)
    for station, field, profession, recipes in STATION_CRAFTS
    for method, recipe in recipes.items()
}
FOOD = {"산밤": 20, "생선": 12, "원정 보존식": 35, "정성 보존식": 45, "산밤 보존식": 40, "조개탕": 45, "마을 스튜": 45, "곡식죽": 55, "산밤 조개찜": 60, "토기 스튜": 65, "향풀차": 5, "소금 보존식": 55, "돌굴 생선구이": 42, "서리 열매": 14, "서리 열매차": 20}
WARM_FOOD = {"향풀차": 25, "돌굴 생선구이": 10, "서리 열매차": 22}
RICH_TEA_WARMTH = 35
FOOTWEAR = {"방한화": 3, "덧댄 방한화": 6, "갯벌화": 0, "방수 갯벌화": 0}
FOOTWEAR_REPAIR_MATERIALS = {
    item: {"가죽": 1, "송진": 1} if item == "방수 갯벌화" else {"가죽": 1}
    for item in FOOTWEAR
}
FOOTWEAR_MAX_CONDITION = 100
FOOTWEAR_ROUGH_WEAR = 10
WEATHER_CYCLE = ("가을", "찬비", "첫서리", "폭설")
THAW_PASSAGE_CLOSURES = ("첫서리", "폭설")
TIDE_CYCLE = ("썰물", "밀물")
DAY_SECONDS = 900
TIDE_PHASE_SECONDS = 120
MOVE_HUNGER = 2
WEATHER_COLD = {"가을": 0, "찬비": 2, "첫서리": 5, "폭설": 9}
PHASES = {"weather": (WEATHER_CYCLE, DAY_SECONDS), "tide": (TIDE_CYCLE, TIDE_PHASE_SECONDS)}
HARVEST_RESTRICTIONS = {
    "서리 전망대": ("weather", ("가을", "찬비", "폭설"), None),
    "눈그늘 열매터": ("weather", ("가을", "찬비", "첫서리"), None),
    "돌여울 둔덕": ("weather", THAW_PASSAGE_CLOSURES, None),
    "오리나무 둔치": ("weather", THAW_PASSAGE_CLOSURES, None),
    "동쪽 샘터": ("weather", ("찬비", *THAW_PASSAGE_CLOSURES), "동쪽 샘터는 가을에만 들어갈 수 있습니다."),
    "동쪽 자작나무 숲": ("weather", ("찬비", *THAW_PASSAGE_CLOSURES), "동쪽 자작나무 숲은 가을에만 들어갈 수 있습니다."),
    "동쪽 돌턱": ("weather", ("찬비", *THAW_PASSAGE_CLOSURES), "동쪽 돌턱은 가을에만 들어갈 수 있습니다."),
    "돌담 잔가지터": ("weather", ("가을", "폭설"), "돌담 잔가지터에는 찬비와 첫서리에만 들어갈 수 있습니다."),
    "동쪽 서리 덤불": ("weather", ("가을", "찬비", "폭설"), "동쪽 서리 덤불에는 첫서리에만 들어갈 수 있습니다."),
    "눈바람 전망턱": ("weather", ("가을", "찬비", "첫서리"), None),
    "눈골 산밤터": ("weather", ("가을", "찬비", "첫서리"), "눈골 산밤터에는 폭설에만 들어갈 수 있습니다."),
    "눈골 소나무터": ("weather", ("가을", "찬비", "첫서리"), "눈골 소나무터에는 폭설에만 들어갈 수 있습니다."),
    "바람 고개": ("weather", ("폭설",), "폭설에는 바람 고개에 들어갈 수 없습니다."),
    "얼음 협곡": ("weather", ("폭설",), "폭설에는 얼음 협곡에 들어갈 수 없습니다."),
    "진흙터": ("weather", ("찬비",), "찬비로 물이 불어 진흙터에 들어갈 수 없습니다."),
    "소나무 숲": ("weather", ("폭설",), None),
    "마른 가지터": ("weather", ("가을", "찬비"), None),
    "곡식밭": ("weather", ("첫서리", "폭설"), None),
    "밤나무 골짜기": ("weather", ("폭설",), "폭설로 골짜기에 들어갈 수 없습니다."),
    "언덕 향풀밭": ("weather", ("폭설",), None),
    "갯벌": ("tide", ("밀물",), "밀물에는 갯벌에 들어갈 수 없습니다."),
    "소금 웅덩이": ("tide", ("밀물",), "밀물에는 소금 웅덩이에 들어갈 수 없습니다."),
}

CRAFT_SECONDS = {"frost_berry_tea": 4, "cave_fish": 5, "ember_kit": 6, "expedition_pack": 6, "quick": 2, "slow": 6, "boots": 2, "closed": 2, "draining": 6, "lined": 6, "chestnut": 6, "shell_quick": 2, "shell_simmer": 6, "stew": 2, "porridge": 6, "trail_shell": 6, "waterproof": 6, "clay_pot": 6, "pot_stew": 6, "wood_basket": 6, "hill_tea": 3, "hill_tea_rich": 6, "salt_fish": 6}
COOKING_TOOLS = {"pot_stew": ("토기 냄비",)}
RECIPES = {
    "frost_berry_tea": ("서리 열매차", {"나무": 1, "서리 열매": 1}, 0, 1, 85),
    "cave_fish": ("돌굴 생선구이", {"나무": 1, "생선": 1, "부싯돌": 1}, 0, 1, 85),
    "salt_fish": ("소금 보존식", {"나무": 1, "생선": 1, "소금": 1}, 0, 2, 85),
    "hill_tea": ("향풀차", {"나무": 1, "향풀": 1}, 0, 1, 80),
    "hill_tea_rich": ("향풀차", {"나무": 1, "향풀": 2}, 1, 2, 90),
    "pot_stew": ("토기 스튜", {"나무": 1, "생선": 1, "곡식": 1}, 0, 2, 90),
    "trail_shell": ("산밤 조개찜", {"나무": 1, "산밤": 1, "조개": 1}, 0, 2, 90),
    "porridge": ("곡식죽", {"나무": 1, "곡식": 2}, 3, 2, 85),
    "stew": ("마을 스튜", {"나무": 1, "생선": 1, "곡식": 1}, 0, 1, 65),
    "quick": ("원정 보존식", {"나무": 1, "생선": 1}, 0, 1, 55),
    "slow": ("정성 보존식", {"나무": 1, "생선": 2}, 2, 2, 90),
    "chestnut": ("산밤 보존식", {"나무": 1, "산밤": 1}, 0, 1, 80),
    "shell_quick": ("조개탕", {"나무": 1, "조개": 1}, 0, 1, 55),
    "shell_simmer": ("조개탕", {"나무": 1, "조개": 2}, 1, 2, 90),
}


def connect():
    return sqlite3.connect(DB, timeout=10, isolation_level=None)


def connect_readonly(path):
    return sqlite3.connect(Path(path).resolve(strict=True).as_uri() + "?mode=ro", uri=True)


def backup_database(destination):
    destination = Path(destination).absolute()
    source_path = Path(DB).resolve(strict=True)
    if os.path.lexists(destination):
        raise ValueError("새 백업 파일 이름을 지정하세요.")
    if source_path == destination.resolve():
        raise ValueError("백업 파일은 사용 중인 DB와 달라야 합니다.")

    with closing(connect_readonly(source_path)) as source:
        if source.execute("SELECT 1 FROM world WHERE id=1").fetchone() is None:
            raise ValueError("저장된 마을 DB를 찾을 수 없습니다.")
        descriptor, name = tempfile.mkstemp(prefix=".village-backup-", dir=destination.parent)
        os.close(descriptor)
        temporary = Path(name)
        try:
            with closing(sqlite3.connect(temporary)) as copy:
                source.backup(copy)
                if copy.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
                    raise ValueError("백업 DB 무결성 검사에 실패했습니다.")
                copy.execute("PRAGMA journal_mode=DELETE")
            with temporary.open("rb+") as stream:
                os.fsync(stream.fileno())
            # Publish the complete copy without overwriting a file created in the meantime.
            os.link(temporary, destination)
        finally:
            temporary.unlink()


def valid_craft_inputs(encoded, quantity):
    if type(quantity) is not int or not 1 <= quantity <= 5:
        return False
    try:
        materials = json.loads(encoded)
    except (TypeError, ValueError):
        return False
    if not isinstance(materials, dict) or not materials:
        return False
    for item, entry in materials.items():
        if item not in ITEMS or not isinstance(entry, list) or len(entry) != 2:
            return False
        amount, scores = entry
        if type(amount) is not int or amount < quantity or amount % quantity or not isinstance(scores, list):
            return False
        if len(scores) != (amount if item in QUALITY_ITEMS else 0):
            return False
        if any(type(score) is not int or not 0 <= score <= 100 for score in scores):
            return False
    return True


def valid_footwear(item, quality, condition, maximum):
    if not isinstance(item, str) or item not in FOOTWEAR or type(condition) is not int or not 0 <= condition <= maximum:
        return False
    if item in QUALITY_ITEMS:
        return type(quality) is int and 0 <= quality <= 100
    return quality is None


def valid_stowed_footwear(encoded):
    try:
        pairs = json.loads(encoded)
    except (TypeError, ValueError):
        return False
    if not isinstance(pairs, list):
        return False
    ids = set()
    for pair in pairs:
        if not isinstance(pair, dict):
            return False
        pair_id = pair.get("id")
        if not isinstance(pair_id, str) or len(pair_id) != 16 or pair_id in ids:
            return False
        if not valid_footwear(pair.get("item"), pair.get("quality"), pair.get("condition"), FOOTWEAR_MAX_CONDITION - 1):
            return False
        ids.add(pair_id)
    return True


def valid_repair_materials(item, encoded):
    try:
        materials = json.loads(encoded)
    except (TypeError, ValueError):
        return False
    return isinstance(materials, dict) and all(type(amount) is int for amount in materials.values()) and (
        materials == {"가죽": 1} or materials == FOOTWEAR_REPAIR_MATERIALS.get(item)
    )


def check_database(path):
    with closing(connect_readonly(path)) as db:
        db.execute("BEGIN")
        counts = {"sqlite": 0 if db.execute("PRAGMA quick_check").fetchall() == [("ok",)] else 1}
        if counts["sqlite"]:
            return {"ok": False, "issues": counts}
        stock = dict(db.execute("SELECT item,quantity FROM warehouse_stock"))
        ledger = dict(db.execute("SELECT item,sum(change) FROM warehouse_entry GROUP BY item"))
        counts["warehouse_balance"] = sum(
            stock.get(item, 0) != ledger.get(item, 0) for item in stock.keys() | ledger.keys()
        )
        counts["order_parties"], = db.execute("""
            SELECT count(*) FROM commission c
            LEFT JOIN player owner ON owner.token=c.owner
            LEFT JOIN player maker ON maker.token=c.maker
            WHERE owner.token IS NULL OR (c.maker IS NOT NULL AND maker.token IS NULL)
                OR (c.status IN ('accepted','completed') AND c.maker IS NULL)
        """).fetchone()
        counts["trade_parties"], = db.execute("""
            SELECT count(*) FROM trade_receipt r
            LEFT JOIN player seller ON seller.token=r.seller
            LEFT JOIN player buyer ON buyer.token=r.buyer
            WHERE seller.token IS NULL OR buyer.token IS NULL OR r.seller=r.buyer
        """).fetchone()
        counts["shelter_stock"], = db.execute(
            "SELECT count(*) FROM shelter_reserve WHERE wood>? OR wood<0", (SHELTER_WOOD_CAPACITY,)
        ).fetchone()
        counts["goal_balance"], = db.execute("""
            WITH pledges AS (SELECT notice_id,sum(wood) AS total FROM board_goal_pledge GROUP BY notice_id)
            SELECT
               (SELECT count(*) FROM pledges p LEFT JOIN board_notice n ON n.id=p.notice_id
                WHERE n.goal IS NULL OR p.total>?) +
               (SELECT count(*) FROM board_notice n LEFT JOIN pledges p ON n.id=p.notice_id
                WHERE n.goal_settled='completed' AND coalesce(p.total,0)<>?)
        """, (SHELTER_GOAL_WOOD, SHELTER_GOAL_WOOD)).fetchone()
        craft_columns = {row[1] for row in db.execute("PRAGMA table_info(craft_job)")}
        if {"quantity", "job_id", "inputs"} <= craft_columns:
            counts["craft_inputs"] = sum(
                not valid_craft_inputs(inputs, quantity)
                for quantity, inputs in db.execute("SELECT quantity,inputs FROM craft_job WHERE job_id IS NOT NULL")
            )
        tables = {name for name, in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if "craft_receipt" in tables:
            counts["craft_receipts"] = sum(
                not present or pending or item not in ITEMS or type(quantity) is not int or not 1 <= quantity <= 5
                or (item in QUALITY_ITEMS and (type(quality) is not int or not 0 <= quality <= 100))
                or (item not in QUALITY_ITEMS and quality is not None)
                or command not in ("collect_craft", "cancel_craft")
                or not isinstance(job_id, str) or len(job_id) != 16
                or any(char not in "0123456789abcdef" for char in job_id)
                or type(settled_at) not in (float, int) or not 0 < settled_at < float("inf")
                for present, pending, item, quantity, quality, command, job_id, settled_at in db.execute("""
                    SELECT p.token IS NOT NULL, j.token IS NOT NULL, r.item, r.quantity,
                           r.quality, r.command, r.job_id, r.settled_at
                    FROM craft_receipt r LEFT JOIN player p ON p.token=r.token
                    LEFT JOIN craft_job j ON j.token=r.token AND j.job_id=r.job_id
                """)
            )
        if {"regional_firewood", "regional_firewood_use"} <= tables:
            counts["regional_firewood_stock"] = sum(
                place not in SHARED_FIRE_PLACES or type(day) is not int or day < 1
                or type(wood) is not int or not 0 <= wood <= FIREWOOD_CAPACITY
                for place, day, wood in db.execute("SELECT place,day,wood FROM regional_firewood")
            )
            counts["regional_firewood_claims"], = db.execute("""
                SELECT count(*) FROM regional_firewood_use u
                LEFT JOIN regional_firewood f ON f.place=u.place AND f.day=u.day
                LEFT JOIN player p ON p.token=u.token
                WHERE f.place IS NULL OR p.token IS NULL
            """).fetchone()
        player_columns = {row[1] for row in db.execute("PRAGMA table_info(player)")}
        if {"footwear", "footwear_quality", "footwear_condition", "stowed_footwear"} <= player_columns:
            counts["equipped_footwear"] = counts["stowed_footwear"] = 0
            for item, quality, condition, stowed in db.execute(
                "SELECT footwear,footwear_quality,footwear_condition,stowed_footwear FROM player"
            ):
                valid_equipped = (quality is None and condition == FOOTWEAR_MAX_CONDITION) if item is None else (
                    valid_footwear(item, quality, condition, FOOTWEAR_MAX_CONDITION)
                )
                counts["equipped_footwear"] += not valid_equipped
                counts["stowed_footwear"] += not valid_stowed_footwear(stowed)
        if "footwear_order" in tables:
            repair_columns = {column[1] for column in db.execute("PRAGMA table_info(footwear_order)")}
            reward_quantity = "f.reward_quantity" if "reward_quantity" in repair_columns else "1"
            materials = "f.materials" if "materials" in repair_columns else "NULL"
            settled = "f.settled_at" if "settled_at" in repair_columns else "NULL"
            counts["footwear_orders"] = sum(
                not owner_exists or reward not in MATERIALS or type(deadline) is not int or deadline < 1
                or type(quantity) is not int or not 1 <= quantity <= REPAIR_REWARD_MAX
                or not isinstance(request_id, str) or not 1 <= len(request_id) <= 64
                or status not in ("open", "completed", "cancelled", "expired")
                or not valid_footwear(item, quality, condition, FOOTWEAR_MAX_CONDITION - 1)
                or (status == "completed" and (not repairer_exists or owner == repairer))
                or (status != "completed" and repairer is not None)
                or ("materials" in repair_columns and not valid_repair_materials(item, encoded))
                or (settled_at is not None and (type(settled_at) is not int or settled_at <= 0 or status == "open"))
                for owner_exists, repairer_exists, owner, repairer, item, quality, condition, reward,
                    deadline, request_id, status, quantity, encoded, settled_at in db.execute(f"""
                    SELECT owner.token IS NOT NULL, repairer.token IS NOT NULL, f.owner,f.repairer,
                           f.item,f.quality,f.condition,f.reward,f.deadline,f.request_id,f.status,{reward_quantity},{materials},{settled}
                    FROM footwear_order f LEFT JOIN player owner ON owner.token=f.owner
                    LEFT JOIN player repairer ON repairer.token=f.repairer
                """)
            )
        marks = ",".join("?" for _ in TRADE_POSTS)
        counts["unknown_market"] = 0
        for table in ("offer", "trade_receipt", "commission", "board_notice"):
            if "market" in {row[1] for row in db.execute(f"PRAGMA table_info({table})")}:
                invalid, = db.execute(f"SELECT count(*) FROM {table} WHERE market NOT IN ({marks})",
                                      TRADE_POSTS).fetchone()
                counts["unknown_market"] += invalid
        if "market" in {row[1] for row in db.execute("PRAGMA table_info(board_notice)")}:
            counts["cross_market_board_links"], = db.execute("""
                SELECT count(*) FROM board_notice n JOIN commission c ON c.id=n.order_id
                WHERE n.market<>c.market
            """).fetchone()
        return {"ok": not any(counts.values()), "issues": counts}


def setup():
    with closing(connect()) as db:
        db.execute("PRAGMA journal_mode=WAL")
        db.executescript("""
        CREATE TABLE IF NOT EXISTS player(
            token TEXT PRIMARY KEY, name TEXT, x INTEGER, y INTEGER, bag TEXT
        );
        CREATE TABLE IF NOT EXISTS offer(
            id INTEGER PRIMARY KEY AUTOINCREMENT, owner TEXT, item TEXT, price TEXT
        );
        CREATE TABLE IF NOT EXISTS offer_revision(
            market TEXT PRIMARY KEY, version INTEGER NOT NULL DEFAULT 0, nonce TEXT NOT NULL DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS warehouse_stock(
            item TEXT PRIMARY KEY, quantity INTEGER NOT NULL CHECK (quantity BETWEEN 0 AND 40)
        );
        CREATE TABLE IF NOT EXISTS warehouse_role(
            resident TEXT PRIMARY KEY, role TEXT NOT NULL CHECK (role IN ('manager', 'keeper'))
        );
        CREATE TABLE IF NOT EXISTS warehouse_permission_entry(
            id INTEGER PRIMARY KEY AUTOINCREMENT, actor TEXT NOT NULL, target TEXT NOT NULL,
            enabled INTEGER NOT NULL CHECK (enabled IN (0, 1)), occurred_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS warehouse_entry(
            id INTEGER PRIMARY KEY AUTOINCREMENT, resident TEXT NOT NULL, item TEXT NOT NULL,
            change INTEGER NOT NULL CHECK (change <> 0), occurred_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS trade_receipt(
            offer_id INTEGER PRIMARY KEY, seller TEXT NOT NULL, buyer TEXT NOT NULL,
            item TEXT NOT NULL, item_quality INTEGER, price TEXT NOT NULL, price_quality INTEGER,
            completed_at INTEGER NOT NULL
        );
        CREATE INDEX IF NOT EXISTS trade_receipt_seller ON trade_receipt(seller, completed_at DESC, offer_id DESC);
        CREATE INDEX IF NOT EXISTS trade_receipt_buyer ON trade_receipt(buyer, completed_at DESC, offer_id DESC);
        CREATE TABLE IF NOT EXISTS world(
            id INTEGER PRIMARY KEY CHECK (id=1), started_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS wildlife_journal(
            resident TEXT NOT NULL, day INTEGER NOT NULL, species TEXT NOT NULL,
            place TEXT NOT NULL, observed_at INTEGER NOT NULL,
            PRIMARY KEY(resident,day,species)
        );
        CREATE TABLE IF NOT EXISTS resource_stock(
            place TEXT PRIMARY KEY, stock INTEGER NOT NULL, next_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS village_meal(
            day INTEGER PRIMARY KEY, portions INTEGER NOT NULL CHECK (portions >= 0)
        );
        CREATE TABLE IF NOT EXISTS meal_claim(
            day INTEGER NOT NULL, token TEXT NOT NULL, PRIMARY KEY(day, token)
        );
        CREATE TABLE IF NOT EXISTS regional_firewood(
            place TEXT NOT NULL, day INTEGER NOT NULL, wood INTEGER NOT NULL CHECK (wood >= 0),
            PRIMARY KEY(place, day)
        );
        CREATE TABLE IF NOT EXISTS regional_firewood_use(
            place TEXT NOT NULL, day INTEGER NOT NULL, token TEXT NOT NULL, PRIMARY KEY(place, day, token)
        );
        CREATE TABLE IF NOT EXISTS craft_job(
            token TEXT PRIMARY KEY, item TEXT NOT NULL, quality INTEGER,
            profession TEXT NOT NULL, xp INTEGER NOT NULL, ready_at REAL NOT NULL
        );
        CREATE TABLE IF NOT EXISTS craft_receipt(
            job_id TEXT PRIMARY KEY, token TEXT NOT NULL, item TEXT NOT NULL,
            quantity INTEGER NOT NULL, quality INTEGER, command TEXT NOT NULL, settled_at REAL NOT NULL
        );
        CREATE INDEX IF NOT EXISTS craft_receipt_owner ON craft_receipt(token, settled_at DESC, job_id DESC);
        CREATE TABLE IF NOT EXISTS footwear_order(
            id INTEGER PRIMARY KEY, owner TEXT NOT NULL, repairer TEXT, item TEXT NOT NULL, quality INTEGER,
            condition INTEGER NOT NULL CHECK(condition BETWEEN 0 AND 99), reward TEXT NOT NULL,
            reward_quantity INTEGER NOT NULL DEFAULT 1 CHECK(reward_quantity BETWEEN 1 AND 5),
            materials TEXT NOT NULL DEFAULT '{"가죽":1}',
            deadline INTEGER NOT NULL, request_id TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'open',
            settled_at INTEGER,
            UNIQUE(owner, request_id)
        );
        CREATE INDEX IF NOT EXISTS footwear_order_open ON footwear_order(id) WHERE status='open';
        CREATE INDEX IF NOT EXISTS footwear_order_deadline ON footwear_order(deadline) WHERE status='open';
        CREATE INDEX IF NOT EXISTS footwear_order_history_owner ON footwear_order(owner,id DESC);
        CREATE INDEX IF NOT EXISTS footwear_order_history_repairer ON footwear_order(repairer,id DESC);
        CREATE TABLE IF NOT EXISTS board_market_revision(
            market TEXT PRIMARY KEY, version INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS board_revision(
            id INTEGER PRIMARY KEY CHECK (id=1), version INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS board_notice(
            id INTEGER PRIMARY KEY AUTOINCREMENT, owner TEXT NOT NULL,
            category TEXT NOT NULL, title TEXT NOT NULL, body TEXT NOT NULL,
            expires_at INTEGER NOT NULL, closed INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS board_goal_pledge(
            notice_id INTEGER NOT NULL, donor TEXT NOT NULL, wood INTEGER NOT NULL CHECK (wood>0),
            PRIMARY KEY(notice_id,donor)
        );
        CREATE INDEX IF NOT EXISTS board_goal_donor ON board_goal_pledge(donor, notice_id DESC);
        CREATE TABLE IF NOT EXISTS shelter_reserve(
            id INTEGER PRIMARY KEY CHECK (id=1), wood INTEGER NOT NULL CHECK (wood>=0)
        );
        CREATE TABLE IF NOT EXISTS shelter_wood_claim(
            day INTEGER NOT NULL, resident TEXT NOT NULL, PRIMARY KEY(day,resident)
        );
        CREATE TABLE IF NOT EXISTS board_participant(
            notice_id INTEGER NOT NULL, resident TEXT NOT NULL,
            PRIMARY KEY(notice_id,resident)
        );
        CREATE TABLE IF NOT EXISTS board_hidden(
            resident TEXT NOT NULL, notice_id INTEGER NOT NULL,
            PRIMARY KEY(resident,notice_id)
        );
        CREATE TABLE IF NOT EXISTS board_report(
            notice_id INTEGER NOT NULL, reporter TEXT NOT NULL, reason TEXT NOT NULL,
            reported_at INTEGER NOT NULL, PRIMARY KEY(notice_id,reporter)
        );
        CREATE TABLE IF NOT EXISTS board_review(
            id INTEGER PRIMARY KEY AUTOINCREMENT, notice_id INTEGER NOT NULL,
            decision TEXT NOT NULL CHECK (decision IN ('dismiss', 'remove')),
            report_count INTEGER NOT NULL, reviewed_at INTEGER NOT NULL
        );
        CREATE INDEX IF NOT EXISTS board_active_owner ON board_notice(owner, category, expires_at)
            WHERE closed=0;
        CREATE TABLE IF NOT EXISTS commission(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            owner TEXT NOT NULL, maker TEXT, item TEXT NOT NULL,
            quantity INTEGER NOT NULL, minimum INTEGER NOT NULL,
            reward TEXT NOT NULL, deadline INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'open'
        );
        """)
        db.execute("BEGIN IMMEDIATE")
        if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='village_firewood'").fetchone():
            db.execute("INSERT INTO regional_firewood SELECT '모닥불',day,wood FROM village_firewood")
            db.execute("INSERT INTO regional_firewood_use SELECT '모닥불',day,token FROM firewood_use")
            db.execute("DROP TABLE village_firewood")
            db.execute("DROP TABLE firewood_use")
        repair_columns = {column[1] for column in db.execute("PRAGMA table_info(footwear_order)")}
        if "reward_quantity" not in repair_columns:
            db.execute("ALTER TABLE footwear_order ADD COLUMN reward_quantity INTEGER NOT NULL DEFAULT 1")
        if "materials" not in repair_columns:
            db.execute("""ALTER TABLE footwear_order ADD COLUMN materials TEXT NOT NULL DEFAULT '{"가죽":1}'""")
        if "settled_at" not in repair_columns:
            db.execute("ALTER TABLE footwear_order ADD COLUMN settled_at INTEGER")
        if "cook_xp" not in {column[1] for column in db.execute("PRAGMA table_info(player)")}:
            db.execute("ALTER TABLE player ADD COLUMN cook_xp INTEGER NOT NULL DEFAULT 0")
        player_columns = {column[1] for column in db.execute("PRAGMA table_info(player)")}
        if "sew_xp" not in player_columns:
            db.execute("ALTER TABLE player ADD COLUMN sew_xp INTEGER NOT NULL DEFAULT 0")
        if "pottery_xp" not in player_columns:
            db.execute("ALTER TABLE player ADD COLUMN pottery_xp INTEGER NOT NULL DEFAULT 0")
        if "woodwork_xp" not in player_columns:
            db.execute("ALTER TABLE player ADD COLUMN woodwork_xp INTEGER NOT NULL DEFAULT 0")
        if "resident_id" not in player_columns:
            db.execute("ALTER TABLE player ADD COLUMN resident_id TEXT")
        db.execute("UPDATE player SET resident_id=lower(hex(randomblob(8))) WHERE resident_id IS NULL")
        db.execute("CREATE UNIQUE INDEX IF NOT EXISTS resident_public_id ON player(resident_id)")
        if "quality" not in player_columns:
            db.execute("ALTER TABLE player ADD COLUMN quality TEXT NOT NULL DEFAULT '{}'")
        offer_columns = {column[1] for column in db.execute("PRAGMA table_info(offer)")}
        if "quality" not in offer_columns:
            db.execute("ALTER TABLE offer ADD COLUMN quality INTEGER")
        if "market" not in offer_columns:
            db.execute("ALTER TABLE offer ADD COLUMN market TEXT NOT NULL DEFAULT '장터'")
        db.execute("CREATE INDEX IF NOT EXISTS offer_market ON offer(market,id)")
        db.execute("CREATE INDEX IF NOT EXISTS offer_market_item ON offer(market,item)")
        db.executemany("INSERT OR IGNORE INTO offer_revision(market) VALUES (?)",
                       [(market,) for market in TRADE_POSTS])
        migrate_offer_revision = "nonce" not in {column[1] for column in db.execute("PRAGMA table_info(offer_revision)")}
        if migrate_offer_revision:
            db.execute("ALTER TABLE offer_revision ADD COLUMN nonce TEXT NOT NULL DEFAULT ''")
        db.execute("UPDATE offer_revision SET nonce=lower(hex(randomblob(16))) WHERE nonce=''")
        for event, markets in (("insert", "NEW.market"), ("delete", "OLD.market"),
                               ("update", "OLD.market, NEW.market")):
            if migrate_offer_revision:
                db.execute(f"DROP TRIGGER IF EXISTS offer_revision_{event}")
            db.execute(f"""
                CREATE TRIGGER IF NOT EXISTS offer_revision_{event} AFTER {event} ON offer
                BEGIN
                    UPDATE offer_revision SET version=version+1, nonce=lower(hex(randomblob(16)))
                    WHERE market IN ({markets});
                END
            """)
        if "market" not in {column[1] for column in db.execute("PRAGMA table_info(trade_receipt)")}:
            db.execute("ALTER TABLE trade_receipt ADD COLUMN market TEXT NOT NULL DEFAULT '장터'")
        for column in ("hunger", "warmth"):
            if column not in player_columns:
                db.execute(f"ALTER TABLE player ADD COLUMN {column} INTEGER NOT NULL DEFAULT 100")
        if "footwear" not in player_columns:
            db.execute("ALTER TABLE player ADD COLUMN footwear TEXT")
        if "footwear_condition" not in player_columns:
            db.execute("ALTER TABLE player ADD COLUMN footwear_condition INTEGER NOT NULL DEFAULT 100")
        if "stowed_footwear" not in player_columns:
            db.execute("ALTER TABLE player ADD COLUMN stowed_footwear TEXT NOT NULL DEFAULT '[]'")
        if "footwear_quality" not in player_columns:
            db.execute("ALTER TABLE player ADD COLUMN footwear_quality INTEGER")
        db.execute("INSERT OR IGNORE INTO world VALUES (1, ?)", (int(time.time()),))
        board_columns = {column[1] for column in db.execute("PRAGMA table_info(board_notice)")}
        if "market" not in board_columns:
            db.execute("ALTER TABLE board_notice ADD COLUMN market TEXT NOT NULL DEFAULT '장터'")
        db.execute("""
            CREATE INDEX IF NOT EXISTS board_market_recent ON board_notice(market,id DESC) WHERE closed=0
        """)
        if "order_id" not in board_columns:
            db.execute("ALTER TABLE board_notice ADD COLUMN order_id INTEGER")
        if "slots" not in board_columns:
            db.execute("ALTER TABLE board_notice ADD COLUMN slots INTEGER")
        for column in ("goal", "goal_settled"):
            if column not in board_columns:
                db.execute(f"ALTER TABLE board_notice ADD COLUMN {column} TEXT")
        db.execute("""
            CREATE INDEX IF NOT EXISTS board_goal_deadline ON board_notice(expires_at)
            WHERE goal IS NOT NULL AND goal_settled IS NULL AND closed=0
        """)
        db.execute("""
            CREATE INDEX IF NOT EXISTS board_goal_owner_history ON board_notice(owner, id DESC)
            WHERE goal_settled IS NOT NULL
        """)
        report_columns = {column[1] for column in db.execute("PRAGMA table_info(board_report)")}
        if "reviewed_at" not in report_columns:
            db.execute("ALTER TABLE board_report ADD COLUMN reviewed_at INTEGER")
        db.execute("""
            CREATE INDEX IF NOT EXISTS board_pending_report ON board_report(notice_id, reported_at)
            WHERE reviewed_at IS NULL
        """)
        warehouse_columns = {column[1] for column in db.execute("PRAGMA table_info(warehouse_entry)")}
        if "request_id" not in warehouse_columns:
            db.execute("ALTER TABLE warehouse_entry ADD COLUMN request_id TEXT")
        db.execute("CREATE UNIQUE INDEX IF NOT EXISTS warehouse_request ON warehouse_entry(resident, request_id)")
        craft_columns = {column[1] for column in db.execute("PRAGMA table_info(craft_job)")}
        for column in ("job_id", "inputs"):
            if column not in craft_columns:
                db.execute(f"ALTER TABLE craft_job ADD COLUMN {column} TEXT")
        if "quantity" not in craft_columns:
            db.execute("ALTER TABLE craft_job ADD COLUMN quantity INTEGER NOT NULL DEFAULT 1")
        order_columns = {column[1] for column in db.execute("PRAGMA table_info(commission)")}
        if "materials" not in order_columns:
            db.execute("ALTER TABLE commission ADD COLUMN materials TEXT NOT NULL DEFAULT '{}'")
        if "market" not in order_columns:
            db.execute("ALTER TABLE commission ADD COLUMN market TEXT NOT NULL DEFAULT '장터'")
        db.execute("""
            CREATE INDEX IF NOT EXISTS commission_market_active ON commission(market,id DESC)
            WHERE status IN ('open','accepted')
        """)
        db.execute("CREATE INDEX IF NOT EXISTS commission_market_open ON commission(market) WHERE status='open'")
        if "assignment" not in order_columns:
            db.execute("ALTER TABLE commission ADD COLUMN assignment INTEGER NOT NULL DEFAULT 0")
        if "request_id" not in order_columns:
            db.execute("ALTER TABLE commission ADD COLUMN request_id TEXT")
        db.execute("CREATE UNIQUE INDEX IF NOT EXISTS commission_request ON commission(owner, request_id)")
        db.execute("""
            CREATE INDEX IF NOT EXISTS commission_pending_deadline ON commission(deadline)
            WHERE status IN ('open', 'accepted')
        """)
        for role in ("owner", "maker"):
            db.execute(f"""
                CREATE INDEX IF NOT EXISTS commission_history_{role} ON commission({role}, id DESC)
                WHERE status IN ('completed', 'expired', 'cancelled')
            """)
        db.execute("INSERT OR IGNORE INTO board_revision(id,version) VALUES (1,0)")
        db.execute("""
            CREATE INDEX IF NOT EXISTS board_notice_deadline ON board_notice(expires_at) WHERE closed=0
        """)
        configure_board_revisions(db)
        if "starter_milestones" not in player_columns:
            db.execute("ALTER TABLE player ADD COLUMN starter_milestones INTEGER NOT NULL DEFAULT 0")
            db.execute("UPDATE player SET starter_milestones=starter_milestones|? WHERE cook_xp>0", (STARTER_COOK,))
            db.execute("""
                UPDATE player SET starter_milestones=starter_milestones|? WHERE token IN (
                    SELECT seller FROM trade_receipt UNION SELECT buyer FROM trade_receipt
                    UNION SELECT owner FROM commission WHERE status='completed'
                    UNION SELECT maker FROM commission WHERE status='completed'
                )
            """, (STARTER_TRADE,))
        db.commit()


def configure_board_revisions(db):
    migrating = not db.execute("SELECT 1 FROM board_market_revision LIMIT 1").fetchone()
    db.executemany("INSERT OR IGNORE INTO board_market_revision(market,version) VALUES (?,0)",
                   [(market,) for market in TRADE_POSTS])
    changes = {
        "board_notice": ("INSERT", "UPDATE", "DELETE"),
        "board_participant": ("INSERT", "DELETE"),
        "board_hidden": ("INSERT", "DELETE"),
        "board_report": ("INSERT", "DELETE"),
        "board_goal_pledge": ("INSERT", "UPDATE", "DELETE"),
        "shelter_reserve": ("INSERT", "UPDATE", "DELETE"),
        "commission": ("UPDATE OF status", "DELETE"),
    }
    for table, operations in changes.items():
        for operation in operations:
            verb = operation.split()[0].lower()
            if migrating:
                db.execute(f"DROP TRIGGER IF EXISTS board_revision_{table}_{verb}")
            record = "OLD" if verb == "delete" else "NEW"
            if table == "shelter_reserve":
                change = "UPDATE board_revision SET version=version+1 WHERE id=1;"
            elif table in ("board_notice", "commission"):
                change = f"UPDATE board_market_revision SET version=version+1 WHERE market={record}.market;"
                if table == "board_notice" and verb == "update":
                    change += """
                        UPDATE board_revision SET version=version+1
                        WHERE id=1 AND NEW.goal_settled IS NOT OLD.goal_settled;
                    """
            else:
                change = f"""
                    UPDATE board_market_revision SET version=version+1
                    WHERE market=(SELECT market FROM board_notice WHERE id={record}.notice_id);
                """
            db.execute(f"""
                CREATE TRIGGER IF NOT EXISTS board_scoped_revision_{table}_{verb} AFTER {operation} ON {table}
                BEGIN {change} END
            """)


def starter_status(db, token):
    flags, = db.execute("SELECT starter_milestones FROM player WHERE token=?", (token,)).fetchone()
    return {"gathered": bool(flags & STARTER_GATHER), "cooked": bool(flags & STARTER_COOK),
            "traded": bool(flags & STARTER_TRADE)}


def mark_starter(db, token, flag):
    db.execute("UPDATE player SET starter_milestones=starter_milestones|? WHERE token=? AND starter_milestones&?=0",
               (flag, token, flag))


def state(db, token):
    row = db.execute("SELECT name,x,y,bag,cook_xp,sew_xp,pottery_xp,woodwork_xp,quality,hunger,warmth,footwear,footwear_quality,footwear_condition,stowed_footwear FROM player WHERE token=?", (token,)).fetchone()
    if not row:
        raise ValueError("접속 키가 유효하지 않습니다.")
    name, x, y, bag, cook_xp, sew_xp, pottery_xp, woodwork_xp, quality, hunger, warmth, footwear, footwear_quality, condition, stowed = row
    bag, quality = json.loads(bag), json.loads(quality)
    for item in QUALITY_ITEMS:
        if bag.get(item, 0) and item not in quality:
            quality[item] = [default_quality(item)] * bag[item]
    return {"name": name, "x": x, "y": y, "bag": bag, "cook_xp": cook_xp,
            "sew_xp": sew_xp, "pottery_xp": pottery_xp, "woodwork_xp": woodwork_xp, "quality": quality, "hunger": hunger,
            "warmth": warmth, "footwear": footwear, "footwear_quality": footwear_quality,
            "footwear_condition": condition, "stowed_footwear": json.loads(stowed)}


def update_player(db, token, player):
    db.execute("UPDATE player SET x=?,y=?,bag=?,cook_xp=?,sew_xp=?,pottery_xp=?,woodwork_xp=?,quality=?,hunger=?,warmth=?,footwear=?,footwear_quality=?,footwear_condition=?,stowed_footwear=? WHERE token=?",
               (player["x"], player["y"], json.dumps(player["bag"]), player["cook_xp"],
                player["sew_xp"], player["pottery_xp"], player["woodwork_xp"], json.dumps(player["quality"]), player["hunger"], player["warmth"],
                player["footwear"], player["footwear_quality"], player["footwear_condition"],
                json.dumps(player["stowed_footwear"]), token))


def market(db, token, market_name, wanted=None):
    query = (
        "SELECT offer.id,owner,name,item,price,offer.quality FROM offer JOIN player ON owner=token "
        "WHERE offer.market=?"
    )
    params = [market_name]
    if wanted:
        conditions = " OR ".join("(item=? AND COALESCE(offer.quality,?)>=?)" for _ in wanted)
        query += " AND owner<>? AND (" + conditions + ")"
        params.append(token)
        for item, minimum in wanted.items():
            params.extend((item, default_quality(item) or 0, minimum))
    return [
        {"id": offer_id, "seller": name, "mine": owner == token, "item": item, "price": price,
         "quality": quality if quality is not None else default_quality(item)}
        for offer_id, owner, name, item, price, quality in db.execute(query + " ORDER BY offer.id", params)
    ]


def offer_snapshot(db, token, market_name, known_stamp):
    version, nonce = db.execute("SELECT version,nonce FROM offer_revision WHERE market=?", (market_name,)).fetchone()
    stamp = f"{market_name}:{version}:{nonce}"
    if stamp == known_stamp:
        return {"offer_stamp": stamp, "offers_unchanged": True}
    return {"offer_stamp": stamp, "offers": market(db, token, market_name)}


def travel_forecast(route, weather, player, shelter_route):
    entry = {"route": route}
    if route:
        cost, condition = route_cost(route, weather, player)
        entry["cost"] = cost
        entry["arrival"] = {stat: max(0, player[stat] - amount) for stat, amount in cost.items()}
        if condition != player["footwear_condition"]:
            entry["footwear_on_arrival"] = condition
    if shelter_route and (route is None or (route and 0 in entry["arrival"].values())):
        entry["shelter_detour"] = shelter_route
    return entry


def after_travel(player, forecast):
    return {**player, **forecast.get("arrival", {}),
            "footwear_condition": forecast.get("footwear_on_arrival", player["footwear_condition"])}


def bank_order_route(bank, station, market, weather, player):
    station_path = shortest_route(bank, weather, (station,))
    station_leg = travel_forecast(station_path, weather, player, None)
    plan = {"weather": weather["weather"], "station": station_leg}
    if station_path is not None:
        delivery_path = shortest_route(station, weather, (market,))
        plan["delivery"] = {"market": market, **travel_forecast(
            delivery_path, weather, after_travel(player, station_leg), None)}
    return plan


def market_routes(db, place, weather, player, shelter_route):
    counts = dict(db.execute("SELECT market,count(*) FROM offer GROUP BY market"))
    open_orders = dict(db.execute("SELECT market,count(*) FROM commission WHERE status='open' GROUP BY market"))
    routes = []
    for name in TRADE_POSTS:
        route = shortest_route(place, weather, (name,))
        entry = {"place": name, "offers": counts.get(name, 0), "open_orders": open_orders.get(name, 0),
                 **travel_forecast(route, weather, player, shelter_route)}
        if name == "언덕 교역소":
            if route is None and weather["weather"] == "찬비":
                entry["reopens_at"] = phase_transition(weather, "weather", ("찬비",), False)
            elif route and any(bridge_approach(origin, target)
                               for origin, target in zip((place, *route[:-1]), route)):
                entry["closes_at"] = phase_transition(weather, "weather", ("찬비",), True)
        routes.append(entry)
    return routes


def trade_receipts(db, token):
    rows = db.execute("""
        WITH sold AS (
            SELECT offer_id, completed_at FROM trade_receipt WHERE seller=?
            ORDER BY completed_at DESC, offer_id DESC LIMIT 10
        ), bought AS (
            SELECT offer_id, completed_at FROM trade_receipt WHERE buyer=?
            ORDER BY completed_at DESC, offer_id DESC LIMIT 10
        ), latest AS (
            SELECT offer_id, completed_at FROM sold UNION SELECT offer_id, completed_at FROM bought
            ORDER BY completed_at DESC, offer_id DESC LIMIT 10
        )
        SELECT receipt.seller, seller.name, buyer.name, receipt.item, receipt.item_quality,
               receipt.price, receipt.price_quality, receipt.completed_at, receipt.market
        FROM latest JOIN trade_receipt receipt USING(offer_id)
        JOIN player seller ON seller.token=receipt.seller
        JOIN player buyer ON buyer.token=receipt.buyer
        ORDER BY receipt.completed_at DESC, receipt.offer_id DESC
    """, (token, token))
    return [
        {"other": buyer_name if seller == token else seller_name, "sold": seller == token,
         "item": item, "item_quality": item_quality, "price": price, "price_quality": price_quality,
         "completed_at": completed_at, "market": market_name}
        for seller, seller_name, buyer_name, item, item_quality, price, price_quality, completed_at, market_name in rows
    ]


def default_quality(item):
    return {"원정 보존식": 55, "정성 보존식": 90, "갯벌화": 55, "산밤 보존식": 80, "조개탕": 55, "마을 스튜": 65, "곡식죽": 85, "산밤 조개찜": 90, "방수 갯벌화": 90, "토기 냄비": 80, "토기 스튜": 90, "나무 바구니": 80, "가죽 원정 가방": 85, "향풀차": 80, "소금 보존식": 85, "원정 불씨통": 80, "돌굴 생선구이": 85, "서리 열매차": 85}.get(item)


def eligible_scores(player, item, minimum):
    return [score for score in player["quality"].get(item, []) if score >= minimum]


def take(player, item, count=1, minimum=0):
    bag = player["bag"]
    if bag.get(item, 0) < count:
        raise ValueError(item + " 수량이 부족합니다.")
    selected = []
    if item in QUALITY_ITEMS:
        scores = player["quality"][item]
        selected = sorted(eligible_scores(player, item, minimum))[:count]
        if len(selected) != count:
            raise ValueError("품질 기준에 맞는 물품이 부족합니다.")
        for score in selected:
            scores.remove(score)
    bag[item] -= count
    return selected


def give(player, item, quality=None, count=1):
    bag = player["bag"]
    bag[item] = bag.get(item, 0) + count
    if item in QUALITY_ITEMS:
        score = default_quality(item) if quality is None else quality
        player["quality"].setdefault(item, []).extend([score] * count)


def footwear_orders(db, token, include_public, after):
    columns = """SELECT f.id,p.name,f.owner,f.repairer,f.item,f.quality,f.condition,f.reward,f.reward_quantity,f.deadline,f.status,f.materials,q.name,f.settled_at
                 FROM footwear_order f JOIN player p ON p.token=f.owner
                 LEFT JOIN player q ON q.token=f.repairer"""
    active = db.execute(columns + """
        WHERE f.status='open' AND f.id>? ORDER BY f.id LIMIT ?
    """, (after or 0, REPAIR_PAGE_SIZE + 1)).fetchall() if include_public else []
    next_after = active[REPAIR_PAGE_SIZE - 1][0] if len(active) > REPAIR_PAGE_SIZE else None
    active = active[:REPAIR_PAGE_SIZE]
    history = db.execute(columns + """
        WHERE f.status<>'open' AND (f.owner=? OR f.repairer=?) ORDER BY f.id DESC LIMIT 12
    """, (token, token)).fetchall()
    own = db.execute(columns + " WHERE f.status='open' AND f.owner=? ORDER BY f.id DESC", (token,)).fetchall()
    return [
        {"id": order_id, "requester": name, "mine": owner == token, "repaired_by_me": repairer == token,
         "item": item, "quality": quality, "condition": condition, "reward": reward, "reward_quantity": quantity, "deadline": deadline,
         "status": status, "materials": json.loads(materials), "repairer": repairer_name, "settled_at": settled_at}
        for order_id, name, owner, repairer, item, quality, condition, reward, quantity, deadline, status, materials, repairer_name, settled_at
        in {row[0]: row for row in active + own + history}.values()
    ], next_after


def return_footwear_order(db, owner, order_id, item, quality, condition, reward, quantity, status, player, now):
    player["stowed_footwear"].append({"id": secrets.token_hex(8), "item": item, "quality": quality,
                                      "condition": condition})
    give(player, reward, count=quantity)
    update_player(db, owner, player)
    db.execute("UPDATE footwear_order SET status=?,settled_at=? WHERE id=?", (status, now, order_id))


def expire_footwear_orders(db, now):
    for order_id, owner, item, quality, condition, reward, quantity in db.execute("""
        SELECT id,owner,item,quality,condition,reward,reward_quantity FROM footwear_order WHERE status='open' AND deadline<=?
    """, (now,)).fetchall():
        return_footwear_order(db, owner, order_id, item, quality, condition, reward, quantity, "expired", state(db, owner), now)


def footwear_order_action(db, command, token, player, data, now):
    if command == "repair_post":
        request_id = data.get("request_id")
        if not isinstance(request_id, str) or not 1 <= len(request_id) <= 64:
            raise ValueError("의뢰 요청 번호를 확인하세요.")
        if db.execute("SELECT 1 FROM footwear_order WHERE owner=? AND request_id=?", (token, request_id)).fetchone():
            return
        reward, minutes = data.get("reward"), data.get("minutes")
        if reward not in MATERIALS or type(minutes) is not int or not 1 <= minutes <= 60:
            raise ValueError("재료 보상과 1~60분의 기한을 정하세요.")
        quantity = data.get("reward_quantity", 1)
        if type(quantity) is not int or not 1 <= quantity <= REPAIR_REWARD_MAX:
            raise ValueError("수선 보상은 1~5개로 정하세요.")
        count, = db.execute("SELECT count(*) FROM footwear_order WHERE owner=? AND status='open'", (token,)).fetchone()
        if count >= 3:
            raise ValueError("진행 중인 수선 의뢰는 세 건까지 가능합니다.")
        pair_id = data.get("pair_id")
        if pair_id is None:
            item, quality, condition = player["footwear"], player["footwear_quality"], player["footwear_condition"]
            if not item or condition == FOOTWEAR_MAX_CONDITION:
                raise ValueError("마모된 신발을 고르세요.")
            if data.get("expected_footwear") != [item, quality, condition]:
                raise ValueError("신고 있는 신발이 바뀌었습니다. 다시 확인하세요.")
            player["footwear"], player["footwear_quality"], player["footwear_condition"] = None, None, FOOTWEAR_MAX_CONDITION
        else:
            stowed = player["stowed_footwear"]
            pair = next((pair for pair in stowed if pair["id"] == pair_id), None)
            if pair is None:
                raise ValueError("보관 중인 신발을 고르세요.")
            item, quality, condition = pair["item"], pair["quality"], pair["condition"]
            stowed.remove(pair)
        take(player, reward, count=quantity)
        db.execute("""
            INSERT INTO footwear_order(owner,item,quality,condition,reward,reward_quantity,deadline,request_id,materials)
            VALUES (?,?,?,?,?,?,?,?,?)
        """, (token, item, quality, condition, reward, quantity, now + 60 * minutes, request_id,
              json.dumps(FOOTWEAR_REPAIR_MATERIALS[item])))
        return
    order_id = data.get("id")
    if type(order_id) is not int or not 1 <= order_id < 2**63:
        raise ValueError("수선 의뢰 번호를 확인하세요.")
    row = db.execute("""
        SELECT owner,item,quality,condition,reward,reward_quantity,status,repairer,materials FROM footwear_order WHERE id=?
    """, (order_id,)).fetchone()
    if row is None:
        raise ValueError("수선 의뢰를 찾을 수 없습니다.")
    owner, item, quality, condition, reward, quantity, status, repairer, materials = row
    if command == "repair_cancel" and owner == token:
        if status == "cancelled":
            return
        if status == "open":
            return_footwear_order(db, owner, order_id, item, quality, condition, reward, quantity, "cancelled", player, now)
            return
    elif command == "repair_complete" and owner != token:
        if status == "completed" and repairer == token:
            return
        if status == "open":
            for material, amount in json.loads(materials).items():
                take(player, material, count=amount)
            customer = state(db, owner)
            give(customer, item, quality)
            update_player(db, owner, customer)
            give(player, reward, count=quantity)
            player["sew_xp"] += 1
            db.execute("UPDATE footwear_order SET status='completed',repairer=?,settled_at=? WHERE id=?", (token, now, order_id))
            return
    raise ValueError("현재 수선 의뢰를 처리할 수 없습니다.")


def commissions(db, token, player, before, market_name):
    columns = """
        SELECT c.id, c.owner, p.name, c.maker, c.item, c.quantity, c.minimum,
               c.reward, c.deadline, c.status, c.materials, c.assignment, c.market
        FROM commission c JOIN player p ON c.owner=p.token
    """
    active = db.execute(columns + """
        WHERE c.market=? AND c.status IN ('open', 'accepted') ORDER BY c.id DESC
    """, (market_name,)).fetchall()
    upper_id = before - 1 if before is not None else 2**63 - 1
    history_limit = HISTORY_PAGE_SIZE + 1
    history = db.execute("""
        WITH requested AS (
            SELECT id FROM commission WHERE owner=? AND id<=?
              AND status IN ('completed', 'expired', 'cancelled')
            ORDER BY id DESC LIMIT ?
        ), supplied AS (
            SELECT id FROM commission WHERE maker=? AND id<=?
              AND status IN ('completed', 'expired', 'cancelled')
            ORDER BY id DESC LIMIT ?
        ), recent AS (
            SELECT id FROM requested UNION SELECT id FROM supplied
            ORDER BY id DESC LIMIT ?
        )
    """ + columns + """
        JOIN recent ON recent.id=c.id ORDER BY c.id DESC
    """, (token, upper_id, history_limit, token, upper_id, history_limit, history_limit)).fetchall()
    next_before = history[HISTORY_PAGE_SIZE - 1][0] if len(history) > HISTORY_PAGE_SIZE else None
    rows = active + history[:HISTORY_PAGE_SIZE]
    orders = [
        {"id": number, "mine": owner == token, "requester": name, "assigned": maker == token,
         "item": item, "quantity": quantity, "minimum": minimum, "reward": reward,
         "deadline": deadline, "status": status, "materials": json.loads(materials), "assignment": assignment, "market": market,
         "held_quantity": player["bag"].get(item, 0) if maker == token and status == "accepted" else None,
         "eligible_quantity": len(eligible_scores(player, item, minimum))
         if maker == token and status == "accepted" else None}
        for number, owner, name, maker, item, quantity, minimum, reward, deadline, status, materials, assignment, market in rows
    ]
    orders.sort(key=lambda order: order["id"], reverse=True)
    return orders, next_before


def remote_orders(db, token, market):
    rows = db.execute("""
        SELECT id,item,quantity,minimum,market,deadline,status,owner=?
        FROM commission WHERE market<>? AND status IN ('open','accepted')
          AND (owner=? OR maker=?)
        ORDER BY deadline,id LIMIT 10
    """, (token, market, token, token))
    return [{"id": number, "item": item, "quantity": quantity, "minimum": minimum,
             "market": name, "deadline": deadline, "status": status, "mine": bool(mine)}
            for number, item, quantity, minimum, name, deadline, status, mine in rows]


def release_escrow(player, reward, materials):
    give(player, reward)
    for item, count in json.loads(materials).items():
        give(player, item, count=count)


def expire_commissions(db, now):
    rows = db.execute("""
        SELECT id, owner, reward, materials FROM commission
        WHERE status IN ('open', 'accepted') AND deadline<=?
    """, (now,)).fetchall()
    for number, owner, reward, materials in rows:
        requester = state(db, owner)
        release_escrow(requester, reward, materials)
        update_player(db, owner, requester)
        db.execute("UPDATE commission SET status='expired' WHERE id=?", (number,))


def commission_action(db, data, token, player, place, now):
    if place not in TRADE_POSTS:
        raise ValueError("지도에 표시된 교역소에서 주문을 처리할 수 있습니다.")
    command = data["command"]
    if command == "post_order":
        item, reward = data.get("item"), data.get("reward")
        quantity, minimum, minutes = data.get("quantity"), data.get("minimum"), data.get("minutes")
        if not isinstance(item, str) or item not in QUALITY_ITEMS or reward not in MATERIALS:
            raise ValueError("주문품과 보상 재료를 고르세요.")
        if type(quantity) is not int or not 1 <= quantity <= 5:
            raise ValueError("주문 수량은 1~5개입니다.")
        if type(minimum) is not int or not 0 <= minimum <= 90:
            raise ValueError("최소 품질은 0~90입니다.")
        if type(minutes) is not int or not 1 <= minutes <= 1440:
            raise ValueError("마감 시간은 1~1440분입니다.")
        request_id = data.get("request_id")
        if not isinstance(request_id, str) or not 1 <= len(request_id) <= 64:
            raise ValueError("주문 요청 번호가 필요합니다.")
        existing = db.execute(
            "SELECT 1 FROM commission WHERE owner=? AND request_id=?", (token, request_id)
        ).fetchone()
        if existing:
            return
        maximum = max(method["quality"] for method in ORDER_RECIPES[item])
        if minimum > maximum:
            raise ValueError(f"{item}의 제작 가능한 최고 품질은 {maximum}입니다.")
        materials = data.get("materials", {})
        if not isinstance(materials, dict) or any(
            material not in MATERIALS or type(count) is not int or not 1 <= count <= 10
            for material, count in materials.items()
        ):
            raise ValueError("제공 재료는 종류별 1~10개를 지정하세요.")
        take(player, reward)
        for material, count in materials.items():
            take(player, material, count)
        db.execute("""
            INSERT INTO commission(owner,item,quantity,minimum,reward,deadline,request_id,materials,market)
            VALUES (?,?,?,?,?,?,?,?,?)
        """, (token, item, quantity, minimum, reward, now + 60 * minutes, request_id, json.dumps(materials), place))
        return
    number = data.get("id")
    if type(number) is not int or not 1 <= number < 2**63:
        raise ValueError("잘못된 주문 번호입니다.")
    row = db.execute("""
        SELECT owner,maker,item,quantity,minimum,reward,status,materials,assignment FROM commission WHERE id=? AND market=?
    """, (number, place)).fetchone()
    if row is None:
        raise ValueError("이 교역소에서 주문을 찾을 수 없습니다.")
    owner, maker, item, quantity, minimum, reward, status, materials, assignment = row
    if command in ("release_order", "deliver_order") and (command == "release_order" or "assignment" in data):
        expected = data.get("assignment")
        if type(expected) is not int or expected != assignment:
            raise ValueError("주문의 수락 상태가 바뀌었습니다. 다시 확인하세요.")
    if command == "deliver_order" and status == "completed" and maker == token and "assignment" in data:
        # The caller is checking the same already-settled assignment.
        return
    if command == "accept_order" and status == "open" and owner != token:
        db.execute("UPDATE commission SET maker=?,status='accepted',assignment=assignment+1 WHERE id=?",
                   (token, number))
    elif command == "release_order" and status == "accepted" and maker == token:
        db.execute("UPDATE commission SET maker=NULL,status='open' WHERE id=?", (number,))
    elif command == "cancel_order" and status == "open" and owner == token:
        release_escrow(player, reward, materials)
        db.execute("UPDATE commission SET status='cancelled' WHERE id=?", (number,))
    elif command == "deliver_order" and status == "accepted" and maker == token:
        scores = take(player, item, quantity, minimum)
        requester = state(db, owner)
        for score in scores:
            give(requester, item, score)
        release_escrow(player, reward, materials)
        update_player(db, owner, requester)
        db.execute("UPDATE commission SET status='completed' WHERE id=?", (number,))
        mark_starter(db, owner, STARTER_TRADE)
        mark_starter(db, token, STARTER_TRADE)
    else:
        raise ValueError("현재 상태에서 이 주문을 처리할 수 없습니다.")


def location(player):
    return player["x"], player["y"]


def pending_craft(db, token):
    return db.execute(
        "SELECT item,quality,profession,xp,ready_at,quantity,job_id,inputs FROM craft_job WHERE token=?", (token,)
    ).fetchone()


def craft_receipts(db, token):
    rows = db.execute(
        """SELECT item, quantity, quality, command, settled_at FROM craft_receipt
        WHERE token=? ORDER BY settled_at DESC, job_id DESC LIMIT 12""", (token,)
    )
    return [{"item": item, "quantity": quantity, "quality": quality if command == "collect_craft" else None,
             "status": "collected" if command == "collect_craft" else "cancelled", "settled_at": settled_at}
            for item, quantity, quality, command, settled_at in rows]


def village_weather(db, now):
    started, = db.execute("SELECT started_at FROM world WHERE id=1").fetchone()
    elapsed = max(0, now - started)
    day_index = elapsed // DAY_SECONDS
    tide_index = elapsed // TIDE_PHASE_SECONDS
    return {
        "day": day_index + 1,
        "weather": WEATHER_CYCLE[day_index % len(WEATHER_CYCLE)],
        "next_weather": WEATHER_CYCLE[(day_index + 1) % len(WEATHER_CYCLE)],
        "weather_changes_at": started + (day_index + 1) * DAY_SECONDS,
        "tide": TIDE_CYCLE[tide_index % len(TIDE_CYCLE)],
        "next_tide": TIDE_CYCLE[(tide_index + 1) % len(TIDE_CYCLE)],
        "tide_changes_at": started + (tide_index + 1) * TIDE_PHASE_SECONDS,
    }


def bridge_approach(origin, target):
    return target == "북쪽 강다리" and origin != "언덕 마을"


def move_error(origin, target, weather):
    if target not in ADJACENT[origin]:
        return "바로 옆 장소로만 이동할 수 있습니다."
    if (origin, target) == ("동쪽 바위 쉼터", "자작나무 귀환길"):
        return "자작나무 귀환길은 바위 쉼터로 내려오는 길입니다."
    if (origin, target) == ("자작나무 귀환길", "돌턱 내리막"):
        return "돌턱 내리막은 귀환길로 내려오는 길입니다."
    if (origin, target) == ("동쪽 바위 쉼터", "동쪽 고갯마루") and weather["weather"] in THAW_PASSAGE_CLOSURES:
        return "첫서리와 폭설에는 동쪽 고갯마루로 올라갈 수 없습니다."
    entering_wind_trail = (origin, target) in (
        ("동쪽 돌담 쉼터", "돌담 바람길"), ("돌담 바람길", "눈바람 전망턱"),
    )
    if entering_wind_trail and weather["weather"] not in THAW_PASSAGE_CLOSURES:
        return "돌담 바람길과 눈바람 전망턱은 첫서리와 폭설에 들어갈 수 있습니다."
    if (origin, target) == ("눈바람 전망턱", "눈골 오솔길") and weather["weather"] != "폭설":
        return "눈골 오솔길로 들어가는 길은 폭설에만 열립니다."
    if (origin, target) == ("눈골 바람막이", "눈골 돌계단") and weather["weather"] != "폭설":
        return "북쪽 눈골로 올라가는 돌계단은 폭설에만 열립니다."
    if bridge_approach(origin, target) and weather["weather"] == "찬비":
        return "찬비에는 언덕으로 가는 다리 진입이 중단됩니다."
    if target == "서리 전망대" and weather["weather"] == "폭설":
        return "폭설에는 서리 전망대에 들어갈 수 없습니다."
    if weather["weather"] in THAW_PASSAGE_CLOSURES and (origin, target) in (
        ("눈그늘 열매터", "해빙 물길"), ("해빙 물길", "돌여울 둔덕"),
        ("돌여울 둔덕", "자갈 물굽이"), ("자갈 물굽이", "오리나무 둔치"),
        ("오리나무 둔치", "동쪽 바위 쉼터"),
    ):
        return "첫서리와 폭설에는 얼어붙은 물길 너머로 갈 수 없습니다."
    if (origin, target) == ("동쪽 서리 덤불", "돌담 잔가지터"):
        return None
    restriction = HARVEST_RESTRICTIONS.get(target)
    if restriction:
        phase, closures, message = restriction
        if weather[phase] in closures:
            return message
    return None


def terrain_effect(target, weather, footwear, quality, condition):
    cold = WEATHER_COLD[weather["weather"]]
    if target in MOUNTAIN and weather["weather"] != "가을":
        cold += 3
    working = footwear if condition > 0 else None
    wet_cold = 0
    if target == "갯벌" and working != "방수 갯벌화":
        wet_cold = 6
        if working == "갯벌화":
            wet_cold = 1 if quality >= 80 else 3
    rough = target == "갯벌" or (target in MOUNTAIN and weather["weather"] == "폭설")
    remaining = max(0, condition - FOOTWEAR_ROUGH_WEAR) if footwear and rough else condition
    return max(0, cold - FOOTWEAR.get(working, 0)) + wet_cold, remaining


def route_cost(route, weather, player):
    condition = player["footwear_condition"]
    warmth = 0
    for step in route:
        cost, condition = terrain_effect(step, weather, player["footwear"], player["footwear_quality"], condition)
        warmth += cost
    return {"hunger": len(route) * MOVE_HUNGER, "warmth": warmth}, condition


def shortest_route(place, weather, targets):
    return route_for_conditions(place, weather["weather"], weather["tide"], frozenset(targets))


@lru_cache(maxsize=1024)
def route_for_conditions(place, weather_name, tide, targets):
    conditions = {"weather": weather_name, "tide": tide}
    paths = deque([(place, ())])
    visited = {place}
    while paths:
        current, route = paths.popleft()
        if current in targets:
            return route
        for neighbor in ADJACENT[current]:
            if neighbor not in visited and not move_error(current, neighbor, conditions):
                visited.add(neighbor)
                paths.append((neighbor, (*route, neighbor)))
    return None


def next_weather_access(db, place, weather, sites):
    for day in range(len(WEATHER_CYCLE)):
        at = weather["weather_changes_at"] + day * DAY_SECONDS
        future = village_weather(db, at)
        available = [site for site in sites if resource_at(site, future)]
        if available and shortest_route(place, future, available) is not None:
            return at
    return None


def next_harvest_access(db, place, weather, site):
    if HARVEST_RESTRICTIONS[site][0] == "weather":
        return next_weather_access(db, place, weather, (site,))
    horizon = weather["weather_changes_at"] + len(WEATHER_CYCLE) * DAY_SECONDS
    future = weather
    while (at := min(future["weather_changes_at"], future["tide_changes_at"])) < horizon:
        future = village_weather(db, at)
        if resource_at(site, future) and shortest_route(place, future, (site,)) is not None:
            return at
    return None


def visible_wildlife(place, weather, now):
    if place not in WILDLIFE_SITES:
        return []
    started = weather["weather_changes_at"] - weather["day"] * DAY_SECONDS
    elapsed = max(0, now - started)
    sightings = []
    for species, (route, interval, forbidden) in WILDLIFE_ROUTES.items():
        step = elapsed // interval
        site = route[step % len(route)]
        moves_at = started + (step + 1) * interval
        if site == "갯벌":
            if weather["tide"] == "밀물":
                site = "북쪽 강둑"
            moves_at = min(moves_at, weather["tide_changes_at"])
        if site == place and weather["weather"] not in forbidden:
            sightings.append({"species": species, "moves_at": moves_at})
    return sightings


def wildlife_journal(db, token):
    entries = db.execute("""
        SELECT day,species,place,observed_at FROM wildlife_journal
        WHERE resident=? ORDER BY day DESC,observed_at DESC,species LIMIT 10
    """, (token,))
    return [{"day": day, "species": species, "place": place, "observed_at": seen}
            for day, species, place, seen in entries]


def observe_wildlife(db, token, species, place, weather, now):
    if not isinstance(species, str) or not any(
        row["species"] == species for row in visible_wildlife(place, weather, now)
    ):
        raise ValueError("지금 이곳에서 볼 수 있는 동물이 아닙니다.")
    db.execute("""
        INSERT OR IGNORE INTO wildlife_journal(resident,day,species,place,observed_at)
        VALUES (?,?,?,?,?)
    """, (token, weather["day"], species, place, now))


def resource_at(place, weather):
    restriction = HARVEST_RESTRICTIONS.get(place)
    if restriction and weather[restriction[0]] in restriction[1]:
        return None
    return RESOURCES.get(place)


def harvest_changes_at(place, weather, opened):
    restriction = HARVEST_RESTRICTIONS.get(place)
    if not restriction:
        return None
    phase, closures, _ = restriction
    return phase_transition(weather, phase, closures, opened)


def phase_transition(weather, phase, closures, opened):
    states, length = PHASES[phase]
    index = states.index(weather[f"next_{phase}"])
    first_change = weather[f"{phase}_changes_at"]
    for offset in range(len(states)):
        future_open = states[(index + offset) % len(states)] not in closures
        if future_open != opened:
            return first_change + offset * length
    return None


def resource_stock_at(place, row, now):
    capacity = RESOURCE_CAPACITY[place]
    interval = RESOURCE_REGROW_SECONDS.get(place, REGROW_SECONDS)
    if row is None:
        return capacity, 0
    stock, next_at = row
    if now >= next_at:
        recovered = 1 + (now - next_at) // interval
        stock = min(capacity, stock + recovered)
        next_at = 0 if stock == capacity else next_at + recovered * interval
    return stock, next_at


def meal_status(db, token, day):
    portions, claimed, diners = db.execute("""
        SELECT COALESCE((SELECT portions FROM village_meal WHERE day=?), 0),
               EXISTS(SELECT 1 FROM meal_claim WHERE day=? AND token=?),
               (SELECT COUNT(*) FROM meal_claim WHERE day=?)
    """, (day, day, token, day)).fetchone()
    return {"portions": portions, "claimed": bool(claimed), "capacity": MEAL_CAPACITY,
            "prepared": portions + diners, "diners": diners,
            "per_stew": MEAL_CONTRIBUTIONS["마을 스튜"], "contributions": MEAL_CONTRIBUTIONS,
            "recovery": MEAL_HUNGER_RECOVERY}


def community_meal(db, command, token, player, place, day, item):
    if place != "모닥불":
        raise ValueError("마을 모닥불에서 공동 식사에 참여하세요.")
    meal = meal_status(db, token, day)
    if command == "donate_meal":
        if not isinstance(item, str) or item not in MEAL_CONTRIBUTIONS:
            raise ValueError("공동 식사에 기여할 스튜를 고르세요.")
        portions = MEAL_CONTRIBUTIONS[item]
        if meal["portions"] + portions > MEAL_CAPACITY:
            raise ValueError("공동 식사를 담을 자리가 부족합니다.")
        take(player, item)
        db.execute("""
            INSERT INTO village_meal(day,portions) VALUES (?,?)
            ON CONFLICT(day) DO UPDATE SET portions=portions+excluded.portions
        """, (day, portions))
        return
    if meal["claimed"]:
        raise ValueError("오늘 공동 식사를 이미 먹었습니다.")
    if not meal["portions"]:
        raise ValueError("남은 공동 식사가 없습니다.")
    if player["hunger"] == 100:
        raise ValueError("포만감이 충분합니다.")
    db.execute("INSERT INTO meal_claim(day,token) VALUES (?,?)", (day, token))
    db.execute("UPDATE village_meal SET portions=portions-1 WHERE day=?", (day,))
    player["hunger"] = min(100, player["hunger"] + MEAL_HUNGER_RECOVERY)


def firewood_status(db, token, place, day):
    wood, used = db.execute("""
        SELECT COALESCE((SELECT wood FROM regional_firewood WHERE place=? AND day=?), 0),
               EXISTS(SELECT 1 FROM regional_firewood_use WHERE place=? AND day=? AND token=?)
    """, (place, day, place, day, token)).fetchone()
    return {"wood": wood, "used": bool(used), "capacity": FIREWOOD_CAPACITY,
            "recovery": SHARED_FIRE_RECOVERY}


def community_fire(db, command, token, player, place, weather):
    if place not in SHARED_FIRE_PLACES or weather["weather"] not in SHARED_FIRE_WEATHER:
        raise ValueError("첫서리와 폭설에 공동 땔감이 있는 쉼터에서 이용할 수 있습니다.")
    day = weather["day"]
    fire = firewood_status(db, token, place, day)
    if command == "donate_firewood":
        if fire["wood"] == FIREWOOD_CAPACITY:
            raise ValueError("공동 땔감이 가득 찼습니다.")
        take(player, "나무")
        db.execute("""
            INSERT INTO regional_firewood(place,day,wood) VALUES (?,?,1)
            ON CONFLICT(place,day) DO UPDATE SET wood=wood+1
        """, (place, day))
        return
    if fire["used"]:
        raise ValueError("오늘 공동 땔감을 이미 이용했습니다.")
    if not fire["wood"]:
        raise ValueError("남은 공동 땔감이 없습니다.")
    if player["warmth"] == 100:
        raise ValueError("체온이 충분합니다.")
    db.execute("INSERT INTO regional_firewood_use(place,day,token) VALUES (?,?,?)", (place, day, token))
    db.execute("UPDATE regional_firewood SET wood=wood-1 WHERE place=? AND day=?", (place, day))
    player["warmth"] = min(100, player["warmth"] + SHARED_FIRE_RECOVERY)


def board_snapshot(db, token, market, now, known_stamp):
    local_version, shared_version, deadline = db.execute("""
        SELECT local.version, shared.version,
               (SELECT min(expires_at) FROM board_notice WHERE market=? AND closed=0 AND expires_at>?)
        FROM board_market_revision local CROSS JOIN board_revision shared
        WHERE local.market=? AND shared.id=1
    """, (market, now, market)).fetchone()
    stamp = f"{market}:{local_version}:{shared_version}:{deadline or 0}"
    if known_stamp == stamp:
        return {"board_stamp": stamp, "board_unchanged": True}
    return {"board_stamp": stamp, "board": board_status(db, token, market, now),
            "board_goal_history": board_goal_history(db, token),
            "hidden_board": hidden_board_status(db, token, market, now), "board_report_reasons": BOARD_REPORT_REASONS}


def board_status(db, token, market, now):
    reserve_full = shelter_wood(db) + SHELTER_GOAL_WOOD > SHELTER_WOOD_CAPACITY
    notices = db.execute("""
        WITH recent AS (
            SELECT id FROM board_notice n WHERE market=? AND closed=0 AND expires_at>?
              AND NOT EXISTS(SELECT 1 FROM board_hidden h WHERE h.notice_id=n.id AND h.resident=?)
            ORDER BY id DESC LIMIT 20
        ), visible AS (
            SELECT id FROM recent UNION
            SELECT id FROM board_notice WHERE owner=? AND market=? AND closed=0 AND expires_at>?
        )
        SELECT n.id, n.owner, p.name, n.category, n.title, n.body, n.expires_at,
               c.id, c.item, c.quantity, c.minimum, c.status, n.slots,
               (SELECT count(*) FROM board_participant WHERE notice_id=n.id),
               EXISTS(SELECT 1 FROM board_participant WHERE notice_id=n.id AND resident=?),
               EXISTS(SELECT 1 FROM board_report WHERE notice_id=n.id AND reporter=?), n.goal, n.goal_settled,
               (SELECT coalesce(sum(wood),0) FROM board_goal_pledge WHERE notice_id=n.id),
               (SELECT coalesce(sum(wood),0) FROM board_goal_pledge WHERE notice_id=n.id AND donor=?)
        FROM visible JOIN board_notice n USING(id) JOIN player p ON p.token=n.owner
        LEFT JOIN commission c ON c.id=n.order_id AND c.owner=n.owner AND c.market=n.market
        ORDER BY n.id DESC
    """, (market, now, token, token, market, now, token, token, token))
    return [{"id": number, "mine": owner == token, "author": author, "category": category,
             "title": title, "body": body, "expires_at": expires, "reported": bool(reported),
             "goal": {"name": goal, "target": SHELTER_GOAL_WOOD, "progress": pledged,
                      "mine": my_wood, "completed": settled == "completed", "reserve_full": reserve_full}
             if goal else None,
             "participation": {"slots": slots or BOARD_DEFAULT_SLOTS, "count": count, "joined": bool(joined)}
             if category == "공동 작업" else None,
             "order": {"id": order_id, "item": item, "quantity": quantity, "minimum": minimum, "status": status}
             if order_id is not None else None}
            for (number, owner, author, category, title, body, expires, order_id, item, quantity, minimum,
                 status, slots, count, joined, reported, goal, settled, pledged, my_wood) in notices]


def board_goal_history(db, token):
    history = db.execute("""
        WITH owned AS (
            SELECT id FROM board_notice WHERE owner=? AND goal_settled IS NOT NULL ORDER BY id DESC LIMIT 10
        ), contributed AS (
            SELECT p.notice_id AS id FROM board_goal_pledge p JOIN board_notice n ON n.id=p.notice_id
            WHERE p.donor=? AND n.goal_settled IS NOT NULL ORDER BY p.notice_id DESC LIMIT 10
        ), recent AS (
            SELECT id FROM owned UNION SELECT id FROM contributed ORDER BY id DESC LIMIT 10
        )
        SELECT n.id,n.title,n.goal,n.goal_settled,n.owner=?,
               coalesce(p.wood,0)
        FROM recent JOIN board_notice n USING(id)
        LEFT JOIN board_goal_pledge p ON p.notice_id=n.id AND p.donor=?
        ORDER BY n.id DESC
    """, (token, token, token, token))
    return [{"id": number, "title": title, "goal": goal, "result": result, "owner": bool(owner),
             "contributed": wood}
            for number, title, goal, result, owner, wood in history]


def hidden_board_status(db, token, market, now):
    return [{"id": number, "title": title} for number, title in db.execute("""
        SELECT n.id,n.title FROM board_hidden h JOIN board_notice n ON n.id=h.notice_id
        WHERE h.resident=? AND n.market=? AND n.closed=0 AND n.expires_at>? ORDER BY n.id DESC LIMIT 20
    """, (token, market, now))]


def board_safety_action(db, data, token, place, now):
    number, command = data.get("id"), data["command"]
    if type(number) is not int or not 1 <= number < 2**63:
        raise ValueError("게시글 번호가 잘못됐습니다.")
    if command == "board_unhide":
        db.execute("""
            DELETE FROM board_hidden WHERE resident=? AND notice_id=?
            AND EXISTS(SELECT 1 FROM board_notice WHERE id=? AND market=?)
        """, (token, number, number, place))
        return
    row = db.execute("SELECT owner FROM board_notice WHERE id=? AND market=? AND closed=0 AND expires_at>?",
                     (number, place, now)).fetchone()
    if row is None or row[0] == token:
        raise ValueError("다른 주민의 유효한 게시글을 고르세요.")
    if command == "board_hide":
        db.execute("INSERT OR IGNORE INTO board_hidden(resident,notice_id) VALUES (?,?)", (token, number))
        return
    reason = data.get("reason")
    if reason not in BOARD_REPORT_REASONS:
        raise ValueError("신고 사유를 고르세요.")
    db.execute("""
        INSERT OR IGNORE INTO board_report(notice_id,reporter,reason,reported_at) VALUES (?,?,?,?)
    """, (number, token, reason, now))


def pending_board_reports(db):
    cases = db.execute("""
        WITH pending AS (
            SELECT notice_id, count(*) AS total, min(reported_at) AS oldest
            FROM board_report WHERE reviewed_at IS NULL GROUP BY notice_id
            ORDER BY oldest, notice_id LIMIT 20
        )
        SELECT p.notice_id, p.total, p.oldest, n.category, n.title, n.body, n.closed
        FROM pending p JOIN board_notice n ON n.id=p.notice_id ORDER BY p.oldest, p.notice_id
    """)
    return [{"id": number, "reports": total, "oldest": oldest, "category": category,
             "title": title, "body": body, "closed": bool(closed),
             "reasons": dict(db.execute("""
                 SELECT reason,count(*) FROM board_report WHERE notice_id=? AND reviewed_at IS NULL GROUP BY reason
             """, (number,)))}
            for number, total, oldest, category, title, body, closed in cases]


def review_board_reports(db, number, decision, now):
    if not 1 <= number < 2**63 or decision not in ("dismiss", "remove"):
        raise ValueError("게시글 번호와 검토 결과를 확인하세요.")
    db.execute("BEGIN IMMEDIATE")
    change = db.execute("""
        UPDATE board_report SET reviewed_at=? WHERE notice_id=? AND reviewed_at IS NULL
    """, (now, number))
    if not change.rowcount:
        raise ValueError("미처리 신고가 없습니다.")
    if decision == "remove":
        refund_board_goal(db, number)
        db.execute("UPDATE board_notice SET closed=1 WHERE id=?", (number,))
    db.execute("INSERT INTO board_review(notice_id,decision,report_count,reviewed_at) VALUES (?,?,?,?)",
               (number, decision, change.rowcount, now))
    db.commit()


def shelter_wood(db):
    stock = db.execute("SELECT wood FROM shelter_reserve WHERE id=1").fetchone()
    return stock[0] if stock else 0


def shelter_wood_used(db, token, day):
    return db.execute("SELECT 1 FROM shelter_wood_claim WHERE day=? AND resident=?",
                      (day, token)).fetchone() is not None


def refund_goal_wood(db, donor, wood):
    resident = state(db, donor)
    give(resident, "나무", count=wood)
    update_player(db, donor, resident)


def refund_board_goal(db, number):
    pending = db.execute("""
        UPDATE board_notice SET goal_settled='refunded'
        WHERE id=? AND goal IS NOT NULL AND goal_settled IS NULL
    """, (number,))
    if pending.rowcount:
        for donor, wood in db.execute("SELECT donor,wood FROM board_goal_pledge WHERE notice_id=?", (number,)):
            refund_goal_wood(db, donor, wood)


def expire_board_goals(db, now):
    numbers = db.execute("""
        SELECT id FROM board_notice
        WHERE closed=0 AND goal IS NOT NULL AND goal_settled IS NULL AND expires_at<=?
    """, (now,)).fetchall()
    for (number,) in numbers:
        refund_board_goal(db, number)


def pledge_board_goal(db, token, number, place, now):
    if type(number) is not int or not 1 <= number < 2**63:
        raise ValueError("게시글 번호가 잘못됐습니다.")
    eligible = db.execute("""
        SELECT 1 FROM board_notice n
        WHERE n.id=? AND n.goal=? AND n.market=? AND n.goal_settled IS NULL AND n.closed=0 AND n.expires_at>?
          AND (n.owner=? OR EXISTS(
               SELECT 1 FROM board_participant WHERE notice_id=n.id AND resident=?))
    """, (number, SHELTER_GOAL, place, now, token, token)).fetchone()
    if eligible is None:
        raise ValueError("참가 중인 유효한 준비 목표를 고르세요.")
    progress, = db.execute("SELECT coalesce(sum(wood),0) FROM board_goal_pledge WHERE notice_id=?",
                           (number,)).fetchone()
    completes = progress + 1 == SHELTER_GOAL_WOOD
    if completes and shelter_wood(db) + SHELTER_GOAL_WOOD > SHELTER_WOOD_CAPACITY:
        raise ValueError("산속 쉼터에 땔감을 더 보관할 자리가 없습니다.")
    donor = state(db, token)
    take(donor, "나무")
    update_player(db, token, donor)
    db.execute("""
        INSERT INTO board_goal_pledge(notice_id,donor,wood) VALUES (?,?,1)
        ON CONFLICT(notice_id,donor) DO UPDATE SET wood=wood+1
    """, (number, token))
    if completes:
        db.execute("UPDATE board_notice SET goal_settled='completed' WHERE id=?", (number,))
        db.execute("""
            INSERT INTO shelter_reserve(id,wood) VALUES (1,?)
            ON CONFLICT(id) DO UPDATE SET wood=wood+excluded.wood
        """, (SHELTER_GOAL_WOOD,))


def board_action(db, data, token, place, now):
    if place not in TRADE_POSTS:
        raise ValueError("교역소에서만 게시판을 이용할 수 있습니다.")
    command = data["command"]
    if command == "board_pledge":
        pledge_board_goal(db, token, data.get("id"), place, now)
        return
    if command in ("board_hide", "board_unhide", "board_report"):
        board_safety_action(db, data, token, place, now)
        return
    if command in ("board_join", "board_leave"):
        board_participation(db, token, data.get("id"), command == "board_join", place, now)
        return
    if command == "board_close":
        number = data.get("id")
        if type(number) is not int or not 1 <= number < 2**63:
            raise ValueError("게시글 번호가 잘못됐습니다.")
        closed = db.execute("""
            UPDATE board_notice SET closed=1 WHERE id=? AND owner=? AND market=? AND closed=0 AND expires_at>?
        """, (number, token, place, now))
        if not closed.rowcount:
            raise ValueError("현재 닫을 수 있는 내 게시글이 아닙니다.")
        refund_board_goal(db, number)
        return
    category, title, body, minutes = (data.get(key) for key in ("category", "title", "body", "minutes"))
    if category not in BOARD_CATEGORIES:
        raise ValueError("교역 또는 공동 작업을 고르세요.")
    if not isinstance(title, str) or not 1 <= len(title.strip()) <= 40:
        raise ValueError("게시 제목을 1~40자로 입력하세요.")
    if not isinstance(body, str) or not 1 <= len(body.strip()) <= 300:
        raise ValueError("게시 내용을 1~300자로 입력하세요.")
    if type(minutes) is not int or not 1 <= minutes <= 120:
        raise ValueError("게시 기간은 1~120분입니다.")
    if db.execute("""
        SELECT 1 FROM board_notice WHERE owner=? AND category=? AND market=? AND closed=0 AND expires_at>? LIMIT 1
    """, (token, category, place, now)).fetchone():
        raise ValueError("같은 분류의 기존 게시글을 닫은 뒤 등록하세요.")
    order_id = data.get("order_id")
    if order_id is not None:
        if category != "교역" or type(order_id) is not int or not 1 <= order_id < 2**63:
            raise ValueError("교역 글에서만 주문 번호를 연결할 수 있습니다.")
        order = db.execute("""
            SELECT 1 FROM commission WHERE id=? AND owner=? AND market=? AND status IN ('open','accepted')
        """, (order_id, token, place)).fetchone()
        if order is None:
            raise ValueError("진행 중인 내 주문을 고르세요.")
    slots = data.get("slots")
    if category == "공동 작업":
        slots = BOARD_DEFAULT_SLOTS if slots is None else slots
        if type(slots) is not int or not 1 <= slots <= BOARD_MAX_SLOTS:
            raise ValueError("공동 작업 참가 정원은 1~8명입니다.")
    elif slots is not None:
        raise ValueError("공동 작업 글에서만 참가 정원을 정할 수 있습니다.")
    goal = data.get("goal")
    if goal is not None and (category != "공동 작업" or goal != SHELTER_GOAL):
        raise ValueError("공동 작업에서만 준비 목표를 선택할 수 있습니다.")
    db.execute("""
        INSERT INTO board_notice(owner,category,title,body,expires_at,order_id,slots,goal,market) VALUES (?,?,?,?,?,?,?,?,?)
    """, (token, category, title.strip(), body.strip(), now + 60 * minutes, order_id, slots, goal, place))


def board_participation(db, token, number, joining, place, now):
    if type(number) is not int or not 1 <= number < 2**63:
        raise ValueError("게시글 번호가 잘못됐습니다.")
    row = db.execute("""
        SELECT owner,slots,goal_settled FROM board_notice
        WHERE id=? AND market=? AND category='공동 작업' AND closed=0 AND expires_at>?
    """, (number, place, now)).fetchone()
    if row is None or row[0] == token:
        raise ValueError("진행 중인 다른 주민의 공동 작업을 고르세요.")
    if not joining:
        left = db.execute("DELETE FROM board_participant WHERE notice_id=? AND resident=?", (number, token))
        if left.rowcount and row[2] is None:
            pledge = db.execute("""
                SELECT wood FROM board_goal_pledge WHERE notice_id=? AND donor=?
            """, (number, token)).fetchone()
            if pledge:
                db.execute("DELETE FROM board_goal_pledge WHERE notice_id=? AND donor=?", (number, token))
                refund_goal_wood(db, token, pledge[0])
        return
    count, joined = db.execute("""
        SELECT count(*), coalesce(max(resident=?),0) FROM board_participant WHERE notice_id=?
    """, (token, number)).fetchone()
    if joined:
        return
    if count >= (row[1] or BOARD_DEFAULT_SLOTS):
        raise ValueError("공동 작업 참가 정원이 찼습니다.")
    db.execute("INSERT INTO board_participant(notice_id,resident) VALUES (?,?)", (number, token))


def warehouse_status(db, token):
    stock = dict(db.execute("SELECT item,quantity FROM warehouse_stock"))
    resident_id, = db.execute("SELECT resident_id FROM player WHERE token=?", (token,)).fetchone()
    role = warehouse_role(db, token)
    transfers = [
        {"resident": resident, "item": item, "change": change, "occurred_at": when}
        for resident, item, change, when in db.execute("""
            SELECT p.name, e.item, e.change, e.occurred_at
            FROM warehouse_entry e JOIN player p ON e.resident=p.token ORDER BY e.id DESC LIMIT 10
        """)
    ]
    permissions = []
    if role == "manager":
        permissions = [
            {"actor": actor, "resident_id": target, "enabled": bool(enabled), "occurred_at": when}
            for actor, target, enabled, when in db.execute("""
                SELECT actor.name,target.resident_id,e.enabled,e.occurred_at
                FROM warehouse_permission_entry e JOIN player actor ON actor.token=e.actor
                JOIN player target ON target.token=e.target ORDER BY e.id DESC LIMIT 10
            """)
        ]
    return {"stock": {item: stock.get(item, 0) for item in MATERIALS},
            "resident_id": resident_id, "role": role, "transfers": transfers, "permissions": permissions,
            "capacity": WAREHOUSE_ITEM_CAPACITY, "transfer_max": WAREHOUSE_TRANSFER_MAX}


def warehouse_role(db, token):
    row = db.execute("SELECT role FROM warehouse_role WHERE resident=?", (token,)).fetchone()
    return row[0] if row else "resident"


def warehouse_resident(db, resident_id):
    if not isinstance(resident_id, str) or len(resident_id) != 16:
        raise ValueError("주민 번호를 확인하세요.")
    row = db.execute("SELECT token FROM player WHERE resident_id=?", (resident_id,)).fetchone()
    if row is None:
        raise ValueError("해당 주민 번호를 찾을 수 없습니다.")
    return row[0]


def set_warehouse_permission(db, actor, resident_id, enabled, now):
    if warehouse_role(db, actor) != "manager":
        raise ValueError("창고 관리자만 출고 권한을 변경할 수 있습니다.")
    if type(enabled) is not bool:
        raise ValueError("지정 또는 해제를 선택하세요.")
    target = warehouse_resident(db, resident_id)
    if warehouse_role(db, target) == "manager":
        raise ValueError("창고 관리자의 권한은 게임에서 변경할 수 없습니다.")
    if enabled:
        change = db.execute("INSERT OR IGNORE INTO warehouse_role(resident,role) VALUES (?, 'keeper')", (target,))
    else:
        change = db.execute("DELETE FROM warehouse_role WHERE resident=? AND role='keeper'", (target,))
    if change.rowcount:
        db.execute("""
            INSERT INTO warehouse_permission_entry(actor,target,enabled,occurred_at) VALUES (?,?,?,?)
        """, (actor, target, enabled, now))


def warehouse_action(db, data, token, player, place, now):
    if place != "공동 창고":
        raise ValueError("공동 창고에서만 재고와 권한을 변경할 수 있습니다.")
    command = data["command"]
    if command == "warehouse_permission":
        set_warehouse_permission(db, token, data.get("resident_id"), data.get("enabled"), now)
        return
    withdrawing = command == "warehouse_withdraw"
    item, quantity = data.get("item"), data.get("quantity")
    if not isinstance(item, str) or item not in MATERIALS:
        raise ValueError("창고에 보관할 재료를 고르세요.")
    if type(quantity) is not int or not 1 <= quantity <= WAREHOUSE_TRANSFER_MAX:
        raise ValueError(f"창고 입출고는 한 번에 1~{WAREHOUSE_TRANSFER_MAX}개입니다.")
    change = -quantity if withdrawing else quantity
    request_id = data.get("request_id")
    if request_id is not None:
        if not isinstance(request_id, str) or not 1 <= len(request_id) <= 64:
            raise ValueError("창고 요청 번호가 잘못됐습니다.")
        previous = db.execute("""
            SELECT item,change FROM warehouse_entry WHERE resident=? AND request_id=?
        """, (token, request_id)).fetchone()
        if previous is not None:
            if previous != (item, change):
                raise ValueError("이 요청 번호는 다른 창고 이동에 사용됐습니다.")
            return
    if withdrawing and warehouse_role(db, token) == "resident":
        raise ValueError("창고 관리자나 출고 담당자만 꺼낼 수 있습니다.")
    row = db.execute("SELECT quantity FROM warehouse_stock WHERE item=?", (item,)).fetchone()
    current = row[0] if row else 0
    if withdrawing:
        if current < quantity:
            raise ValueError("공동 창고 재고가 부족합니다.")
        give(player, item, count=quantity)
    else:
        if current + quantity > WAREHOUSE_ITEM_CAPACITY:
            raise ValueError("창고의 재료 보관 한도를 넘습니다.")
        take(player, item, quantity)
    db.execute("""
        INSERT INTO warehouse_stock(item,quantity) VALUES (?,?)
        ON CONFLICT(item) DO UPDATE SET quantity=excluded.quantity
    """, (item, current + change))
    db.execute("INSERT INTO warehouse_entry(resident,item,change,occurred_at,request_id) VALUES (?,?,?,?,?)",
               (token, item, change, now, request_id))


def grant_warehouse_manager(resident_id):
    with closing(connect()) as db:
        db.execute("BEGIN IMMEDIATE")
        token = warehouse_resident(db, resident_id)
        db.execute("""
            INSERT INTO warehouse_role(resident,role) VALUES (?, 'manager')
            ON CONFLICT(resident) DO UPDATE SET role='manager'
        """, (token,))
        db.commit()


COOKING_PLACES = {
    "quick": ("모닥불", "동쪽 바위 쉼터"),
    "slow": ("모닥불", "동쪽 돌담 쉼터"),
    "frost_berry_tea": ("고지대 쉼터", "얼음 골짜기 쉼터", "동쪽 돌담 쉼터"),
    "cave_fish": ("돌굴 쉼터",),
    "salt_fish": ("모닥불", "해안 쉼터"),
    "chestnut": ("모닥불", "산속 쉼터", "눈골 바람막이"),
    "hill_tea": ("모닥불", "언덕 마을"),
    "hill_tea_rich": ("모닥불", "언덕 마을"),
}


def cooking_places(method):
    return COOKING_PLACES.get(method, ("모닥불",))


def order_recipes():
    result = {}
    for station, _, profession, methods in STATION_CRAFTS:
        for method, (item, materials, minimum_xp, quality) in methods.items():
            if item in QUALITY_ITEMS:
                result.setdefault(item, []).append({
                    "method": method, "materials": materials, "quality": quality, "minimum_xp": minimum_xp,
                    "profession": profession, "places": [station], "seconds": CRAFT_SECONDS[method],
                })
    for method, (item, materials, minimum_xp, _, quality) in RECIPES.items():
        result.setdefault(item, []).append({
            "method": method, "materials": materials, "quality": quality, "minimum_xp": minimum_xp,
            "profession": "요리", "places": cooking_places(method), "seconds": CRAFT_SECONDS[method],
            "tools": COOKING_TOOLS.get(method, ()),
        })
    return result


ORDER_RECIPES = order_recipes()
ORDER_RECIPE_STAMP = sha256(json.dumps(ORDER_RECIPES, sort_keys=True).encode()).hexdigest()[:16]


def craft_capacity(place, player):
    recipes = [(method, item, materials, xp, profession, ())
               for method, (station, profession, _, (item, materials, xp, _)) in STATION_METHODS.items()
               if station == place]
    recipes.extend((method, item, materials, xp, "cook_xp", COOKING_TOOLS.get(method, ()))
                   for method, (item, materials, xp, _, _) in RECIPES.items() if place in cooking_places(method))
    result = {}
    bag = player["bag"]
    for method, item, materials, xp, profession, tools in recipes:
        missing_tools = [tool for tool in tools if not bag.get(tool, 0)]
        maximum = min(5, *(bag.get(material, 0) // amount for material, amount in materials.items()))
        reason = None
        if player[profession] < xp:
            reason = "숙련 부족"
        elif missing_tools:
            reason = "필요 도구: " + ", ".join(missing_tools)
        elif not maximum:
            reason = "재료 부족"
        result[method] = {"item": item, "maximum": 0 if reason else maximum, "reason": reason}
    return result


def recipe_snapshot(trade_post, known_stamp):
    if not trade_post:
        return {"order_recipes": None}
    if known_stamp == ORDER_RECIPE_STAMP:
        return {"recipe_stamp": ORDER_RECIPE_STAMP, "recipes_unchanged": True}
    return {"recipe_stamp": ORDER_RECIPE_STAMP, "order_recipes": ORDER_RECIPES}



def can_use_basket(player, item, place):
    eligible = item in BASKET_RESOURCES or (item == "나무" and place in BASKET_WOOD_SITES)
    return eligible and player["bag"].get("나무 바구니", 0) > 0


def can_use_expedition_pack(player, item, place):
    return item is not None and place in EXPEDITION_SITES and player["bag"].get("가죽 원정 가방", 0) > 0


def recovery_harvest(place, weather, harvest, items, need):
    available = {row["place"]: row["item"] for row in harvest
                 if row["item"] in items and row["open"] and row["stock"] > 0}
    route = shortest_route(place, weather, available) if available else None
    if route is None:
        return {"action": f"{need}에 쓸 재료를 채집할 수 있는 곳이 없습니다. 채집터와 날씨를 확인하세요."}
    target = route[-1] if route else place
    action = f"{target}에서 {available[target]} 채집으로 {need}에 필요한 재료를 구하세요."
    return {"action": action, "route": route} if route else {"action": action, "command": "gather"}


def can_use_ember_kit(place, weather):
    return place not in SHELTERS and place not in LOWLAND and weather["weather"] != "가을"


def survival_hint(player, place, weather, shelter_route, reserve, reserve_used, harvest, fire, reserved_tea):
    if player["warmth"] == 0:
        warm_food = next((item for item in WARM_FOOD if player["bag"].get(item, 0)
                          and not (reserved_tea and item == "서리 열매차")), None)
        if warm_food:
            return {"action": f"{warm_food}로 체온을 회복하세요.", "command": "eat", "item": warm_food}
    if player["hunger"] == 0:
        food = next((item for item in FOOD if player["bag"].get(item, 0)
                     and not (reserved_tea and item == "서리 열매차")), None)
        if food:
            return {"action": f"{food}으로 포만감을 회복하세요.", "command": "eat", "item": food}
        return recovery_harvest(place, weather, harvest, FOOD, "포만감 회복")
    if player["warmth"] == 0:
        if reserve and not reserve_used:
            return {"action": "쉼터 예비 땔감으로 몸을 녹이세요.", "command": "use_shelter_reserve"}
        if fire and fire["wood"] and not fire["used"]:
            return {"action": "공동 땔감으로 몸을 녹이세요.", "command": "use_shared_fire"}
        if player["bag"].get("원정 불씨통", 0) and can_use_ember_kit(place, weather):
            return {"action": "원정 불씨통으로 체온을 회복하세요.", "command": "use_ember_kit"}
        if player["bag"].get("나무", 0):
            if place in SHELTERS:
                return {"action": "나무로 몸을 녹이세요.", "command": "warm_up"}
            return {"action": "가까운 대피처에서 나무로 몸을 녹이세요.", "route": shelter_route}
        return recovery_harvest(place, weather, harvest, ("나무",), "체온 회복")
    return None



def can_spare_order_item(player, item, assignments):
    # Consuming an item removes its lowest quality first.
    scores = sorted(player["quality"].get(item, ()))[1:]
    reserved = 0
    demands = sorted(((minimum, quantity) for name, quantity, minimum in assignments if name == item),
                     reverse=True)
    for minimum, quantity in demands:
        reserved += quantity
        if sum(score >= minimum for score in scores) < reserved:
            return False
    return True


def add_trip_recovery(db, token, player, guide, fire, place, weather, stone_shelter_route, warehouse_convoy=None):
    guide = guide or {}
    harvest_return = guide.get("harvest_return", {})
    windbreak = harvest_return.get("windbreak", {})
    warehouse = guide.get("warehouse_alternative", {})
    forecasts = (guide, stone_shelter_route, warehouse_convoy, guide.get("early_entry"), guide.get("reopening_route"),
                 harvest_return, windbreak,
                 harvest_return.get("after_close") if harvest_return.get("at_source") else None,
                 windbreak.get("warmed_return"), warehouse, warehouse.get("station"), guide.get("station_route"),
                 guide.get("craft_departure"), guide.get("delivery_route"),
                 *(plan.get(leg) for plan in guide.get("bank_order_routes", ()) if "at" not in plan
                   for leg in ("station", "delivery")),
                 *guide.get("delivery_alternatives", ()), *guide.get("alternative_sources", ()),
                 *(source.get("field_return") for source in guide.get("alternative_sources", ())),
                 *(guide.get("station_route") or {}).get("alternatives", ()))
    risks = [forecast for forecast in forecasts if (
        forecast and forecast.get("arrival") and not all(forecast["arrival"].values())
    )]
    if not risks:
        return
    assignments = db.execute(
        "SELECT item,quantity,minimum FROM commission WHERE maker=? AND status='accepted'", (token,),
    ).fetchall()
    protected = {item for item, _, _ in assignments}
    if warehouse_convoy:
        protected.update(warehouse_convoy["cargo"])
    if "서리 열매차" in protected and can_spare_order_item(player, "서리 열매차", assignments):
        protected.remove("서리 열매차")
    trip = guide.get("recipe_trip")
    if trip:
        materials = ORDER_RECIPES[trip["item"]][trip["method_index"]]["materials"]
        remaining = guide.get("craft_goal", {}).get("remaining", 1)
        spare_spring_fish = (
            guide.get("place") == "동쪽 샘터" and "생선" in materials
            and player["bag"].get("생선", 0) > materials["생선"] * remaining
        )
        protected.update(item for item in materials if item != "생선" or not spare_spring_fish)
    for forecast in risks:
        cold, hungry = (forecast["arrival"][stat] == 0 for stat in ("warmth", "hunger"))
        actions = []
        if cold and fire and fire["wood"] and not fire["used"] and player["warmth"] < 100:
            actions.append({"command": "use_shared_fire"})
        if (cold and forecast is harvest_return and harvest_return.get("at_source")
                and place in EASTERN_HARVEST_RETREATS and can_use_ember_kit(place, weather)
                and player["bag"].get("원정 불씨통", 0)
                and min(100, player["warmth"] + EMBER_KIT_RECOVERY) > forecast["cost"]["warmth"]):
            if can_spare_order_item(player, "원정 불씨통", assignments):
                actions.append({"command": "use_ember_kit"})
        food = next((
            item for item in FOOD if player["bag"].get(item, 0) and item not in protected
            and ((cold and item in WARM_FOOD and player["warmth"] < 100)
                 or (hungry and player["hunger"] < 100))
        ), None)
        if food:
            actions.append({"command": "eat", "item": food})
        if actions:
            forecast["recovery"] = actions


def starter_hint(flags, place, player, weather, job):
    if not flags["gathered"]:
        target, action = "숲", "나무를 채집하세요."
    elif not flags["cooked"]:
        if job:
            return {"target": None, "action": "제작이 끝나면 완성품을 받으세요.", "route": []}
        if not player["bag"].get("나무", 0):
            target, action = "숲", "요리에 필요한 나무를 채집하세요."
        elif not player["bag"].get("생선", 0):
            target, action = "물가", "요리에 필요한 생선을 채집하세요."
        else:
            target, action = "모닥불", "빠르게 굽기로 보존식을 만드세요."
    elif not flags["traded"]:
        target, action = "장터", "다른 주민과 교환하거나 주문을 납품하세요."
    else:
        return None
    return {"target": target, "action": action, "route": shortest_route(place, weather, (target,))}


def snow_expedition(place, weather, player, shelter_route, destination):
    targets = (destination,)
    route = shortest_route(place, weather, targets)
    opened = weather["weather"] != "폭설"
    return {
        **travel_forecast(route, weather, player, shelter_route),
        "destination": destination, "pass_open": opened,
        "changes_at": phase_transition(weather, "weather", ("폭설",), opened),
        "snow_route": shortest_route(place, {**weather, "weather": "폭설"}, targets),
    }


def western_expedition(place, weather, player, shelter_route):
    if place not in WEST_WOODS:
        return None
    destination = "서쪽 바람막이" if place == "돌굴 쉼터" else "돌굴 쉼터"
    return snow_expedition(place, weather, player, shelter_route, destination)


def highland_expedition(place, weather, player, shelter_route):
    if place not in HIGHLANDS:
        return None
    destination = "언덕 교역소" if place == "고지대 쉼터" else "고지대 쉼터"
    return snow_expedition(place, weather, player, shelter_route, destination)



def ice_valley_expedition(place, weather, player, shelter_route):
    if place != "고지대 쉼터" and place not in ICE_VALLEY:
        return None
    destination = "고지대 쉼터" if place in {"얼음 골짜기 쉼터", "눈그늘 열매터"} else "얼음 골짜기 쉼터"
    expedition = snow_expedition(place, weather, player, shelter_route, destination)
    if place in THAW_INTERIOR or place == "눈그늘 열매터":
        opened = weather["weather"] not in THAW_PASSAGE_CLOSURES
        expedition["thaw_passage"] = {
            "open": opened, "changes_at": phase_transition(weather, "weather", THAW_PASSAGE_CLOSURES, opened),
            "return_only": not opened and place != "눈그늘 열매터",
        }
    return expedition


def snapshot(db, token, player, weather, now, history_before=None, board_stamp=None, recipe_stamp=None, repair_after=None, harvest_target=None, recipe_trip=None, offer_stamp=None, warehouse_trip=False):
    job = pending_craft(db, token)
    place = next(name for name, coords in PLACES.items() if coords == location(player))
    capacity = craft_capacity(place, player)
    destinations = [name for name in ADJACENT[place] if not move_error(place, name, weather)]
    shelter_route = shortest_route(place, weather, SHELTERS)
    shelter_cost = route_cost(shelter_route, weather, player)[0] if shelter_route else None
    resource = resource_at(place, weather)
    stock_rows = {name: (stock, next_at) for name, stock, next_at in db.execute(
        "SELECT place,stock,next_at FROM resource_stock")}
    harvest = []
    stock, next_at = None, 0
    for name, item in RESOURCES.items():
        opened = resource_at(name, weather) is not None
        quantity, regrow_at = resource_stock_at(name, stock_rows.get(name), now) if opened else (None, 0)
        harvest.append({"place": name, "item": item, "open": opened,
                        "stock": quantity, "capacity": RESOURCE_CAPACITY[name], "regrow_at": regrow_at or None,
                        "changes_at": harvest_changes_at(name, weather, opened)})
        if name == place:
            stock, next_at = quantity, regrow_at
    routes_to_markets = market_routes(db, place, weather, player, shelter_route)
    markets = {entry["place"]: entry for entry in routes_to_markets}
    accepted = []
    if recipe_trip:
        accepted = db.execute("""
            SELECT id, assignment, market, quantity, minimum, deadline FROM commission
            WHERE maker=? AND item=? AND status='accepted' ORDER BY deadline, id
        """, (token, recipe_trip["item"])).fetchall()
        if "order_id" in recipe_trip:
            method = ORDER_RECIPES[recipe_trip["item"]][recipe_trip["method_index"]]
            accepted = [order for order in accepted if (
                (order[0], order[1]) == (recipe_trip["order_id"], recipe_trip["assignment"])
                and method["quality"] >= order[4]
            )]
            if not accepted:
                recipe_trip = harvest_target = None
    harvest_route = None
    if harvest_target or recipe_trip:
        harvest_route = {}
        if harvest_target:
            selected = next(row for row in harvest if row["place"] == harvest_target)
            route = shortest_route(place, weather, (harvest_target,)) if selected["open"] else None
            harvest_route = {**selected, **travel_forecast(route, weather, player, shelter_route)}
            restocks_after_closing = (
                selected["stock"] == 0 and selected["changes_at"] is not None
                and selected["regrow_at"] is not None and selected["regrow_at"] >= selected["changes_at"]
            )
            if (route is None or restocks_after_closing) and harvest_target in HARVEST_RESTRICTIONS:
                access = next_harvest_access(db, place, weather, harvest_target)
                if access is not None:
                    harvest_route["route_reopens_at"] = access
                    expected_stock, _ = resource_stock_at(harvest_target, stock_rows.get(harvest_target), access)
                    condition = HARVEST_RESTRICTIONS[harvest_target][0]
                    future = village_weather(db, access)
                    harvest_route["reopening"] = {
                        condition: future[condition], "stock": expected_stock,
                    }
                    future_route = shortest_route(place, future, (harvest_target,))
                    harvest_route["reopening_route"] = travel_forecast(future_route, future, player, shelter_route)
            if harvest_target == "동쪽 서리 덤불" and not selected["open"]:
                camp = EASTERN_HARVEST_RETREATS[harvest_target]
                stage = shortest_route(place, weather, (camp,))
                if stage is not None:
                    phase, closures, _ = HARVEST_RESTRICTIONS[harvest_target]
                    harvest_route["early_entry"] = {
                        **travel_forecast(stage, weather, player, shelter_route),
                        "at": phase_transition(weather, phase, closures, False),
                    }
        if recipe_trip:
            station = recipe_trip["station"]
            return_route = shortest_route(place, weather, (station,))
            method = ORDER_RECIPES[recipe_trip["item"]][recipe_trip["method_index"]]
            harvest_route["recipe_trip"] = recipe_trip
            candidates = [
                (markets[market]["route"] is None, deadline, order_id, quantity - held, minimum, market)
                for order_id, _, market, quantity, minimum, deadline in accepted
                if method["quality"] >= minimum
                and markets[market].get("reopens_at", 0) < deadline
                and (held := len(eligible_scores(player, recipe_trip["item"], minimum))) < quantity
            ]
            batch = 1
            if candidates:
                _, deadline, order_id, remaining, minimum, target_market = min(candidates)
                in_progress = min(remaining, job[5]) if (
                    job and job[0] == recipe_trip["item"] and job[1] >= minimum
                ) else 0
                remaining -= in_progress
                batch = min(remaining, 5)
                goal = {"id": order_id, "remaining": remaining, "batch": batch}
                if in_progress:
                    goal["in_progress"] = in_progress
                harvest_route["craft_goal"] = goal
                harvest_route["craft_deadline"] = deadline
                completion = None
                if in_progress and not remaining:
                    completion = int(job[4])
                elif not job and place == station and player["hunger"] and player["warmth"]:
                    if capacity[method["method"]]["maximum"] >= remaining:
                        completion = now + method["seconds"] * remaining
                if completion is not None:
                    if min(weather["weather_changes_at"], weather["tide_changes_at"]) <= completion:
                        future = village_weather(db, completion)
                        future_route = shortest_route(place, future, (target_market,))
                        future_shelter = shortest_route(place, future, SHELTERS)
                        forecast = travel_forecast(future_route, future, player, future_shelter)
                        current = markets[target_market]
                        if future_route != current["route"] or forecast.get("cost") != current.get("cost"):
                            harvest_route["craft_departure"] = {
                                "market": target_market, "weather": future["weather"], **forecast,
                            }
                    if completion >= deadline:
                        harvest_route["craft_late"] = True
            missing = {
                item: count * batch - player["bag"].get(item, 0)
                for item, count in method["materials"].items()
                if count * batch > player["bag"].get(item, 0)
            }
            harvest_route["missing_materials"] = missing
            entry = harvest_route.get("early_entry")
            if entry and candidates and harvest_route["item"] in missing:
                entry["misses_deadline"] = entry["at"] + method["seconds"] * remaining >= deadline
            alternatives = []
            for source in harvest:
                item = source["item"]
                if item not in missing or not source["open"] or source["place"] == harvest_target:
                    continue
                path = shortest_route(place, weather, (source["place"],))
                if path is not None:
                    forecast = travel_forecast(path, weather, player, shelter_route)
                    arrival = forecast.get("arrival", {stat: player[stat] for stat in ("warmth", "hunger")})
                    alternative = {**source, "steps": len(path), "arrival": arrival}
                    if forecast.get("shelter_detour"):
                        alternative["shelter_detour"] = forecast["shelter_detour"]
                    if shelter := EASTERN_HARVEST_RETREATS.get(source["place"]):
                        after_outward = after_travel(player, forecast)
                        retreat = shortest_route(source["place"], weather, (shelter,))
                        alternative["field_return"] = travel_forecast(retreat, weather, after_outward, None)
                    alternatives.append(alternative)
            harvest_route["alternative_sources"] = sorted(alternatives, key=lambda source: (
                source["item"], not source["stock"], 0 in source["arrival"].values(),
                0 in source.get("field_return", {}).get("arrival", {}).values(), source["steps"],
            ))
            # Residents at a closed eastern site still need its one-way retreat.
            at_closed_eastern_site = (
                place == harvest_target and place in EASTERN_HARVEST_RETREATS and not harvest_route["open"]
            )
            open_but_unreachable = harvest_route.get("open") and harvest_route.get("route") is None
            if harvest_target and (harvest_route["stock"] == 0 or at_closed_eastern_site or open_but_unreachable):
                available = next((source for source in harvest_route["alternative_sources"]
                                  if source["item"] == harvest_route["item"] and source["stock"]), None)
                if available:
                    harvest_route["available_source"] = available["place"]
            if harvest_target and not harvest_route["open"] and not at_closed_eastern_site:
                replacement = next((source for source in harvest_route["alternative_sources"]
                                    if source["item"] == harvest_route["item"] and source["stock"]), None)
                if replacement:
                    route = shortest_route(place, weather, (replacement["place"],))
                    if access := harvest_route.get("route_reopens_at"):
                        harvest_route["redirected_reopens_at"] = access
                        if candidates:
                            earliest = max(access, int(job[4])) if job else access
                            if earliest + method["seconds"] * remaining >= deadline:
                                harvest_route["redirected_misses_deadline"] = True
                    elif harvest_target == "동쪽 서리 덤불":
                        harvest_route["redirected_requires_early_entry"] = True
                    for key in ("cost", "arrival", "shelter_detour", "footwear_on_arrival",
                                "route_reopens_at", "reopening", "reopening_route"):
                        harvest_route.pop(key, None)
                    harvest_route.update({key: value for key, value in replacement.items() if key != "field_return"},
                                         **travel_forecast(route, weather, player, shelter_route))
                    harvest_route["redirected_from"] = harvest_target
                    harvest_route["alternative_sources"].remove(replacement)
            access = harvest_route.get("route_reopens_at")
            if candidates and access is not None and harvest_route["item"] in missing:
                earliest = max(access, int(job[4])) if job else access
                if earliest + method["seconds"] * remaining >= deadline:
                    harvest_route["reopening_misses_deadline"] = True
            reopening = []
            unreachable = []
            wanted = {}
            for item, quantity in missing.items():
                sources = [source for source in harvest if source["item"] == item]
                if not sources:
                    continue
                stocked = [source for source in sources if source["stock"]
                           and shortest_route(place, weather, (source["place"],)) is not None]
                reachable_stock = sum(source["stock"] for source in stocked)
                if reachable_stock:
                    harvest_route.setdefault("harvest_supply", {})[item] = {
                        "stock": reachable_stock, "sources": len(stocked),
                    }
                if reachable_stock >= quantity:
                    continue
                wanted[item] = 0
                if reachable_stock:
                    continue
                open_sites = [source["place"] for source in sources if source["open"]]
                if open_sites:
                    if shortest_route(place, weather, open_sites) is None:
                        entry = {"item": item, "places": open_sites}
                        at = next_weather_access(db, place, weather, [source["place"] for source in sources])
                        if at is not None:
                            entry["at"] = at
                        unreachable.append(entry)
                    continue
                earliest = min((source["changes_at"] for source in sources if source["changes_at"]), default=None)
                if earliest is not None:
                    reopening.append({"item": item, "at": earliest,
                                      "places": [source["place"] for source in sources if source["changes_at"] == earliest]})
            if reopening:
                harvest_route["reopening_sources"] = reopening
            if unreachable:
                harvest_route["unreachable_sources"] = unreachable
            # A closed selected site calls for comparing supplies even when a
            # farther open site has enough stock. Keep the original selection
            # here: the displayed route may already have redirected west.
            if harvest_target:
                selected_source = next(source for source in harvest if source["place"] == harvest_target)
                if not selected_source["open"] and selected_source["item"] in missing:
                    wanted[selected_source["item"]] = 0
            if missing and warehouse_role(db, token) != "resident":
                warehouse_path = shortest_route(place, weather, ("공동 창고",))
                if warehouse_path is not None:
                    warehouse_rows = db.execute("SELECT item,quantity FROM warehouse_stock WHERE quantity>0")
                    supplies = {item: min(quantity, missing[item], WAREHOUSE_TRANSFER_MAX)
                                for item, quantity in warehouse_rows if item in missing}
                    if supplies:
                        approach = travel_forecast(warehouse_path, weather, player, shelter_route)
                        onward = shortest_route("공동 창고", weather, (station,))
                        remaining_materials = {name: need - supplies.get(name, 0)
                                               for name, need in missing.items() if need > supplies.get(name, 0)}
                        harvest_after = {}
                        for source in harvest:
                            name = source["item"]
                            if (name in remaining_materials and source["stock"]
                                    and shortest_route("공동 창고", weather, (source["place"],)) is not None):
                                harvest_after[name] = harvest_after.get(name, 0) + source["stock"]
                        harvest_route["warehouse_alternative"] = {
                            **approach, "supplies": supplies, "remaining_materials": remaining_materials,
                            "harvest_after": {name: min(quantity, remaining_materials[name])
                                              for name, quantity in harvest_after.items()},
                            "station": {"place": station, **travel_forecast(
                                onward, weather, after_travel(player, approach), None)},
                        }
            if wanted:
                product = recipe_trip["item"]
                if candidates and remaining:
                    wanted[product] = minimum
                exchanges = []
                for market_name, entry in markets.items():
                    if not entry["offers"] or entry["route"] is None:
                        continue
                    for offer in market(db, token, market_name, wanted):
                        item = offer["item"]
                        price = offer["price"]
                        can_pay = bool(player["bag"].get(price))
                        exchange = {**offer, "market": market_name, "route": entry["route"],
                                    "arrival": entry.get("arrival"), "can_pay": can_pay}
                        after_batch = min(remaining - 1, 5) if item == product else batch
                        if can_pay:
                            if item == product:
                                exchange["remaining_order"] = remaining - 1
                                if remaining == 1 and market_name != target_market:
                                    delivery_path = shortest_route(market_name, weather, (target_market,))
                                    exchange["delivery_after_exchange"] = {
                                        "market": target_market, **travel_forecast(
                                            delivery_path, weather, after_travel(player, entry), None),
                                    }
                        warehouse_supplies = harvest_route.get("warehouse_alternative", {}).get("supplies", {})
                        if can_pay or warehouse_supplies:
                            after_trade = {name: count * after_batch - player["bag"].get(name, 0)
                                           - (item == name) + (price == name)
                                           for name, count in method["materials"].items()}
                            if can_pay:
                                exchange["remaining_materials"] = {name: gap for name, gap in after_trade.items()
                                                                   if gap > 0}
                            if (warehouse_supplies and player["bag"].get(price, 0) + warehouse_supplies.get(price, 0)
                                    and shortest_route("공동 창고", weather, (market_name,)) is not None):
                                combined = {name: gap - warehouse_supplies.get(name, 0) for name, gap in after_trade.items()
                                            if gap > warehouse_supplies.get(name, 0)}
                                if combined != exchange.get("remaining_materials"):
                                    exchange["after_warehouse"] = combined
                                    exchange["payment_after_warehouse"] = not can_pay
                                    warehouse_plan = harvest_route["warehouse_alternative"]
                                    onward = shortest_route("공동 창고", weather, (market_name,))
                                    exchange["warehouse_market_route"] = travel_forecast(
                                        onward, weather, after_travel(player, warehouse_plan), None)
                        exchanges.append(exchange)
                harvest_route["exchange_alternatives"] = sorted(exchanges, key=lambda offer: (
                    not offer["can_pay"], sum(offer.get("remaining_materials", {}).values()),
                    len(offer["route"]), offer["id"],
                ))[:5]
            harvest_route["held_materials"] = {
                item: player["bag"].get(item, 0) for item in method["materials"]
            }
            station_forecast = travel_forecast(return_route, weather, player, shelter_route)
            if station in {"동쪽 돌담 쉼터", "눈골 바람막이"} and return_route is None:
                for days in range(len(WEATHER_CYCLE)):
                    opens_at = weather["weather_changes_at"] + days * DAY_SECONDS
                    future = village_weather(db, opens_at)
                    future_path = shortest_route(place, future, (station,))
                    if future_path is not None:
                        station_forecast["reopens_at"] = opens_at
                        station_forecast["reopening"] = {
                            "weather": future["weather"], **travel_forecast(future_path, future, player, None),
                        }
                        if candidates and opens_at + method["seconds"] * remaining >= deadline:
                            station_forecast["reopening_misses_deadline"] = True
                        break
                alternatives = []
                for alternative in method["places"]:
                    if alternative == station:
                        continue
                    path = shortest_route(place, weather, (alternative,))
                    if path is not None:
                        alternatives.append({
                            "place": alternative, **travel_forecast(path, weather, player, shelter_route),
                        })
                if alternatives:
                    station_forecast["alternatives"] = sorted(alternatives, key=lambda entry: (
                        bool(entry["route"]) and 0 in entry["arrival"].values(), len(entry["route"]),
                    ))
            harvest_route["station_route"] = station_forecast
            if place == station:
                harvest_route["station_method"] = method["method"]
                if station in {"동쪽 바위 쉼터", "동쪽 돌담 쉼터", "눈골 바람막이"} and (
                        needed := method["materials"].get("나무", 0) * batch):
                    wood = player["bag"].get("나무", 0)
                    harvest_route["station_wood"] = {"reserved": min(wood, needed), "spare": max(0, wood - needed)}
    source = None
    if harvest_route:
        target = harvest_route.get("place")
        if place in THAW_HARVEST_SITES and (harvest_target is None or place == harvest_target):
            source = place
        elif target in THAW_HARVEST_SITES and harvest_route["route"] is not None:
            source = target
    if source:
        after_outward = player if place == source else after_travel(player, harvest_route)
        home = shortest_route(source, weather, ("얼음 골짜기 쉼터",))
        harvest_route["harvest_return"] = {
            **travel_forecast(home, weather, after_outward, None), "at_source": place == source,
        }
        if place == source == "오리나무 둔치" and resource:
            harvest_route["gather_tools"] = {
                "basket": BASKET_CAPACITY if can_use_basket(player, resource, place) else 0,
                "pack": EXPEDITION_CAPACITY if can_use_expedition_pack(player, resource, place) else 0,
            }
        windbreak = "물길 바람막이"
        via = shortest_route(source, weather, (windbreak,))
        stop = travel_forecast(via, weather, after_outward, None)
        after_stop = after_travel(after_outward, stop)
        wood = after_stop["bag"].get("나무", 0)
        needed = method["materials"].get("나무", 0) * batch if recipe_trip else 0
        reserved = min(wood, needed)
        spare = wood - reserved
        if needed:
            stop["craft_wood"] = {"reserved": reserved, "spare": spare, "missing": needed - reserved}
        if weather["weather"] in SHARED_FIRE_WEATHER:
            stop["shared_fire"] = firewood_status(db, token, windbreak, weather["day"])
        fire_at_stop = stop.get("shared_fire")
        gain = 0
        if fire_at_stop and fire_at_stop["wood"] and not fire_at_stop["used"]:
            gain = fire_at_stop["recovery"]
            stop["warming_source"] = "shared_fire"
        elif spare:
            gain = WOOD_WARMTH_RECOVERY
            stop["warming_source"] = "wood"
        if gain and after_stop["warmth"] < 100:
            after_stop["warmth"] = min(100, after_stop["warmth"] + gain)
            onward = shortest_route(windbreak, weather, ("얼음 골짜기 쉼터",))
            stop["warmed_return"] = travel_forecast(onward, weather, after_stop, None)
        harvest_route["harvest_return"]["windbreak"] = stop
        if source == "돌여울 둔덕" and recipe_trip and candidates:
            current_plan = bank_order_route(source, station, target_market, weather, after_outward)
            at = weather["weather_changes_at"]
            plans = [current_plan]
            if at < deadline:
                future = village_weather(db, at)
                plans.append({"at": at, **bank_order_route(source, station, target_market, future, after_outward)})
            else:
                harvest_route["bank_closes_after_deadline"] = True
            earliest = max(now, int(job[4])) if job else now
            if earliest + method["seconds"] * remaining >= deadline:
                harvest_route["bank_craft_late"] = True
            harvest_route["bank_order_routes"] = plans
    elif harvest_route and harvest_route.get("place") in EASTERN_HARVEST_RETREATS:
        target = harvest_route["place"]
        at_source = place == target
        if at_source or harvest_route["route"] is not None:
            retreat_shelter = EASTERN_HARVEST_RETREATS[target]
            return_route = shortest_route(target, weather, (retreat_shelter,))
            after_harvest = after_travel(player, harvest_route)
            retreat = travel_forecast(return_route, weather, after_harvest, None)
            retreat["at_source"] = at_source
            if harvest_route["open"] and (closes_at := harvest_route["changes_at"]):
                next_weather = village_weather(db, closes_at)
                after_close = shortest_route(target, next_weather, (retreat_shelter,))
                retreat["after_close"] = {
                    "weather": next_weather["weather"], "at": closes_at,
                    **travel_forecast(after_close, next_weather, after_harvest, None),
                }
            if weather["weather"] in SHARED_FIRE_WEATHER:
                retreat["shared_fire"] = firewood_status(db, token, retreat_shelter, weather["day"])
            remaining_batch = harvest_route.get("craft_goal", {}).get("remaining", 1)
            needed = method["materials"].get("나무", 0) * remaining_batch if recipe_trip else 0
            wood = player["bag"].get("나무", 0)
            retreat["spare_wood"] = max(0, wood - needed)
            if needed:
                retreat["reserved_wood"] = min(wood, needed)
            if retreat.get("arrival") and (warmth := retreat["arrival"]["warmth"]) < 100:
                shared = retreat.get("shared_fire")
                if shared and shared["wood"] and not shared["used"]:
                    retreat["warming"] = {"source": "shared_fire", "wood": 1,
                                          "warmth": min(100, warmth + shared["recovery"])}
                elif retreat["spare_wood"]:
                    retreat["warming"] = {"source": "wood", "wood": 1,
                                          "warmth": min(100, warmth + WOOD_WARMTH_RECOVERY)}
            harvest_route["harvest_return"] = retreat
    trade_post = place if place in TRADE_POSTS else None
    if accepted and player["bag"].get(recipe_trip["item"], 0):
        item = recipe_trip["item"]
        deliveries = {}
        for order_id, assignment, market_name, quantity, minimum, deadline in accepted:
            if market_name in deliveries or len(eligible_scores(player, item, minimum)) < quantity:
                continue
            deliveries[market_name] = {
                **markets[market_name], "id": order_id, "assignment": assignment, "item": item,
                "market": market_name, "quantity": quantity, "minimum": minimum, "deadline": deadline,
            }
        if deliveries:
            primary, *alternatives = sorted(
                deliveries.values(), key=lambda entry: entry["route"] is None,
            )
            harvest_route["delivery_route"] = primary
            if alternatives:
                harvest_route["delivery_alternatives"] = alternatives
    orders, next_before = commissions(db, token, player, history_before, trade_post or "장터")
    starter = starter_status(db, token)
    reserve = shelter_wood(db) if place == "산속 쉼터" else None
    reserve_used = place == "산속 쉼터" and shelter_wood_used(db, token, weather["day"])
    fire = firewood_status(db, token, place, weather["day"]) if (
        place in SHARED_FIRE_PLACES and weather["weather"] in SHARED_FIRE_WEATHER
    ) else None
    cave_recipe_route = travel_forecast(shortest_route(place, weather, ("돌굴 쉼터",)), weather, player, shelter_route) if trade_post else None
    at_workshop = place == "재봉 작업대"
    repairs, repair_next = footwear_orders(db, token, at_workshop, repair_after)
    repair_route = None
    if not at_workshop and (player["footwear_condition"] < FOOTWEAR_MAX_CONDITION or player["stowed_footwear"]
                            or any(order["status"] == "open" for order in repairs)):
        route = shortest_route(place, weather, ("재봉 작업대",))
        repair_route = travel_forecast(route, weather, player, shelter_route)
    tea_order_stock = None
    if player["bag"].get("서리 열매차"):
        assignments = db.execute(
            "SELECT item,quantity,minimum FROM commission WHERE maker=? AND status='accepted' AND item=?",
            (token, "서리 열매차"),
        ).fetchall()
        if assignments:
            tea_order_stock = {
                "required": sum(quantity for _, quantity, _ in assignments),
                "can_spare": can_spare_order_item(player, "서리 열매차", assignments),
            }
    reserved_tea = tea_order_stock is not None and not tea_order_stock["can_spare"]
    recovery = survival_hint(player, place, weather, shelter_route, reserve, reserve_used, harvest, fire, reserved_tea)
    stone_shelter_route = None
    if place == "동쪽 바위 쉼터":
        path = shortest_route(place, weather, ("동쪽 돌담 쉼터",))
        stone_shelter_route = {
            **travel_forecast(path, weather, player, shelter_route),
            "changes_at": phase_transition(weather, "weather", THAW_PASSAGE_CLOSURES, path is not None),
        }
        if path is not None:
            stone_shelter_route["craft_supplies"] = [
                {**entry, "missing": {item: quantity - player["bag"].get(item, 0)
                                     for item, quantity in RECIPES[method][1].items()
                                     if quantity > player["bag"].get(item, 0)}}
                for method, entry in craft_capacity("동쪽 돌담 쉼터", player).items()
            ]
    elif place in {"동쪽 고갯마루", "동쪽 돌담 쉼터"}:
        path = shortest_route(place, weather, ("동쪽 바위 쉼터",))
        stone_shelter_route = {**travel_forecast(path, weather, player, shelter_route), "descending": True}
    lookout_shelters = []
    shelter_choices = {
        "눈바람 전망턱": ("동쪽 돌담 쉼터", "눈골 바람막이"),
        "눈골 바람막이": ("북쪽 눈골 쉼터",),
        "눈골 돌계단": ("눈골 바람막이", "북쪽 눈골 쉼터"),
        "북쪽 눈골 쉼터": ("눈골 바람막이",),
    }
    if place in shelter_choices:
        for destination in shelter_choices[place]:
            path = shortest_route(place, weather, (destination,))
            forecast = {"place": destination, **travel_forecast(path, weather, player, shelter_route)}
            if destination == "북쪽 눈골 쉼터" and path is None:
                forecast["reopens_at"] = phase_transition(weather, "weather", ("가을", "찬비", "첫서리"), False)
            if path is not None and weather["weather"] in SHARED_FIRE_WEATHER:
                shared = firewood_status(db, token, destination, weather["day"])
                forecast["shared_fire"] = shared
                if shared["wood"] and not shared["used"]:
                    forecast["warmed"] = min(100, forecast["arrival"]["warmth"] + shared["recovery"])
            lookout_shelters.append(forecast)
    warehouse_convoy = None
    if warehouse_trip or place in {"눈골 바람막이", "눈골 산밤터", "눈골 오솔길",
                                    "눈골 돌계단", "북쪽 눈골 쉼터", "눈골 소나무터"}:
        cargo = {item: player["bag"][item] for item in ("나무", "산밤", "송진") if player["bag"].get(item, 0)}
        if cargo:
            path = shortest_route(place, weather, ("공동 창고",))
            warehouse_convoy = {"cargo": cargo, "active": warehouse_trip,
                                **travel_forecast(path, weather, player, shelter_route)}
            if recipe_trip:
                quantity = harvest_route.get("craft_goal", {}).get("remaining", 0 if accepted else 1)
                if not accepted and job and job[0] == recipe_trip["item"] and job[1] >= method["quality"]:
                    quantity = 0
                requirements = method["materials"]
                reserved = {item: min(count, requirements[item] * quantity)
                            for item, count in cargo.items() if item in requirements}
                if reserved:
                    warehouse_convoy["craft_reserve"] = reserved
                    warehouse_convoy["spare_cargo"] = {item: count - reserved.get(item, 0)
                                                      for item, count in cargo.items()}
            if warehouse_convoy.get("arrival") and 0 in warehouse_convoy["arrival"].values():
                for index, destination in enumerate(path):
                    if destination in SHELTERS:
                        rest = {"place": destination,
                                **travel_forecast(path[:index + 1], weather, player, None)}
                        if destination in SHARED_FIRE_PLACES and weather["weather"] in SHARED_FIRE_WEATHER:
                            rest["shared_fire"] = firewood_status(db, token, destination, weather["day"])
                        warehouse_convoy["rest_stop"] = rest
                        break
    if warehouse_convoy or stone_shelter_route or (harvest_route and (
            recipe_trip or harvest_route.get("harvest_return") or harvest_route.get("reopening_route")
            or harvest_route.get("early_entry"))):
        add_trip_recovery(db, token, player, harvest_route, fire, place, weather, stone_shelter_route, warehouse_convoy)
    return {"player": player, "starter": starter, "survival_hint": recovery, "tea_order_stock": tea_order_stock,
            "starter_hint": None if recovery else starter_hint(starter, place, player, weather, job),
            **offer_snapshot(db, token, trade_post or "장터", offer_stamp),
            "trade_post": trade_post, "market_routes": routes_to_markets, "orders": orders,
            "remote_orders": remote_orders(db, token, trade_post or "장터"), "world": weather,
            "history_before": history_before, "history_next": next_before,
            "cave_recipe_route": cave_recipe_route, "stone_shelter_route": stone_shelter_route,
            "lookout_shelters": lookout_shelters, "warehouse_convoy": warehouse_convoy,
            **recipe_snapshot(trade_post, recipe_stamp), "craft_capacity": capacity,
            **(board_snapshot(db, token, trade_post, now, board_stamp) if trade_post else {
                "board": None, "board_goal_history": [], "hidden_board": [], "board_report_reasons": []}),
            "craft_receipts": craft_receipts(db, token),
            "footwear_orders": repairs, "repair_route": repair_route,
            "repair_recipes": FOOTWEAR_REPAIR_MATERIALS if at_workshop else None,
            "repair_after": repair_after if at_workshop else None, "repair_next": repair_next,
            "trade_receipts": trade_receipts(db, token) if trade_post else [],
            "warehouse": warehouse_status(db, token) if place == "공동 창고" else None,
            "western_expedition": western_expedition(place, weather, player, shelter_route),
            "highland_expedition": highland_expedition(place, weather, player, shelter_route),
            "ice_valley_expedition": ice_valley_expedition(place, weather, player, shelter_route),
            "ember_kit_usable": can_use_ember_kit(place, weather),
            "shelter_wood": reserve, "shelter_wood_used": reserve_used,
            "community_meal": meal_status(db, token, weather["day"]) if place == "모닥불" else None,
            "community_fire": fire,
            "place": place, "destinations": destinations, "shelter_route": shelter_route, "shelter_cost": shelter_cost,
            "map": [{"name": name, "x": x, "y": y, "mountain": name in MOUNTAIN,
                     "lowland": name in LOWLAND, "west_woods": name in WEST_WOODS, "shelter": name in SHELTERS}
                    for name, (x, y) in PLACES.items()],
            "harvest_conditions": harvest, "harvest_route": harvest_route, "wildlife": visible_wildlife(place, weather, now),
            "wildlife_journal": wildlife_journal(db, token),
            "resource": resource, "resource_stock": stock,
            "basket_capacity": BASKET_CAPACITY if can_use_basket(player, resource, place) else 0,
            "expedition_capacity": EXPEDITION_CAPACITY if can_use_expedition_pack(player, resource, place) else 0,
            "regrow_seconds": max(0, next_at - now), "shelter": place in SHELTERS,
            "craft_job": {"item": job[0], "quantity": job[5], "job_id": job[6],
                          "can_cancel": bool(job[6]) and job[4] > time.time(), "remaining_ms": max(0, int((job[4] - time.time()) * 1000 + 0.999))}
            if job else None}


def execute(db, data, now):
    command, token = data.get("command"), data.get("token")
    history_before = data.get("history_before")
    if history_before is not None and (type(history_before) is not int or not 1 <= history_before < 2**63):
        raise ValueError("잘못된 주문 이력 페이지입니다.")
    repair_after = data.get("repair_after")
    if repair_after is not None and (type(repair_after) is not int or not 1 <= repair_after < 2**63):
        raise ValueError("수선 의뢰 목록의 위치가 올바르지 않습니다.")
    warehouse_trip = data.get("warehouse_trip") is True
    harvest_target = data.get("harvest_target")
    if not isinstance(harvest_target, str) or harvest_target not in RESOURCES:
        harvest_target = None
    recipe_trip = data.get("recipe_trip")
    if isinstance(recipe_trip, dict) and (harvest_target or data.get("harvest_target") is None):
        item, station = recipe_trip.get("item"), recipe_trip.get("station")
        method_index = recipe_trip.get("method_index")
        methods = ORDER_RECIPES.get(item, ()) if isinstance(item, str) else ()
        recipe_trip = next((
            {"item": item, "station": station, "method_index": index}
            for index, method in enumerate(methods)
            if (method_index is None or (type(method_index) is int and method_index == index))
            and station in method["places"]
            and (harvest_target is None or RESOURCES[harvest_target] in method["materials"])
        ), None)
        supplied_trip = data["recipe_trip"]
        if recipe_trip and ("order_id" in supplied_trip or "assignment" in supplied_trip):
            order_id, assignment = supplied_trip.get("order_id"), supplied_trip.get("assignment")
            if all(type(value) is int and 1 <= value < 2**63 for value in (order_id, assignment)):
                recipe_trip.update(order_id=order_id, assignment=assignment)
            else:
                recipe_trip = harvest_target = None
    else:
        recipe_trip = None
    weather = village_weather(db, now)
    if command == "join":
        name = data.get("name", "")
        if not isinstance(name, str) or not 1 <= len(name.strip()) <= 20:
            raise ValueError("이름은 1~20자로 입력하세요.")
        token = secrets.token_urlsafe(24)
        db.execute("INSERT INTO player(token,name,x,y,bag,resident_id) VALUES (?,?,?,?,?,?)",
                   (token, name.strip(), 0, 0, "{}", secrets.token_hex(8)))
        return {"token": token, **snapshot(db, token, state(db, token), weather, now)}

    if not isinstance(token, str):
        raise ValueError("접속 키가 필요합니다.")
    player = state(db, token)
    if command == "craft" and (player["hunger"] == 0 or player["warmth"] == 0):
        raise ValueError("포만감과 체온을 회복한 뒤 제작하세요.")
    place = next(name for name, coords in PLACES.items() if coords == location(player))
    if command == "move":
        target = data.get("place")
        if not isinstance(target, str) or target not in PLACES:
            raise ValueError("갈 수 없는 장소입니다.")
        error = move_error(place, target, weather)
        if error:
            raise ValueError(error)
        player["x"], player["y"] = PLACES[target]
        player["hunger"] = max(0, player["hunger"] - MOVE_HUNGER)
        cold, player["footwear_condition"] = terrain_effect(
            target, weather, player["footwear"], player["footwear_quality"], player["footwear_condition"]
        )
        player["warmth"] = max(0, player["warmth"] - cold)
    elif command in {"donate_firewood", "use_shared_fire"}:
        community_fire(db, command, token, player, place, weather)
    elif command in {"donate_meal", "eat_meal"}:
        community_meal(db, command, token, player, place, weather["day"], data.get("item", "마을 스튜"))
    elif command == "eat":
        item = data.get("item")
        if not isinstance(item, str) or item not in FOOD:
            raise ValueError("먹을 음식을 고르세요.")
        warmth_gain = WARM_FOOD.get(item, 0)
        if player["hunger"] == 100 and (not warmth_gain or player["warmth"] == 100):
            raise ValueError("포만감이 충분합니다." if not warmth_gain else "포만감과 체온이 충분합니다.")
        consumed = take(player, item)
        if item == "향풀차" and consumed[0] >= 90:
            warmth_gain = RICH_TEA_WARMTH
        player["hunger"] = min(100, player["hunger"] + FOOD[item])
        player["warmth"] = min(100, player["warmth"] + warmth_gain)
    elif command == "equip":
        stowed = player["stowed_footwear"]
        pair_id = data.get("pair_id")
        if pair_id is not None:
            if not isinstance(pair_id, str):
                raise ValueError("보관 중인 신발을 고르세요.")
            pair = next((pair for pair in stowed if pair["id"] == pair_id), None)
            if pair is None:
                raise ValueError("보관 중인 신발을 고르세요.")
            stowed.remove(pair)
            item, quality, condition = pair["item"], pair["quality"], pair["condition"]
        else:
            item = data.get("item")
            if not isinstance(item, str) or item not in FOOTWEAR:
                raise ValueError("신을 신발을 고르세요.")
            best_quality = max(player["quality"].get(item, []), default=0)
            scores = take(player, item, minimum=best_quality)
            quality, condition = scores[0] if scores else None, FOOTWEAR_MAX_CONDITION
        if player["footwear"]:
            if player["footwear_condition"] == FOOTWEAR_MAX_CONDITION:
                give(player, player["footwear"], player["footwear_quality"])
            else:
                stowed.append({"id": secrets.token_hex(8), "item": player["footwear"],
                               "quality": player["footwear_quality"], "condition": player["footwear_condition"]})
        player["footwear"], player["footwear_quality"], player["footwear_condition"] = item, quality, condition
    elif command in {"repair_post", "repair_cancel", "repair_complete"}:
        if place != "재봉 작업대":
            raise ValueError("재봉 작업대에서 수선 의뢰를 처리할 수 있습니다.")
        footwear_order_action(db, command, token, player, data, now)
    elif command == "repair_footwear":
        if place != "재봉 작업대":
            raise ValueError("재봉 작업대에서 신발을 수선할 수 있습니다.")
        if not player["footwear"] or player["footwear_condition"] == FOOTWEAR_MAX_CONDITION:
            raise ValueError("먼저 수선할 신발을 신으세요.")
        for material, amount in FOOTWEAR_REPAIR_MATERIALS[player["footwear"]].items():
            take(player, material, count=amount)
        player["footwear_condition"] = FOOTWEAR_MAX_CONDITION
    elif command == "use_shelter_reserve":
        if place != "산속 쉼터" or player["warmth"] == 100:
            raise ValueError("체온이 낮을 때 산속 쉼터에서 이용할 수 있습니다.")
        day = weather["day"]
        if shelter_wood_used(db, token, day):
            raise ValueError("오늘 이미 쉼터 예비 땔감을 사용했습니다.")
        if not db.execute("UPDATE shelter_reserve SET wood=wood-1 WHERE id=1 AND wood>0").rowcount:
            raise ValueError("쉼터 예비 땔감이 없습니다.")
        db.execute("INSERT INTO shelter_wood_claim(day,resident) VALUES (?,?)", (day, token))
        player["warmth"] = min(100, player["warmth"] + 40)
    elif command == "observe_wildlife":
        observe_wildlife(db, token, data.get("species"), place, weather, now)
    elif command == "use_ember_kit":
        if not can_use_ember_kit(place, weather):
            raise ValueError("추운 날 저지대와 쉼터 밖에서 쓸 수 있습니다.")
        if player["warmth"] == 100:
            raise ValueError("체온이 충분합니다.")
        take(player, "원정 불씨통")
        player["warmth"] = min(100, player["warmth"] + EMBER_KIT_RECOVERY)
    elif command == "warm_up":
        if place not in SHELTERS:
            raise ValueError("지도에 표시된 대피처에서 몸을 녹이세요.")
        if player["warmth"] == 100:
            raise ValueError("체온이 충분합니다.")
        take(player, "나무")
        player["warmth"] = min(100, player["warmth"] + WOOD_WARMTH_RECOVERY)
    elif command in ("gather", "gather_basket", "gather_pack"):
        item = resource_at(place, weather)
        if not item:
            raise ValueError("이곳에서 채집할 수 없습니다.")
        current = db.execute("SELECT stock,next_at FROM resource_stock WHERE place=?", (place,)).fetchone()
        stock, next_at = resource_stock_at(place, current, now)
        if stock == 0:
            raise ValueError(f"{item} 재생까지 {next_at - now}초 남았습니다.")
        quantity = 1
        if command == "gather_basket":
            if not can_use_basket(player, item, place):
                raise ValueError("이 자원을 바구니로 채집하려면 나무 바구니가 필요합니다.")
            quantity = min(BASKET_CAPACITY, stock)
        elif command == "gather_pack":
            if not can_use_expedition_pack(player, item, place):
                raise ValueError("이 채집터에서 원정 가방을 사용하려면 가죽 원정 가방이 필요합니다.")
            quantity = min(EXPEDITION_CAPACITY, stock)
        db.execute("""
            INSERT INTO resource_stock(place,stock,next_at) VALUES (?,?,?)
            ON CONFLICT(place) DO UPDATE SET stock=excluded.stock,next_at=excluded.next_at
        """, (place, stock - quantity, next_at or now + RESOURCE_REGROW_SECONDS.get(place, REGROW_SECONDS)))
        give(player, item, count=quantity)
        mark_starter(db, token, STARTER_GATHER)
    elif command in ("board_post", "board_close", "board_join", "board_leave",
                     "board_hide", "board_unhide", "board_report", "board_pledge"):
        board_action(db, data, token, place, now)
        player = state(db, token)
    elif command in ("warehouse_deposit", "warehouse_withdraw", "warehouse_permission"):
        warehouse_action(db, data, token, player, place, now)
    elif command == "craft":
        quantity = data.get("quantity", 1)
        if type(quantity) is not int or not 1 <= quantity <= 5:
            raise ValueError("한 번에 1~5개를 제작할 수 있습니다.")
        if pending_craft(db, token):
            raise ValueError("진행 중인 제작품을 먼저 받으세요.")
        method = data.get("method", "quick")
        if not isinstance(method, str):
            raise ValueError("알 수 없는 제작법입니다.")
        if method in STATION_METHODS:
            station, profession, profession_name, recipe = STATION_METHODS[method]
            if place != station:
                raise ValueError(f"{station}에서만 이 물품을 만들 수 있습니다.")
            result, materials, minimum_xp, quality = recipe
            reward_xp = 1
        else:
            if method not in RECIPES:
                raise ValueError("알 수 없는 조리법입니다.")
            if place not in cooking_places(method):
                if method == "frost_berry_tea":
                    raise ValueError("고지대 쉼터, 얼음 골짜기 쉼터 또는 동쪽 돌담 쉼터에서 서리 열매차를 끓이세요.")
                if method == "salt_fish":
                    raise ValueError("모닥불이나 해안 쉼터에서 소금 보존식을 만드세요.")
                if method == "chestnut":
                    raise ValueError("모닥불이나 산속 쉼터에서 산밤을 조리하세요.")
                if method in ("hill_tea", "hill_tea_rich"):
                    raise ValueError("모닥불이나 언덕 마을에서 향풀차를 끓이세요.")
                raise ValueError("모닥불에서만 만들 수 있습니다.")
            result, materials, minimum_xp, reward_xp, quality = RECIPES[method]
            profession, profession_name = "cook_xp", "요리"
            for tool in COOKING_TOOLS.get(method, ()):
                if not player["bag"].get(tool, 0):
                    raise ValueError(f"제작을 시작하려면 {tool}가 필요합니다.")
        if player[profession] < minimum_xp:
            raise ValueError(f"{profession_name} 숙련도가 부족합니다.")
        consumed = {}
        for item, count in materials.items():
            amount = count * quantity
            consumed[item] = (amount, take(player, item, amount))
        db.execute(
            "INSERT INTO craft_job(token,item,quality,profession,xp,ready_at,quantity,job_id,inputs) VALUES (?,?,?,?,?,?,?,?,?)",
            (token, result, quality, profession, reward_xp * quantity,
             time.time() + CRAFT_SECONDS[method] * quantity, quantity, secrets.token_hex(8), json.dumps(consumed)),
        )
    elif command in ("collect_craft", "cancel_craft"):
        requested_job = data.get("job_id")
        if data.get("confirm_replay") is True:
            if not isinstance(requested_job, str) or len(requested_job) != 16:
                raise ValueError("제작 작업 번호를 확인하세요.")
            if db.execute(
                "SELECT 1 FROM craft_receipt WHERE job_id=? AND token=? AND command=?",
                (requested_job, token, command),
            ).fetchone():
                return snapshot(db, token, player, weather, now, history_before, repair_after=repair_after, harvest_target=harvest_target, recipe_trip=recipe_trip, warehouse_trip=warehouse_trip)
        job = pending_craft(db, token)
        if job is None:
            raise ValueError("진행 중이거나 받을 제작품이 없습니다.")
        item, quality, profession, xp, ready_at, quantity, job_id, inputs = job
        if "job_id" in data and data["job_id"] != job_id:
            raise ValueError("제작 작업이 바뀌었습니다. 다시 확인하세요.")
        finished = time.time() >= ready_at
        if command == "cancel_craft":
            if not job_id or data.get("job_id") != job_id or not inputs:
                raise ValueError("취소할 제작 작업을 확인하세요.")
            if finished:
                raise ValueError("제작이 끝났습니다. 완성품을 받으세요.")
            for material, (amount, scores) in json.loads(inputs).items():
                if scores:
                    for score in scores:
                        give(player, material, score)
                else:
                    give(player, material, count=amount)
        else:
            if not finished:
                raise ValueError("아직 제작 중입니다.")
            give(player, item, quality, count=quantity)
            player[profession] += xp
            if profession == "cook_xp":
                mark_starter(db, token, STARTER_COOK)
        if job_id is not None:
            db.execute(
                "INSERT INTO craft_receipt VALUES (?,?,?,?,?,?,?)",
                (job_id, token, item, quantity, quality, command, time.time()),
            )
        db.execute("DELETE FROM craft_job WHERE token=?", (token,))
    elif command in ("offer", "buy", "cancel"):
        if place not in TRADE_POSTS:
            raise ValueError("지도에 표시된 교역소에서 교환할 수 있습니다.")
        if command == "offer":
            item, price = data.get("item"), data.get("price")
            if not isinstance(item, str) or not isinstance(price, str) or item not in ITEMS or price not in ITEMS or item == price:
                raise ValueError("서로 다른 물품을 고르세요.")
            scores = take(player, item)
            quality = scores[0] if scores else None
            db.execute("INSERT INTO offer(owner,item,price,quality,market) VALUES (?,?,?,?,?)",
                       (token,item,price,quality,place))
        else:
            offer_id = data.get("id")
            if type(offer_id) is not int or not 1 <= offer_id < 2**63:
                raise ValueError("잘못된 거래 번호입니다.")
            row = db.execute("SELECT owner,item,price,quality FROM offer WHERE id=? AND market=?",
                             (offer_id, place)).fetchone()
            if not row:
                if command == "buy" and data.get("confirm_replay") is True and db.execute("""
                    SELECT 1 FROM trade_receipt WHERE offer_id=? AND buyer=?
                """, (offer_id, token)).fetchone():
                    return snapshot(db, token, player, weather, now, history_before, repair_after=repair_after, harvest_target=harvest_target, recipe_trip=recipe_trip, warehouse_trip=warehouse_trip)
                raise ValueError("이 교역소에서 진행 중인 매물이 없습니다.")
            owner, item, price, quality = row
            if (command == "cancel") != (owner == token):
                raise ValueError("이 거래를 처리할 권한이 없습니다.")
            if command == "buy":
                scores = take(player, price)
                seller = state(db, owner)
                price_quality = scores[0] if scores else None
                give(seller, price, price_quality)
                update_player(db, owner, seller)
                mark_starter(db, owner, STARTER_TRADE)
                mark_starter(db, token, STARTER_TRADE)
                db.execute("""
                    INSERT INTO trade_receipt(offer_id,seller,buyer,item,item_quality,price,price_quality,completed_at,market)
                    VALUES (?,?,?,?,?,?,?,?,?)
                """, (offer_id, owner, token, item, quality if quality is not None else default_quality(item),
                      price, price_quality, now, place))
            give(player, item, quality)
            db.execute("DELETE FROM offer WHERE id=?", (offer_id,))
    elif command in ("post_order", "accept_order", "cancel_order", "deliver_order", "release_order"):
        commission_action(db, data, token, player, place, now)
    elif command != "status":
        raise ValueError("지원하지 않는 행동입니다.")
    if command != "status":
        update_player(db, token, player)
    known_board = data.get("board_stamp") if command == "status" else None
    known_recipes = data.get("recipe_stamp") if command == "status" else None
    known_offers = data.get("offer_stamp") if command == "status" else None
    return snapshot(db, token, player, weather, now, history_before, known_board, known_recipes,
                    repair_after, harvest_target, recipe_trip, offer_stamp=known_offers, warehouse_trip=warehouse_trip)


def run_action(db, data):
    if data.get("command") == "status":
        db.execute("BEGIN")
        now = int(time.time())
        expired = db.execute("""
            SELECT 1 FROM commission
            WHERE status IN ('open', 'accepted') AND deadline<=? LIMIT 1
        """, (now,)).fetchone()
        expired_goal = db.execute("""
            SELECT 1 FROM board_notice WHERE closed=0 AND goal IS NOT NULL
            AND goal_settled IS NULL AND expires_at<=? LIMIT 1
        """, (now,)).fetchone()
        expired_repair = db.execute(
            "SELECT 1 FROM footwear_order WHERE status='open' AND deadline<=? LIMIT 1", (now,)
        ).fetchone()
        if expired is None and expired_goal is None and expired_repair is None:
            result = execute(db, data, now)
            db.commit()
            return result
        # Release the read snapshot before taking the writer lock.
        db.rollback()

    db.execute("BEGIN IMMEDIATE")
    now = int(time.time())
    expire_commissions(db, now)
    expire_board_goals(db, now)
    expire_footwear_orders(db, now)
    db.execute("SAVEPOINT action")
    try:
        result = execute(db, data, now)
    except ValueError:
        db.execute("ROLLBACK TO action")
        db.commit()
        raise
    db.commit()
    return result


class VillageServer(ThreadingHTTPServer):
    # Let a full test cohort reconnect or poll in the same burst.
    request_queue_size = 64


class Handler(BaseHTTPRequestHandler):
    timeout = 10

    def reply(self, status, payload, content_type="application/json; charset=utf-8"):
        body = payload if isinstance(payload, bytes) else json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode()
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/health":
            try:
                with closing(connect()) as db:
                    db.execute("SELECT token FROM player LIMIT 1").fetchone()
            except sqlite3.Error:
                self.reply(503, {"ready": False})
            else:
                self.reply(200, {"ready": True})
        elif self.path == "/":
            self.reply(200, (ROOT / "index.html").read_bytes(), "text/html; charset=utf-8")
        else:
            self.reply(404, {"error": "페이지를 찾을 수 없습니다."})

    def do_POST(self):
        if self.path != "/action":
            self.reply(404, {"error": "지원하지 않는 경로입니다."})
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 1 <= length <= 8192:
                raise ValueError("요청 크기가 잘못됐습니다.")
            body = self.rfile.read(length)
            if len(body) != length:
                raise ValueError("요청 본문을 끝까지 읽지 못했습니다.")
            try:
                data = json.loads(body)
            except (ValueError, RecursionError) as error:
                raise ValueError("요청 본문은 JSON으로 보내세요.") from error
            if not isinstance(data, dict) or not isinstance(data.get("command"), str):
                raise ValueError("요청에 문자 명령이 필요합니다.")
            with closing(connect()) as db:
                result = run_action(db, data)
        except TimeoutError:
            self.reply(408, {"error": "요청 시간이 초과됐습니다."})
            return
        except ValueError as error:
            self.reply(400, {"error": str(error)})
            return
        except sqlite3.Error:
            self.reply(503, {"error": "저장소가 응답하지 않습니다. 잠시 후 다시 시도하세요."})
            return
        self.reply(200, result)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--db-check":
        if len(sys.argv) > 3:
            sys.exit("사용법: --db-check [DB파일]")
        try:
            result = check_database(sys.argv[2] if len(sys.argv) == 3 else DB)
        except (OSError, sqlite3.Error) as error:
            sys.exit(str(error))
        print(json.dumps(result))
        sys.exit(0 if result["ok"] else 1)
    if len(sys.argv) > 1 and sys.argv[1] == "--backup":
        if len(sys.argv) != 3:
            sys.exit("사용법: --backup 새백업파일")
        try:
            backup_database(sys.argv[2])
        except (ValueError, OSError, sqlite3.Error) as error:
            sys.exit(str(error))
        sys.exit(0)
    setup()
    if len(sys.argv) == 3 and sys.argv[1] == "--warehouse-manager":
        try:
            grant_warehouse_manager(sys.argv[2])
        except ValueError as error:
            sys.exit(str(error))
        sys.exit(0)
    if sys.argv[1:] == ["--board-reports"]:
        with closing(connect()) as db:
            db.execute("BEGIN")
            print(json.dumps(pending_board_reports(db), ensure_ascii=False))
        sys.exit(0)
    if len(sys.argv) > 1 and sys.argv[1] == "--board-review":
        if len(sys.argv) != 4:
            sys.exit("사용법: --board-review 게시글번호 dismiss|remove")
        try:
            number = int(sys.argv[2])
            with closing(connect()) as db:
                review_board_reports(db, number, sys.argv[3], int(time.time()))
        except ValueError as error:
            sys.exit(str(error))
        sys.exit(0)
    port = int(os.environ.get("FROST_PORT", "8765"))
    host = ipaddress.IPv4Address(os.environ.get("FROST_HOST", "127.0.0.1"))
    private_ranges = tuple(map(ipaddress.IPv4Network, ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")))
    if not host.is_loopback and not any(host in network for network in private_ranges):
        sys.exit("FROST_HOST must be a loopback or a private LAN IPv4 address.")
    with VillageServer((str(host), port), Handler) as server:
        url = f"http://{host}:{server.server_port}/"
        print(f"First Frost Market: {url}", flush=True)
        if "--open" in sys.argv:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
