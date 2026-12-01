from pathlib import Path

from streamlit.testing.v1 import AppTest

from app_helpers import TRUNCATION_NOTE

APP = str(Path(__file__).resolve().parents[1] / "app.py")


def run_app():
    return AppTest.from_file(APP, default_timeout=60).run()


def test_app_tabs_render():
    at = run_app()
    assert not at.exception
    assert [t.label for t in at.tabs][:3] == ["Count vs. yield", "What goes with yield", "STEM by field"]
    texts = [m.value for m in at.markdown] + [c.value for c in at.caption]
    assert any(TRUNCATION_NOTE in t for t in texts)


def test_national_share_tile_shown():
    at = run_app()
    assert any("25.7%" in m.value for m in at.markdown)
