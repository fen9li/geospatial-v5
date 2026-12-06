import pytest

@pytest.fixture(autouse=True)
def isolate_db_pool():
    """
    This fixture automatically runs for every test.
    It ensures that the global PostGIS pool reference is reset 
    after every test to prevent "Event loop is closed" errors.
    """
    yield
    import app.integrations.postgis as pg
    pg._pool = None