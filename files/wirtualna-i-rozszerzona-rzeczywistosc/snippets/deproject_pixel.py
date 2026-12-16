"""Modele głębi osiowej, radialnej i rektyfikowanego stereo."""

from math import hypot, isfinite


def deproject(u, v, z, fx, fy, cx, cy):
    if not all(map(isfinite, (u, v, z, fx, fy, cx, cy))) or min(z, fx, fy) <= 0:
        raise ValueError("Skończone dane, dodatnie Z i ogniskowe")
    # Parametry odnoszą się do tego samego obrazu rektyfikowanego.
    x = (u - cx) * z / fx
    y = (v - cy) * z / fy
    if not isfinite(x) or not isfinite(y):
        raise ValueError("Punkt poza zakresem numerycznym")
    return x, y, z


def radial_to_axial(u, v, distance, fx, fy, cx, cy):
    xn, yn, _ = deproject(u, v, 1.0, fx, fy, cx, cy)
    if not isfinite(distance) or distance <= 0:
        raise ValueError("Dodatnia, skończona odległość radialna")
    return distance / hypot(1, xn, yn)


def stereo_depth(disparity, f=800.0, baseline=0.1, sigma_d=0.5):
    """Z i sigma_Z w metrach; tylko mała niepewność dysparycji."""
    if not all(map(isfinite, (disparity, f, baseline, sigma_d))):
        raise ValueError("Parametry stereo muszą być skończone")
    if min(disparity, f, baseline) <= 0 or sigma_d < 0:
        raise ValueError("Dodatnie d, f, B oraz nieujemne sigma_d")
    z = f * baseline / disparity
    sigma_z = z * (sigma_d / disparity)
    if not isfinite(z) or not isfinite(sigma_z) or z <= 0:
        raise ValueError("Głębia poza zakresem numerycznym")
    return z, sigma_z


if __name__ == "__main__":
    point = deproject(410, 260, 1.35, 615, 615, 320, 240)
    print(f"X={point[0]:.3f}, Y={point[1]:.3f}, Z={point[2]:.3f} m")
    for d in (40, 20):
        z, sigma = stereo_depth(d)
        print(f"d={d} px: Z={z:.2f} m, sigma_Z={sigma:.3f} m")
