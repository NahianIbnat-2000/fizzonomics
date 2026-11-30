"""Power and minimum-detectable-effect helpers (pipelines/fizz/estimate/run_precision.py), on synthetic draws."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipelines"))
from fizz.estimate.run_precision import mde, power  # noqa: E402


def test_power_at_zero_is_size_and_rises_with_effect():
    draws = np.random.default_rng(1).standard_normal(200_000)
    assert abs(power(0.0, 1.0, draws, 1.96) - 0.05) < 0.003
    ps = [power(d, 1.0, draws, 1.96) for d in (0.5, 1.0, 2.0, 3.0)]
    assert all(a < b for a, b in zip(ps, ps[1:]))


def test_mde_matches_textbook_formula_for_normal_errors():
    draws = np.random.default_rng(2).standard_normal(200_000)
    # 80% power, two-sided 5%: (1.96 + 0.84) x SE
    assert abs(mde(0.5, draws, 1.96) - 2.8016 * 0.5) < 0.01


def test_heavier_tails_raise_the_mde():
    rng = np.random.default_rng(3)
    normal, heavy = rng.standard_normal(100_000), rng.standard_t(4, 100_000)
    c_n, c_h = np.quantile(np.abs(normal), 0.95), np.quantile(np.abs(heavy), 0.95)
    assert mde(1.0, heavy, c_h) > mde(1.0, normal, c_n)
