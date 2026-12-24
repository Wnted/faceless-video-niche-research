"""The brightness check on sleep clips and renders: lightning and strobing are named, cuts and slow changes are not."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import sleep_review as S

# mean brightness at 10 frames a second around 1557 s in the first dry render of episode 001 (a stock clip with lightning)
STORM = [4] * 32 + [3] * 5 + [2] * 9 + [31, 30] + [2] * 5 + [1] * 7 + [25, 24, 1, 1, 1] + [0] * 13 + [17, 16, 0, 22, 0, 1, 1, 23, 24] + [25] * 50


def test_lightning_is_found_also_after_a_long_quiet_start():
    assert S.flash_times(STORM, 10)
    drift = [60 - i / 40 for i in range(2000)] + STORM  # an hour of slow drift before it must not blind the check
    assert [t for t, _ in S.flash_times(drift, 10)][0] >= 200


def test_cuts_fades_and_waves_of_light_pass():
    assert S.flash_times([20] * 30 + [90] * 60 + [30] * 60 + [120] * 60, 10) == []       # three cuts, seconds apart
    assert S.flash_times([i / 2 for i in range(300)] + [150 - i / 2 for i in range(300)], 10) == []
    assert S.flash_times([60 + 5 * (i % 2) for i in range(300)], 10) == []                # glitter on water
    assert S.flash_times([], 15) == []
