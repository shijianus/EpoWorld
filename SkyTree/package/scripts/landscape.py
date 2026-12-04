from math import atan2, cos, exp, hypot, pi, sin
import random

from common import Batch, TAU, array_attr, beam, box, catmull, cube_arrays, loft, mesh, puff, puff_arrays, tube


TERRAIN = 'TERRAIN_PATHS'
VEGETATION = 'VEGETATION'
PROPS = 'PROPS'
APPROACH = [(19, -63), (16.1, -49), (12.2, -39.2), (8, -32.4), (3.1, -25.8), (-.8, -19.3), (-.85, -13.5), (0, -8.2), (0, -5.6)]
SIDE_PATH = [(3.4, -26), (-4, -25.7), (-10.1, -22.7), (-12.4, -17.3), (-12.5, -12.6), (-10, -9), (-6.1, -8.3), (-2.4, -9), (0, -8.4)]
FAR_HILLS = [(-126, 119, 13, 59, 36), (-53, 159, 22, 45, 54), (37, 160, 17, 54, 43), (112, 137, 17, 49, 48),
             (179, 92, 20, 47, 60), (-164, -81, 17, 70, 44), (190, -113, 15, 53, 48), (-42, -190, 19, 60, 52),
             (6, 248, 35, 90, 48), (169, 247, 27, 70, 60), (-196, 226, 35, 72, 60)]
FARMS = [(-34, -30, .26, 4.3, 3.25), (38, -30, -.52, 3.4, 2.65), (35, 24, -.14, 4.6, 3.1),
         (-47, 19, -.43, 3.1, 2.6), (-18, -53, .38, 3.55, 2.5), (9, 65, -.18, 2.7, 2.18)]
FIELD_SITES = [(-67, -37), (-47, -46), (-31, -54), (-12, -65), (32, -53), (49, -47), (71, -21),
               (-78, -12), (-55, -11), (-38, 18), (-54, 37), (-39, 61), (-14, 47), (11, 49), (36, 37),
               (53, 11), (58, 33), (78, 20), (52, 60), (20, 80), (-7, 86), (-67, 68), (-97, 43), (90, 50)]


def height(x_coord, y_coord):
    distance = hypot(x_coord, y_coord * 1.044)
    center = 2.15 * exp(-((x_coord + 1) / 24)**2 - ((y_coord - 2) / 29)**2)
    base = .27 + .20 * sin(x_coord * .071 + y_coord * .016) * sin(y_coord * .082) + .37 * sin((x_coord - 2 * y_coord) / 68)
    shoulder = .48 * exp(-((x_coord + 23) / 30)**2 - ((y_coord - 16) / 22)**2)
    far = sum(amplitude * exp(-((x_coord - left) / width)**2 - ((y_coord - back) / depth)**2)
              for left, back, amplitude, width, depth in FAR_HILLS) if distance > 55 else 0
    return base + center + shoulder + far * min(1, max(0, (distance - 55) / 28))


def ring_point(angle):
    radius = 33.7 + 2.35 * sin(angle * 2 - .36) + 1.48 * cos(angle * 3 + .8)
    return (radius * cos(angle) - 1.3, radius * sin(angle) * .96 + 2)


def centers_for(points):
    return [tuple(point) for point in catmull(points, 9)]


def roads():
    around = [ring_point(TAU * index / 244) for index in range(244)]
    return [(around, 4.45, True), (centers_for(APPROACH), 3.12, False), (centers_for(SIDE_PATH), 2.05, False),
            (centers_for([(-30, 18), (-40, 24), (-54, 30), (-74, 51)]), 2.85, False),
            (centers_for([(32, 16), (43, 22), (53, 34), (78, 41)]), 2.65, False)]


ROAD_FOOTPRINTS = [(point[0], point[1], width * .52) for points, width, cycle in roads() for point in points]


def off_road(x_coord, y_coord, padding=.23):
    return all((x_coord - point_x)**2 + (y_coord - point_y)**2 > (width + padding)**2
               for point_x, point_y, width in ROAD_FOOTPRINTS)


def terrain_mesh():
    axes = [-420, -350, -290, -245, -211, -180, -154, -132, -116, -102, -92, -83, -75, -69]
    axes += [round(index * .86, 4) for index in range(-78, 79)]
    axes += [69, 75, 83, 92, 102, 116, 132, 154, 180, 211, 245, 290, 350, 420]
    vertices = [(axis_x, axis_y, height(axis_x, axis_y)) for axis_y in axes for axis_x in axes]
    span = len(axes)
    faces = [(index * span + column, index * span + column + 1, (index + 1) * span + column + 1,
              (index + 1) * span + column) for index in range(span - 1) for column in range(span - 1)]
    terrain = mesh('Meadow | continuous sculpted land', vertices, faces, ['meadow'], TERRAIN, smooth=True)
    tones = [.55, .9, .76, .60, .31, .77, .44, .38, .78, .24, .59, .64, .65, .77, .40, .52, .90, .39, .80, .64, .49, .68, .88, .34]
    values = []
    for axis_x, axis_y, altitude in vertices:
        radii = [(hypot(axis_x - point_x, axis_y - point_y), tones[index])
                 for index, (point_x, point_y) in enumerate(FIELD_SITES)]
        nearest = min(radii)
        distance = hypot(axis_x, axis_y)
        local_tone = .54 + .09 * sin(axis_x / 12) * cos(axis_y / 8)
        blend = max(0, min(1, (distance - 32) / 10)) * max(0, min(1, (122 - distance) / 26))
        values.append(local_tone * (1 - blend) + nearest[1] * blend)
    array_attr(terrain.data, 'field_color', 'FLOAT', values)
    terrain['construction'] = 'FM001 pasture envelope. Meters, z up, front -Y.'
    return terrain


def ribbon(name, points, width, cycle):
    vertices, edges = [], []
    columns = [-1, -.89, -.69, -.37, 0, .37, .69, .89, 1]
    total = len(points)
    for index, (xx, yy) in enumerate(points):
        past = points[(index - 1) % total] if cycle else points[max(0, index - 1)]
        ahead = points[(index + 1) % total] if cycle else points[min(total - 1, index + 1)]
        direction = atan2(ahead[1] - past[1], ahead[0] - past[0]) + pi / 2
        width_here = width * (.96 + .063 * sin(index * .23) + .034 * sin(index * .91))
        for across in columns:
            lateral = .5 * width_here * across
            pos_x, pos_y = xx + cos(direction) * lateral, yy + sin(direction) * lateral
            vertices.append((pos_x, pos_y, height(pos_x, pos_y) + .026 + .043 * (1 - abs(across))))
            edges.append(abs(across))
    span = len(columns)
    faces = [(index * span + column, ((index + 1) % total) * span + column,
              ((index + 1) % total) * span + column + 1, index * span + column + 1)
             for index in range(total if cycle else total - 1) for column in range(span - 1)]
    obj = mesh(name, vertices, faces, ['path'], TERRAIN, smooth=True)
    array_attr(obj.data, 'track_edge', 'FLOAT', edges)


def patch_strip(center, size, yaw, index, batch):
    xx, yy = center
    width, depth = size
    count = int(width / .68)
    for strip in range(count):
        direction = (strip - (count - 1) / 2) * .68
        patch, faces = [], []
        for row in range(13):
            forward = (row / 12 - .5) * depth * (1 - .18 * abs(direction) / width)
            for cross in (-.27, 0, .27):
                offset = direction + cross + .12 * sin(forward * .37 + index)
                pos_x = xx + offset * cos(yaw) - forward * sin(yaw)
                pos_y = yy + offset * sin(yaw) + forward * cos(yaw)
                patch.append((pos_x, pos_y, height(pos_x, pos_y) + (.087 if cross == 0 else .024)))
            if row:
                for column in range(2):
                    base = (row - 1) * 3 + column
                    faces.append((base, base + 1, base + 4, base + 3))
        batch.add(patch, faces, (index + strip % 5 == 0) % 2 if index < 4 else index % 2)


def farm_house(index, x_coord, y_coord, yaw, span, depth):
    floor = height(x_coord, y_coord) + .12
    wall_height = 2 if span > 3.5 else 1.68
    wall = box(f'Field cottage {index:02} | plaster', (x_coord, y_coord, floor + wall_height / 2),
               (span, depth, wall_height), 'plaster_far', PROPS, .12, yaw)
    wall['construction'] = 'Distant support farmstead mass based on FM001, exact plan inferred'
    roof = Batch(['roof_far', 'roof_umber', 'roof_far_hi'])
    base = floor + wall_height - .02
    for direction in (-1, 1):
        for row in range(5):
            near = row / 5
            far = (row + 1.17) / 5
            for column in range(10):
                left = (column / 10 - .5) * (span + .54)
                right = ((column + .99) / 10 - .5) * (span + .54)
                tile = []
                for drop in (0, -.095):
                    for along, cross in ((near, left), (near, right), (far, right), (far, left)):
                        longitudinal = direction * max(.018, along) * (depth * .5 + .28)
                        tile.append((x_coord + cross * cos(yaw) - longitudinal * sin(yaw),
                                     y_coord + cross * sin(yaw) + longitudinal * cos(yaw),
                                     base + 1.22 * max(0, 1 - along)**1.18 + drop))
                faces = ([(0, 1, 2, 3), (7, 6, 5, 4), (1, 0, 4, 5), (2, 1, 5, 6), (3, 2, 6, 7), (0, 3, 7, 4)]
                         if direction == 1 else [(3, 2, 1, 0), (4, 5, 6, 7), (5, 4, 0, 1), (6, 5, 1, 2), (7, 6, 2, 3), (4, 7, 3, 0)])
                roof.add(tile, faces, (row * 11 + column * 3 + index) % 11 % 3)
    roof.object(f'Field cottage {index:02} | shingled roof', PROPS)
    facade = Batch(['wood_dark', 'glass_gold'])
    for offset in (-span * .27, span * .27):
        facade.add(*cube_arrays((x_coord + offset * cos(yaw) + depth * .49 * sin(yaw),
                                 y_coord + offset * sin(yaw) - depth * .49 * cos(yaw), floor + 1.20), (.58, .16, .62), yaw))
        facade.add(*cube_arrays((x_coord + offset * cos(yaw) + depth * .52 * sin(yaw),
                                 y_coord + offset * sin(yaw) - depth * .52 * cos(yaw), floor + 1.20), (.41, .13, .44), yaw), 1)
    facade.object(f'Field cottage {index:02} | window casings', PROPS)
    box(f'Field cottage {index:02} | chimney', (x_coord + .8, y_coord, floor + wall_height + 1.17),
        (.44, .43, .87), 'stone_mid', PROPS, .07, yaw)


def shape_ground():
    terrain_mesh()
    for name, entry in zip(('Processional loop', 'South approach', 'Garden footpath', 'West farm track', 'East farm track'), roads()):
        ribbon(name, *entry)
    furrows = Batch(['furrow_wheat', 'furrow_green'])
    for index, entry in enumerate([((-31, -50), (14, 11), .37), ((35, -46), (15, 15), -.45), ((-60, -24), (17, 20), -.23),
                                  ((-44, 36), (16, 16), .54), ((46, 35), (15, 16), -.33), ((12, 52), (16, 11), .12),
                                  ((74, -23), (16, 14), .64), ((-62, 57), (14, 10), -.67), ((68, 57), (18, 19), .3)]):
        patch_strip(*entry, index, furrows)
    furrows.object('Worked fields | raised rows', TERRAIN, True)
    for index, farm in enumerate(FARMS, 1):
        farm_house(index, *farm)


def shape_vegetation():
    randomizer = random.Random(15574)
    belts = Batch(['orchard_dark', 'orchard_mid', 'orchard_light'])
    stems = Batch(['bark'])
    sites = []
    for bearing in [-2.95,-2.8,-2.66,-2.39,-2.2,-1.61,-1.46,-1.42,-.88,-.78,-.12,.05,.37,.55,1.02,1.29,1.52,1.96,2.08,2.38,2.62,2.79]:
        xx, yy = ring_point(bearing)
        offset = randomizer.choice((-1, 1)) * randomizer.uniform(3.7, 5.45)
        sites.append((xx + cos(bearing) * offset, yy + sin(bearing) * offset, randomizer.uniform(1.3, 3.05), 'spires'))
    for x_pos, y_pos, yaw, house_span, house_depth in FARMS:
        for index in range(randomizer.randrange(5, 10)):
            bearing = randomizer.uniform(0, TAU)
            distance = randomizer.uniform(4.4, 7.7)
            sites.append((x_pos + distance * cos(bearing), y_pos + distance * sin(bearing), randomizer.uniform(1.2, 2.9), 'groves'))
    for index in range(205):
        x_pos, y_pos = randomizer.uniform(-190, 190), randomizer.uniform(-120, 197)
        if hypot(x_pos, y_pos) > 53 and sin(x_pos * .102) * cos(y_pos * .22) > -.15:
            sites.append((x_pos, y_pos, randomizer.uniform(1.75, 6.0), 'groves'))
    for index, (x_pos, y_pos, total_height, kind) in enumerate(sites):
        if not off_road(x_pos, y_pos, .45):
            continue
        zz = height(x_pos, y_pos)
        width = (.22 if kind == 'spires' else .40) * total_height
        from common import tube_arrays
        stems.add(*tube_arrays([(x_pos, y_pos, zz - .07, total_height * .052),
                               (x_pos + .05, y_pos, zz + total_height * .70, total_height * .021)], sides=7, subdivisions=1))
        for lobe in range(3):
            angle = lobe * TAU / 3 + index
            left = x_pos + width * .31 * cos(angle)
            back = y_pos + width * .31 * sin(angle)
            crown_center = zz + (lobe * .135 + .52) * total_height
            shape = (width * (.82 - lobe * .09), width * (.76 - lobe * .08), total_height * (.38 - lobe * .064))
            belts.add(*puff_arrays((left, back, crown_center), shape, angle, index * .6, rings=8, sides=13, rough=.19),
                      (index * 5 + lobe) % 3)
    belts.object('Orchards and valley windbreaks | linked surfaces', VEGETATION, True)
    stems.object('Orchards and valley windbreaks | stems', VEGETATION, True)
