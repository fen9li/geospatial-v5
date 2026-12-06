from app.main import app

def test_app_exists():
    assert app is not None
    assert app.title == "Geospatial Agent API"