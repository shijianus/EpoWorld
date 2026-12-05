"""SkyTree native environment controls. Blender 4.3.2.

All persistent animation uses Blender keyframes and native simple-expression
drivers. No frame handlers, custom driver namespace, external cache, add-on,
or automatic Python execution is required when the saved file is reopened.
The visible lamps are a conservative reconstruction, not a verified film prop.
"""
import bpy
import math
import random
import json
from pathlib import Path
from mathutils import Vector

SEED = 260113
SPECIAL_NOTICE = "依据剧情线索重建，具体灯光细节待原片核验。"
ROOF_EXCLUSION_ZONES = [
    {'name':'主树屋','center_xy_m':[0,0],'radius_m':17},
    {'name':'西侧农舍','center_xy_m':[-48,-12],'radius_m':15},
    {'name':'东南农舍','center_xy_m':[42,-48],'radius_m':15},
    {'name':'东北农舍','center_xy_m':[36,36],'radius_m':15},
]

PARAMETERS = {
    'time_of_day': (0.0, 24.0, 13.4, '小时；太阳/月亮、世界天空、主光、环境光、星光'),
    'season_phase': (0.0, 1.0, .25, '四季循环：0/1春；0.25夏；0.5秋；0.75冬，区间线性混合'),
    'cloud_amount': (0.0, 1.0, .2, '云体、全天空阴云混合与直射光衰减'),
    'fog_density': (0.0, .035, .0007, '体积散射密度，单位约为米的倒数'),
    'rain_amount': (0.0, 1.0, 0.0, '室外降雨可见度；主树屋和三个农舍的固定屋顶排除区不生成降水'),
    'snowfall_amount': (0.0, 1.0, 0.0, '室外雪花可见度；与积雪厚度独立，采用四处固定屋顶排除区'),
    'snow_cover': (0.0, 1.0, 0.0, '独立 Snow_* 上向雪层厚度与可见性'),
    'wind_strength': (0.0, 2.0, .24, '叶簇/草轻摆，云移动及雨雪倾斜'),
    'wind_direction': (0.0, 360.0, 35.0, '度，世界XY平面内风的移动方向'),
    'special_light_mix': (0.0, 1.0, 0.0, '电影点灯重建开关/渐变，分组错开亮起'),
    'special_light_strength': (0.0, 5.0, 1.0, '灯具自发光与同步实际灯光的共同强度'),
    'preview_quality': (0.0, 1.0, 1.0, '0预览/1完整；增加云体、雨雪细节层；渲染采样另由渲染配置控制'),
    'wetness': (0.0, 1.0, 0.0, '雨后地表湿润度，可独立于降雨量保留'),
}

PRESET_OVERRIDES = [
    ('Film_Base', 1, dict(time_of_day=13.4, season_phase=.25, cloud_amount=.2, fog_density=.0007), '电影主参考启发的基准；绝对尺度、背面及空间连接为工程推定'),
    ('Spring_Morning', 41, dict(time_of_day=7.6, season_phase=0.0, cloud_amount=.18, fog_density=.0013, wind_strength=.15), '设计扩展'),
    ('Summer_Day', 81, dict(time_of_day=12.8, season_phase=.25, cloud_amount=.12, fog_density=.0004, wind_strength=.3), '设计扩展，保留电影主参考蓝绿色冠层身份'),
    ('Autumn_Sunset', 121, dict(time_of_day=17.6, season_phase=.5, cloud_amount=.28, fog_density=.0012, wind_strength=.32), '设计扩展；仅部分暖色变化，不替换为红枫'),
    ('Winter_Snow', 161, dict(time_of_day=10.2, season_phase=.75, cloud_amount=.62, fog_density=.0022, snowfall_amount=.62, snow_cover=.8, wind_strength=.22), '设计扩展；保留常绿主冠，独立上向积雪层'),
    ('Clear_Night', 201, dict(time_of_day=22.3, season_phase=.25, cloud_amount=.04, fog_density=.0006, wind_strength=.12), '设计扩展'),
    ('Cloudy_Day', 241, dict(time_of_day=13.0, season_phase=.25, cloud_amount=.88, fog_density=.0013, wind_strength=.42), '设计扩展；云量可继续调至1成为阴天'),
    ('Mist_Morning', 281, dict(time_of_day=7.9, season_phase=.12, cloud_amount=.4, fog_density=.008, wind_strength=.08), '设计扩展'),
    ('Rain_After', 321, dict(time_of_day=14.5, season_phase=.25, cloud_amount=.74, fog_density=.003, rain_amount=.22, wetness=.8, wind_strength=.5), '设计扩展；小雨与雨后湿润可独立控制'),
    ('Film_LightsOn', 361, dict(time_of_day=18.25, season_phase=.25, cloud_amount=.2, fog_density=.0016, special_light_mix=1.0, special_light_strength=1.0, wind_strength=.14), SPECIAL_NOTICE + ' 黄昏是本项目展示选择，未认定为原片时段。'),
]

def _collection(scene, supplied, name):
    col = supplied.get(name) if hasattr(supplied, 'get') else None
    col = col or bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        scene.collection.children.link(col)
    return col

def _move(obj, col):
    for old in list(obj.users_collection):
        old.objects.unlink(obj)
    col.objects.link(obj)
    return obj

def _driver(target, path, expression, control, variables=None, index=None):
    curve = target.driver_add(path) if index is None else target.driver_add(path, index)
    drv = curve.driver
    drv.type = 'SCRIPTED'
    for old in list(drv.variables):
        drv.variables.remove(old)
    variables = variables or {'v': path}
    for name, prop in variables.items():
        var = drv.variables.new()
        var.name = name
        var.type = 'SINGLE_PROP'
        var.targets[0].id = control
        var.targets[0].data_path = '["%s"]' % prop
    drv.expression = expression
    return curve

def _mat(name, color=(1,1,1,1), roughness=.6, emission=0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = color
    bsdf.inputs['Roughness'].default_value = roughness
    if emission:
        bsdf.inputs['Emission Color'].default_value = color
        bsdf.inputs['Emission Strength'].default_value = emission
    mat.diffuse_color = color
    return mat, bsdf

def _mesh(name, verts, faces, mat, col):
    mesh = bpy.data.meshes.new(name + '_Mesh')
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(mat)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj

def _uvsphere(name, location, scale, mat, col, segments=16, rings=8):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return _move(obj, col)

def _light(name, kind, location, color, energy, col):
    data = bpy.data.lights.new(name, kind)
    data.color = color
    data.energy = energy
    obj = bpy.data.objects.new(name, data)
    obj.location = location
    col.objects.link(obj)
    return obj

def _key(control, frame, overrides=None):
    values = {key: info[2] for key, info in PARAMETERS.items()}
    values.update(overrides or {})
    for prop, value in values.items():
        control[prop] = value
        control.keyframe_insert(data_path='["%s"]' % prop, frame=frame, group='ENV ' + prop)
    return values

def _season_expression(colors, channel):
    weights = ['(max(0,1-4*s)+max(0,4*s-3))', 'max(0,1-abs(4*s-1))', 'max(0,1-abs(4*s-2))', 'max(0,1-abs(4*s-3))']
    return '+'.join('%.5f*%s' % (color[channel], weight) for color, weight in zip(colors, weights))

def _season_tint(material, control, kind):
    if not material or not material.use_nodes:
        return
    tree = material.node_tree
    bsdf = next((node for node in tree.nodes if node.type == 'BSDF_PRINCIPLED'), None)
    if bsdf is None:
        return
    palettes = {
        'leaf': [(0.87,1.12,.82), (1,1,1), (1.38,.96,.77), (.86,.98,1.06)],
        'leaf_light': [(0.95,1.16,.83), (1,1,1), (1.65,1.04,.67), (.92,1.03,1.13)],
        'grass': [(1.04,1.12,.81), (1,1,1), (1.35,.96,.69), (.76,.9,.9)],
        'soil': [(1,1.03,.95), (1,1,1), (1.08,.94,.86), (.82,.9,1.02)],
    }
    colors = palettes[kind]
    base = bsdf.inputs['Base Color']
    tint = tree.nodes.new('ShaderNodeMixRGB')
    tint.name = 'ENV_Season_Tint'
    tint.label = '四季色彩 · 保留基础纹理'
    tint.blend_type = 'MULTIPLY'
    tint.inputs[0].default_value = 1.0
    tint.location = (bsdf.location.x-190, bsdf.location.y+110)
    if base.is_linked:
        original = base.links[0].from_socket
        tree.links.remove(base.links[0])
        tree.links.new(original, tint.inputs[1])
    else:
        tint.inputs[1].default_value = tuple(base.default_value)
    tint.inputs[2].default_value = (1,1,1,1)
    for ch in range(3):
        _driver(tint.inputs[2], 'default_value', _season_expression(colors,ch), control, {'s':'season_phase'}, ch)
    tree.links.new(tint.outputs[0], base)
    if kind in ('soil','grass'):
        rough = bsdf.inputs['Roughness']
        if rough.is_linked:
            original = rough.links[0].from_socket
            tree.links.remove(rough.links[0])
            mult = tree.nodes.new('ShaderNodeMath')
            mult.operation = 'MULTIPLY'
            mult.label = '雨后粗糙度'
            mult.location = (bsdf.location.x-190,bsdf.location.y-180)
            tree.links.new(original,mult.inputs[0])
            _driver(mult.inputs[1], 'default_value', '1-.55*w', control, {'w':'wetness'})
            tree.links.new(mult.outputs[0], rough)
        else:
            base_rough = float(rough.default_value)
            _driver(rough,'default_value', 'max(.2,%.5f*(1-.55*w))' % base_rough, control, {'w':'wetness'})

def setup_environment(scene, collections=None, materials=None):
    collections = collections or {}
    materials = materials or {}
    rng = random.Random(SEED)
    envcol = _collection(scene,collections,'ENV_SKY_WEATHER')
    specialcol = _collection(scene,collections,'SPECIAL_LIGHTS')
    ctrlcol = _collection(scene,collections,'CONTROLS')
    control = bpy.data.objects.new('ENV_Control',None)
    ctrlcol.objects.link(control)
    control.empty_display_type = 'PLAIN_AXES'
    control.empty_display_size = 2.0
    control.location = (0,0,-2)
    control['README'] = '在对象自定义属性编辑；跳到时间线标记可恢复预设。原生驱动，无需自动执行脚本。'
    control['special_state_evidence'] = SPECIAL_NOTICE
    for prop,(lo,hi,default,description) in PARAMETERS.items():
        control[prop] = default
        control.id_properties_ui(prop).update(min=lo,max=hi,soft_min=lo,soft_max=hi,description=description)

    daylight = 'max(0,sin((t-6)*.2617993878))'
    daytime = 'min(1,max(0,3*sin((t-6)*.2617993878)))'
    night = '(1-min(1,max(0,3*sin((t-6)*.2617993878))))'

    world = bpy.data.worlds.new('SkyTree_Full_Sky')
    world.use_nodes = True
    scene.world = world
    nodes = world.node_tree.nodes
    links = world.node_tree.links
    nodes.clear()
    out = nodes.new('ShaderNodeOutputWorld'); out.location = (800,0)
    sky = nodes.new('ShaderNodeTexSky'); sky.location = (-600,160)
    sky.sky_type = 'NISHITA'
    sky.sun_disc = True
    sky.sun_size = .0349
    sky.sun_intensity = .7
    sky.air_density = 1.0
    sky.dust_density = 1.6
    sky.ozone_density = 1.0
    _driver(sky,'sun_elevation','sin((t-6)*.2617993878)*1.12',control,{'t':'time_of_day'})
    _driver(sky,'sun_rotation','(t-6)*.2617993878+1.0',control,{'t':'time_of_day'})
    cloudmix = nodes.new('ShaderNodeMixRGB'); cloudmix.location=(-320,170)
    cloudmix.blend_type='MIX'; cloudmix.label='阴云全天空'
    cloudmix.inputs[2].default_value=(.48,.57,.66,1)
    links.new(sky.outputs['Color'],cloudmix.inputs[1])
    _driver(cloudmix.inputs[0],'default_value','.86*c',control,{'c':'cloud_amount'})
    daybg=nodes.new('ShaderNodeBackground'); daybg.location=(0,160)
    links.new(cloudmix.outputs[0],daybg.inputs['Color'])
    _driver(daybg.inputs['Strength'],'default_value','.29-.09*c',control,{'c':'cloud_amount'})
    nightbg=nodes.new('ShaderNodeBackground'); nightbg.location=(0,-110)
    nightbg.inputs['Color'].default_value=(.022,.042,.095,1)
    nightbg.inputs['Strength'].default_value=.5
    mix=nodes.new('ShaderNodeMixShader'); mix.location=(480,0)
    links.new(daybg.outputs[0],mix.inputs[1]); links.new(nightbg.outputs[0],mix.inputs[2])
    _driver(mix.inputs[0],'default_value',night,control,{'t':'time_of_day'})
    links.new(mix.outputs[0],out.inputs['Surface'])

    sun=_light('ENV_Sun','SUN',(30,-30,60),(1,.94,.79),3.2,envcol)
    sun.data.angle=.08
    _driver(sun,'rotation_euler','1.5707963268-sin((t-6)*.2617993878)*1.12',control,{'t':'time_of_day'},0)
    _driver(sun,'rotation_euler','(t-6)*.2617993878+1.0',control,{'t':'time_of_day'},2)
    _driver(sun.data,'energy','3.0*'+daylight+'*(1-.83*c)',control,{'t':'time_of_day','c':'cloud_amount'})
    _driver(sun.data,'angle','.06+.3*c',control,{'c':'cloud_amount'})
    for ch,expr in enumerate(['1.0','.54+.4*'+daylight,'.31+.57*'+daylight]):
        _driver(sun.data,'color',expr,control,{'t':'time_of_day'},ch)
    moon=_light('ENV_Moonlight','SUN',(-25,20,55),(.38,.56,1),.6,envcol)
    moon.data.angle=.12
    _driver(moon,'rotation_euler','1.5707963268-sin((t-18)*.2617993878)*1.12',control,{'t':'time_of_day'},0)
    _driver(moon,'rotation_euler','(t-18)*.2617993878+1.0',control,{'t':'time_of_day'},2)
    _driver(moon.data,'energy','.72*'+night+'*(1-.66*c)',control,{'t':'time_of_day','c':'cloud_amount'})
    nightfill=_light('ENV_Night_SoftFill','AREA',(15,-22,30),(.3,.48,.78),1000,envcol)
    nightfill.data.shape='DISK'; nightfill.data.size=35
    nightfill.rotation_euler=(Vector((0,0,12))-nightfill.location).to_track_quat('-Z','Y').to_euler()
    _driver(nightfill.data,'energy','1450*'+night,control,{'t':'time_of_day'})

    moonmat,_=_mat('ENV_Moon_Disc',(.63,.77,1,1),.8,1.2)
    moonball=_uvsphere('ENV_Moon_Visual',(0,0,100),(1.8,1.8,1.8),moonmat,envcol,24,12)
    m='sin((t-18)*.2617993878)*1.12'
    az='((t-18)*.2617993878+1.0)'
    for idx,expr in enumerate(['130*cos('+m+')*cos('+az+')','130*cos('+m+')*sin('+az+')','130*sin('+m+')']):
        _driver(moonball,'location',expr,control,{'t':'time_of_day'},idx)

    starmat=bpy.data.materials.new('ENV_Stars_Emission'); starmat.use_nodes=True
    sn=starmat.node_tree.nodes; sl=starmat.node_tree.links; sn.clear()
    sout=sn.new('ShaderNodeOutputMaterial'); semit=sn.new('ShaderNodeEmission'); strans=sn.new('ShaderNodeBsdfTransparent'); smix=sn.new('ShaderNodeMixShader')
    semit.inputs['Color'].default_value=(.7,.83,1,1); semit.inputs['Strength'].default_value=3.5
    sl.new(strans.outputs[0],smix.inputs[1]); sl.new(semit.outputs[0],smix.inputs[2]); sl.new(smix.outputs[0],sout.inputs['Surface'])
    _driver(smix.inputs[0],'default_value',night+'*(1-c)',control,{'t':'time_of_day','c':'cloud_amount'})
    verts=[]; faces=[]
    for i in range(420):
        phi=rng.uniform(0,2*math.pi); z=rng.uniform(.08,1); rr=math.sqrt(1-z*z)
        p=Vector((210*rr*math.cos(phi),210*rr*math.sin(phi),210*z))
        normal=p.normalized(); side=normal.cross(Vector((0,0,1))).normalized(); up=normal.cross(side).normalized()
        size=rng.uniform(.045,.13)
        n=len(verts); verts.extend([p+side*size,p-side*size+up*size,p-side*size-up*size]); faces.append((n,n+1,n+2))
    _mesh('ENV_Stars',verts,faces,starmat,envcol)

    cloudmat,cloudbsdf=_mat('ENV_Cloud_Surface',(.82,.88,.93,1),1)
    for ch,expression in enumerate(['.9-.3*c','.94-.3*c','1-.3*c']):
        _driver(cloudbsdf.inputs['Base Color'],'default_value',expression,control,{'c':'cloud_amount'},ch)
    cloudbsdf.inputs['Subsurface Weight'].default_value=.08
    for i in range(30):
        angle=2*math.pi*i/30+rng.uniform(-.08,.08)
        radius=rng.uniform(75,160)
        position=(math.cos(angle)*radius,math.sin(angle)*radius,rng.uniform(46,65))
        base=(rng.uniform(7,13),rng.uniform(4,7),rng.uniform(1.4,2.8))
        cloud=_uvsphere('ENV_Cloud_%02d'%i,position,base,cloudmat,envcol,20,10)
        for axis,value in enumerate(base):
            _driver(cloud,'scale','%.6f*(.001+1.45*c)'%value,control,{'c':'cloud_amount'},axis)
        _driver(cloud,'location','%.6f+frame*.009*w*cos(d*.01745329252)'%position[0],control,{'w':'wind_strength','d':'wind_direction'},0)
        _driver(cloud,'location','%.6f+frame*.009*w*sin(d*.01745329252)'%position[1],control,{'w':'wind_strength','d':'wind_direction'},1)
        if i%3==0:
            _driver(cloud,'hide_render','q<.5',control,{'q':'preview_quality'})

    fogmat=bpy.data.materials.new('ENV_Fog_Volume'); fogmat.use_nodes=True
    fn=fogmat.node_tree.nodes; fl=fogmat.node_tree.links; fn.clear()
    fo=fn.new('ShaderNodeOutputMaterial'); fv=fn.new('ShaderNodeVolumeScatter')
    fv.inputs['Color'].default_value=(.76,.86,.93,1)
    fv.inputs['Anisotropy'].default_value=.18
    _driver(fv.inputs['Density'],'default_value','f',control,{'f':'fog_density'})
    fl.new(fv.outputs[0],fo.inputs['Volume'])
    bpy.ops.mesh.primitive_cube_add(size=1,location=(0,0,28))
    fog=bpy.context.object; fog.name='ENV_Atmosphere_Volume'; fog.scale=(350,350,60); fog.data.materials.append(fogmat); fog.display_type='WIRE'; _move(fog,envcol)

    rainmat,rbsdf=_mat('ENV_Rain_Ribbons',(.32,.53,.7,1),.16,.12)
    rbsdf.inputs['Alpha'].default_value=.45
    if hasattr(rainmat,'surface_render_method'): rainmat.surface_render_method='DITHERED'
    _driver(rbsdf.inputs['Alpha'],'default_value','.5*r',control,{'r':'rain_amount'})
    snowmat,sbsdf=_mat('ENV_Falling_Snow',(.87,.94,1,1),.7,.16)
    _driver(sbsdf.inputs['Alpha'],'default_value','s',control,{'s':'snowfall_amount'})
    if hasattr(snowmat,'surface_render_method'): snowmat.surface_render_method='DITHERED'
    for is_snow in (False,True):
        for group in range(16):
            verts=[]; faces=[]
            count=45 if is_snow else 60
            for j in range(count):
                angle=rng.uniform(0,2*math.pi); radius=math.sqrt(rng.uniform(17**2,100**2)); height=rng.uniform(0,65)
                x=math.cos(angle)*radius; y=math.sin(angle)*radius
                size=rng.uniform(.04,.085) if is_snow else rng.uniform(.008,.014)
                length=size*1.5 if is_snow else rng.uniform(.28,.65)
                # Consume all random draws belonging to this precipitation
                # element before exclusion. Later elements and lamp locations
                # therefore retain the original stable random sequence.
                if any((x-zone['center_xy_m'][0])**2+(y-zone['center_xy_m'][1])**2 < zone['radius_m']**2 for zone in ROOF_EXCLUSION_ZONES[1:]):
                    continue
                n=len(verts)
                verts.extend([(x-size,y,height),(x+size,y,height),(x+size,y,height+length),(x-size,y,height+length),
                              (x,y-size,height),(x,y+size,height),(x,y+size,height+length),(x,y-size,height+length)])
                faces.extend([(n,n+1,n+2,n+3),(n+4,n+5,n+6,n+7)])
            weather=_mesh(('ENV_Snowfall_' if is_snow else 'ENV_Rain_')+'%02d'%group,verts,faces,snowmat if is_snow else rainmat,envcol)
            speed=.065 if is_snow else .47
            fall_cycle='fmod(frame*%.4f+%.4f,24)'%(speed,rng.uniform(0,24))
            _driver(weather,'location','-'+fall_cycle,control,{'v':'wind_strength'},2)
            _driver(weather,'location','.03*w*'+fall_cycle+'*cos(d*.01745329252)',control,{'w':'wind_strength','d':'wind_direction'},0)
            _driver(weather,'location','.03*w*'+fall_cycle+'*sin(d*.01745329252)',control,{'w':'wind_strength','d':'wind_direction'},1)
            _driver(weather,'rotation_euler','.055*w*sin(d*.01745329252)',control,{'w':'wind_strength','d':'wind_direction'},0)
            _driver(weather,'rotation_euler','-.055*w*cos(d*.01745329252)',control,{'w':'wind_strength','d':'wind_direction'},1)
            amount='snowfall_amount' if is_snow else 'rain_amount'
            visibility='a<.001' if group<8 else 'a<.001 or q<.5'
            _driver(weather,'hide_render',visibility,control,{'a':amount,'q':'preview_quality'})

    # Every lamp is a fixed fixture. No particles, petals or tree deformation.
    brass,_=_mat('SPECIAL_Lamp_Brass',(.19,.1,.035,1),.36)
    lamp_colors=[(1,.55,.16,1),(1,.72,.32,1),(1,.84,.52,1)]
    for band in range(4):
        mat,bsdf=_mat('SPECIAL_Lamp_Emission_%d'%band,lamp_colors[band%3],.3,0)
        bsdf.inputs['Emission Color'].default_value=lamp_colors[band%3]
        offset=band*.12
        ramp='max(0,min(1,(m-%.4f)/%.4f))'%(offset,1-offset)
        _driver(bsdf.inputs['Emission Strength'],'default_value','(18*'+ramp+')*s',control,{'m':'special_light_mix','s':'special_light_strength'})
        for i in range(18):
            a=2*math.pi*i/18+band*.36
            radius=[7.5,13.8,16.4,10.8][band] * rng.uniform(.9,1.03)
            z=[17.8,22.8,26.9,30.8][band]+rng.uniform(-.8,.8)
            pos=(radius*math.cos(a),radius*math.sin(a),z)
            lamp=_uvsphere('SPECIAL_Lamp_%d_%02d'%(band,i),pos,(.105,.105,.15),mat,specialcol,12,6)
            lamp['evidence']=SPECIAL_NOTICE
            if i%6==0:
                light=_light('SPECIAL_Crown_Light_%d_%02d'%(band,i),'POINT',pos,lamp_colors[band%3][:3],0,specialcol)
                light.data.shadow_soft_size=1.3
                _driver(light.data,'energy','270*'+ramp+'*s',control,{'m':'special_light_mix','s':'special_light_strength'})
    warm=(1,.57,.22)
    # These real lights provide responsive illumination on trunk, steps, path and fog.
    for i,pos in enumerate([(-3.8,-5.4,4.6),(3.8,-5.4,4.6),(-8,-8,6),(8,-8,6),(0,4,8)]):
        light=_light('SPECIAL_Ground_Response_%02d'%i,'POINT',pos,warm,0,specialcol)
        light.data.shadow_soft_size=1.1
        _driver(light.data,'energy','360*m*s',control,{'m':'special_light_mix','s':'special_light_strength'})

    for name,kind in [('Leaf_Main','leaf'),('Leaf_Light','leaf_light'),('Leaf_Shade','leaf'),('Ground_Grass','grass'),('Ground_Dirt','soil')]:
        mat=materials.get(name) or bpy.data.materials.get(name)
        _season_tint(mat,control,kind)

    foliage_count=0; snow_count=0
    for obj in list(scene.objects):
        if obj.name.startswith('Snow_'):
            # World-space mesh vertices with an origin at zero must not be
            # scaled: that would drag an elevated roof cap toward the ground.
            # Their authored support-facing surface stays fixed; only a thin
            # outward shell is animated. Local, centered small caps may scale.
            if obj.type=='MESH' and obj.location.length < .00001:
                shell=obj.modifiers.new('ENV_Snow_Surface_Thickness','SOLIDIFY')
                shell.offset=1.0
                shell.use_even_offset=True
                _driver(shell,'thickness','.012+.11*c',control,{'c':'snow_cover'})
            else:
                original=float(obj.scale.z)
                _driver(obj,'scale','%.6f*c'%original,control,{'c':'snow_cover'},2)
            _driver(obj,'hide_render','c<.003',control,{'c':'snow_cover'})
            _driver(obj,'hide_viewport','c<.003',control,{'c':'snow_cover'})
            snow_count+=1
        if obj.name.startswith(('FoliagePivot','GrassWind')):
            is_grass=obj.name.startswith('GrassWind')
            amp=.055 if is_grass else .009
            # GrassWind groups have a world-zero origin. Each child's own
            # rooted local pivot is animated so the lawn cannot orbit the tree.
            wind_targets=list(obj.children) if is_grass else [obj]
            for wind_obj in wind_targets:
                phase=rng.uniform(0,2*math.pi)
                base_x=float(wind_obj.rotation_euler.x); base_y=float(wind_obj.rotation_euler.y)
                _driver(wind_obj,'rotation_euler','%.6f+%.6f*w*sin(frame*.045+%.5f)*cos(d*.01745329252)'%(base_x,amp,phase),control,{'w':'wind_strength','d':'wind_direction'},0)
                _driver(wind_obj,'rotation_euler','%.6f+%.6f*w*sin(frame*.045+%.5f)*sin(d*.01745329252)'%(base_y,amp,phase),control,{'w':'wind_strength','d':'wind_direction'},1)
            if not is_grass:
                seasonal='(.97*(max(0,1-4*s)+max(0,4*s-3))+max(0,1-abs(4*s-1))+.96*max(0,1-abs(4*s-2))+.94*max(0,1-abs(4*s-3)))'
                for axis,value in enumerate(tuple(obj.scale)):
                    _driver(obj,'scale','%.6f*'%value+seasonal,control,{'s':'season_phase'},axis)
            foliage_count+=len(wind_targets)

    # Compositor Fog Glow is the supported 4.3 glow path, separate from lighting.
    scene.use_nodes=True
    comp=scene.node_tree; comp.nodes.clear()
    layer=comp.nodes.new('CompositorNodeRLayers'); layer.location=(-280,0)
    glow=comp.nodes.new('CompositorNodeGlare'); glow.name='SPECIAL_Optical_Glow'; glow.label='镜头辉光（与实际照明分开）'; glow.location=(0,0)
    glow.glare_type='FOG_GLOW'; glow.quality='MEDIUM'; glow.threshold=1.4; glow.size=7; glow.mix=-.85
    output=comp.nodes.new('CompositorNodeComposite'); output.location=(240,0)
    comp.links.new(layer.outputs['Image'],glow.inputs['Image']); comp.links.new(glow.outputs['Image'],output.inputs['Image'])

    presets=[]
    for name,frame,overrides,evidence in PRESET_OVERRIDES:
        values=_key(control,frame,overrides)
        scene.timeline_markers.new(name,frame=frame)
        presets.append(dict(name=name,frame=frame,parameters=values,evidence=evidence))
    # A continuous 24h loop crosses midnight with equal cyclic lighting on both sides.
    for frame,time in [(1001,5),(1061,11),(1121,17),(1191,24),(1192,0),(1241,5)]:
        _key(control,frame,dict(time_of_day=time,season_phase=.25,cloud_amount=.18,fog_density=.0009))
    for frame,season in [(1301,0),(1361,.25),(1421,.5),(1481,.75),(1541,1)]:
        _key(control,frame,dict(time_of_day=12.8,season_phase=season,cloud_amount=.24,snow_cover=.72 if season==.75 else 0,snowfall_amount=.25 if season==.75 else 0))
    for frame,mix in [(1601,0),(1649,0),(1721,1),(1777,1),(1841,0)]:
        _key(control,frame,dict(time_of_day=18.25,special_light_mix=mix,fog_density=.0016,cloud_amount=.2))
    _key(control,1901)
    _key(control,2001)
    _key(control,2480)
    for frame,rain,wet in [(2601,.7,.5),(2721,.35,.8),(2841,0,.9)]:
        _key(control,frame,dict(time_of_day=14.5,cloud_amount=.8,rain_amount=rain,wetness=wet,fog_density=.0025,wind_strength=.35))
    action=control.animation_data.action
    action.name='ENV_Presets_And_Continuous_Demos'
    for fc in action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation='LINEAR' if 1001<=kp.co.x<1841 or 2601<=kp.co.x<2841 else 'CONSTANT'
    for name,frame in [('DEMO_DayNight',1001),('DEMO_Seasons',1301),('DEMO_Lights',1601),('WALK_Start',2001),('WALK_End',2480),('DEMO_RainToAfter',2601)]:
        scene.timeline_markers.new(name,frame=frame)
    scene.frame_start=1; scene.frame_end=2841; scene.render.fps=24
    scene['ENV_Control_instructions']='Select ENV_Control > Object Properties > Custom Properties. Presets: timeline frames 1,41,...361. For manual editing, disable the ENV action or edit/keyframe the chosen frame.'
    scene['special_light_evidence']=SPECIAL_NOTICE
    scene['weather_roof_handling']='Fixed precipitation exclusions: (0,0), radius 17m; (-48,-12), (42,-48), (36,36), radius 15m each. Includes conservative wind-drift clearance. This is not general roof collision simulation.'
    scene['weather_wind_handling']='Clouds and precipitation drift toward +cos(wind_direction), +sin(wind_direction). Rain streak upper ends lean upwind; lateral precipitation travel reuses the exact vertical fall phase. Authored approximation, not fluid simulation.'
    scene['environment_random_seed']=SEED
    scene.frame_set(1)
    meta={'blender_target':'4.3.2','seed':SEED,'parameters':{p:{'min':v[0],'max':v[1],'default':v[2],'description':v[3]} for p,v in PARAMETERS.items()},'presets':presets,'demos':{'day_night':[1001,1241],'seasons':[1301,1541],'special_lights':[1601,1841],'first_person_walk':[2001,2480],'rain_to_after':[2601,2841]},'special_notice':SPECIAL_NOTICE,'native_driver_method':'simple expressions; no Python namespace or frame handler','bound_snow_objects':snow_count,'bound_wind_objects':foliage_count,'precipitation_shelter_exclusion_radius_m':17}
    meta['precipitation_shelter_exclusion_zones']=ROOF_EXCLUSION_ZONES
    meta['precipitation_shelter_method']='固定基准XY圆形排除区，留有风向偏转余量；不是通用屋顶碰撞，新增建筑需修改区域。'
    meta['precipitation_wind_method']='云与雨雪沿+cos/+sin风向漂移；雨丝上端偏向上风，降水横向漂移与竖向下落复用同一fmod相位，不增加随机数消耗。'
    path=Path(__file__).resolve().parent
    (path/'environment_controls.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8')
    (path.parent/'presets.json').write_text(json.dumps(presets,ensure_ascii=False,indent=2),encoding='utf-8')
    return {'control':control,'world':world,'sun':sun,'moon':moon,'metadata':meta,'presets':presets}

if __name__=='__main__':
    setup_environment(bpy.context.scene)
