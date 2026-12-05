"""End-to-end checks: whole workflows, privacy (nothing logged or saved), and no secrets in the repo."""
import logging
import os
import re
import subprocess
from pathlib import Path

from engines.context_analyzer import analyse
from engines.empathy_repair import rewrite
from engines.integrity_mirror import run_mirror
from engines.mutation_tracker import explain, track
from engines.ripple_simulator import RippleSettings, compare_paths, simulate
from tests.fakes import FakeProvider

ROOT = Path(__file__).resolve().parent.parent
SECRET_TEXT = "Zorblax: my secret code is purple-giraffe-4471 call 98765 43210"


def test_full_offline_workflow_all_five_modules():
    assert analyse("Neil: don't add Arjun\nNeil: and don't tell him", "", None).ok
    assert compare_paths(RippleSettings())
    t = track(["I heard it might rain", "It will rain", "It will definitely rain! Share now"])
    assert explain(t, None).ok
    assert run_mirror("I'm A. B was rude.", "I'm B. A started it.", "", None).ok
    assert rewrite("you are so stupid", None).ok


def test_raw_text_is_never_logged(caplog, capsys):
    caplog.set_level(logging.DEBUG)
    analyse(SECRET_TEXT, "", None)
    rewrite(SECRET_TEXT, None)
    run_mirror(SECRET_TEXT, "I'm B. no", "", None)
    out = capsys.readouterr()
    everything = caplog.text + out.out + out.err
    assert "purple-giraffe" not in everything and "Zorblax" not in everything


def test_nothing_is_written_to_disk(tmp_path, monkeypatch):
    before = {p for p in ROOT.rglob("*") if p.is_file() and "__pycache__" not in p.parts and ".pytest_cache" not in p.parts}
    analyse(SECRET_TEXT, "", None)
    run_mirror(SECRET_TEXT, "I'm B. no", "", None)
    after = {p for p in ROOT.rglob("*") if p.is_file() and "__pycache__" not in p.parts and ".pytest_cache" not in p.parts}
    assert before == after


def test_code_has_no_logging_or_file_writes_of_user_text():
    offenders = []
    for path in list(ROOT.glob("*/*.py")) + [ROOT / "app.py", ROOT / "config.py"]:
        if "tests" in path.parts or "scripts" in path.parts:   # scripts/ is a developer tool the app never runs
            continue
        code = path.read_text()
        if re.search(r"\bprint\(|logging\.|(?<!st)(?<!left)(?<!right)(?<!col1)(?<!col2)(?<!column)\.write\(|open\([^)]*['\"][wa]", code):
            offenders.append(path.name)
    assert offenders == []


def test_ai_sees_text_with_private_details_hidden():
    p = FakeProvider([{"answer": "x"}])
    run_mirror(SECRET_TEXT, "I'm B. fine", "", p)
    assert all("98765" not in prompt for _, prompt in p.prompts)


def test_no_api_key_or_secret_committed():
    files = subprocess.run(["git", "ls-files", "--others", "--cached", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True).stdout.split()
    assert ".env" not in files and ".streamlit/secrets.toml" not in files
    for name in files:
        path = ROOT / name
        if path.suffix in {".py", ".md", ".toml", ".txt", ".json", ".example"} or path.name.startswith(".env"):
            assert not re.search(r"AIza[0-9A-Za-z_-]{30,}", path.read_text(errors="ignore")), f"key-like text in {name}"


def test_simulation_has_no_ai_dependency():
    code = (ROOT / "engines" / "ripple_simulator.py").read_text()
    assert "llm_provider" not in code and "genai" not in code


def test_ai_cannot_change_simulation_numbers():
    a = simulate(RippleSettings(seed=4), "forward").metrics
    analyse("anything", "", FakeProvider([{"summary": "x"}]))
    assert simulate(RippleSettings(seed=4), "forward").metrics == a
