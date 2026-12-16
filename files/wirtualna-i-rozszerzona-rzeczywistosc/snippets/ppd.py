"""Illustrative models for WiRR W02. All numerical inputs are synthetic."""

import math


def mean_ppd(n_px: int, fov_deg: float) -> float:
    validate_projection(n_px, fov_deg, 0.0)
    return n_px / fov_deg


def local_ppd(n_px: int, fov_deg: float, theta_deg: float = 0.0) -> float:
    validate_projection(n_px, fov_deg, theta_deg)
    focal_px = n_px / (2 * math.tan(math.radians(fov_deg / 2)))
    return focal_px * math.pi / 180 / math.cos(math.radians(theta_deg)) ** 2


def _finite_number(value: object) -> bool:
    """Check finite numeric values without leaking conversion errors."""
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def validate_projection(n_px: int, fov_deg: float, theta_deg: float) -> None:
    if (
        not isinstance(n_px, int) or isinstance(n_px, bool) or n_px <= 0 or not _finite_number(n_px)
        or not _finite_number(fov_deg) or not _finite_number(theta_deg)
        or not 0 < fov_deg < 180 or abs(theta_deg) > fov_deg / 2
    ):
        raise ValueError("Positive pixels and a finite angle inside the FOV are required")


def percentile(values: list[float], probability: float) -> float:
    """Nearest-rank percentile for a nonempty sample, with 0 < p <= 1."""
    if (
        not values or not _finite_number(probability) or not 0 < probability <= 1
        or any(not _finite_number(value) for value in values)
    ):
        raise ValueError("Expected finite samples and a probability in (0, 1]")
    return sorted(values)[math.ceil(probability * len(values)) - 1]


def late_percent(values: list[float], refresh_hz: float) -> float:
    """Share of processing times exceeding the refresh period, not dropped frames."""
    if (
        not values or not _finite_number(refresh_hz) or refresh_hz <= 0
        or any(not _finite_number(value) or value < 0 for value in values)
    ):
        raise ValueError("Expected nonnegative finite frame times and positive refresh Hz")
    budget_ms = 1000.0 / refresh_hz
    return 100.0 * sum(value > budget_ms for value in values) / len(values)


def main() -> None:
    for fov in (90, 120):
        validate_projection(2160, fov, fov / 2)
        print(
            f"FOV {fov}: mean={mean_ppd(2160, fov):.2f}, "
            f"center={local_ppd(2160, fov):.2f}, "
            f"edge={local_ppd(2160, fov, fov / 2):.2f}"
        )
    # Modelowe czasy wykonania jednego etapu aplikacji, w milisekundach.
    for name, values in (("A", [11.0] * 100), ("B", [9.0] * 90 + [29.0] * 10)):
        print(
            name,
            "mean",
            sum(values) / len(values),
            "p50/p95/p99",
            [percentile(values, q) for q in (0.50, 0.95, 0.99)],
            "over-budget %",
            late_percent(values, 90),
        )
    print("VAC D:", 1 / 0.4 - 1 / 1.3)
    print("registration degrees / pixels:", 100 * 0.020, 100 * 0.020 * 20)
    coverage = 0.5 * (
        math.erf((71 - 63) / (3.6 * math.sqrt(2))) - math.erf((58 - 63) / (3.6 * math.sqrt(2)))
    )
    print("illustrative IPD coverage:", coverage)
    print("SSQ eyestrain=2: O / TS:", 2 * 7.58, 2 * 3.74)


if __name__ == "__main__":
    main()
