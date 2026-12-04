from math import cos, hypot, pi, sin, sqrt
import random

from common import Batch, TAU, array_attr, catmull, difference, extruded_arch, loft, mesh, puff_arrays, tube, tube_arrays
from landscape import height


STRUCTURE = 'TREE_STRUCTURE'
FOLIAGE = 'TREE_FOLIAGE'
HOUSE = 'TREEHOUSE'
FLOOR = 2.70
DOOR = (0, -5.65, FLOOR)
DOOR_HALF = 1.14
DOOR_SPRING = 1.95
DOOR_RISE = 1.03
WINDOWS = [((4.63, -.92, FLOOR + 1.02), pi / 2, .70, .48, .62),
           ((-4.30, 1.05, FLOOR + .93), -pi / 2, .71, .55, .66),
           ((-.4, 4.61, FLOOR + 1.17), pi, .62, .41, .58)]
ROOT_DIRECTIONS = [(-2.72, 11.2, 1.71), (-2.06, 8.52, 1.36), (-.88, 9.20, 1.45), (-.39, 11.25, 1.46),
                   (.48, 9.40, 1.68), (1.17, 8.9, 1.43), (1.79, 10.32, 1.66), (2.41, 10.6, 1.72), (3.05, 11.56, 1.82)]
STEM = [(0, .1, 1.40, 5.86, 5.36), (-.1, .13, 2.46, 5.62, 5.26), (.01, .07, 3.80, 5.16, 5.11),
        (.08, .03, 5.75, 4.83, 4.94), (.17, .26, 7.85, 4.49, 4.48), (.38, .41, 10.20, 4.04, 3.96),
        (.65, .49, 12.95, 3.72, 3.46), (.37, .73, 15.54, 3.18, 2.85), (-.53, .73, 18.10, 2.68, 2.34),
        (-1.28, 1.11, 20.48, 1.97, 1.71), (-.74, 1.89, 23.23, 1.44, 1.22),
        (.42, 2.03, 26.05, .68, .61), (.55, 2.07, 28.7, .15, .13)]
ARMS = [
    [(1, -1.2, 10.7, 2.39), (5.6, -2.2, 13.7, 2.01), (9.8, -3.7, 16.8, 1.48), (14.4, -3.45, 18.8, .99), (19.05, -2.1, 20.4, .23)],
    [(-1.7, -.35, 11.9, 2.31), (-6.1, -1.18, 15.54, 1.94), (-10.85, -2.93, 17.86, 1.54), (-15.23, -4.93, 19.67, .91), (-18.18, -5.4, 21.4, .29)],
    [(1.4, 1.45, 12.25, 2.27), (5.2, 4.0, 15.5, 1.75), (11, 6.03, 18.29, 1.18), (15.6, 8.8, 20.73, .62), (17.48, 10.3, 22.9, .14)],
    [(-.4, 1.40, 12.72, 2.24), (-4.9, 4.84, 15.96, 1.65), (-9.6, 7.47, 18.73, 1.1), (-15.1, 8.0, 20.23, .67), (-17.16, 10.4, 22.6, .16)],
    [(-.6, -1.6, 14.1, 1.66), (-2.1, -5.62, 17.2, 1.32), (-3.8, -10.3, 18.38, .80), (-5.1, -13.3, 19.87, .35), (-6.9, -13.5, 21.03, .12)],
    [(0, 1.65, 14.9, 1.95), (.5, 6.04, 17.63, 1.35), (-.4, 9.74, 19.6, .88), (-1.96, 13.65, 22.3, .53), (-3.7, 15.2, 24, .11)],
    [(1.1, .6, 16.55, 1.91), (5.46, .91, 20.54, 1.49), (8.34, 1.57, 23.02, 1.03), (11.25, 1.7, 26.28, .56), (12.95, 1.52, 27.5, .12)],
    [(-1.6, -.4, 17.2, 1.82), (-5.40, -1.7, 21.13, 1.31), (-8.27, -4.05, 24.83, .85), (-10.1, -5.3, 26.1, .53), (-12.1, -5.2, 27.19, .15)],
    [(-1.2, 1.73, 18.91, 1.71), (-3.22, 5.35, 22.15, 1.11), (-5.21, 7.54, 25.32, .70), (-7.45, 8.4, 28.0, .31), (-8.4, 10.17, 29.19, .13)],
    [(1.2, -.60, 16.30, 1.68), (4.50, -4.97, 20.3, 1.27), (5.90, -8.43, 22.3, .69), (7.82, -10.91, 23.3, .46), (11.16, -11.73, 25.4, .13)],
]
CROWN = [
    (-15.1, -3.0, 20.3, 5.3, 5.0, 3.25, -.27), (-10.0, -6.0, 19.9, 6.0, 4.8, 3.33, -.35),
    (-4.8, -10.2, 20.1, 5.9, 4.55, 3.05, -.12), (1.35, -11.5, 20.6, 5.7, 4.13, 3.3, .11),
    (7.5, -9.6, 21.02, 6.25, 4.55, 3.31, .24), (13.5, -5.05, 20.4, 5.83, 4.82, 3.14, .55),
    (17.65, .3, 20.96, 4.67, 5.12, 3.18, -.16), (14.0, 7.25, 21.44, 5.26, 5.88, 3.46, -.64),
    (7.15, 10.72, 21.85, 5.9, 5.0, 3.44, .26), (1.16, 12.32, 21.57, 5.4, 4.68, 3.22, -.25),
    (-5.16, 11.13, 22.09, 6.3, 4.83, 3.38, -.14), (-11.25, 8.0, 21, 5.48, 5.55, 3.24, -.39),
    (-15.4, 3.4, 20.3, 4.78, 4.57, 3.34, .33), (-8.85, 1.3, 21.58, 5.85, 6.53, 3.97, .17),
    (-.15, .01, 20.51, 5.54, 6.46, 4.22, .37), (8.65, 1.3, 21.72, 5.94, 6.07, 3.75, -.13),
    (-11.63, -4.15, 24.45, 4.85, 4.90, 3.55, -.1), (-5.78, -7.04, 24.02, 4.74, 4.8, 3.57, .51),
    (.0, -6.9, 24.68, 4.65, 4.66, 3.48, -.58), (6.55, -5.77, 25.1, 5.02, 4.91, 3.28, .18),
    (11.0, .34, 24.19, 5.48, 4.45, 3.68, .09), (8.56, 6.68, 25.69, 4.78, 4.95, 3.62, .43),
    (2.2, 8.86, 25.29, 5.83, 5.03, 3.41, .54), (-4.74, 8.87, 25.95, 4.65, 4.86, 3.32, -.31),
    (-10.15, 4.43, 25.12, 5.03, 4.8, 3.41, .10), (-6.1, -.15, 27.65, 4.37, 5.1, 3.32, .24),
    (.7, .82, 28.99, 5.20, 5.3, 3.67, -.27), (4.8, 4.06, 28.09, 4.23, 4.25, 3.28, -.15),
    (-1.36, 4.62, 29.86, 4.18, 3.86, 3.35, -.54), (-1.46, -3.52, 28.61, 4.18, 3.94, 2.85, -.16),
]


def bark_radius(angle, index, altitude):
    shift = .102 * altitude + .15 * sin(altitude * .42)
    channeled = (cos(7 * (angle + shift * .22)) + .49 * cos(13 * angle - shift * 1.75) + .32 * cos(25 * angle + shift * 2.09))
    coarse = sin(angle * 3 + shift * .73) + .59 * cos(angle * 5 - shift * .89)
    front = max(0, 1 - abs((angle + pi / 2 + pi) % TAU - pi) / .33)
    restraint = 1 - .51 * front * max(0, 1 - (altitude - 2.3) / 6)
    return 1 + restraint * (.046 * channeled + .044 * coarse)


def shape_tree():
    radial = catmull([sample[:4] for sample in STEM], 5)
    depth = catmull([(sample[4], 0) for sample in STEM], 5)
    rings = [tuple(sample) + (width[0],) for sample, width in zip(radial, depth)]
    trunk = loft('Sky Tree | fluted hollow trunk', rings, 'bark', STRUCTURE, 144, bark_radius)
    trunk['evidence'] = 'FM001 visible silhouette; complete volume, interior and nonvisible sides inferred.'
    hollow = loft('Interior void', [(0, .04, 2.35, 4.10, 4.12), (0, .04, 2.69, 4.13, 4.15),
                                   (.06, .02, 5.45, 4.11, 4.09), (.10, .0, 6.23, 3.74, 3.78),
                                   (.15, .01, 6.63, 3.08, 3.05)], 'bark', STRUCTURE, 96)
    difference(trunk, hollow)
    cut = extruded_arch('Portal cut volume', DOOR, 0, 1.18, DOOR_SPRING, DOOR_RISE + .02, -1.42, 3.12, 'bark', STRUCTURE, -.20)
    difference(trunk, cut)
    for position, yaw, span, spring, rise in WINDOWS:
        cut = extruded_arch('Window cut volume', position, yaw, span + .04, spring, rise + .05, -1.82, 2.52, 'bark', STRUCTURE, -.04)
        difference(trunk, cut)
    for polygon in trunk.data.polygons:
        polygon.use_smooth = True
    for index, (direction, length, girth) in enumerate(ROOT_DIRECTIONS):
        profile = []
        for step, reach, rise, size in [(0, 3.14, 4.23, 1), (.15, 4.53, 2.65, .96), (.37, 6.35, .95, .85),
                                        (.61, length * .84, .26, .55), (1, length, -.13, .06)]:
            bearing = direction + .15 * sin(step * pi + index * .7)
            x_pos, y_pos = reach * cos(bearing), reach * sin(bearing)
            profile.append((x_pos, y_pos, height(x_pos, y_pos) + rise, size * girth))
        tube(f'Root buttress {index + 1:02}', profile, 'root_bark', STRUCTURE, 24, .86, .16, 6)
        if index % 2 or index == 2:
            x_pos, y_pos, zz, width = profile[2]
            offshoot = direction + (.38 if index % 2 else -.30)
            tip_x, tip_y = (length + 1.25) * cos(offshoot), (length + 1.25) * sin(offshoot)
            tube(f'Root spur {index + 1:02}', [(x_pos, y_pos, zz - .19, width * .58), ((x_pos + tip_x) / 2, (y_pos + tip_y) / 2, zz - .63, width * .37),
                                              (tip_x, tip_y, height(tip_x, tip_y) - .10, .035)], 'root_bark', STRUCTURE, 15, .78, .14)
    randomizer = random.Random(8104)
    twig_batch = Batch(['bark', 'twig'])
    for index, points in enumerate(ARMS):
        tube(f'Primary bough {index + 1:02}', points, 'bark', STRUCTURE, 24, .91, .12, 7)
        for fork in range(3):
            origin = points[1 + fork % 2]
            last = points[-1]
            vector = (last[0] - origin[0], last[1] - origin[1])
            norm = hypot(*vector)
            offshoot = (vector[0] / norm, vector[1] / norm)
            normal = (-offshoot[1], offshoot[0])
            side = (-1 if fork == 1 else 1) * randomizer.uniform(2.0, 5.1)
            span = randomizer.uniform(3.1, 6.4)
            path = [(origin[0], origin[1], origin[2], origin[3] * .61),
                    (origin[0] + offshoot[0] * span * .53 + normal[0] * side * .45,
                     origin[1] + offshoot[1] * span * .53 + normal[1] * side * .45, origin[2] + 1.02, origin[3] * .41),
                    (origin[0] + offshoot[0] * span + normal[0] * side,
                     origin[1] + offshoot[1] * span + normal[1] * side, origin[2] + randomizer.uniform(2.13, 4.2), .052)]
            twig_batch.add(*tube_arrays(path, sides=13, subdivisions=6), int(fork == 1))
            for budding in (-1, 1):
                pos_x, pos_y, pos_z, radius = path[1]
                end_x, end_y = path[2][0] + normal[0] * budding * 1.92, path[2][1] + normal[1] * budding * 1.92
                twig_batch.add(*tube_arrays([(pos_x, pos_y, pos_z, radius * .44), ((pos_x + end_x) / 2, (pos_y + end_y) / 2, pos_z + .59, .13),
                                             (end_x, end_y, path[2][2] - .86, .021)], sides=8, subdivisions=4), 1)
    twig_batch.object('Secondary forks and branch interiors', STRUCTURE, True)
    return trunk


def leaf_volume():
    bough_parcels = Batch(['crown_deep', 'crown_blue', 'crown_teal', 'crown_light'])
    randomizer = random.Random(16328)
    for index, (xx, yy, zz, span_x, span_y, span_z, yaw) in enumerate(CROWN):
        bough_parcels.add(*puff_arrays((xx, yy, zz), (span_x * .91, span_y * .89, span_z * .85), yaw, index * .79,
                                       rings=15, sides=27, rough=.145), 1 if zz > 23 else 0)
        for lobe in range(9):
            longitude = lobe * TAU * .618034 + yaw
            altitude = randomizer.uniform(-.76, .89)
            rim = sqrt(1 - altitude**2) * randomizer.uniform(.57, .85)
            center = (xx + span_x * rim * cos(longitude), yy + span_y * rim * sin(longitude), zz + span_z * altitude * .83)
            size = randomizer.uniform(.20, .49)
            dimensions = (span_x * size, span_y * size * randomizer.uniform(.68, 1.2), span_z * size * randomizer.uniform(.79, 1.45))
            slot = 0 if altitude < -.3 and zz < 24 else (1 + int(altitude > .24) + int(altitude > .52 and xx < 5))
            bough_parcels.add(*puff_arrays(center, dimensions, longitude + lobe * .45, index + lobe / 3, rings=10, sides=17, rough=.15), slot)
    obj = bough_parcels.object('Closed crown parcels | sculpted broad silhouette', FOLIAGE, True)
    obj['construction'] = 'Hand-positioned bough parcels. Detailed leaf meshes overlay these closed volumes.'
    return obj
