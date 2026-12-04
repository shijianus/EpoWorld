from math import atan2, cos, exp, pi, sin

from mathutils import Vector

from common import camera, catmull
from landscape import height
from tree import FLOOR


EYE = 1.63
FPS = 24
TOUR_END = 912


def eye(x_coord, y_coord, lift=0):
    return (x_coord, y_coord, height(x_coord, y_coord) + EYE + lift)


def route_floor(x_coord, y_coord):
    if abs(x_coord) < 1.10 and y_coord > -7.91:
        if y_coord > -6.57:
            return FLOOR + .005
        heel = max(0, min(1, (y_coord + 7.91) / 1.34))
        return height(x_coord, y_coord) * (1 - heel) + FLOOR * heel
    return height(x_coord, y_coord) + .052


def fixed_cameras():
    views = {}
    values = [
        ('FP_Start', eye(12.2, -39.2, .055), (-.10, .30, 14.65), 26.7),
        ('FP_Entry', eye(-.39, -11.6, .055), (.3, -.28, 7.18), 22.6),
        ('FP_Interior', (1.05, -2.72, FLOOR + EYE), (-.69, 1.22, 4.12), 21.2),
        ('FP_Under_Canopy', eye(-10.74, -8.5), (-1.5, 1.5, 18.0), 21.50),
        ('FP_Yard', eye(-5.9, -12.5), (.21, -3.18, 5.70), 27.0),
        ('Survey_Oblique', (50, -69, 34.2), (-3.25, 3.6, 11.8), 42),
        ('Survey_Front', (0, -72, 18), (0, .4, 15.1), 42),
        ('Survey_Back', (0, 71, 18), (0, 0, 15.4), 42),
        ('Survey_Side', (68, 1.05, 18.8), (0, .7, 15.5), 42),
        ('Survey_Top', (0, -.2, 112), (0, .1, 1.5), 35),
    ]
    for name, position, target, lens in values:
        views[name] = camera(name, position, target, lens)
    return views


def feel_path(knots, time):
    for index in range(len(knots) - 1):
        if time <= knots[index + 1][0]:
            break
    past, start = knots[max(0, index - 1)], knots[index]
    end, following = knots[index + 1], knots[min(len(knots) - 1, index + 2)]
    span = end[0] - start[0]
    blend = max(0, min(1, (time - start[0]) / span))
    vec_start, vec_end = Vector(start[1]), Vector(end[1])
    vel_start = (vec_end - Vector(past[1])) / max(.01, end[0] - past[0])
    vel_end = (Vector(following[1]) - vec_start) / max(.01, following[0] - start[0])
    return ((2 * blend**3 - 3 * blend**2 + 1) * vec_start + (blend**3 - 2 * blend**2 + blend) * span * vel_start +
            (-2 * blend**3 + 3 * blend**2) * vec_end + (blend**3 - blend**2) * span * vel_end)


def tour_camera(scene, start_cam):
    route = [
        (0, (12.2, -39.2)), (2.8, (9.3, -34.2)), (6.1, (5.3, -28.7)), (8.4, (2.13, -24.45)),
        (10.1, (-.28, -21.1)), (12.5, (-1.11, -16.45)), (15.3, (-.74, -11.51)), (17.65, (-.16, -8.51)),
        (19.85, (-.19, -5.06)), (22.45, (-.14, -1.38)), (24.3, (.40, .36)), (26.1, (.54, .47)),
        (28.3, (.41, -1.26)), (30.46, (.18, -4.84)), (32.55, (-.27, -8.12)),
        (34.7, (-2.50, -10.43)), (36.6, (-4.95, -11.11)), (37.96, (-6.18, -10.71)),
    ]
    gaze = [
        (0, (-.10, .30, 14.65)), (4.6, (0, .05, 14.8)), (9.2, (0, .0, 15.0)), (13.4, (-.95, .2, 16.50)),
        (15.8, (-2.5, -.87, 13.86)), (18.3, (0, -4.10, FLOOR + 1.58)), (21.0, (-1.03, .9, 4.19)),
        (24.8, (-2.43, 2.10, 4.14)), (25.9, (-1.63, 2.38, 4.48)), (26.8, (2.36, 2.03, 4.32)),
        (28.2, (3.67, -2.0, 4.15)), (30.2, (1.48, -11.9, 4.10)), (32.35, (-.42, -13.21, 4.08)),
        (34.6, (-10.0, -9.15, 4.42)), (37.96, (-1.8, -.9, 12.4)),
    ]
    result = camera('FP_Tour', start_cam.location, (-.1, .3, 14.65), 24.8)
    result.rotation_mode = 'QUATERNION'
    last_quaternion = None
    for frame in list(range(2, TOUR_END, 3)) + [TOUR_END]:
        time = (frame - 1) / FPS
        x_coord, y_coord = feel_path(route, time)
        result.location = (x_coord, y_coord, route_floor(x_coord, y_coord) + EYE)
        aim = feel_path(gaze, time) - result.location
        quaternion = aim.to_track_quat('-Z', 'Y')
        if last_quaternion is not None and last_quaternion.dot(quaternion) < 0:
            quaternion.negate()
        result.rotation_quaternion = quaternion
        last_quaternion = quaternion
        result.keyframe_insert('location', frame=frame, group='Grounded position')
        result.keyframe_insert('rotation_quaternion', frame=frame, group='Stable look direction')
    result['eye_height_m'] = EYE
    result['range'] = '2–912 · 37.9 seconds / 24fps'
    scene.frame_start = 1
    scene.frame_end = TOUR_END
    scene.timeline_markers.new('FP_Start · Film_Base', frame=1).camera = start_cam
    scene.timeline_markers.new('FP_Tour · walk begins', frame=2).camera = result
    for frame, name in [(205, 'Canopy overlook'), (368, 'Under boughs'), (454, 'Door and steps'),
                        (580, 'Main room'), (783, 'Return to yard')]:
        scene.timeline_markers.new(name, frame=frame)
    return result
