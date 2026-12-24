"""Application entry-point smoke tests."""
from main import app


def test_main_exports_the_fastapi_application():
    assert app.title == "CINDER Infrastructure Risk API"
    assert app.version == "1.1.0"
