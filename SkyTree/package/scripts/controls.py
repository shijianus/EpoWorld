from common import place


PARAMETERS = {
    'time_of_day': (10.65, 0.0, 24.0, 'Solar time in hours. 0 and 24 are equivalent.'),
    'season_phase': (.25, 0.0, 1.0, 'Season loop: 0/.25/.50/.75/1 = spring/day summer/autumn/winter/spring.'),
    'cloud_amount': (.26, 0.0, 1.0, 'Cloud coverage, silver lining and sunlight attenuation.'),
    'fog_density': (.075, 0.0, 1.0, 'Low aerial water vapor; volume excludes the room.'),
    'rain_amount': (0.0, 0.0, 1.0, 'Falling exterior drizzle and concurrent wetting.'),
    'ground_wetness': (0.0, 0.0, 1.0, 'Residual ground wetness after rain stops.'),
    'snowfall_amount': (0.0, 0.0, 1.0, 'Falling snow, independent of deposited snow.'),
    'snow_cover': (0.0, 0.0, 1.0, 'Patchy deposits on upward-facing exposed surfaces.'),
    'wind_strength': (.23, 0.0, 1.0, 'Strength shared by cloud drift, blade sway and precipitation.'),
    'wind_direction': (28.0, 0.0, 360.0, 'Advection azimuth, degrees, +X toward +Y.'),
    'special_light_mix': (0.0, 0.0, 1.0, 'Progressive switch for the story-inspired lighting.'),
    'special_light_strength': (1.0, 0.0, 2.0, 'Gain for bulb emission and synchronized direct light.'),
    'preview_quality': (1.0, 0.0, 1.0, '0 = lower cloud detail, fewer grass sprays. 1 = full detail.'),
}
DEFAULT = {key: entry[0] for key, entry in PARAMETERS.items()}
PRESETS = {
    'Film_Base': {},
    'Spring_Morning': {'time_of_day': 7.05, 'season_phase': 0, 'fog_density': .19, 'cloud_amount': .19, 'wind_strength': .19},
    'Summer_Day': {'time_of_day': 12.6, 'cloud_amount': .09, 'fog_density': .025},
    'Autumn_Sunset': {'time_of_day': 17.28, 'season_phase': .5, 'cloud_amount': .24, 'fog_density': .145, 'wind_strength': .39},
    'Winter_Snow': {'time_of_day': 11.55, 'season_phase': .75, 'cloud_amount': .75, 'snow_cover': .88,
                    'snowfall_amount': .78, 'fog_density': .31, 'wind_strength': .32, 'wind_direction': 67},
    'Clear_Night': {'time_of_day': 1.2, 'cloud_amount': .07, 'fog_density': .095, 'wind_strength': .12},
    'Cloudy_Day': {'time_of_day': 11.65, 'cloud_amount': .92, 'wind_strength': .38, 'fog_density': .10},
    'Mist_Morning': {'time_of_day': 6.72, 'cloud_amount': .35, 'fog_density': .77, 'wind_strength': .115},
    'Rain_After': {'time_of_day': 14.45, 'cloud_amount': .87, 'rain_amount': .34, 'ground_wetness': .90,
                   'fog_density': .27, 'wind_strength': .42, 'wind_direction': 45},
    'Film_LightsOn': {'time_of_day': 18.82, 'cloud_amount': .24, 'fog_density': .23, 'wind_strength': .16,
                      'special_light_mix': 1, 'special_light_strength': 1.22},
}
PRESET_FRAMES = {name: 960 + 48 * index for index, name in enumerate(PRESETS)}
DEMO_RANGES = {'Day_Night': (1440, 1704), 'Four_Seasons': (1740, 2004), 'Tree_Lighting': (2040, 2260), 'Rain_To_Wet': (2290, 2436)}


def prop_path(key):
    return f'["{key}"]'


def expression(target, path, equation, variables, index=None):
    fcurve = target.driver_add(path) if index is None else target.driver_add(path, index)
    driver = fcurve.driver
    driver.type = 'SCRIPTED'
    for label, (owner, source_path) in variables.items():
        variable = driver.variables.new()
        variable.name = label
        variable.type = 'SINGLE_PROP'
        item = variable.targets[0]
        item.id_type = owner.id_type
        item.id = owner
        item.data_path = source_path
    driver.expression = equation
    return fcurve


def drive(target, path, evaluated, equation, index=None, **variables):
    return expression(target, path, equation, {key: (evaluated, prop_path(value)) for key, value in variables.items()}, index)


def key_control(track, frame, values):
    for key, value in (DEFAULT | values).items():
        track[key] = float(value)
        track.keyframe_insert(data_path=prop_path(key), frame=frame, group='Environment states')


def add_controls(final):
    entry = place('ENV_Control', None, 'CONTROLS')
    track = place('ENV_Timeline', None, 'CONTROLS')
    resolved = place('ENV_Evaluated', None, 'CONTROLS')
    entry.empty_display_type = 'CIRCLE'
    entry.empty_display_size = 1.25
    entry.location = (-13, -11, 1.5)
    entry['use_timeline_presets'] = bool(final)
    entry.id_properties_ui('use_timeline_presets').update(description='Checked: play saved timeline states. Uncheck to use and keyframe the local slider values.')
    for key, (default, lower, upper, description) in PARAMETERS.items():
        entry[key] = default
        entry.id_properties_ui(key).update(min=lower, max=upper, soft_min=lower, soft_max=upper, description=description, default=default)
        track[key] = default
        resolved[key] = default
        expression(resolved, prop_path(key), 'animated if auto else manual', {'animated': (track, prop_path(key)),
                   'manual': (entry, prop_path(key)), 'auto': (entry, prop_path('use_timeline_presets'))})
    return entry, resolved


def program_timeline(scene, start, entry_view, tour, final):
    if not final:
        return
    import bpy
    track = bpy.data.objects['ENV_Timeline']
    key_control(track, 1, {})
    key_control(track, 913, {})
    scene.timeline_markers.new('STATES · fixed inspection view', frame=913).camera = start
    for name, frame in PRESET_FRAMES.items():
        key_control(track, frame, PRESETS[name])
        key_control(track, frame + 22, PRESETS[name])
        scene.timeline_markers.new(name, frame=frame)
    for frame, hour in ((1440, 5.9), (1475, 9), (1510, 13.1), (1555, 18.35), (1582, 23.999),
                        (1583, 0), (1616, 2.3), (1660, 4.7), (1704, 5.9)):
        key_control(track, frame, {'time_of_day': hour, 'cloud_amount': .16})
    for frame, season, cover, snowfall in ((1740, 0, 0, 0), (1806, .25, 0, 0), (1872, .50, 0, 0),
                                           (1938, .75, .88, .48), (1990, .94, .07, 0), (2004, 1, 0, 0)):
        key_control(track, frame, {'time_of_day': 11.2, 'season_phase': season, 'snow_cover': cover, 'snowfall_amount': snowfall})
    for frame, mixture in ((2040, 0), (2063, 0), (2091, .22), (2124, .75), (2143, 1), (2200, 1), (2260, 0)):
        key_control(track, frame, PRESETS['Film_LightsOn'] | {'special_light_mix': mixture})
    for frame, rain, wet, cloud in ((2290, .68, .67, .92), (2314, .71, .92, .88), (2350, .08, .92, .74), (2436, 0, .82, .51)):
        key_control(track, frame, PRESETS['Rain_After'] | {'rain_amount': rain, 'ground_wetness': wet, 'cloud_amount': cloud})
    for name, (first, end) in DEMO_RANGES.items():
        scene.timeline_markers.new(f'DEMO · {name}', frame=first).camera = entry_view if name == 'Rain_To_Wet' else start
    track.animation_data.action.name = '01 · Presets and environment transitions'
    for layer in track.animation_data.action.layers:
        for strip in layer.strips:
            channel = strip.channelbag(track.animation_data.action_slot)
            if channel is not None:
                for fcurve in channel.fcurves:
                    for key in fcurve.keyframe_points:
                        key.interpolation = 'LINEAR' if key.co.x in (1582, 1583) else 'BEZIER'
                        key.handle_left_type = 'AUTO_CLAMPED'
                        key.handle_right_type = 'AUTO_CLAMPED'
    scene.render.use_sequencer = False
    scene.use_preview_range = True
    scene.frame_preview_start = 1
    scene.frame_preview_end = 912
    scene['Preset access'] = 'Home frame 1. Disable Timeline preview range (Alt+P over Timeline) to scrub all markers. Manual: ENV_Control > uncheck use_timeline_presets.'
    scene['Reusable tour'] = 'Playback 2–912 with use_timeline_presets unchecked, or copy the preset slider values to ENV_Control.'
