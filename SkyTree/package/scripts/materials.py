from collections import defaultdict

import bpy

from common import MAT, linear
from controls import drive


PALETTE = {
    'bark': ('513326', '9e693f', .84), 'root_bark': ('4b3626', '9d6f44', .85), 'twig': ('513331', '89613b', .78),
    'crown_deep': ('103754', '205b7e', .76), 'crown_blue': ('194b75', '3084a7', .69),
    'crown_teal': ('215987', '329eac', .65), 'crown_light': ('3079a1', '6eb8b7', .62),
    'meadow': ('3c694a', 'a2c768', .92), 'path': ('977d51', 'dcca92', .92),
    'furrow_wheat': ('7e873e', 'c1bd62', .95), 'furrow_green': ('4f824f', '9fbb60', .9),
    'orchard_dark': ('245947', '4a824a', .86), 'orchard_mid': ('386b4b', '6b9c58', .86),
    'orchard_light': ('527747', '92b766', .83), 'plaster_far': ('977f4b', 'd2bd80', .83),
    'roof_far': ('634a37', 'a46f4b', .85), 'roof_far_hi': ('967443', 'be9c61', .83),
    'roof_umber': ('4d3a39', '795742', .79), 'roof_plum': ('43334a', '795368', .75),
    'roof_slate': ('4d4355', '867182', .75), 'roof_clay': ('71505a', 'ab7970', .77),
    'stone_dark': ('6b6558', '9a8e73', .86), 'stone_mid': ('8b8068', 'baac90', .85),
    'stone_cream': ('b4a585', 'dfcda5', .84), 'wood_dark': ('513427', '7c502f', .78),
    'wood_trim': ('855335', 'ba8653', .71), 'wood_floor': ('8f592f', 'b6854c', .66),
    'wood_floor_light': ('a5703d', 'c6985b', .67), 'wood_floor_dark': ('825332', 'a87042', .72),
    'glass_gold': ('a77a38', 'ffe3a0', .27), 'glass_blue': ('3d83a1', 'afd4d4', .26),
    'house_wall': ('a37d47', 'd6b876', .86), 'fence': ('b4a481', 'e6d8a6', .79),
    'door_blue': ('174369', '367ea4', .64), 'sofa': ('a9682d', 'd7a150', .91),
    'sofa_base': ('87502b', 'b27445', .94), 'sedge': ('4a733c', '97b860', .84), 'grass': ('42794e', '78ac58', .80),
    'grass_light': ('638e48', 'a7bd65', .87), 'vine': ('416147', '7aa04f', .76), 'moss': ('4d6441', '9cab62', .93),
    'brass': ('9d7444', 'dab578', .42), 'iron': ('414840', '655f51', .62), 'cream': ('d6be90', 'f1d9a2', .87),
    'rug_ink': ('31545a', '4f807a', .97), 'rug_trim': ('b78a45', 'e3ba67', .97), 'linen': ('a1a875', 'd4d5aa', .93),
    'book_red': ('773b35', 'b2684f', .83), 'book_blue': ('32526b', '658d93', .83), 'book_green': ('56734a', '8ca164', .83),
    'pottery': ('4a837f', '83b4a5', .51), 'clay': ('9f5b49', 'bd8561', .81), 'wall_inner': ('9a7446', 'cba570', .82),
    'special_bulb': ('8b7851', 'e4c590', .32), 'room_bulb': ('c1985a', 'ffdc89', .33),
    'rain': ('85aab3', 'b1d3d9', .41), 'flake': ('d9e9e7', 'f9ffff', .77), 'fallen': ('9b713e', 'ca9756', .85),
}


def paint():
    for key, definition in PALETTE.items():
        light = linear(definition[1])
        material = MAT[key]
        material.diffuse_color = light
        material.node_tree.nodes.clear()
        nodes, links = material.node_tree.nodes, material.node_tree.links
        shader = nodes.new('ShaderNodeBsdfPrincipled')
        shader.inputs['Base Color'].default_value = light
        shader.inputs['Roughness'].default_value = definition[2]
        output = nodes.new('ShaderNodeOutputMaterial')
        links.new(shader.outputs['BSDF'], output.inputs['Surface'])


class Graph:
    def __init__(self, node_tree, evaluated):
        self.tree, self.evaluated = node_tree, evaluated

    def node(self, type_name, label):
        obj = self.tree.nodes.new(type_name)
        obj.label = label
        return obj

    def into(self, value, socket):
        if isinstance(value, bpy.types.NodeSocket):
            self.tree.links.new(value, socket)
        else:
            socket.default_value = value

    def val(self, label, formula, **params):
        socket = self.node('ShaderNodeValue', label).outputs[0]
        drive(socket, 'default_value', self.evaluated, formula, **params)
        return socket

    def calc(self, op, first, second=None, clamp=False, label=''):
        node = self.node('ShaderNodeMath', label)
        node.operation = op
        node.use_clamp = clamp
        self.into(first, node.inputs[0])
        if second is not None:
            self.into(second, node.inputs[1])
        return node.outputs[0]

    def vector(self, op, values, label=''):
        node = self.node('ShaderNodeVectorMath', label)
        node.operation = op
        for index, value in enumerate(values):
            self.into(value, node.inputs[index])
        return node.outputs['Value' if op in ('DOT_PRODUCT', 'DISTANCE', 'LENGTH') else 'Vector']

    def mix(self, factor, first, second, label=''):
        node = self.node('ShaderNodeMixRGB', label)
        for index, value in enumerate((factor, first, second)):
            self.into(value, node.inputs[index])
        return node.outputs[0]

    def ramp(self, source, values, label='', interpolation='EASE'):
        node = self.node('ShaderNodeValToRGB', label)
        node.color_ramp.interpolation = interpolation
        initial = node.color_ramp.elements
        first, last = values[0], values[-1]
        initial[0].position, initial[0].color = first
        initial[1].position, initial[1].color = last
        for position, color in values[1:-1]:
            initial.new(position).color = color
        self.into(source, node.inputs[0])
        return node.outputs[0]

    def noise(self, vector, scale, detail, label=''):
        node = self.node('ShaderNodeTexNoise', label)
        self.into(vector, node.inputs['Vector'])
        self.into(scale, node.inputs['Scale'])
        self.into(detail, node.inputs['Detail'])
        node.inputs['Roughness'].default_value = .58
        return node.outputs['Fac']

    def remap(self, value, start, end, out_start=0, out_end=1, label=''):
        node = self.node('ShaderNodeMapRange', label)
        node.clamp = True
        node.interpolation_type = 'SMOOTHERSTEP'
        for index, item in enumerate((value, start, end, out_start, out_end)):
            self.into(item, node.inputs[index])
        return node.outputs[0]

    def attr(self, name):
        node = self.node('ShaderNodeAttribute', name)
        node.attribute_name = name
        return node.outputs['Fac']

    def separate(self, vector, axis):
        node = self.node('ShaderNodeSeparateXYZ', 'Split vector')
        self.into(vector, node.inputs[0])
        return node.outputs[axis]

    def organize(self, output):
        depths = {}
        def assign(node, depth):
            if depths.get(node.name, -1) >= depth:
                return
            depths[node.name] = depth
            for socket in node.inputs:
                for link in socket.links:
                    assign(link.from_node, depth + 1)
        assign(output, 0)
        vertical = defaultdict(int)
        for node in self.tree.nodes:
            depth = depths.get(node.name, 0)
            node.location = (-240 * depth, vertical[depth])
            node.width = 190
            vertical[depth] -= 320 if node.bl_idname in ('ShaderNodeBsdfPrincipled', 'ShaderNodeTexNoise') else 186


def finish_materials(evaluated):
    colors = linear
    snow_types = {'meadow', 'root_bark', 'bark', 'fence', 'vine', 'moss', 'grass', 'sedge', 'grass_light', 'house_wall',
                  'stone_cream', 'stone_mid', 'stone_dark', 'furrow_green', 'furrow_wheat', 'path'}
    for key, (dark, bright, roughness) in PALETTE.items():
        material = MAT[key]
        graph = Graph(material.node_tree, evaluated)
        nodes = graph.tree.nodes
        shader = next(node for node in nodes if node.type == 'BSDF_PRINCIPLED')
        output = next(node for node in nodes if node.type == 'OUTPUT_MATERIAL')
        geometry = graph.node('ShaderNodeNewGeometry', 'World-scale surface coordinates')
        position = geometry.outputs['Position']
        canopy = key.startswith('crown')
        wooden = key.startswith('wood') or key in ('bark', 'root_bark', 'twig', 'fence', 'wall_inner', 'door_blue')
        summer_growth = key.startswith('orchard') or key in ('meadow', 'grass', 'grass_light', 'sedge', 'furrow_green', 'furrow_wheat', 'vine', 'moss')
        if wooden:
            grain = (3.4, 3.4, .23) if key in ('bark', 'root_bark', 'twig', 'wall_inner') else (.65, 11, 7)
            flow = graph.vector('MULTIPLY', (position, grain), 'Flow with wood grain')
            broad = graph.noise(flow, 1.24, 2.3, 'Broad grain figure')
        else:
            broad = graph.noise(position, .53 if key in ('meadow', 'path') else (1.47 if canopy else 3.6), 2.15, 'Soft color mottling')
        ramp_value = graph.remap(broad, .26, .75)
        if key == 'meadow':
            ramp_value = graph.calc('ADD', graph.calc('MULTIPLY', graph.attr('field_color'), .83), graph.calc('MULTIPLY', ramp_value, .26), True)
        hue = graph.mix(ramp_value, colors(dark), colors(bright), 'Material palette')
        if canopy or summer_growth:
            season = graph.val('Four seasons', 'phase', phase='season_phase')
            if canopy:
                accent = ['419d9f', bright, '8e8156', '65888b', '419d9f']
                influence = .52 if key != 'crown_deep' else .33
            else:
                accent = ['a3c886', bright, 'b89a55', '8c9891', 'a3c886']
                influence = .53
            tint = graph.ramp(season, list(zip((0, .25, .50, .75, 1), map(colors, accent))), 'Season palette')
            change = graph.val('Leave summer colors intact', f'{influence}*min(1,4*abs(p-.25))', p='season_phase')
            hue = graph.mix(graph.calc('MULTIPLY', ramp_value, change), hue, tint, 'Selective seasonal color')
        if key == 'path':
            edge = graph.remap(graph.attr('track_edge'), .66, 1)
            hue = graph.mix(edge, hue, colors('8f8d58'), 'Grassy verge')
        if key in ('path', 'meadow', 'stone_cream', 'stone_mid', 'stone_dark', 'root_bark', 'roof_plum', 'roof_slate'):
            wet = graph.val('Rain and retained wetness', 'max(r,w)', r='rain_amount', w='ground_wetness')
            hue = graph.mix(graph.calc('MULTIPLY', wet, .44), hue, colors('51574f' if key == 'meadow' else dark), 'Wet surface color')
            graph.into(graph.calc('SUBTRACT', roughness, graph.calc('MULTIPLY', wet, .42)), shader.inputs['Roughness'])
        if canopy or key in snow_types or key.startswith(('roof', 'orchard', 'plaster_far')):
            melt = graph.val('Independent deposited snow', 's', s='snow_cover')
            up = graph.separate(geometry.outputs['Normal'], 'Z')
            exposure = graph.remap(up, .26 if canopy else .38, .94, label='Deposit on upward faces')
            drift = graph.noise(position, 1.39 if canopy else .87, 2, 'Wind-scoured edges')
            cover_bias = .54 if key == 'path' else (.31 if canopy else .16)
            collected = graph.calc('SUBTRACT', melt, graph.calc('ADD', cover_bias, graph.calc('MULTIPLY', drift, .62)))
            snow = graph.calc('MULTIPLY', graph.calc('MULTIPLY', collected, 6, True), exposure)
            if key == 'path':
                snow = graph.calc('MULTIPLY', snow, graph.remap(graph.attr('track_edge'), .62, 1, .05, .6))
            crystal = graph.mix(drift, colors('d0e1e2'), colors('f9f7e8'), 'Snow tint')
            hue = graph.mix(snow, hue, crystal, 'Surface deposits')
        if wooden or key.startswith(('roof', 'stone')):
            fine = graph.noise(flow if wooden else position, 11 if wooden else 17, 1.5, 'Fine physical surface')
            bump = graph.node('ShaderNodeBump', 'Restrained near-surface relief')
            bump.inputs['Strength'].default_value = .20 if wooden else .15
            bump.inputs['Distance'].default_value = .095 if key in ('bark', 'root_bark') else .035
            graph.into(fine, bump.inputs['Height'])
            graph.into(bump.outputs[0], shader.inputs['Normal'])
        graph.into(hue, shader.inputs['Base Color'])
        if key in ('brass', 'iron'):
            shader.inputs['Metallic'].default_value = .63 if key == 'brass' else .46
        if canopy or key.startswith(('grass', 'orchard')):
            shader.inputs['Subsurface Weight'].default_value = .055
            shader.inputs['Subsurface Radius'].default_value = (1, .65, .25)
            shader.inputs['Subsurface Scale'].default_value = .037
        if key in ('glass_blue', 'glass_gold', 'room_bulb', 'special_bulb', 'rain', 'flake'):
            shader.inputs['Emission Color'].default_value = colors({'glass_blue': '73b7bf', 'glass_gold': 'ffca80',
                'room_bulb': 'ffca76', 'special_bulb': 'ffd082', 'rain': 'c5e5f4', 'flake': 'e1f2fa'}[key])
            socket = shader.inputs['Emission Strength']
            if key.startswith('glass'):
                drive(socket, 'default_value', evaluated, '.07+.43*max(0,min(1,abs(t-12)/5-1))', t='time_of_day')
                shader.inputs['Coat Weight'].default_value = .29
                shader.inputs['Transmission Weight'].default_value = .14 if key == 'glass_blue' else .03
            elif key == 'special_bulb':
                drive(socket, 'default_value', evaluated, '12.5*m*s', m='special_light_mix', s='special_light_strength')
            else:
                socket.default_value = {'room_bulb': 3.1, 'rain': .30, 'flake': .12}[key]
        graph.organize(output)
