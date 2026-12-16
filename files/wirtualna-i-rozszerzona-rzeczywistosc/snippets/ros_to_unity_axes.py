"""ROS body FLU -> Unity RUF: position and rotation represented as matrices.

Pure numerical contract, not a test of the Unity runtime or its Quaternion API.
"""
from __future__ import annotations

from math import isfinite

M = ((0, -1, 0), (0, 0, 1), (1, 0, 0))
IDENTITY = ((1, 0, 0), (0, 1, 0), (0, 0, 1))
RZ90 = ((0, -1, 0), (1, 0, 0), (0, 0, 1))


def transpose(a):
    return tuple(tuple(a[j][i] for j in range(3)) for i in range(3))


def matmul(a, b):
    return tuple(
        tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3))
        for i in range(3)
    )


def matvec(a, v):
    return tuple(sum(a[i][k] * v[k] for k in range(3)) for i in range(3))


def det3(a):
    return (
        a[0][0] * (a[1][1] * a[2][2] - a[1][2] * a[2][1])
        - a[0][1] * (a[1][0] * a[2][2] - a[1][2] * a[2][0])
        + a[0][2] * (a[1][0] * a[2][1] - a[1][1] * a[2][0])
    )


def ros_body_to_unity(position_m):
    """Convert a 3-vector in ROS body FLU to Unity scene coordinates."""
    if len(position_m) != 3 or not all(isfinite(a) for a in position_m):
        raise ValueError("Expected three finite metric components")
    return matvec(M, position_m)


def ros_rotation_to_unity(rotation_ros):
    """Convert an orthonormal 3x3 rotation through M R M^T.

    Input and output are matrices acting on column vectors in their own
    respective coordinate conventions. This is not an engine quaternion API.
    """
    if len(rotation_ros) != 3 or any(len(row) != 3 for row in rotation_ros):
        raise ValueError("Expected a 3x3 rotation matrix")
    if not all(isinstance(value, (int, float)) and isfinite(value) for row in rotation_ros for value in row):
        raise ValueError("Rotation contains non-finite or non-numeric elements")
    gram = matmul(transpose(rotation_ros), rotation_ros)
    if any(abs(gram[i][j] - IDENTITY[i][j]) > 1e-9 for i in range(3) for j in range(3)) or abs(det3(rotation_ros) - 1) > 1e-9:
        raise ValueError("Expected an orthonormal right-handed rotation (SO(3))")
    return matmul(matmul(M, rotation_ros), transpose(M))


if __name__ == "__main__":
    assert ros_body_to_unity((1, 0, 0)) == (0, 0, 1)
    assert ros_body_to_unity((0, 1, 0)) == (-1, 0, 0)
    assert ros_body_to_unity((0, 0, 1)) == (0, 1, 0)
    assert ros_body_to_unity((0.4, 0.1, 0.8)) == (-0.1, 0.8, 0.4)
    assert matmul(M, transpose(M)) == IDENTITY
    assert det3(M) == -1

    # +90 degrees around ROS z; vector ROS +x -> ROS +y.
    rz90 = RZ90
    ru = ros_rotation_to_unity(rz90)
    assert matmul(ru, transpose(ru)) == IDENTITY
    assert det3(ru) == 1
    # Unity forward maps to Unity left (-x), as expected by M.
    assert matvec(ru, ros_body_to_unity((1, 0, 0))) == (-1, 0, 0)
    assert ros_rotation_to_unity(IDENTITY) == IDENTITY
    print("ROS FLU -> Unity RUF: position and rotation checks passed")
