from math import cos, hypot, pi, sin, sqrt

from common import Batch, TAU, arch_trim, beam, beveled, box, cube_arrays, extruded_arch, loft, mesh, puff, transform, tube
from landscape import height
from tree import DOOR, DOOR_HALF, DOOR_RISE, DOOR_SPRING, FLOOR, HOUSE, WINDOWS


ROOM = 'INTERIOR'
PROPS = 'PROPS'
DOOR_YAW = 1.68


def door_transform(point):
    return transform((point[0] - 1.075, point[1], point[2]), (1.075, DOOR[1] - .13, FLOOR + .044), DOOR_YAW)


def hood_height(x_coord, fraction):
    return 5.43 + .93 * sqrt(max(0, 1 - (x_coord / 1.91)**2)) + .13 * fraction + .11 * sin(pi * fraction)


def hood_shape():
    vertices = []
    for index in range(12):
        fraction = index / 11
        for strip in range(23):
            x_coord = 1.84 * (strip / 11 - 1)
            y_coord = -6.79 + fraction * 2.24 + .17 * (x_coord / 1.8)**2
            vertices.append((x_coord, y_coord, hood_height(x_coord, fraction)))
    faces = [(index * 23 + strip, index * 23 + strip + 1, (index + 1) * 23 + strip + 1, (index + 1) * 23 + strip)
             for index in range(11) for strip in range(22)]
    roof = mesh('Entry hood | curved roof body', vertices, faces, ['roof_umber'], HOUSE, smooth=True)
    thickness = roof.modifiers.new('Structural deck', 'SOLIDIFY')
    thickness.thickness = .15


def entry_shell():
    arch_trim('Entry | carved wide timber casing', (0, -5.75, FLOOR), 0, DOOR_HALF, DOOR_SPRING, DOOR_RISE,
              .25, -.16, .51, 'wood_trim', HOUSE)
    arch_trim('Entry | second timber reveal', (0, -4.21, FLOOR), 0, DOOR_HALF, DOOR_SPRING, DOOR_RISE,
              .15, -.17, .34, 'wood_trim', ROOM)
    arch_trim('Entry | timber jamb through trunk', (0, -5.23, FLOOR), 0, DOOR_HALF, DOOR_SPRING, DOOR_RISE,
              .075, -.68, .99, 'wood_dark', HOUSE)
    box('Entry | threshold and passage floor', (0, -4.87, FLOOR - .105), (2.28, 2.03, .21), 'wood_floor', HOUSE, .037)
    box('Stair foundation inside roots', (0, -5.56, FLOOR - .26), (2.34, 1.56, .44), 'stone_dark', HOUSE, .08)
    for index, radius in enumerate((1.84, 1.70, 1.50)):
        elevation = FLOOR - (.24 - .12 * index)
        front = (1.70, 1.37, 1.02)[index]
        center = -5.93
        loft(f'Entry | rounded stone step {index + 1}', [(0, center, elevation - .38, radius * .98, front * .98),
             (0, center, elevation - .041, radius, front), (0, center, elevation, radius - .035, front - .026)],
             ('stone_dark', 'stone_mid', 'stone_cream')[index], HOUSE, 62)
    extruded_arch('Blue oak door | propped fully open', door_transform((0, 0, 0)), DOOR_YAW,
                  1.06, 1.90, .97, -.061, .061, 'door_blue', HOUSE)
    hood_shape()
    for center, yaw, span, spring, rise in WINDOWS:
        arch_trim(f'Window | {yaw:.2f} outer frame', center, yaw, span, spring, rise, .16, -.55, .38, 'wood_trim', HOUSE, True)
        extruded_arch(f'Window | {yaw:.2f} glazing', center, yaw, span, spring, rise, -.21, -.195, 'glass_blue', HOUSE)
        across = transform((0, -.34, spring), center, yaw)
        box(f'Window | {yaw:.2f} horizontal mullion', across, (span * 1.94, .13, .092), 'wood_trim', HOUSE, .022, yaw)
        box(f'Window | {yaw:.2f} vertical mullion', transform((0, -.34, (spring + rise) * .50), center, yaw),
            (.088, .13, (spring + rise) * .97), 'wood_trim', HOUSE, .020, yaw)
        inner = transform((0, 1.07, 0), center, yaw)
        arch_trim(f'Window | {yaw:.2f} lined deep interior reveal', inner, yaw, span, spring, rise, .11, -.73, .30, 'wood_floor', ROOM, True)


def annexes():
    sites = [('East nook', 4.06, 1.81, 5.67, 2.23, 1.75, 2.73, .7),
             ('West loft', -4.16, .76, 7.15, 1.59, 1.53, 2.42, -.7),
             ('Rear lookout', -1.86, 4.26, 7.96, 1.60, 1.38, 2.38, pi)]
    for name, xx, yy, zz, span_x, span_y, wall, direction in sites:
        loft(f'{name} | oval cottage drum', [(xx, yy, zz - .22, span_x * .90, span_y * .85), (xx, yy, zz, span_x, span_y),
              (xx, yy, zz + 1.13, span_x * 1.02, span_y * .99), (xx, yy, zz + wall, span_x * .86, span_y * .93)],
             'house_wall', HOUSE, 48, lambda angle, level, altitude: 1 + .028 * sin(angle * 5 + level))
        roof_z = zz + wall - .06
        loft(f'{name} | rounded timber eaves', [(xx, yy, roof_z - .14, span_x * 1.19, span_y * 1.24),
             (xx, yy, roof_z, span_x * 1.21, span_y * 1.28), (xx + .09, yy + .08, roof_z + .38, span_x * .98, span_y * 1.03),
             (xx - .12, yy + .10, roof_z + .86, span_x * .65, span_y * .67), (xx - .37, yy + .03, roof_z + 1.25, span_x * .31, span_y * .29),
             (xx - .41, yy + .02, roof_z + 1.37, .075, .075)], 'roof_far', HOUSE, 54)
        front = (xx + span_y * .89 * sin(direction), yy - span_y * .89 * cos(direction), zz + .76)
        arch_trim(f'{name} | fitted ochre window frame', front, direction, .47, .59, .39, .14, -.18, .25, 'wood_trim', HOUSE, True)
        extruded_arch(f'{name} | blue window', front, direction, .47, .59, .39, -.11, -.058, 'glass_blue', HOUSE)
        box(f'{name} | window crossbar', transform((0, -.165, .52), front, direction), (.91, .094, .1), 'wood_trim', HOUSE, .022, direction)
        box(f'{name} | window center', transform((0, -.169, .48), front, direction), (.088, .10, .96), 'wood_trim', HOUSE, .017, direction)
        for delta in (-.89, .94):
            start = (xx - .67 * sin(direction), yy + .67 * cos(direction), zz - 2.02)
            end = transform((delta, .22, -.18), front, direction)
            tube(f'{name} | carved timber brace', [(*start, .25), ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2, zz - .91, .22),
                 (end[0], end[1], zz + .02, .18)], 'wood_dark', HOUSE, 12, .79)
    return sites


def floorboards():
    boards = Batch(['wood_floor', 'wood_floor_light', 'wood_floor_dark'])
    for row in range(24):
        y_coord = (row - 11.5) * .341
        outer = sqrt(max(.1, 4.17**2 - (abs(y_coord) + .16)**2))
        cursor = -outer
        column = 0
        while cursor < outer - .012:
            end = min(outer, cursor + 1.56 + .57 * sin(row * 1.97 + column * 2.15))
            boards.add(*cube_arrays(((cursor + end) / 2, y_coord + .04, FLOOR - .069), (end - cursor - .008, .333, .14)), (row * 5 + column * 2) % 3)
            cursor = end
            column += 1
    beveled(boards.object('Room | individually laid solid oak planks', ROOM), .014)


def interior_shell():
    floorboards()
    loft('Room | recessed ceiling infill', [(0, .04, 6.17, 3.70, 3.73), (0, .04, 6.29, 3.70, 3.73)], 'wood_trim', ROOM, 64)
    for index in range(-3, 4):
        x_coord = index * 1.03
        span = sqrt(3.77**2 - x_coord**2)
        beam('Room | ceiling cross-beam', (x_coord, -span, 6.06), (x_coord, span, 6.06), .205, .225, 'wood_dark', ROOM, .047)
    for index in range(16):
        angle = (index + .5) * TAU / 16
        y_coord = 4.04 * sin(angle)
        x_coord = 4.04 * cos(angle)
        if y_coord < -3.66 or (abs(x_coord) > 3.70 and abs(y_coord) < 1.9) or (y_coord > 3.8 and abs(x_coord) < 1.25):
            continue
        beam('Room | exposed radial ribs', (x_coord, y_coord, FLOOR + .05), (x_coord * .92, y_coord * .92, 6.18),
             .165, .17, 'wood_dark', ROOM, .036)
    box('Reading alcove | couch base', (-2.66, 1.83, FLOOR + .33), (2.15, 1.06, .56), 'sofa_base', ROOM, .20, -.41)
    for x_coord, y_coord in [(-3.04, 1.92), (-2.25, 1.58)]:
        box('Reading alcove | round ochre seat cushion', (x_coord, y_coord, FLOOR + .58), (.91, .80, .32), 'sofa', ROOM, .158, -.41)
    box('Reading alcove | upholstered back', (-2.48, 2.27, FLOOR + .93), (2.14, .42, .95), 'sofa', ROOM, .20, -.41)
    for pos in ((-3.61, 2.11), (-1.64, 1.34)):
        box('Reading alcove | upholstered arm', (*pos, FLOOR + .72), (.35, .92, .44), 'sofa', ROOM, .173, -.41)
    box('Reading alcove | low table', (-1.72, .25, FLOOR + .55), (1.30, .85, .17), 'wood_trim', ROOM, .079, -.23)
    for pos in ((-2.17, -.04), (-1.26, -.15), (-2.09, .51), (-1.20, .38)):
        box('Reading alcove | low table leg', (*pos, FLOOR + .255), (.15, .15, .50), 'wood_dark', ROOM, .036, -.23)
    box('Room | shelf cabinet core', (2.68, 1.89, FLOOR + 1.12), (1.82, .70, 2.22), 'wood_dark', ROOM, .092, .58)
    for index in range(4):
        box('Room | shelf ledge', (2.80, 1.69, FLOOR + .31 + index * .52), (1.86, .77, .098), 'wood_floor', ROOM, .032, .58)
    box('Room | worktop with rounded edges', (1.38, 3.00, FLOOR + .96), (1.42, .78, .15), 'wood_trim', ROOM, .071, -.67)
    box('Room | worktop base', (1.38, 3.00, FLOOR + .49), (1.32, .68, .9), 'house_wall', ROOM, .082, -.67)


def garden_rails():
    for direction in (-1, 1):
        points = [(direction * span, y_coord) for span, y_coord in [(1.89, -7.92), (2.20, -9.57), (2.55, -11.2), (2.92, -12.98),
                   (3.23, -14.82), (3.01, -16.59), (2.63, -18.15), (2.48, -19.34)]]
        for index, (xx, yy) in enumerate(points):
            zz = height(xx, yy)
            box(f'Yard {direction:+} | wood fence post {index + 1}', (xx, yy, zz + .50), (.22, .23, 1.11), 'fence', PROPS, .061)
            if index:
                old_x, old_y = points[index - 1]
                old_z = height(old_x, old_y)
                for level in (.34, .72):
                    beam(f'Yard {direction:+} | horizontal fence rail', (old_x, old_y, old_z + level), (xx, yy, zz + level),
                         .11, .18, 'fence', PROPS, .025)


def shape_house():
    entry_shell()
    sites = annexes()
    interior_shell()
    garden_rails()
    return sites
