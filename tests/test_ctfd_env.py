"""ctfd-setup.py writes CTFD_TOKEN / CTFD_ADMIN_PASSWORD into .env so that
read_env() (last KEY= line wins) always sees the new value."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _mod():
    spec = importlib.util.spec_from_file_location("ctfd_setup_env", ROOT / "scripts" / "ctfd-setup.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_fills_placeholder(tmp_path):
    m, env = _mod(), tmp_path / ".env"
    env.write_text("A=1\n# CTFD_TOKEN=ctfd_...\nB=2\n")
    m.set_env_value(str(env), "CTFD_TOKEN", "new")
    assert env.read_text() == "A=1\nCTFD_TOKEN=new\nB=2\n"


def test_active_line_beats_placeholder_and_duplicates_go(tmp_path):
    # a hand-edited .env: placeholder kept, real token added further down, twice
    m, env = _mod(), tmp_path / ".env"
    env.write_text("# CTFD_TOKEN=ctfd_...\nCTFD_TOKEN=old\nX=1\nCTFD_TOKEN=older\n")
    m.set_env_value(str(env), "CTFD_TOKEN", "new")
    assert m.read_env(str(env))["CTFD_TOKEN"] == "new"
    assert env.read_text().count("CTFD_TOKEN=") == 2          # placeholder + one active line


def test_appends_when_absent(tmp_path):
    m, env = _mod(), tmp_path / ".env"
    env.write_text("A=1\n")
    m.set_env_value(str(env), "CTFD_ADMIN_PASSWORD", "pw")
    assert m.read_env(str(env))["CTFD_ADMIN_PASSWORD"] == "pw"
