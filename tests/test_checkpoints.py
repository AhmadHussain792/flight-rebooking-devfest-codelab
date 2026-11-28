"""Catch-up folders: `cp -r checkpoints/stepN/* .` must leave a working repo with the step done."""
import difflib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CP = ROOT / "checkpoints"
STEPS = ["step3", "step4", "step6"]


def files(step):
    return {p.relative_to(CP / step).as_posix(): p.read_text(encoding="utf-8") for p in (CP / step).rglob("*.py")}


def test_each_checkpoint_includes_the_earlier_ones():
    for earlier, later in zip(STEPS, STEPS[1:]):
        before, after = files(earlier), files(later)
        for rel, text in before.items():
            assert after.get(rel) == text, f"{later} must carry {rel} from {earlier}"


def test_checkpoints_only_fill_the_agy_gaps():
    for step in STEPS:
        for rel, done in files(step).items():
            shipped = (ROOT / rel).read_text(encoding="utf-8")
            assert "TODO(agy)" in shipped, f"{rel} has no TODO(agy) gap"
            assert "TODO(agy)" not in done, f"{step}/{rel} still has a TODO(agy)"
            changed = [l for l in difflib.unified_diff(shipped.splitlines(), done.splitlines(), lineterm="", n=0)
                       if l[:1] in "+-" and not l.startswith(("+++", "---"))]
            assert changed, f"{step}/{rel} is identical to the shipped file"
            if rel.startswith("agents/"):
                assert len(changed) <= 6, f"{step}/{rel} changes more than the gap: {changed}"


def test_every_gap_has_a_checkpoint():
    gaps = {p.relative_to(ROOT).as_posix() for p in ROOT.glob("*/**/*.py")
            if ".venv" not in p.parts and not p.is_relative_to(CP) and "TODO(agy)" in p.read_text(encoding="utf-8")
            and "tests" not in p.parts}
    assert gaps == set(files("step6"))
