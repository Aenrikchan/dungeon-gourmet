import pytest

from dungeon_gourmet.config import RunConfig
from dungeon_gourmet.models import CreateWorld
from dungeon_gourmet.rules import Catalogue
from dungeon_gourmet.simulator import Simulator


@pytest.fixture(scope="session")
def catalogue():
    return Catalogue()


@pytest.fixture
def config():
    return RunConfig.load()


@pytest.fixture
def make_world(catalogue, config):
    def create(seed=42, **updates):
        cfg = RunConfig.model_validate({**config.model_dump(), **updates})
        return Simulator(
            catalogue,
            cfg,
            CreateWorld(
                world_id="world", chain_id="chain", episode_id="episode", seed=seed
            ),
        )

    return create
