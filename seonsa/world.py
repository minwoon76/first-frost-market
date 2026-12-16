"""예전 이름으로도 쓸 수 있게 남겨 둔 입구. 실제 코드는 game/ 패키지에 있다."""
from game.config import B, ITEMS, RECIPES, JOBS, ANIMALS, RESOURCES, CONFIG  # noqa: F401
from game.terrain import *  # noqa: F401,F403
from game.terrain import _hash  # noqa: F401
from game.entities import Res, Fire, Grave, Tiger, Person, Animal, Struct  # noqa: F401
from game.systems.weather import SEASONS  # noqa: F401
from game.world import World  # noqa: F401
