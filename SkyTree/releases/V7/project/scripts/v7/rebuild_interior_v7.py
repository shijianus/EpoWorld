"""V7: a restrained TV007--TV009 interior, adapted to the retained V5 cavity.

Call ``report = apply(bpy, ROOT)`` from the V7 integrator. This module does not
open/save a blend, render, export, or publish. ROOT is the package directory.

The existing V4 door/window interfaces, shell, bearing ceiling and foundation
are kept. Furniture and finish layers are rebuilt from one CCTV episode, not
from the V6 rustic/game references. The round cavity, furniture dimensions and
connection to the movie-inspired exterior are engineering reconstructions.
"""
from __future__ import annotations

import json
import math
import random
from pathlib import Path

VERSION = "V7_Original_TV_Interior"
FLOOR = 0.625
BED_TOP = 0.617
STONE_RADIUS = 3.59
THRESHOLD_HALF_WIDTH = 1.35
THRESHOLD_BACK_Y = -3.02
SOURCE_URL = "https://tv.cctv.com/2013/11/14/VIDE57V0FMQWjKlDK5G0WKrD131114.shtml"
SOURCE_TIMES = {"TV007": "01:24.00", "TV008": "01:34.00", "TV009": "01:39.00"}


def _clip(poly, a, b, c):
    """Clip a counterclockwise 2D polygon to a*x+b*y <= c."""
    if not poly:
        return []
    result = []
    prev = poly[-1]
    dp = a * prev[0] + b * prev[1] - c
    for cur in poly:
        dc = a * cur[0] + b * cur[1] - c
        if (dc <= 1e-9) != (dp <= 1e-9):
            den = dp - dc
            t = dp / den if abs(den) > 1e-12 else 0.0
            result.append((prev[0] + t * (cur[0] - prev[0]),
                           prev[1] + t * (cur[1] - prev[1])))
        if dc <= 1e-9:
            result.append(cur)
        prev, dp = cur, dc
    return result


def _without_threshold(poly):
    """Three disjoint convex pieces of floor outside the retained threshold."""
    back = _clip(poly, 0, -1, -THRESHOLD_BACK_Y)
    front = _clip(poly, 0, 1, THRESHOLD_BACK_Y)
    left = _clip(front, 1, 0, -THRESHOLD_HALF_WIDTH)
    right = _clip(front, -1, 0, -THRESHOLD_HALF_WIDTH)
    return [p for p in (back, left, right) if len(p) >= 3]


def _area(poly):
    return abs(sum(poly[i][0] * poly[(i + 1) % len(poly)][1]
                   - poly[(i + 1) % len(poly)][0] * poly[i][1]
                   for i in range(len(poly)))) * 0.5


class RoomBuilder:
    def __init__(self, bpy, collection):
        from mathutils import Vector, Matrix
        self.bpy = bpy
        self.Vector = Vector
        self.Matrix = Matrix
        self.collection = collection
        self.created = []
        self.groups = {}
        self.materials = {}

    def tag(self, obj, role, refs=(), tier=0, walkable=False, obstacle=True):
        obj["v7_module"] = "interior"
        obj["v7_role"] = role
        obj["v7_source_ids"] = ",".join(refs)
        obj["v7_detail_tier"] = int(tier)
        obj["v7_walkable"] = bool(walkable)
        obj["v7_obstacle"] = bool(obstacle and not walkable)
        obj["v7_layout_evidence"] = "Same-episode visible forms; dimensions/backside/placement in retained V5 round cavity are engineering reconstruction."
        return obj

    def group(self, name, parent=None, refs=()):
        obj = self.bpy.data.objects.new(name, None)
        self.collection.objects.link(obj)
        obj.empty_display_type = "PLAIN_AXES"
        obj.empty_display_size = .16
        if parent:
            obj.parent = parent
        self.tag(obj, "editable_group", refs, obstacle=False)
        self.created.append(obj)
        self.groups[name] = obj
        return obj

    def mesh(self, name, verts, faces, material, group, role, refs=(), tier=0,
             smooth=False, walkable=False, obstacle=True):
        import bmesh
        data = self.bpy.data.meshes.new(name + "_Mesh")
        data.from_pydata(verts, [], faces)
        data.update()
        bm = bmesh.new()
        bm.from_mesh(data)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.to_mesh(data)
        bm.free()
        if material:
            data.materials.append(material)
        obj = self.bpy.data.objects.new(name, data)
        self.collection.objects.link(obj)
        if group:
            obj.parent = group
        for face in data.polygons:
            face.use_smooth = smooth
        self.tag(obj, role, refs, tier, walkable, obstacle)
        self.created.append(obj)
        return obj

    def bevel(self, obj, width, segments=3):
        if width <= 0:
            return obj
        mod = obj.modifiers.new("V7 soft crafted edge", "BEVEL")
        mod.width = width
        mod.segments = segments
        mod.harden_normals = True
        return obj

    def box(self, name, center, dims, mat, group, role, refs=(), tier=0,
            angle=0.0, bevel=.015, walkable=False, obstacle=True):
        x, y, z = (d * .5 for d in dims)
        v = [(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),
             (-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
        f = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
        obj = self.mesh(name, v, f, mat, group, role, refs, tier,
                        walkable=walkable, obstacle=obstacle)
        obj.location = center
        obj.rotation_euler.z = angle
        self.bevel(obj, min(bevel, min(dims) * .23))
        return obj

    def ellipsoid(self, name, center, scale, mat, group, role, refs=(), tier=0,
                  n=24, rings=12, angle=0.0, obstacle=True):
        verts = [(0, 0, -scale[2])]
        for j in range(1, rings):
            p = -math.pi * .5 + math.pi * j / rings
            for i in range(n):
                t = math.tau * i / n
                verts.append((scale[0] * math.cos(p) * math.cos(t),
                              scale[1] * math.cos(p) * math.sin(t),
                              scale[2] * math.sin(p)))
        verts.append((0, 0, scale[2]))
        top = len(verts) - 1
        faces = [(0, 1 + (i + 1) % n, 1 + i) for i in range(n)]
        for j in range(rings - 2):
            for i in range(n):
                a = 1 + j * n + i
                b = 1 + j * n + (i + 1) % n
                faces.append((a,b,b+n,a+n))
        for i in range(n):
            a = 1 + (rings - 2) * n + i
            b = 1 + (rings - 2) * n + (i + 1) % n
            faces.append((a,b,top))
        obj = self.mesh(name, verts, faces, mat, group, role, refs, tier,
                        smooth=True, obstacle=obstacle)
        obj.location = center
        obj.rotation_euler.z = angle
        return obj

    def polygon(self, name, poly, z0, z1, mat, group, role, refs=(), tier=0,
                bevel=0, walkable=False, obstacle=True):
        n = len(poly)
        verts = [(x,y,z) for z in (z0,z1) for x,y in poly]
        faces = [tuple(reversed(range(n))), tuple(range(n,2*n))]
        faces += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
        obj = self.mesh(name, verts, faces, mat, group, role, refs, tier,
                        walkable=walkable, obstacle=obstacle)
        self.bevel(obj, bevel, 2)
        return obj

    def curve(self, name, points, radius, mat, group, role, refs=(), tier=0,
              cyclic=False, obstacle=True):
        data = self.bpy.data.curves.new(name + "_Curve", "CURVE")
        data.dimensions = "3D"
        data.bevel_depth = radius
        data.bevel_resolution = 2
        data.resolution_u = 4
        data.use_fill_caps = True
        sp = data.splines.new("POLY")
        sp.points.add(len(points)-1)
        sp.use_cyclic_u = cyclic
        for p, co in zip(sp.points, points):
            p.co = (*co, 1)
        data.materials.append(mat)
        obj = self.bpy.data.objects.new(name, data)
        self.collection.objects.link(obj)
        if group:
            obj.parent = group
        self.tag(obj, role, refs, tier, obstacle=obstacle)
        self.created.append(obj)
        return obj

    def lathe(self, name, center, profile, mat, group, role, refs=(), tier=0,
              n=24, axis=(0,0,1)):
        verts = [(r*math.cos(math.tau*i/n),r*math.sin(math.tau*i/n),z)
                 for r,z in profile for i in range(n)]
        faces = []
        for j in range(len(profile)-1):
            for i in range(n):
                k = (i+1)%n
                faces.append((j*n+i,j*n+k,(j+1)*n+k,(j+1)*n+i))
        faces += [tuple(reversed(range(n))), tuple(range((len(profile)-1)*n,len(profile)*n))]
        obj = self.mesh(name, verts, faces, mat, group, role, refs, tier, smooth=True)
        obj.location = center
        obj.rotation_euler = self.Vector(axis).normalized().to_track_quat("Z", "Y").to_euler()
        return obj

    def mat(self, name, color, family, roughness=.7, variation=.05, grain=False,
            bump=.0, metallic=.0):
        mat = self.bpy.data.materials.get(name) or self.bpy.data.materials.new(name)
        mat.use_nodes = True
        mat.diffuse_color = (*color, 1)
        mat["v7_material_family"] = family
        mat["v7_authorship"] = "Original procedural project material; no film screengrab or AI texture."
        n = mat.node_tree.nodes
        l = mat.node_tree.links
        n.clear()
        out = n.new("ShaderNodeOutputMaterial")
        out.location = (620,0)
        bs = n.new("ShaderNodeBsdfPrincipled")
        bs.location = (330,0)
        bs.inputs["Base Color"].default_value = (*color,1)
        bs.inputs["Roughness"].default_value = roughness
        bs.inputs["Metallic"].default_value = metallic
        bs.inputs["IOR"].default_value = 1.43
        bs.inputs["Specular IOR Level"].default_value = .25
        l.new(bs.outputs["BSDF"],out.inputs["Surface"])
        cloth = name.startswith("V7I_Sofa_")
        mat["v7_surface_finish"] = "restrained procedural surface; unchanged base palette"
        if variation > 0 or bump > 0:
            tex = n.new("ShaderNodeTexCoord")
            tex.location = (-700,0)
            scale = n.new("ShaderNodeVectorMath")
            scale.operation = "MULTIPLY"
            scale.inputs[1].default_value = (.8,17,4) if grain else (3,3,3)
            scale.location = (-500,0)
            l.new(tex.outputs["Generated"],scale.inputs[0])
            noise = n.new("ShaderNodeTexNoise")
            noise.inputs["Scale"].default_value = 2.8 if grain else 1.2
            noise.inputs["Detail"].default_value = 1.3
            noise.inputs["Roughness"].default_value = .42
            noise.location = (-300,0)
            l.new(scale.outputs["Vector"],noise.inputs["Vector"])
            surface_factor = noise.outputs["Fac"]
            if grain:
                # Broad readable grain plus gentle distortion. Base hue and
                # average brightness remain those of the source-derived wood.
                wave = n.new("ShaderNodeTexWave")
                wave.name = "V7 wood grain direction"
                wave.wave_type = "BANDS"
                wave.bands_direction = "Y"
                wave.inputs["Scale"].default_value = 9.0
                wave.inputs["Distortion"].default_value = 1.3
                wave.inputs["Detail"].default_value = 1.0
                wave.inputs["Detail Scale"].default_value = 1.2
                wave.inputs["Detail Roughness"].default_value = .45
                wave.location = (-285,-240)
                l.new(tex.outputs["Generated"],wave.inputs["Vector"])
                mix = n.new("ShaderNodeMixRGB")
                mix.name = "V7 subtle grain, no palette shift"
                mix.inputs[0].default_value = .32
                mix.location = (-60,-200)
                l.new(noise.outputs["Fac"],mix.inputs[1])
                l.new(wave.outputs["Fac"],mix.inputs[2])
                surface_factor = mix.outputs["Color"]
                variation = max(variation,.10)
                rough = n.new("ShaderNodeMapRange")
                rough.name = "V7 wood roughness grain"
                rough.inputs["To Min"].default_value = max(.1,roughness-.045)
                rough.inputs["To Max"].default_value = min(1,roughness+.045)
                rough.location = (115,-290)
                l.new(surface_factor,rough.inputs["Value"])
                l.new(rough.outputs["Result"],bs.inputs["Roughness"])
                mat["v7_surface_finish"] = "directional low-contrast wood grain; roughness +/-0.045; shallow relief <=0.0018m before strength; original base hue"
            ramp = n.new("ShaderNodeValToRGB")
            ramp.location = (-75,80)
            ramp.color_ramp.elements[0].position = .12
            ramp.color_ramp.elements[1].position = .88
            ramp.color_ramp.elements[0].color = (*(c*(1-variation) for c in color),1)
            ramp.color_ramp.elements[1].color = (*(min(1,c*(1+variation)) for c in color),1)
            if grain:
                ramp.color_ramp.elements[0].position = .23
                ramp.color_ramp.elements[1].position = .77
            l.new(surface_factor,ramp.inputs["Fac"])
            l.new(ramp.outputs["Color"],bs.inputs["Base Color"])
            if bump > 0:
                bn = n.new("ShaderNodeBump")
                bn.inputs["Strength"].default_value = .17 if grain else .11
                bn.inputs["Distance"].default_value = min(bump,.0018) if grain else bump
                bn.location = (110,-140)
                l.new(surface_factor,bn.inputs["Height"])
                l.new(bn.outputs["Normal"],bs.inputs["Normal"])
            if cloth:
                # Object coordinates keep this weave in model-space units.
                # Three axes make the same shader useful on the curved back,
                # seat and arms without a different noise texture per object.
                sep = n.new("ShaderNodeSeparateXYZ")
                sep.name = "V7 cloth local metre coordinates"
                sep.location = (-700,-430)
                l.new(tex.outputs["Object"],sep.inputs[0])
                waves=[]
                for i,axis in enumerate(("X","Y","Z")):
                    mul=n.new("ShaderNodeMath");mul.operation="MULTIPLY"
                    mul.inputs[1].default_value=750.0
                    mul.location=(-510,-410-i*105)
                    l.new(sep.outputs[axis],mul.inputs[0])
                    sine=n.new("ShaderNodeMath");sine.operation="SINE"
                    sine.location=(-335,-410-i*105)
                    l.new(mul.outputs[0],sine.inputs[0]);waves.append(sine.outputs[0])
                add=n.new("ShaderNodeMath");add.operation="ADD"
                l.new(waves[0],add.inputs[0]);l.new(waves[1],add.inputs[1])
                total=n.new("ShaderNodeMath");total.operation="ADD"
                l.new(add.outputs[0],total.inputs[0]);l.new(waves[2],total.inputs[1])
                height=n.new("ShaderNodeMapRange")
                height.name="V7 fine woven thread relief"
                height.inputs["From Min"].default_value=-3
                height.inputs["From Max"].default_value=3
                height.inputs["To Min"].default_value=.15
                height.inputs["To Max"].default_value=.85
                l.new(total.outputs[0],height.inputs["Value"])
                weave=n.new("ShaderNodeBump")
                weave.name="V7 restrained cloth weave"
                weave.inputs["Strength"].default_value=.16
                weave.inputs["Distance"].default_value=.0006
                weave.location=(120,-480)
                l.new(height.outputs["Result"],weave.inputs["Height"])
                l.new(weave.outputs["Normal"],bs.inputs["Normal"])
                rough=n.new("ShaderNodeMapRange")
                rough.name="V7 fabric roughness variation"
                rough.inputs["To Min"].default_value=max(.1,roughness-.025)
                rough.inputs["To Max"].default_value=min(1,roughness+.025)
                l.new(height.outputs["Result"],rough.inputs["Value"])
                l.new(rough.outputs["Result"],bs.inputs["Roughness"])
                if "Sheen Weight" in bs.inputs:
                    bs.inputs["Sheen Weight"].default_value=.16
                if "Sheen Roughness" in bs.inputs:
                    bs.inputs["Sheen Roughness"].default_value=.80
                mat["v7_surface_finish"]="fine model-space cloth weave (~8.4mm repeat); 0.0006m relief before strength .16; roughness +/-0.025; gentle fabric sheen; unchanged brown palette"
        self.materials[name] = mat
        return mat


def _portrait_material(builder, index):
    """Editable original color-shape portraits: no copied image pixels."""
    b = builder
    backgrounds = [(.48,.42,.26),(.56,.45,.28),(.47,.41,.30),(.55,.47,.33)]
    mat = b.mat("V7I_Portrait_%02d"%index, backgrounds[index], "paper", .88, 0)
    n, l = mat.node_tree.nodes, mat.node_tree.links
    bs = next(v for v in n if v.type == "BSDF_PRINCIPLED")
    tex = n.new("ShaderNodeTexCoord")
    sep = n.new("ShaderNodeSeparateXYZ")
    l.new(tex.outputs["Generated"],sep.inputs[0])
    base = n.new("ShaderNodeRGB")
    base.outputs[0].default_value = (*backgrounds[index],1)
    last = base.outputs[0]
    def ellipse(cx,cz,rx,rz,color):
        nonlocal last
        terms=[]
        for socket,center,radius in ((sep.outputs["X"],cx,rx),(sep.outputs["Z"],cz,rz)):
            sub=n.new("ShaderNodeMath");sub.operation="SUBTRACT";sub.inputs[1].default_value=center;l.new(socket,sub.inputs[0])
            div=n.new("ShaderNodeMath");div.operation="DIVIDE";div.inputs[1].default_value=radius;l.new(sub.outputs[0],div.inputs[0])
            sq=n.new("ShaderNodeMath");sq.operation="MULTIPLY";l.new(div.outputs[0],sq.inputs[0]);l.new(div.outputs[0],sq.inputs[1]);terms.append(sq.outputs[0])
        add=n.new("ShaderNodeMath");add.operation="ADD";l.new(terms[0],add.inputs[0]);l.new(terms[1],add.inputs[1])
        mask=n.new("ShaderNodeMath");mask.operation="LESS_THAN";mask.inputs[1].default_value=1;l.new(add.outputs[0],mask.inputs[0])
        mix=n.new("ShaderNodeMixRGB");mix.blend_type="MIX";l.new(mask.outputs[0],mix.inputs[0]);l.new(last,mix.inputs[1]);mix.inputs[2].default_value=(*color,1);last=mix.outputs[0]
    body=[(.12,.25,.35),(.28,.15,.06),(.13,.22,.29),(.42,.23,.07)][index]
    head=[(.21,.35,.47),(.38,.26,.14),(.28,.35,.38),(.48,.39,.23)][index]
    ellipse(.5,.16,.34,.26,body)
    ellipse(.5,.58,.29,.27,head)
    ellipse(.5,.45,.265,.16,(.79,.70,.48))
    ellipse(.50,.50,.09,.085,(.48,.045,.023))
    ellipse(.38,.63,.026,.045,(.025,.018,.012))
    ellipse(.63,.63,.026,.045,(.025,.018,.012))
    if index == 1:
        ellipse(.5,.80,.28,.09,(.50,.31,.08))
    l.new(last,bs.inputs["Base Color"])
    mat["v7_portrait_note"]="Original schematic color shapes echo source-visible small portraits; not a film screenshot or exact character portrait."
    return mat


def _floor(builder, group, materials):
    b=builder
    refs=("TV007","TV008","TV009")
    circle=[(STONE_RADIUS*math.cos(math.tau*i/128),STONE_RADIUS*math.sin(math.tau*i/128)) for i in range(128)]
    for i,p in enumerate(_without_threshold(circle)):
        b.polygon("V7_StoneFloor_ContinuousBed_%02d"%i,p,.520,BED_TOP,materials["grout"],group,
                  "walkable_floor_bed",refs,walkable=True,obstacle=False)
    rng=random.Random(7309)
    seeds=[]
    for j in range(-5,6):
        for i in range(-5,6):
            x=i*.73+(j%2)*.36+rng.uniform(-.14,.14)
            y=j*.70+rng.uniform(-.14,.14)
            if math.hypot(x,y)<4.05:
                seeds.append((x,y))
    stones=[]
    for k,s in enumerate(seeds):
        poly=list(circle)
        for t in seeds:
            if t==s:
                continue
            a=t[0]-s[0];c=t[1]-s[1]
            poly=_clip(poly,a,c,(t[0]*t[0]+t[1]*t[1]-s[0]*s[0]-s[1]*s[1])*.5)
            if not poly:
                break
        if len(poly)<3 or _area(poly)<.008:
            continue
        cx=sum(p[0] for p in poly)/len(poly);cy=sum(p[1] for p in poly)/len(poly)
        # An actual narrow joint, with the continuous bed visible 8mm below.
        poly=[(cx+(x-cx)*.980,cy+(y-cy)*.980) for x,y in poly]
        for q,p in enumerate(_without_threshold(poly)):
            if _area(p)<.002:
                continue
            obj=b.polygon("V7_StoneFloor_%03d_%d"%(k,q),p,BED_TOP,FLOOR,
                          materials["stones"][k%len(materials["stones"])] ,group,
                          "walkable_stone",refs,bevel=.0015,walkable=True,obstacle=False)
            obj["v7_surface_top_z_m"]=FLOOR
            stones.append(obj)
    mat=b.box("V7_Entrance_Mat",(0,-2.43,FLOOR+.005),(1.12,.70,.010),materials["mat"],group,
              "walkable_entrance_mat",("TV008",),bevel=.002,walkable=True,obstacle=False)
    # Source-visible small inset, not an additional floor rug.
    b.box("V7_Entrance_Mat_Inset",(0,-2.43,FLOOR+.0115),(.92,.50,.003),materials["mat_inner"],group,
          "walkable_entrance_mat",("TV008",),tier=1,bevel=.0005,walkable=True,obstacle=False)
    return {"stone_count":len(stones),"top_z_m":FLOOR,"seam_bed_z_m":BED_TOP,
            "seed":7309,"threshold_exclusion":{"half_width_x_m":THRESHOLD_HALF_WIDTH,"back_y_m":THRESHOLD_BACK_Y},
            "note":"All stone tops stay at .625m; continuous bed is .617m. Mat is a source-visible thin traversable finish."}


def _sofa(b, group, m):
    refs=("TV007","TV008")
    cx,cy=-2.20,-.25
    for i,(dx,dy) in enumerate(((-.36,-.92),(.36,-.92),(-.36,.92),(.36,.92))):
        b.box("V7_Sofa_Foot_%02d"%i,(cx+dx,cy+dy,.6875),(.14,.16,.125),m["wood_dark"],group,"sofa_support",refs,bevel=.025)
    b.box("V7_Sofa_LowerBody",(cx,cy,.865),(1.02,2.32,.28),m["sofa_dark"],group,"sofa_body",refs,bevel=.065)
    b.ellipsoid("V7_Sofa_ContinuousSeat",(cx+.06,cy,1.035),(.49,1.13,.13),m["sofa"],group,"sofa_seat",refs,n=32,rings=12)
    # A single shaped back with two broad lobes, not rectangular pillow blocks.
    outline=[(-1.20,.91),(1.20,.91),(1.21,1.54),(1.08,1.72),(.83,1.86),
             (.53,1.91),(.25,1.84),(0,1.79),(-.24,1.86),(-.53,1.92),
             (-.84,1.87),(-1.09,1.72),(-1.21,1.54)]
    n=len(outline)
    verts=[(x,cy+y,z) for x in (-2.75,-2.41) for y,z in outline]
    faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    back=b.mesh("V7_Sofa_CurvedBack",verts,faces,m["sofa"],group,"sofa_back",refs)
    b.bevel(back,.075,5)
    for side in (-1,1):
        b.ellipsoid("V7_Sofa_RolledArm_%s"%side,(cx+.035,cy+side*1.17,1.135),(.58,.205,.26),
                    m["sofa_dark"],group,"sofa_arm",refs,n=24,rings=12)
        b.ellipsoid("V7_Sofa_ArmEnd_%s"%side,(cx+.535,cy+side*1.17,1.145),(.055,.156,.185),
                    m["sofa"],group,"sofa_arm_face",refs,tier=1,n=20,rings=10)
    pts=[(-2.402,cy-1.0+2.0*i/48,1.53+.055*math.sin(i/48*math.tau*1.7)) for i in range(49)]
    b.curve("V7_Sofa_SourceWave",pts,.013,m["sofa_pattern"],group,"source_upholstery_pattern",refs,tier=0)
    for i in range(7):
        y=cy-.83+i*.275
        b.ellipsoid("V7_Sofa_SourceDot_%02d"%i,(-2.405,y,1.67+.04*math.cos(i)),(.007,.028,.018),
                    m["sofa_pattern"],group,"source_upholstery_pattern",refs,tier=2,n=12,rings=6)


def _desk_and_chair(b, desk_group, chair_group, m):
    refs=("TV008","TV009")
    cx,cy=-.35,.60
    top=1.455
    b.box("V7_CentralDesk_Top",(cx,cy,top-.065),(2.0,1.05,.13),m["wood"],desk_group,"central_desk",refs,bevel=.045)
    for i,(dx,dy) in enumerate(((-.80,-.35),(.80,-.35),(-.80,.35),(.80,.35))):
        b.box("V7_CentralDesk_Leg_%02d"%i,(cx+dx,cy+dy,(FLOOR+1.39)/2),(.15,.16,1.39-FLOOR),m["wood_dark"],desk_group,"desk_support",refs,bevel=.025)
    b.box("V7_CentralDesk_FrontPanel",(cx,cy-.406,1.175),(1.60,.115,.39),m["wood"],desk_group,"desk_front_panel",refs,bevel=.027)
    for side in (-1,1):
        b.box("V7_CentralDesk_SideApron_%s"%side,(cx+side*.83,cy,1.285),(.11,.71,.21),m["wood_dark"],desk_group,"desk_joinery",refs,bevel=.012)
    b.box("V7_CentralDesk_PanelInset",(cx,cy-.469,1.175),(1.37,.015,.245),m["wood_light"],desk_group,"desk_panel_detail",refs,tier=2,bevel=.003)
    # Complete green highback chair. Rear posts run continuously from floor.
    x,y=-.35,1.62
    seat_z=1.105
    b.box("V7_GreenChair_Seat",(x,y,seat_z-.055),(.72,.68,.11),m["green"],chair_group,"green_chair_seat",refs,bevel=.035)
    for side in (-1,1):
        b.box("V7_GreenChair_FrontLeg_%s"%side,(x+side*.27,y-.25,(FLOOR+seat_z-.06)/2),(.105,.105,seat_z-.06-FLOOR),m["green_dark"],chair_group,"chair_support",refs,bevel=.018)
        b.box("V7_GreenChair_BackPost_%s"%side,(x+side*.29,y+.27,(FLOOR+2.13)/2),(.115,.115,2.13-FLOOR),m["green_dark"],chair_group,"chair_back_support",refs,bevel=.025)
    b.box("V7_GreenChair_BackPanel",(x,y+.265,1.67),(.52,.09,.78),m["green"],chair_group,"green_chair_back",refs,bevel=.02)
    b.box("V7_GreenChair_TopRail",(x,y+.265,2.12),(.79,.15,.17),m["green_light"],chair_group,"green_chair_toprail",refs,bevel=.045)
    b.box("V7_GreenChair_BackInset",(x,y+.207,1.70),(.39,.012,.53),m["green_light"],chair_group,"chair_panel_detail",refs,tier=2,bevel=.002)
    # Two softly arched blocks of pages seated on a complete thin book cover.
    bx,by=cx-.13,cy+.04
    b.box("V7_Desk_OpenBook_Cover",(bx,by,top+.012),(.65,.45,.024),m["book_cover"],desk_group,"source_open_book",("TV008",),bevel=.006)
    for side in (-1,1):
        verts=[]
        nu,nv=10,4
        for layer in (0,1):
            for j in range(nv+1):
                for i in range(nu+1):
                    t=i/nu
                    xx=bx+side*(.012+.293*t)
                    yy=by-.20+.40*j/nv
                    zz=top+.024+(.012+.027*math.sin(math.pi*t*.9))*layer
                    verts.append((xx,yy,zz))
        nn=(nu+1)*(nv+1);faces=[]
        for j in range(nv):
            for i in range(nu):
                a=j*(nu+1)+i
                faces.extend(((a,a+1,a+nu+2,a+nu+1),(nn+a,nn+a+nu+1,nn+a+nu+2,nn+a+1)))
        boundary=list(range(nu+1))+[j*(nu+1)+nu for j in range(1,nv+1)]+[nv*(nu+1)+i for i in range(nu-1,-1,-1)]+[j*(nu+1) for j in range(nv-1,0,-1)]
        for i,a in enumerate(boundary):
            c=boundary[(i+1)%len(boundary)];faces.append((a,c,c+nn,a+nn))
        b.mesh("V7_Desk_OpenBook_Pages_%s"%side,verts,faces,m["paper"],desk_group,"source_open_book",("TV008",))
        for k in range(6):
            yy=by-.15+k*.056
            pts=[]
            for i in range(9):
                t=.14+.70*i/8
                pts.append((bx+side*(.012+.293*t),yy,top+.0372+.027*math.sin(math.pi*t*.9)))
            b.curve("V7_Desk_BookInk_%s_%02d"%(side,k),pts,.0014,m["ink"],desk_group,"book_authored_marks",("TV008",),tier=2)
    # The long paper cylinder visible next to the book is kept small and plain.
    b.lathe("V7_Desk_Scroll",(cx+.62,cy+.15,top+.049),[(.041,-.20),(.049,-.18),(.049,.18),(.041,.20)],
            m["paper_roll"],desk_group,"source_scroll",("TV008",),n=20,axis=(0,1,0))
    return top


def _cabinet_and_small_contents(b, left_group, right_group, scroll_group, m):
    refs=("TV007",)
    # Slightly inward of the first plan, clear of the retained Window03 sill.
    x,y=-1.48,2.25
    width,depth,height=1.10,.50,2.25
    b.box("V7_LeftDisplay_Back",(x,y+.215,FLOOR+height/2),(width,.07,height),m["wood_dark"],left_group,"source_display_cabinet",refs,bevel=.012)
    for side in (-1,1):
        b.box("V7_LeftDisplay_Stile_%s"%side,(x+side*.51,y,FLOOR+height/2),(.09,depth,height),m["wood"],left_group,"display_support",refs,bevel=.022)
    levels=[FLOOR+.07,FLOOR+.75,FLOOR+1.45,FLOOR+2.18]
    for i,z in enumerate(levels):
        b.box("V7_LeftDisplay_Shelf_%02d"%i,(x,y,z),(1.12,.54,.10),m["wood"],left_group,"display_shelf",refs,bevel=.020)
    b.box("V7_LeftDisplay_ThickCrown",(x,y,FLOOR+2.29),(1.24,.60,.16),m["wood_light"],left_group,"display_crown",refs,bevel=.04)
    colors=[m["ceramic_blue"],m["ceramic_cream"],m["ceramic_rust"]]
    # Six intentionally simplified source-visible bottle/cup silhouettes.
    profiles=[[(.055,0),(.10,.04),(.095,.16),(.06,.21),(.04,.26),(.04,.29)],
              [(.055,0),(.08,.03),(.075,.11),(.06,.14),(.06,.19),(.048,.19),(.048,.15),(.035,.04)],
              [(.06,0),(.09,.05),(.085,.18),(.04,.25),(.04,.31)]]
    for i in range(6):
        row=i//2
        xx=x+(-.25 if i%2==0 else .23)
        zz=levels[row]+.05
        b.lathe("V7_Display_Collectible_%02d"%i,(xx,y-.04,zz),profiles[i%3],colors[i%3],left_group,
                "source_simplified_collectible",refs,n=20)
    # Right low cabinet follows the retained circular wall, beyond the route.
    angle=.28
    center=(2.90*math.cos(angle),2.90*math.sin(angle))
    rot=angle-math.pi/2
    tangent=(math.cos(rot),math.sin(rot));radial=(-math.sin(rot),math.cos(rot))
    def point(u,v,z):
        return (center[0]+u*tangent[0]+v*radial[0],center[1]+u*tangent[1]+v*radial[1],z)
    for side in (-1,1):
        b.box("V7_RightCabinet_Side_%s"%side,point(side*.48,0,FLOOR+.385),(.09,.40,.77),m["wood"],right_group,"right_cabinet",("TV008",),angle=rot,bevel=.02)
    b.box("V7_RightCabinet_Back",point(0,.165,FLOOR+.385),(.96,.07,.77),m["wood_dark"],right_group,"right_cabinet",("TV008",),angle=rot,bevel=.009)
    b.box("V7_RightCabinet_Base",point(0,0,FLOOR+.06),(1.05,.43,.12),m["wood_dark"],right_group,"right_cabinet",("TV008",),angle=rot,bevel=.02)
    top=FLOOR+.84
    b.box("V7_RightCabinet_Top",point(0,0,top-.06),(1.09,.47,.12),m["wood"],right_group,"right_cabinet",("TV008",),angle=rot,bevel=.025)
    for side in (-1,1):
        b.box("V7_RightCabinet_Front_%s"%side,point(side*.235,-.195,FLOOR+.43),(.45,.045,.57),m["wood_light"],right_group,"cabinet_front",("TV008",),angle=rot,bevel=.012)
        b.ellipsoid("V7_RightCabinet_Knob_%s"%side,point(side*.08,-.228,FLOOR+.46),(.025,.025,.025),m["wood_dark"],right_group,"cabinet_joinery_detail",("TV008",),tier=2,n=12,rings=6)
    px,py,_=point(-.19,0,top)
    _plant(b,"V7_RightCabinet_Plant",(px,py,top),right_group,m)
    for index,(cx,cy) in enumerate(((-2.02,1.40),(2.10,1.72))):
        b.lathe("V7_ScrollPot_%02d"%index,(cx,cy,FLOOR),[(.10,0),(.15,.035),(.16,.19),(.125,.29),(.13,.32),(.103,.32),(.10,.285),(.10,.05)],
                m["ceramic_green"],scroll_group,"source_scroll_pot",("TV007","TV008"),n=24)
        for j in range(3):
            b.lathe("V7_ScrollPot_%02d_Paper_%02d"%(index,j),(cx+(j-1)*.047,cy+(j%2)*.028,FLOOR+.37+j*.035),
                    [(.022,-.14),(.024,.14)],m["paper_roll"],scroll_group,"source_rolled_paper",("TV007","TV008"),n=12,
                    axis=(.13*(j-1),.06*(j%2),1))


def _plant(b, name, base, group, m):
    x,y,z=base
    refs=("TV008",)
    b.lathe(name+"_Pot",(x,y,z),[(.09,0),(.115,.025),(.14,.19),(.15,.21),(.15,.245),(.12,.245),(.115,.21),(.08,.04)],
            m["ceramic_green"],group,"source_plant_pot",refs,n=24)
    b.lathe(name+"_Soil",(x,y,z+.215),[(.116,0),(.116,.008)],m["soil"],group,"plant_soil",refs,n=20)
    for i in range(10):
        a=i*math.tau/10
        end=(x+.15*math.cos(a),y+.15*math.sin(a),z+.35+.05*(i%3))
        b.curve(name+"_Stem_%02d"%i,[(x,y,z+.22),end],.009,m["plant_dark"],group,"source_plant_stem",refs,tier=1)
        obj=b.ellipsoid(name+"_Leaf_%02d"%i,(end[0]+.045*math.cos(a),end[1]+.045*math.sin(a),end[2]+.035),(.115,.065,.035),
                        m["plant"] if i%3 else m["plant_light"],group,"source_plant_leaf",refs,n=16,rings=8,angle=a)
        obj.rotation_euler.y=-.20


def _curved_plate(b,name,width,height,angle,zc,front,back,corner,mat,group,role,refs=(),tier=0):
    # The face follows the circular wall instead of crossing it with flat ends.
    n=36
    us=[-width*.5+width*i/n for i in range(n+1)]
    verts=[]
    for radius in (front,back):
        for top in (False,True):
            for u in us:
                q=max(0,abs(u)-(width*.5-corner))
                cut=corner-math.sqrt(max(0,corner*corner-q*q)) if q else 0
                zz=zc+(height*.5-cut)*(1 if top else -1)
                t=angle+u/front
                verts.append((radius*math.cos(t),radius*math.sin(t),zz))
    k=n+1;faces=[]
    for i in range(n):
        faces.extend(((i,i+1,k+i+1,k+i),(2*k+i,3*k+i,3*k+i+1,2*k+i+1),
                      (i,2*k+i,2*k+i+1,i+1),(k+i,k+i+1,3*k+i+1,3*k+i)))
    faces.extend(((0,k,3*k,2*k),(n,2*k+n,3*k+n,k+n)))
    return b.mesh(name,verts,faces,mat,group,role,refs,tier)


def _wall_elements(b,group,m):
    refs=("TV009",)
    a=1.80
    _curved_plate(b,"V7_TealWallPanel_Frame",1.72,1.12,a,1.52,3.29,3.45,.17,m["teal"],group,"source_dark_wall_panel_frame",refs)
    board=_curved_plate(b,"V7_TealWallPanel_DarkInset",1.46,.88,a,1.52,3.278,3.291,.12,m["panel_dark"],group,"source_dark_wall_panel",refs)
    board["v7_function_uncertain"]="Dark framed wall panel visible in TV009; exact function not asserted."
    for i,a in enumerate((1.02,1.27,1.87,2.12)):
        r=3.385;rot=a-math.pi/2
        p=(r*math.cos(a),r*math.sin(a),3.23)
        b.box("V7_WallPortrait_%02d_Frame"%i,p,(.49,.09,.66),m["wood_light"],group,"source_portrait_frame",refs,angle=rot,bevel=.025)
        face=((r-.052)*math.cos(a),(r-.052)*math.sin(a),3.23)
        b.box("V7_WallPortrait_%02d_AuthoredCanvas"%i,face,(.37,.014,.53),_portrait_material(b,i),group,"source_portrait_authored_shapes",refs,angle=rot,bevel=.002)
    # The source has an oval wall object above the portraits, not enough detail
    # to call it a clock; keep a dark oval in a warm frame without clock hands.
    a=math.pi/2
    pts=[(.34*math.cos(t),3.390,4.20+.47*math.sin(t)) for t in [math.tau*i/64 for i in range(64)]]
    b.curve("V7_OvalWallObject_Frame",pts,.065,m["frame_ochre"],group,"source_oval_wall_object",refs,cyclic=True)
    b.ellipsoid("V7_OvalWallObject_DarkInset",(0,3.423,4.20),(.31,.024,.44),m["panel_dark"],group,"source_oval_wall_object",refs,n=32,rings=16)
    for i,(a,zc,w,h) in enumerate(((3.00,2.66,.39,.53),(3.13,2.88,.43,.60))):
        r=3.43;rot=a-math.pi/2
        b.box("V7_PinnedPaper_%02d"%i,(r*math.cos(a),r*math.sin(a),zc),(w,.006,h),m["paper_pinned"],group,"source_pinned_paper",("TV007",),angle=rot,bevel=.001)
        b.ellipsoid("V7_PinnedPaper_%02d_Pin"%i,((r-.011)*math.cos(a),(r-.011)*math.sin(a),zc+h*.38),(.012,.012,.012),m["wood_dark"],group,"paper_attachment",("TV007",),tier=2,n=10,rings=6)
        for j in range(4):
            # Small abstract strokes, never copied or invented official text.
            z=zc+.10-j*.065
            rad=(r-.006)
            pts=[]
            for u in (-w*.28,w*(.25-.03*(j%2))):
                pts.append((rad*math.cos(a)-u*math.sin(a),rad*math.sin(a)+u*math.cos(a),z))
            b.curve("V7_PinnedPaper_%02d_Stroke_%02d"%(i,j),pts,.0018,m["ink"],group,"paper_authored_marks",("TV007",),tier=2)


def _replace_material(obj, mats):
    if obj.type not in {"MESH","CURVE"}:
        return
    if obj.data.users>1:
        obj.data=obj.data.copy()
    obj.data.materials.clear()
    for mat in mats:
        obj.data.materials.append(mat)


def apply(bpy, ROOT):
    """Rebuild the loaded actual V5 room and return a serializable build record."""
    root=Path(ROOT)
    collection=bpy.data.collections.get("INTERIOR")
    if collection is None:
        raise RuntimeError("V7 interior requires the retained V5 INTERIOR collection.")
    original=list(collection.all_objects)
    remove_groups={"V4_INT_Seating","V4_INT_Tea_Table","V4_INT_Tea_Service",
                   "V4_INT_Writing_Desk","V4_INT_Stool_Tucked","V4_INT_Bookcase","V4_INT_Decor"}
    remove=[]
    for obj in original:
        chain=[];p=obj
        while p is not None:
            chain.append(p.name);p=p.parent
        reason=None
        if obj.get("v7_module")=="interior":
            reason="replace_previous_V7_module_output"
        elif any(n in remove_groups for n in chain):
            reason="replace_previous_project_furniture_or_decor_with_TV007_009"
        elif obj.name.startswith("V4_Floor_Plank_"):
            reason="replace_wood_planks_with_source_stone_floor"
        elif obj.name in {"V4_Wainscot_Panels","V4_Chair_Rail"} or obj.name.startswith("V4_Wainscot_Seam_"):
            reason="remove_unselected_wood_wainscot_finish"
        elif obj.name.startswith("V4_Pendant_"):
            reason="pendant_shape_not_established_by_selected_three_frames"
        if reason:
            remove.append((obj,reason))
    removed=[{"name":o.name,"reason":reason} for o,reason in remove]
    for obj,reason in reversed(remove):
        data=obj.data if obj.type in {"MESH","CURVE"} else None
        dtype=obj.type
        bpy.data.objects.remove(obj,do_unlink=True)
        if data and data.users==0:
            (bpy.data.meshes if dtype=="MESH" else bpy.data.curves).remove(data)
    b=RoomBuilder(bpy,collection)
    parent=bpy.data.objects.get("V4_INT_Room_Assembly")
    assembly=b.group("V7_INT_SourceRoom",parent,("TV007","TV008","TV009"))
    groups={k:b.group("V7_INT_"+k,assembly) for k in ("StoneFloor","Sofa","CentralDesk","GreenChair","LeftDisplay","RightCabinet","ScrollPots","WallProps")}
    m={}
    m["wood"]=b.mat("V7I_Wood_Warm",(.29,.145,.057),"wood",.68,.055,True,.006)
    m["wood_dark"]=b.mat("V7I_Wood_Edge",(.15,.068,.024),"wood",.74,.05,True,.004)
    m["wood_light"]=b.mat("V7I_Wood_Light",(.36,.215,.095),"wood",.69,.05,True,.005)
    m["plaster"]=b.mat("V7I_Plaster_YellowBeige",(.60,.52,.30),"plaster",.88,.035,False,.003)
    m["sofa"]=b.mat("V7I_Sofa_Brown",(.32,.175,.070),"linen",.84,.035,False,.002)
    m["sofa_dark"]=b.mat("V7I_Sofa_ShadowBrown",(.225,.104,.034),"linen",.86,.03,False,.002)
    m["sofa_pattern"]=b.mat("V7I_Sofa_SourceGoldPattern",(.48,.315,.14),"linen",.87,.02)
    m["green"]=b.mat("V7I_Chair_Green",(.23,.34,.13),"wood",.76,.025)
    m["green_dark"]=b.mat("V7I_Chair_GreenEdge",(.15,.24,.085),"wood",.78,.025)
    m["green_light"]=b.mat("V7I_Chair_GreenLight",(.31,.43,.18),"wood",.76,.025)
    m["teal"]=b.mat("V7I_Panel_TealFrame",(.10,.24,.205),"wood",.78,.025)
    m["panel_dark"]=b.mat("V7I_Panel_Dark",(.046,.052,.038),"plaster",.92,.015)
    m["frame_ochre"]=b.mat("V7I_Frame_Ochre",(.46,.285,.075),"wood",.69,.04)
    m["paper"]=b.mat("V7I_Paper_Book",(.76,.70,.52),"paper",.90,.018)
    m["paper_roll"]=b.mat("V7I_Paper_Scroll",(.61,.52,.31),"paper",.90,.02)
    m["paper_pinned"]=b.mat("V7I_Paper_Pinned",(.64,.55,.34),"paper",.92,.02)
    m["book_cover"]=b.mat("V7I_Book_Cover",(.25,.115,.035),"linen",.83,.02)
    m["ink"]=b.mat("V7I_AuthoredInk",(.23,.19,.12),"paper",.96,0)
    m["ceramic_blue"]=b.mat("V7I_Collectible_Blue",(.13,.235,.28),"ceramic",.55,.025)
    m["ceramic_cream"]=b.mat("V7I_Collectible_Cream",(.59,.53,.39),"ceramic",.61,.025)
    m["ceramic_rust"]=b.mat("V7I_Collectible_Rust",(.35,.13,.055),"ceramic",.59,.025)
    m["ceramic_green"]=b.mat("V7I_Pot_Sage",(.28,.32,.14),"ceramic",.67,.035)
    m["soil"]=b.mat("V7I_Plant_Soil",(.065,.042,.021),"stone",.98,.06)
    m["plant"]=b.mat("V7I_Plant_Green",(.12,.28,.055),"linen",.84,.04)
    m["plant_dark"]=b.mat("V7I_Plant_Stem",(.09,.16,.027),"wood",.90,.03)
    m["plant_light"]=b.mat("V7I_Plant_Light",(.22,.37,.07),"linen",.85,.04)
    m["grout"]=b.mat("V7I_Stone_Grout",(.38,.355,.28),"stone",.92,.02)
    m["stones"]=[b.mat("V7I_Stone_%02d"%i,c,"stone",.86,.035,False,.002) for i,c in enumerate(((.38,.365,.295),(.43,.409,.335),(.355,.352,.30),(.405,.39,.318),(.37,.38,.33)))]
    m["mat"]=b.mat("V7I_EntryMat_Ochre",(.58,.34,.075),"linen",.92,.035)
    m["mat_inner"]=b.mat("V7I_EntryMat_Inset",(.69,.46,.16),"linen",.92,.025)
    kept=[]
    for obj in list(collection.all_objects):
        if obj.get("v7_module")=="interior":
            continue
        if obj.name=="V4_Wall_Continuous_Lining":
            _replace_material(obj,[m["plaster"]])
        elif obj.name=="V4_Shared_Entry_Window00_Joinery":
            _replace_material(obj,[m["wood"],m["wood_dark"],m["wood_light"]])
        elif obj.name.startswith(("V4_Ceiling_Beam_","V4_Pilaster_")) or obj.name in {"V4_Baseboard","V4_Ceiling_Bearing_Ring","V4_Ceiling_Central_Boss"}:
            _replace_material(obj,[m["wood_dark"]])
        elif obj.name.startswith("V4_Window_") or obj.name in {"V4_Ceiling_Panel","V4_Entry_Finish_Threshold"}:
            _replace_material(obj,[m["wood"]])
        elif obj.name=="Interior_Foundation":
            _replace_material(obj,[m["grout"]])
        if obj.type in {"MESH","CURVE"}:
            obj["v7_detail_tier"]=0
            obj["v7_obstacle"]=obj.name not in {"Interior_Foundation","V4_Entry_Finish_Threshold"}
            obj["v7_walkable"]=obj.name in {"Interior_Foundation","V4_Entry_Finish_Threshold"}
            obj["v7_preserved_geometry"]=True
            obj["v7_layout_evidence"]="Retained V5 cavity/joinery engineering geometry; not a newly confirmed TV floor plan."
            kept.append(obj.name)
    floor_info=_floor(b,groups["StoneFloor"],m)
    _sofa(b,groups["Sofa"],m)
    desk_top=_desk_and_chair(b,groups["CentralDesk"],groups["GreenChair"],m)
    _cabinet_and_small_contents(b,groups["LeftDisplay"],groups["RightCabinet"],groups["ScrollPots"],m)
    _wall_elements(b,groups["WallProps"],m)
    lights=[]
    for name,loc,power,color,size in (("Interior_Ceiling_Light",(0,0,4.30),300,(1,.83,.62),2.2),
                                      ("Interior_Window_Fill",(0,-2.1,3.4),110,(.75,.86,1),2.0)):
        obj=bpy.data.objects.get(name)
        if obj is None:
            ld=bpy.data.lights.new(name,"AREA")
            obj=bpy.data.objects.new(name,ld);collection.objects.link(obj)
        obj.location=loc
        obj.data.type="AREA"
        obj.data.energy=power
        obj.data.color=color
        obj.data.shape="DISK"
        obj.data.size=size
        direction=b.Vector((-.2,.45,1.05))-obj.location
        obj.rotation_euler=direction.to_track_quat("-Z","Y").to_euler()
        obj["v7_runtime_light"]=True
        obj["v7_role"]="engineering_interior_fill"
        obj["v7_source_ids"]=""
        obj["v7_light_evidence"]="Engineering illumination only; no unverified decorative pendant model."
        lights.append({"name":name,"type":obj.data.type,"location_m":list(obj.location),"energy_w":power,"size_m":size,"source_visible_fixture":False})
    bpy.context.view_layer.update()
    def group_bounds(group):
        pts=[]
        for obj in b.created:
            p=obj
            while p and p is not group:
                p=p.parent
            if p is group and obj.type in {"MESH","CURVE"}:
                pts.extend(obj.matrix_world@b.Vector(v) for v in obj.bound_box)
        return [[round(min(p[i] for p in pts),6) for i in range(3)],
                [round(max(p[i] for p in pts),6) for i in range(3)]] if pts else None
    furniture_bounds={k:group_bounds(groups[k]) for k in ("Sofa","CentralDesk","GreenChair","LeftDisplay","RightCabinet")}
    source_map=[]
    for key,refs,observation in (
        ("StoneFloor",["TV007","TV008","TV009"],"Irregular warm-gray stone floor and source-visible small entrance mat."),
        ("Sofa",["TV007","TV008"],"Brown curved-back sofa with rounded arms, restrained source-visible upholstery wave; no extra pillows/blanket."),
        ("CentralDesk",["TV008","TV009"],"Thick wooden desk, one open book and one rolled paper; page marks are original abstract strokes."),
        ("GreenChair",["TV008","TV009"],"One green highback chair behind the desk."),
        ("LeftDisplay",["TV007"],"Open wood cabinet with six simplified source-visible small collectible silhouettes, no invented book wall."),
        ("RightCabinet",["TV008"],"Low side cabinet and one small green plant; arrangement fitted to retained cavity."),
        ("ScrollPots",["TV007","TV008"],"Two source-visible sparse scroll pots, with three rolled papers in each; no new decorative contents."),
        ("WallProps",["TV007","TV009"],"Dark low teal-framed panel of uncertain function, four authored schematic portraits, one source-visible oval wall object and two pinned papers.")):
        group=groups[key]
        names=[]
        for obj in b.created:
            p=obj
            while p and p is not group:
                p=p.parent
            if p is group and obj.type!="EMPTY":
                names.append(obj.name)
        source_map.append({"group":group.name,"reference_ids":refs,"source_url":SOURCE_URL,
                           "timestamps":{k:SOURCE_TIMES[k] for k in refs},"evidence_level":"画面直接可见 / 空间推定",
                           "observation":observation,"objects":names,
                           "inferred":"Dimensions, exact 3D back surfaces, counts of indistinct small contents, wall mounting and placement in V5 round cavity are engineering reconstruction."})
    bpy.context.scene["V7_Interior_Rebuild"]=VERSION
    bpy.context.scene["V7_Interior_SourceGroup"]="CCTV 谁动了神奇笔 TV007-TV009; adapted into retained V5 round cavity/windows"
    return {
        "version":VERSION,"source_blend_loaded":bpy.data.filepath,"master_saved_by_module":False,
        "source_group":{"episode":"谁动了神奇笔","source_url":SOURCE_URL,"reference_ids":["TV007","TV008","TV009"],"timestamps":SOURCE_TIMES},
        "created_objects":len(b.created),"created_mesh_objects":sum(o.type=="MESH" for o in b.created),
        "created_base_mesh_polygons":sum(len(o.data.polygons) for o in b.created if o.type=="MESH"),
        "removed_extensions":removed,"retained_structure_objects":kept,
        "retained_interfaces":["V4_Shared_Entry_Window00_Joinery","V4_Window_00_Seated_Sill","V4_Entry_Finish_Threshold"],
        "floor":floor_info,"desk_top_z_m":desk_top,"furniture_bounds_m":furniture_bounds,
        "source_prop_map":source_map,
        "navigation_contract":{"proposed_route_xy":[[0,-2.8],[1.55,-1.6],[1.55,.15]],"floor_z_m":FLOOR,
                               "walkable_names_prefix":["V7_StoneFloor_","V7_Entrance_Mat"],
                               "walkable_flag":"v7_walkable","obstacle_flag":"v7_obstacle",
                               "note":"Root integrator authors the actual camera route. This is a layout contract, not a collision-controller or whole-scene no-intersection claim."},
        "materials":[{"name":m.name,"family":m.get("v7_material_family"),"roughness":next(n for n in m.node_tree.nodes if n.type=="BSDF_PRINCIPLED").inputs["Roughness"].default_value,"surface_finish":m.get("v7_surface_finish","")} for m in b.materials.values()],
        "quality_contract":{"detail_tier_property":"v7_detail_tier","family_property":"v7_material_family",
                            "tier_0":"Full floor, furniture volumes, main source-visible sofa wave, cabinet contents, wall panel, portrait shapes and green plant leaves.",
                            "tier_1":"Arm inset faces, source mat inset and plant stems.",
                            "tier_2":"Fine book/paper marks, cabinet handles, chair/desk insets and small upholstery dots.",
                            "tier_3":"No additional invented contents; renderer can use higher material texture resolution."},
        "lights":lights,
        "limitations":["TV interiors are adapted into the retained V5 round room and existing four windows; not a film-accurate official floor plan.",
                       "Exact furniture dimensions, backside construction and connections are engineering reconstruction.",
                       "Small framed portraits are original editable procedural shapes, not film screenshots; source identities are not asserted.",
                       "TV007-TV009 do not establish a complete ceiling-lamp design, so previous invented pendant geometry is removed and illumination is explicitly engineering fill.",
                       "No complete-scene intersection test, device FPS benchmark, or reopened-master acceptance claim is made by this module."]
    }
