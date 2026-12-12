"""Procedural first-pass character asset generator for Arkady vs Homelander.
Run with Blender 4.x: blender -b -P generate_characters.py
Exports separate GLBs and a combined GLB to UE5Film/Exports.
These are rig-ready-ish static mesh blockouts, not final scanned/production characters.
"""
import bpy, math, os
from mathutils import Vector

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "Exports")
os.makedirs(OUT, exist_ok=True)

def clear_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    for datablocks in (bpy.data.materials,):
        pass

def mat(name, color, metallic=0.0, rough=0.45):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Metallic"].default_value = metallic
    bs.inputs["Roughness"].default_value = rough
    return m

SKIN = mat("Skin | warm natural", (0.58,0.32,0.22), 0, .48)
BLUE = mat("Arkady | deep aviation blue", (.025,.10,.34), .18, .3)
RED = mat("Arkady | cape crimson", (.48,.018,.035), .08, .32)
GOLD = mat("Brushed gold", (.72,.42,.08), .72, .25)
WHITE = mat("Ivory insignia", (.82,.84,.78), .12, .28)
DARK = mat("Homelander | midnight navy", (.012,.025,.075), .3, .27)
RED2 = mat("Homelander | flag red", (.48,.025,.035), .25, .26)
HAIR = mat("Hair | dark brown", (.045,.018,.012), 0, .62)
BLACK = mat("Boot leather", (.012,.014,.022), .12, .3)
EYE = mat("Eyes", (.88,.82,.68), 0, .22)

def finish(obj, name, material, bevel=0):
    obj.name = name
    if material: obj.data.materials.append(material)
    if bevel and obj.type == 'MESH':
        mod=obj.modifiers.new("Soft tailored edges","BEVEL"); mod.width=bevel; mod.segments=3
        obj.modifiers.new("Weighted corner normals","WEIGHTED_NORMAL")
    return obj

def uv(name, loc, scale, material, seg=32, rings=20):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, location=loc)
    o=bpy.context.object; o.scale=scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.object.shade_smooth()
    return finish(o,name,material)

def cube(name, loc, scale, material, bevel=.06):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o=bpy.context.object; o.dimensions=scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o,name,material,bevel)

def cyl(name, loc, radius, depth, material, vertices=32, rot=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc, rotation=rot or (0,0,0))
    o=bpy.context.object
    return finish(o,name,material,.025)

def cone_between(name, a, b, r1, r2, material, vertices=24):
    mid=(Vector(a)+Vector(b))/2; vec=Vector(b)-Vector(a)
    bpy.ops.mesh.primitive_cone_add(vertices=vertices, radius1=r1, radius2=r2, depth=vec.length, location=mid)
    o=bpy.context.object; o.rotation_mode='QUATERNION'; o.rotation_quaternion=vec.to_track_quat('Z','Y')
    bpy.ops.object.shade_smooth()
    return finish(o,name,material,.025)

def curve_tube(name, points, radius, material, cyclic=False):
    cu=bpy.data.curves.new(name,'CURVE'); cu.dimensions='3D'; cu.bevel_depth=radius; cu.bevel_resolution=4
    sp=cu.splines.new('BEZIER'); sp.bezier_points.add(len(points)-1)
    for p,co in zip(sp.bezier_points,points):
        p.co=co; p.handle_left_type='AUTO'; p.handle_right_type='AUTO'
    sp.use_cyclic_u=cyclic
    ob=bpy.data.objects.new(name,cu); bpy.context.collection.objects.link(ob); ob.data.materials.append(material)
    return ob

def torso(name, x, material, width=.72):
    uv(name+" | chest",(x,0,3.72),(width,.34,.67),material)
    uv(name+" | abdomen",(x,0,3.05),(width*.72,.29,.55),material)
    uv(name+" | pelvis",(x,0,2.55),(width*.68,.31,.32),material)

def head(name,x,skin):
    uv(name+" | neck",(x,0,4.58),(.19,.2,.28),skin)
    uv(name+" | head",(x,-.015,5.02),(.34,.31,.46),skin)
    # jaw/chin and cheek planes
    uv(name+" | jaw",(x,-.055,4.82),(.27,.285,.22),skin)
    for s in (-1,1):
        uv(name+" | ear",(x+s*.34,0,5.02),(.075,.10,.13),skin,20,12)
        uv(name+" | eye",(x+s*.135,-.292,5.09),(.075,.035,.045),EYE,20,12)
        uv(name+" | pupil",(x+s*.135,-.324,5.09),(.021,.012,.025),BLACK,16,10)
        uv(name+" | brow",(x+s*.14,-.29,5.18),(.105,.045,.035),HAIR,20,12)
    curve_tube(name+" | nose bridge",[(x,-.30,5.12),(x,-.36,4.99),(x,-.34,4.94)],.035,skin)
    curve_tube(name+" | mouth",[(x-.11,-.31,4.86),(x,-.34,4.84),(x+.11,-.31,4.86)],.018,HAIR)

def legs(name,x,material):
    for s in (-1,1):
        xx=x+s*.25
        uv(name+" | thigh "+str(s),(xx,0,2.10),(.22,.25,.57),material)
        uv(name+" | knee "+str(s),(xx,-.015,1.55),(.19,.22,.20),material)
        uv(name+" | shin "+str(s),(xx,0,1.05),(.16,.19,.49),material)
        uv(name+" | boot "+str(s),(xx,-.12,.48),(.21,.38,.25),BLACK)

def arms(name,x,material,skin,pose=0):
    for s in (-1,1):
        shoulder=(x+s*.76,0,4.05)
        elbow=(x+s*(.94 if pose==0 else .82),-.02,3.48)
        wrist=(x+s*(.92 if pose==0 else .65),-.08,2.98)
        uv(name+" | shoulder "+str(s),shoulder,(.28,.29,.30),material)
        cone_between(name+" | upper arm "+str(s),shoulder,elbow,.20,.16,material)
        uv(name+" | elbow "+str(s),elbow,(.17,.18,.17),material)
        cone_between(name+" | forearm "+str(s),elbow,wrist,.16,.115,material)
        uv(name+" | glove "+str(s),(wrist[0],wrist[1]-.02,wrist[2]-.16),(.14,.16,.20),BLACK if material==BLUE else material)

def arkady(x):
    torso("ARKADY",x,BLUE,.73); legs("ARKADY",x,BLUE); arms("ARKADY",x,BLUE,SKIN)
    head("ARKADY",x,SKIN)
    # swept dark hair cap and locks
    uv("ARKADY | hair cap",(x,-.005,5.34),(.35,.30,.19),HAIR)
    for s in (-1,1):
        uv("ARKADY | hair lock",(x+s*.20,-.12,5.29),(.13,.19,.18),HAIR)
    # red cape behind torso, broad and tapered silhouette
    verts=[(x-.42,.24,4.38),(x+.42,.24,4.38),(x+.76,.34,1.35),(x-.72,.34,1.35),
           (x-.36,.34,3.55),(x+.36,.34,3.55)]
    faces=[(0,1,5,4),(4,5,2,3)]
    me=bpy.data.meshes.new("Arkady cape mesh"); me.from_pydata(verts,[],faces); me.materials.append(RED)
    ob=bpy.data.objects.new("ARKADY | flowing crimson cape",me); bpy.context.collection.objects.link(ob)
    sol=ob.modifiers.new("Cape thickness","SOLIDIFY"); sol.thickness=.035
    bev=ob.modifiers.new("Cape soft folds","BEVEL"); bev.width=.06; bev.segments=3
    # gold piping and train emblem
    cyl("ARKADY | chest emblem base",(x,-.355,3.83),.25,.055,GOLD,48,(math.pi/2,0,0))
    cyl("ARKADY | emblem face",(x,-.39,3.83),.205,.025,WHITE,48,(math.pi/2,0,0))
    # stylized locomotive front
    cube("ARKADY | train emblem body",(x,-.42,3.84),(.22,.035,.12),BLUE,.025)
    cyl("ARKADY | train wheel L",(x-.075,-.445,3.75),.045,.025,GOLD,20,(math.pi/2,0,0))
    cyl("ARKADY | train wheel R",(x+.075,-.445,3.75),.045,.025,GOLD,20,(math.pi/2,0,0))
    for s in (-1,1):
        cube("ARKADY | gold shoulder trim "+str(s),(x+s*.77,-.015,4.05),(.10,.32,.10),GOLD,.025)
        cube("ARKADY | belt",(x,-.315,2.63),(1.0,.08,.12),GOLD,.025)

def homelander(x):
    torso("HOMELANDER",x,DARK,.76); legs("HOMELANDER",x,DARK); arms("HOMELANDER",x,DARK,SKIN)
    head("HOMELANDER",x,SKIN)
    # iconic swept blond hair, layered locks
    blond=mat("Homelander | golden blond hair",(.72,.48,.16),.05,.42)
    uv("HOMELANDER | hair crown",(x,-.005,5.35),(.36,.30,.17),blond)
    for i in range(5):
        xx=x-.24+i*.12
        cone_between("HOMELANDER | swept hair strand "+str(i),(xx,-.10,5.35),(xx+.12,-.12,5.49),.075,.018,blond,16)
    # red-white shoulder mantle and cape
    for s in (-1,1):
        uv("HOMELANDER | gold shoulder armor "+str(s),(x+s*.76,-.01,4.12),(.32,.34,.20),GOLD)
        curve_tube("HOMELANDER | shoulder piping "+str(s),[(x+s*.54,-.27,4.19),(x+s*.76,-.30,4.25),(x+s*.96,-.20,4.13)],.045,RED2)
    verts=[(x-.48,.26,4.4),(x+.48,.26,4.4),(x+.82,.38,1.28),(x-.82,.38,1.28)]
    me=bpy.data.meshes.new("Homelander cape mesh"); me.from_pydata(verts,[],[(0,1,2,3)]); me.materials.append(RED2)
    ob=bpy.data.objects.new("HOMELANDER | red cape",me); bpy.context.collection.objects.link(ob)
    sol=ob.modifiers.new("Cape thickness","SOLIDIFY"); sol.thickness=.04
    # chest eagle-like abstract crest (original geometric insignia)
    cyl("HOMELANDER | crest medallion",(x,-.37,3.88),.30,.045,GOLD,48,(math.pi/2,0,0))
    uv("HOMELANDER | crest center",(x,-.405,3.88),(.11,.025,.13),WHITE,24,16)
    for s in (-1,1):
        cone_between("HOMELANDER | crest wing "+str(s),(x,-.42,3.89),(x+s*.26,-.42,4.02),.075,.012,WHITE,16)
    cube("HOMELANDER | belt",(x,-.32,2.62),(1.0,.09,.13),GOLD,.03)
    # red gauntlet accents
    for s in (-1,1):
        cube("HOMELANDER | wrist accent "+str(s),(x+s*.88,-.02,3.10),(.29,.30,.10),RED2,.03)

def export_selected(path):
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True,
                              export_apply=True, export_materials='EXPORT')

clear_scene()
arkady(-1.35)
bpy.ops.object.select_all(action='DESELECT')
for o in bpy.context.scene.objects:
    if o.name.startswith("ARKADY"): o.select_set(True)
export_selected(os.path.join(OUT,"Arkady_Parovozov_v01.glb"))

bpy.ops.object.select_all(action='DESELECT')
homelander(1.35)
for o in bpy.context.scene.objects:
    if o.name.startswith("HOMELANDER"): o.select_set(True)
export_selected(os.path.join(OUT,"Homelander_v01.glb"))

# Export combined scene with both heroes for composition review.
bpy.ops.object.select_all(action='SELECT')
export_selected(os.path.join(OUT,"Arkady_vs_Homelander_v01.glb"))
print("EXPORT_OK", sorted(os.listdir(OUT)))
