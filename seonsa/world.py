"""선사시대 세계: 1단계 규칙(world_base) + 2단계 "첫 마을"(phase2)."""
from world_base import *  # noqa: F401,F403
from world_base import BaseWorld, _hash  # noqa: F401
from phase2 import Phase2Mixin, INVENTIONS, JOB_MEMORIES, ANIMALS, SEASONS, Animal, Struct  # noqa: F401


class World(Phase2Mixin, BaseWorld):
    pass
