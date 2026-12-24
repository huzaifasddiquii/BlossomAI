import os

import pytest

import fresh  # noqa: F401  (the pages load it first too)
from flower_engine import APP_DIR, FlowerEngine, read_image


@pytest.fixture(scope="session")
def engine():
    return FlowerEngine(threads=2)


@pytest.fixture(scope="session")
def photo():
    return lambda name: read_image(open(os.path.join(APP_DIR, "samples", name), "rb").read())
