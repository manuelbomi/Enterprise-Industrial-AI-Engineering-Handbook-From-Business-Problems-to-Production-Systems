"""Coordinate frames, mobile kinematics and planar arm geometry — simulation only.

A pose is (x metres, y metres, yaw radians), right-handed, x-forward/y-left.
These calculations do not send commands to a robot.
"""
from __future__ import annotations

import json
import numpy as np
from scipy.spatial.transform import Rotation


def finite_vector(values, shape, name):
    result = np.asarray(values, dtype=float)
    if result.shape != shape or not np.isfinite(result).all():
        raise ValueError(f"{name} must have shape {shape} and finite values")
    return result


def wrap(angle):
    """Angles differing by 2*pi describe the same orientation."""
    return (np.asarray(angle) + np.pi) % (2 * np.pi) - np.pi


def se2(pose):
    """T_parent_child maps child-frame homogeneous points to parent frame."""
    x, y, yaw = finite_vector(pose, (3,), "pose")
    c, s = np.cos(yaw), np.sin(yaw)
    return np.array([[c, -s, x], [s, c, y], [0, 0, 1]])


def se3(translation_m, quaternion_xyzw):
    """Use ROS convention xyzw; reject malformed/nonunit calibration."""
    t = finite_vector(translation_m, (3,), "translation")
    q = finite_vector(quaternion_xyzw, (4,), "quaternion xyzw")
    if not np.isclose(np.linalg.norm(q), 1.0, atol=1e-6):
        raise ValueError("Expected normalized quaternion")
    transform = np.eye(4)
    transform[:3, :3] = Rotation.from_quat(q).as_matrix()
    transform[:3, 3] = t
    return transform


def transform_points(transform, points):
    matrix = np.asarray(transform, dtype=float)
    n = matrix.shape[0] - 1
    if n not in (2, 3) or matrix.shape != (n + 1, n + 1):
        raise ValueError("Expected 3x3 or 4x4 homogeneous transform")
    points = np.asarray(points, dtype=float)
    if points.ndim != 2 or points.shape[1] != n or not np.isfinite(points).all():
        raise ValueError("Expected finite N x dimension points")
    rotation = matrix[:n, :n]
    if (not np.isfinite(matrix).all() or not np.allclose(matrix[-1], np.r_[np.zeros(n), 1])
            or not np.allclose(rotation.T @ rotation, np.eye(n)) or not np.isclose(np.linalg.det(rotation), 1)):
        raise ValueError("Transform must be proper rigid, not scale/reflection")
    return points @ rotation.T + matrix[:n, n]


def differential_twist(left_rad_s, right_rad_s, radius_m, track_m):
    """Ideal no-slip differential drive from wheel angular velocities."""
    inputs = finite_vector([left_rad_s, right_rad_s, radius_m, track_m], (4,), "wheel inputs")
    left, right, radius, track = inputs
    if radius <= 0 or track <= 0:
        raise ValueError("Positive wheel radius and track width required")
    return np.array([radius * (right + left) / 2, radius * (right - left) / track])


def integrate(pose, speed_m_s, yaw_rate_rad_s, dt_s):
    """Exact constant-twist arc, using sinc to avoid division by near-zero rate."""
    x, y, yaw = finite_vector(pose, (3,), "pose")
    speed, rate, dt = finite_vector([speed_m_s, yaw_rate_rad_s, dt_s], (3,), "twist")
    if dt <= 0:
        raise ValueError("Positive step time required")
    delta = rate * dt
    # sin(delta/2)/(delta/2) = np.sinc(delta/(2*pi)).
    distance = speed * dt * np.sinc(delta / (2 * np.pi))
    return np.array([x + distance * np.cos(yaw + delta / 2),
                     y + distance * np.sin(yaw + delta / 2), float(wrap(yaw + delta))])


def bicycle_twist(speed_m_s, steer_rad, wheelbase_m):
    """Kinematic rear-axle bicycle approximation; no tire/traction model."""
    speed, steer, wheelbase = finite_vector([speed_m_s, steer_rad, wheelbase_m], (3,), "bicycle")
    if wheelbase <= 0 or abs(steer) >= np.pi / 2:
        raise ValueError("Invalid wheelbase or steering geometry")
    return np.array([speed, speed * np.tan(steer) / wheelbase])


def arm_fk(angles_rad, lengths_m):
    """End effector x,y and planar Jacobian for a two-link revolute arm."""
    a, b = finite_vector(angles_rad, (2,), "angles")
    l1, l2 = finite_vector(lengths_m, (2,), "lengths")
    if min(l1, l2) <= 0:
        raise ValueError("Positive link lengths required")
    pos = np.array([l1*np.cos(a)+l2*np.cos(a+b), l1*np.sin(a)+l2*np.sin(a+b)])
    jacobian = np.array([[-l1*np.sin(a)-l2*np.sin(a+b), -l2*np.sin(a+b)],
                         [l1*np.cos(a)+l2*np.cos(a+b), l2*np.cos(a+b)]])
    return pos, jacobian


def arm_ik(target_m, lengths_m):
    """Geometric solutions, not trajectory planning or joint-limit checking."""
    x, y = finite_vector(target_m, (2,), "target")
    l1, l2 = finite_vector(lengths_m, (2,), "lengths")
    if min(l1, l2) <= 0:
        raise ValueError("Positive link lengths required")
    c = (x*x+y*y-l1*l1-l2*l2)/(2*l1*l2)
    if abs(c) > 1+1e-10:
        return []  # outside reach workspace
    if np.hypot(x, y) < 1e-10 and np.isclose(l1, l2):
        return []  # continuum of folded, ambiguous solutions
    solutions = []
    for b in sorted(set([np.arccos(np.clip(c, -1, 1)), -np.arccos(np.clip(c, -1, 1))])):
        a = np.arctan2(y, x)-np.arctan2(l2*np.sin(b), l1+l2*np.cos(b))
        candidate = wrap([a, b])
        if not any(np.allclose(candidate, previous) for previous in solutions):
            solutions.append(candidate)
    return solutions


def run():
    # A sensor mounted 0.2 m forward; base at (2,1), heading north.
    world_from_base = se2([2, 1, np.pi/2])
    base_from_sensor = se2([.2, 0, 0])
    world_from_sensor = world_from_base @ base_from_sensor
    point = transform_points(world_from_sensor, [[1, 0]])[0]
    reconstructed = transform_points(np.linalg.inv(world_from_sensor), [point])[0]
    v, omega = differential_twist(2, 4, .1, .5)
    pose = integrate([0, 0, 0], v, omega, 1.)
    target = np.array([.6, .3])
    solutions = arm_ik(target, [.4, .4])
    errors = [float(np.linalg.norm(arm_fk(sol, [.4, .4])[0]-target)) for sol in solutions]
    return {"synthetic": True, "world_point_m": point.tolist(), "roundtrip_error_m": float(np.linalg.norm(reconstructed-[1,0])),
            "differential_twist_m_s_rad_s": [float(v), float(omega)], "integrated_pose": pose.tolist(),
            "bicycle_twist": bicycle_twist(1., .2, 1.5).tolist(), "arm_ik_solutions_rad": [s.tolist() for s in solutions],
            "arm_ik_residual_m": errors, "straight_arm_jacobian_det": float(np.linalg.det(arm_fk([0,0],[.4,.4])[1])),
            "unreachable_solutions": len(arm_ik([1.,0],[.4,.4]))}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, allow_nan=False))
