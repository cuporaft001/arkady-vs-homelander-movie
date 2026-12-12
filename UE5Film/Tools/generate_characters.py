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
BLUE = mat("Arkady | pale blue-grey torso", (.39,.49,.62), .12, .32)
SILVER = mat("Arkady | silver limbs", (.63,.69,.73), .42, .27)
TRUNKS = mat("Arkady | royal blue trunks", (.018,.075,.34), .08, .32)
BOOTBLUE = mat("Arkady | blue boots", (.025,.12,.43), .18, .28)
STRIPE = mat("Arkady | white boot stripes", (.88,.91,.94), .15, .25)
ORANGE = mat("Arkady | orange curly hair", (.68,.25,.035), .02, .58)
RED = mat("Arkady | cape crimson", (.48,.018,.035), .08, .32)
GOLD = mat("Brushed gold", (.72,.42,.08), .72, .25)
WHITE = mat("Ivory insignia", (.82,.84,.78), .12, .28)
DARK = mat("Homelander | textured midnight navy fabric", (.012,.027,.075), .12, .62)
# Fine procedural weave bump gives the dark suit a fabric-like surface in Blender/GLB.
_nodes=DARK.node_tree.nodes; _links=DARK.node_tree.links
_bs=_nodes.get("Principled BSDF")
_noise=_nodes.new("ShaderNodeTexNoise"); _noise.inputs["Scale"].default_value=185; _noise.inputs["Detail"].default_value=2
_bump=_nodes.new("ShaderNodeBump"); _bump.inputs["Strength"].default_value=.16; _bump.inputs["Distance"].default_value=.018
_links.new(_noise.outputs["Fac"],_bump.inputs["Height"]); _links.new(_bump.outputs["Normal"],_bs.inputs["Normal"])
RED2 = mat("Homelander | crimson red leather", (.25,.012,.022), .18, .34)
BRONZE = mat("Homelander | aged bronze gauntlets", (.24,.13,.055), .78, .28)
GLOVERED = mat("Homelander | red leather gloves", (.22,.012,.02), .12, .32)
COLLAR = mat("Homelander | burgundy high collar", (.24,.045,.055), .16, .34)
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
    # Match the supplied animated-series reference: oversized pale blue-grey chest,
    # silver limbs, blue trunks, striped boots, orange curls and hands-on-hips pose.
    uv("ARKADY | huge rounded chest",(x,0,3.82),(.91,.43,.78),BLUE,48,32)
    uv("ARKADY | tapered abdomen",(x,0,3.10),(.66,.36,.48),BLUE,40,28)
    uv("ARKADY | blue briefs",(x,0,2.58),(.57,.34,.34),TRUNKS,40,24)
    # neck and broad jawed cartoon face
    uv("ARKADY | neck",(x,0,4.57),(.24,.23,.26),SKIN)
    uv("ARKADY | head",(x,-.015,5.03),(.38,.34,.48),SKIN,40,28)
    uv("ARKADY | broad jaw",(x,-.055,4.83),(.32,.30,.22),SKIN)
    for side in (-1,1):
        uv("ARKADY | ear",(x+side*.38,0,5.03),(.075,.10,.13),SKIN,20,12)
        uv("ARKADY | eye",(x+side*.14,-.318,5.12),(.070,.035,.047),EYE,24,16)
        uv("ARKADY | pupil",(x+side*.14,-.35,5.12),(.022,.014,.027),BLACK,16,10)
        uv("ARKADY | thick eyebrow",(x+side*.14,-.31,5.22),(.12,.055,.045),ORANGE,20,12)
        uv("ARKADY | cheek",(x+side*.22,-.25,4.96),(.12,.10,.12),SKIN)
    uv("ARKADY | nose",(x,-.355,5.00),(.105,.11,.12),SKIN)
    curve_tube("ARKADY | confident smile",[(x-.17,-.315,4.88),(x,-.36,4.84),(x+.17,-.315,4.88)],.025,HAIR)
    # clustered curls, clearly orange and rounded rather than swept brown hair
    for row,z in enumerate((5.36,5.46)):
        for i in range(7):
            xx=x-.28+i*.093
            uv("ARKADY | orange curl %d %d"%(row,i),(xx,-.015,z+(0.035 if i%2 else 0)),(.085,.085,.085),ORANGE,16,12)
    # short silver arms bent inward, hands planted at waist
    for side in (-1,1):
        shoulder=(x+side*.88,0,4.05)
        elbow=(x+side*1.00,-.015,3.42)
        wrist=(x+side*.60,-.30,2.91)
        uv("ARKADY | silver shoulder",(shoulder[0],0,shoulder[2]),(.30,.34,.34),SILVER)
        cone_between("ARKADY | upper silver arm",shoulder,elbow,.22,.17,SILVER)
        uv("ARKADY | elbow",(elbow[0],elbow[1],elbow[2]),(.18,.19,.18),SILVER)
        cone_between("ARKADY | bent forearm",elbow,wrist,.18,.14,SILVER)
        uv("ARKADY | hand on hip",(x+side*.48,-.34,2.88),(.19,.13,.13),SKIN)
        # thumb angled forward, fingers grouped against the waist
        cone_between("ARKADY | thumb",(x+side*.48,-.42,2.91),(x+side*.34,-.43,2.80),.055,.035,SKIN,16)
    # muscular silver legs, blue knee cuffs, blue boots with white stripes
    for side in (-1,1):
        xx=x+side*.29
        uv("ARKADY | silver thigh",(xx,0,2.12),(.25,.29,.57),SILVER)
        uv("ARKADY | knee",(xx,-.015,1.58),(.19,.22,.19),SILVER)
        uv("ARKADY | silver shin",(xx,0,1.13),(.15,.19,.43),SILVER)
        cyl("ARKADY | blue boot cuff",(xx,0,.79),.18,.16,BOOTBLUE,32)
        uv("ARKADY | blue boot",(xx,-.10,.43),(.18,.31,.22),BOOTBLUE)
        for j in range(3):
            cyl("ARKADY | white boot stripe",(xx,-.005,.83+j*.075),.184-j*.006,.027,STRIPE,32)
    # red cape, broad and clearly visible behind the body
    verts=[(x-.50,.24,4.38),(x+.50,.24,4.38),(x+.95,.36,1.30),(x-.92,.36,1.30),
           (x-.40,.33,3.45),(x+.40,.33,3.45)]
    me=bpy.data.meshes.new("Arkady cape mesh"); me.from_pydata(verts,[],[(0,1,5,4),(4,5,2,3)]); me.materials.append(RED)
    ob=bpy.data.objects.new("ARKADY | red cape",me); bpy.context.collection.objects.link(ob)
    sol=ob.modifiers.new("Cape thickness","SOLIDIFY"); sol.thickness=.035
    # yellow belt with square buckle
    cube("ARKADY | white belt",(x,-.385,2.66),(1.00,.10,.15),STRIPE,.035)
    cube("ARKADY | yellow square buckle",(x,-.455,2.66),(.25,.06,.25),GOLD,.025)
    # red-bordered triangular chest badge and black locomotive pictogram
    verts=[(x, -.465,4.18),(x-.27,-.465,3.73),(x+.27,-.465,3.73)]
    me=bpy.data.meshes.new("Arkady triangular badge"); me.from_pydata(verts,[],[(0,1,2)]); me.materials.append(RED2)
    badge=bpy.data.objects.new("ARKADY | red triangular badge border",me); bpy.context.collection.objects.link(badge)
    sol=badge.modifiers.new("Badge thickness","SOLIDIFY"); sol.thickness=.035
    inner=[(x,-.49,4.12),(x-.21,-.49,3.77),(x+.21,-.49,3.77)]
    me2=bpy.data.meshes.new("Arkady badge white inset"); me2.from_pydata(inner,[],[(0,1,2)]); me2.materials.append(WHITE)
    ob2=bpy.data.objects.new("ARKADY | white badge inset",me2); bpy.context.collection.objects.link(ob2)
    cube("ARKADY | locomotive icon body",(x,-.515,3.91),(.22,.025,.075),BLACK,.012)
    cyl("ARKADY | locomotive wheel one",(x-.07,-.535,3.86),.035,.018,BLACK,16,(math.pi/2,0,0))
    cyl("ARKADY | locomotive wheel two",(x+.07,-.535,3.86),.035,.018,BLACK,16,(math.pi/2,0,0))
def homelander(x):
    # Photographic Homelander reference: tall human silhouette, navy textured suit,
    # raised burgundy collar, gold eagle-like shoulder plates, bronze cuffs and red gloves.
    torso("HOMELANDER",x,DARK,.70)
    # long tailored legs and polished dark boots
    for side in (-1,1):
        xx=x+side*.24
        uv("HOMELANDER | fitted thigh",(xx,0,2.10),(.19,.23,.57),DARK)
        uv("HOMELANDER | knee",(xx,0,1.57),(.16,.19,.18),DARK)
        uv("HOMELANDER | fitted shin",(xx,0,1.08),(.14,.17,.45),DARK)
        uv("HOMELANDER | boot",(xx,-.08,.48),(.17,.29,.22),BLACK)
    # adult face and swept-back blond hair
    head("HOMELANDER",x,SKIN)
    blond=mat("Homelander | pale swept blond hair",(.55,.48,.30),.02,.55)
    uv("HOMELANDER | swept hair cap",(x,.005,5.34),(.35,.30,.17),blond)
    for i in range(9):
        xx=x-.29+i*.072
        cone_between("HOMELANDER | swept hair lock "+str(i),(xx,.0,5.34),(xx+.05,.055,5.49),.052,.012,blond,16)
    # high burgundy collar wraps neck, visible above suit
    cyl("HOMELANDER | raised red collar",(x,0,4.64),.245,.28,COLLAR,48)
    # arms bent toward hips, like the reference portrait
    for side in (-1,1):
        shoulder=(x+side*.73,0,4.03)
        elbow=(x+side*.91,-.02,3.37)
        wrist=(x+side*.59,-.28,2.83)
        uv("HOMELANDER | shoulder",(shoulder[0],0,shoulder[2]),(.26,.29,.28),DARK)
        cone_between("HOMELANDER | upper sleeve",shoulder,elbow,.19,.145,DARK)
        uv("HOMELANDER | elbow",(elbow[0],0,elbow[2]),(.15,.17,.16),DARK)
        cone_between("HOMELANDER | forearm sleeve",elbow,wrist,.15,.12,DARK)
        # bronze ribbed gauntlet cuffs
        cuff=cyl("HOMELANDER | bronze forearm cuff",(x+side*.70,-.18,3.08),.17,.42,BRONZE,40)
        cuff.rotation_euler[1]=side*.35
        for k in range(4):
            ring=cyl("HOMELANDER | cuff raised ring",(x+side*.70,-.18,2.91+k*.10),.176,.025,GOLD,40)
        uv("HOMELANDER | red glove",(x+side*.52,-.36,2.76),(.19,.13,.15),GLOVERED)
        for f in range(4):
            uv("HOMELANDER | glove finger",(x+side*(.42+f*.055),-.43,2.70),(.035,.07,.09),GLOVERED,16,10)
    # layered gold eagle-shaped shoulder armor plates
    for side in (-1,1):
        uv("HOMELANDER | gold shoulder pauldron",(x+side*.75,-.02,4.16),(.32,.32,.16),GOLD)
        for j in range(3):
            cone_between("HOMELANDER | feather plate "+str(j),
                (x+side*(.61+j*.09),-.23,4.20-j*.035),
                (x+side*(.78+j*.10),-.22,4.10-j*.075),.075,.018,GOLD,16)
    # red cape with pale inner lining, visible along sides and back
    verts=[(x-.46,.24,4.38),(x+.46,.24,4.38),(x+.72,.36,.95),(x-.72,.36,.95)]
    me=bpy.data.meshes.new("Homelander cape mesh"); me.from_pydata(verts,[],[(0,1,2,3)]); me.materials.append(RED2)
    cape=bpy.data.objects.new("HOMELANDER | crimson cape",me); bpy.context.collection.objects.link(cape)
    sol=cape.modifiers.new("Cape thickness","SOLIDIFY"); sol.thickness=.045
    # narrow pale lining at cape edge
    curve_tube("HOMELANDER | cape pale edge",[(x-.47,.29,4.30),(x-.57,.38,2.55),(x-.67,.39,1.02)],.025,WHITE)
    # diagonal piping, broad dark belt and metallic eagle buckle
    curve_tube("HOMELANDER | suit piping",[(x-.38,-.34,4.20),(x-.18,-.37,3.85),(x,-.37,3.55),(x+.20,-.36,3.22)],.018,GOLD)
    cube("HOMELANDER | black gold belt",(x,-.34,2.65),(1.05,.12,.16),BLACK,.035)
    cyl("HOMELANDER | belt medallion",(x,-.425,2.65),.13,.045,GOLD,40,(math.pi/2,0,0))


def denis(x):
    # Denis Orlov: original civilian witness who recorded Homelander's crime.
    charcoal=mat("Denis | charcoal field jacket",(.075,.085,.10),.04,.78)
    shirt=mat("Denis | muted slate shirt",(.18,.22,.25),0,.82)
    jeans=mat("Denis | dark denim",(.035,.055,.085),.02,.8)
    skin=mat("Denis | natural skin",(.48,.29,.22),0,.58)
    hair=mat("Denis | short dark hair",(.025,.018,.014),0,.75)
    leather=mat("Denis | worn dark boots",(.035,.025,.02),.08,.65)
    torso("DENIS ORLOV",x,charcoal,.48)
    uv("DENIS | shirt front",(x,-.315,3.72),(.28,.055,.50),shirt)
    for side in (-1,1):
        xx=x+side*.18
        uv("DENIS | jeans thigh",(xx,0,2.10),(.17,.22,.54),jeans)
        uv("DENIS | jeans knee",(xx,0,1.58),(.15,.18,.17),jeans)
        uv("DENIS | jeans shin",(xx,0,1.10),(.13,.16,.44),jeans)
        uv("DENIS | boot",(xx,-.08,.48),(.16,.27,.20),leather)
        shoulder=(x+side*.50,0,4.03)
        elbow=(x+side*.55,-.04,3.55)
        wrist=(x+side*.30,-.28,3.20)
        uv("DENIS | jacket shoulder",(shoulder[0],0,shoulder[2]),(.20,.23,.23),charcoal)
        cone_between("DENIS | jacket sleeve",shoulder,elbow,.15,.12,charcoal)
        uv("DENIS | elbow",(elbow[0],elbow[1],elbow[2]),(.12,.14,.13),charcoal)
        cone_between("DENIS | bent sleeve",elbow,wrist,.12,.095,charcoal)
        uv("DENIS | hand",(x+side*.28,-.32,3.16),(.11,.09,.12),skin)
    uv("DENIS | neck",(x,0,4.56),(.16,.17,.23),skin)
    uv("DENIS | head",(x,-.01,4.98),(.29,.27,.40),skin,36,24)
    uv("DENIS | jaw",(x,-.045,4.79),(.24,.24,.19),skin)
    uv("DENIS | hair",(x,.005,5.30),(.30,.27,.14),hair)
    for side in (-1,1):
        uv("DENIS | ear",(x+side*.29,0,4.99),(.055,.075,.10),skin,16,10)
        uv("DENIS | eye",(x+side*.11,-.255,5.04),(.045,.025,.03),EYE,16,10)
        uv("DENIS | pupil",(x+side*.11,-.278,5.04),(.014,.01,.018),BLACK,12,8)
        uv("DENIS | brow",(x+side*.11,-.25,5.11),(.075,.03,.025),hair,16,10)
    curve_tube("DENIS | nose",[(x,-.26,5.06),(x,-.30,4.94),(x,-.28,4.91)],.022,skin)
    cube("DENIS | evidence smartphone",(x,-.405,3.28),(.16,.045,.25),BLACK,.025)
    cube("DENIS | phone screen",(x,-.433,3.29),(.125,.012,.19),DARK,.012)
    curve_tube("DENIS | messenger strap",[(x-.38,-.25,4.30),(x-.18,-.36,3.85),(x+.12,-.34,3.25)],.035,BLACK)
    cube("DENIS | messenger bag",(x+.34,-.22,2.98),(.34,.20,.40),charcoal,.07)
    cube("DENIS | bag clasp",(x+.34,-.34,3.05),(.08,.025,.05),GOLD,.012)

def export_selected(path):
    # Export only the explicitly selected character objects; do not select the whole scene here.
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True,
                              export_apply=True, export_materials='EXPORT')

# Export each character independently, then the combined composition.
clear_scene()
arkady(-1.35)
bpy.ops.object.select_all(action='DESELECT')
for obj in bpy.context.scene.objects:
    if obj.name.startswith("ARKADY"): obj.select_set(True)
export_selected(os.path.join(OUT, "Arkady_Parovozov_v01.glb"))

bpy.ops.object.select_all(action='DESELECT')
homelander(1.35)
for obj in bpy.context.scene.objects:
    if obj.name.startswith("HOMELANDER"): obj.select_set(True)
export_selected(os.path.join(OUT, "Homelander_v01.glb"))

bpy.ops.object.select_all(action='DESELECT')
denis(4.05)
bpy.ops.object.select_all(action='DESELECT')
for obj in bpy.context.scene.objects:
    if obj.name.startswith("DENIS"): obj.select_set(True)
export_selected(os.path.join(OUT, "Denis_Orlov_v01.glb"))

bpy.ops.object.select_all(action='SELECT')
export_selected(os.path.join(OUT, "Arkady_Homelander_Denis_v01.glb"))
print("EXPORT_OK", sorted(os.listdir(OUT)))
