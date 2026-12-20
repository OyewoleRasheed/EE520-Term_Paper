import pytest

from network import load_network, make_network


@pytest.fixture(scope="session")
def net():
    return load_network()


@pytest.fixture
def two_bus():
    return make_network([1], [2], [0.01], [0.02])


@pytest.fixture(scope="session")
def base():
    from schedules import load_schedule
    return load_schedule("base")


@pytest.fixture(scope="session")
def minus30():
    from schedules import load_schedule
    return load_schedule("minus30")


@pytest.fixture(scope="session")
def base_ac(net, base):
    from run_objective2 import solve_schedule
    return solve_schedule(net, base)


@pytest.fixture(scope="session")
def minus30_ac(net, minus30):
    from run_objective2 import solve_schedule
    return solve_schedule(net, minus30)
