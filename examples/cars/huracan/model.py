# SPDX-License-Identifier: GPL-2.0-or-later
"""Lamborghini Huracán EVO coupé for CityDriveTest.
Run install/blender.exe examples/cars/huracan/model.py --final --views front side rear nose tail detail top
The only external dependency is the fleet studio. No image files are loaded.
"""
import sys
from math import pi, sqrt, cos, sin, exp, radians, atan2
from mathutils import Vector, Matrix
from bisect import bisect_right
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import studio

bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system='METRIC'

def group(name):
    global target
    target=bpy.data.collections.new(name)
    scene.collection.children.link(target)
def link(data,n):
    obj=bpy.data.objects.new(n,data)
    target.objects.link(obj)
    return obj

def material(name,color,metal=0,rough=.34,coat=0,coatRough=.12,emit=0,ior=1.5,transmit=0):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*color,1)
    bs=m.node_tree.nodes.get("Principled BSDF")
    for key,v in [('Base Color',(*color,1)),('Metallic',metal),('Roughness',rough),('Coat Weight',coat),('Coat Roughness',coatRough),('IOR',ior),('Transmission Weight',transmit)]:
        bs.inputs[key].default_value=v
    if emit:
        bs.inputs["Emission Color"].default_value=(*color,1)
        bs.inputs["Emission Strength"].default_value=emit
    return m

def grain(m,scale,strength,dist,rough=None):
    tree=m.node_tree
    n=tree.nodes.new('ShaderNodeTexNoise')
    n.location=(-600,-200)
    n.inputs['Scale'].default_value=scale
    n.inputs['Detail'].default_value=3
    tex=tree.nodes.new('ShaderNodeTexCoord')
    tex.location=(-850,-200)
    tree.links.new(tex.outputs['Object'],n.inputs['Vector'])
    normal=tree.nodes.new('ShaderNodeBump')
    normal.location=(-240,-200)
    normal.inputs['Strength'].default_value=strength
    normal.inputs['Distance'].default_value=dist
    tree.links.new(n.outputs['Fac'],normal.inputs['Height'])
    bs=tree.nodes.get('Principled BSDF')
    tree.links.new(normal.outputs['Normal'],bs.inputs['Normal'])
    if rough:
        r=tree.nodes.new('ShaderNodeMapRange')
        r.location=(-240,40)
        r.inputs['To Min'].default_value=rough[0]
        r.inputs['To Max'].default_value=rough[1]
        tree.links.new(n.outputs['Fac'],r.inputs['Value'])
        tree.links.new(r.outputs[0],bs.inputs['Roughness'])
    return n

paint=material("Arancio | metallic base and clear varnish",(.904,.111,.002),.495,.192,.382,.09)
grain(paint,1800,.09,.00006,(.156,.209))
black=material("Nero | piano black lacquer",(.006,.007,.009),.33,.20,.42,.135)
carbon=material("Carbon composite",(.014,.016,.019),.42,.32,.24,.18)
grain(carbon,670,.17,.00014)
seal=material('EPDM | window seals',(.006,.007,.009),.02,.49)
gap=material("Panel gaps",(.002,.0014,.001),0,.82)
cavity=material("Deep shadow | ducts and inner fender",(.0025,.003,.004),0,.87)
graphite=material("Graphite | forged alloy",(.058,.063,.073),.84,.25,.28,.18)
bright=material("Diamond cut | polished aluminium",(.46,.47,.495),.92,.22,.22)
satin=material("Dark brushed metal",(.115,.13,.14),.83,.31)
chrome=material("Vacuum metallized reflector",(.64,.66,.7),.984,.10)
brake=material("Brake ceramic",(.063,.065,.07),.45,.445)
grain(brake,600,.24,.00024,(.32,.55))
gold=material('Satin gold',(.86,.46,.1),.79,.28)
tyre=material("P Zero | side wall",(.012,.013,.015),.02,.62)
grain(tyre,480,.21,.00024,(.45,.72))
rubber=material("Summer compound",(.015,.016,.018),0,.70)
grain(rubber,430,.26,.00024)
raised=material("Sidewall relief",(.018,.019,.021),0,.53)
amber=material('Indicator',(.94,.19,.009),.3,.22,.32,emit=.055)
led=material("Daylight LED | 5400 K",(.82,.92,1),.2,.21,.16,emit=6.5)
tail=material('Rear LED',(.94,.003,.004),.12,.187,.236,emit=3.28)
flag_red=material('Rosso | sill flag',(.56,.007,.008),.27,.24,.38)
leather=material("Nero Ade | seat leather",(.041,.04,.038),0,.53)
grain(leather,710,.26,.00018)
suede=material("Alcantara",(.019,.020,.022),.025,.78)
thread=material("Arancio contrast stitching",(.52,.075,.005),.05,.47)
def thin_glass(name,reflect,tint,roughness):
    m=material(name,(.006,.007,.009),.0,roughness)
    t=m.node_tree
    bs=t.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(1,1,1,1)
    bs.inputs['Metallic'].default_value=1
    passing=t.nodes.new('ShaderNodeBsdfTransparent')
    passing.inputs[0].default_value=(*tint,1)
    passing.location=(0,-300)
    fres=t.nodes.new('ShaderNodeFresnel')
    fres.location=(-370,280)
    fres.inputs[0].default_value=reflect
    mix=t.nodes.new('ShaderNodeMixShader')
    mix.location=(340,180)
    out=t.nodes.get('Material Output')
    out.location=(585,180)
    g=t.nodes.new("ShaderNodeNewGeometry")
    g.location=(-370,640)
    inside=t.nodes.new("ShaderNodeMixRGB")
    inside.location=(-28,470)
    inside.inputs[2].default_value=(.051,.051,.051,1)
    t.links.new(g.outputs['Backfacing'],inside.inputs[0])
    t.links.new(fres.outputs[0],inside.inputs[1])
    t.links.new(inside.outputs[0],mix.inputs[0])
    t.links.new(passing.outputs[0],mix.inputs[1])
    t.links.new(bs.outputs[0],mix.inputs[2])
    t.links.new(mix.outputs[0],out.inputs[0])
    return m
windscreen=thin_glass('Laminated | windscreen',1.435,(.743,.768,.779),.048)
sideglass=thin_glass('Laminated | side windows',1.432,(.63,.656,.671),.053)
optic=thin_glass('Optics | anti-glare lens',1.084,(.874,.917,.959),.067)

# Working coordinates in metres: +X aft, +Y towards driver's side, +Z up.
# Mirror the Y axis here, then rotate all parts into fleet space at the end.
def world(p):
    return (p[0],-p[1],p[2])
def V(a):
    return Vector(a)
def mix(a,b,t):
    return a+(b-a)*t
def lerp(a,b,t):
    return tuple(mix(i,j,t) for i,j in zip(a,b))
def add(p,q):
    return tuple(i+j for i,j in zip(p,q))
def side(p,s):
    return p[0],s*p[1],p[2]
def seq(a=0,b=1,n=20):
    return [mix(a,b,i/n) for i in range(n+1)]
def clamp(x,a=0,b=1):
    return max(a,min(b,x))
def smooth(x):
    x=clamp(x)
    return x*x*(3-2*x)
def bell(x):
    return exp(-x*x)
def curve(keys,x,linear=False):
    # Hermite interpolation with control of turning points.
    if x<=keys[0][0]:return keys[0][1]
    if x>=keys[-1][0]:return keys[-1][1]
    i=bisect_right(keys,(x,1e9))-1
    a,p=keys[i];b,q=keys[i+1]
    t=(x-a)/(b-a)
    if linear:return mix(p,q,t)
    def slope(j):
        if j==0 or j==len(keys)-1:return (q-p)/(b-a)
        l,o=keys[j-1];m,r=keys[j];h,s=keys[j+1]
        u=(r-o)/(m-l);v=(s-r)/(h-m)
        if u*v<=0:return 0.
        return 2*u*v/(u+v)
    return mix(p,q,smooth(t))+(b-a)*t*(1-t)*((1-t)*slope(i)-t*slope(i+1))
def C(x,*keys):
    return curve(keys,x)
def path_sample(points,step=.01,loop=False):
    res=[]
    for a,b in zip(points,points[1:]+([points[0]] if loop else [])):
        dist=sqrt(sum((i-j)**2 for i,j in zip(a,b)))
        res+=[lerp(a,b,t) for t in seq(0,1,1+int(dist/step))[:-1]]
    if not loop:res.append(points[-1])
    return res

def mesh(name,verts,faces,m,sm=False,bevel=0,thick=0,flip=False):
    data=bpy.data.meshes.new(name)
    data.from_pydata([world(v) for v in verts],[],[tuple(reversed(f)) if not flip else tuple(f) for f in faces])
    data.update()
    obj=link(data,name)
    obj.data.materials.append(m)
    if sm:data.polygons.foreach_set('use_smooth',[True]*len(faces))
    if thick:
        mod=obj.modifiers.new("Panel thickness",'SOLIDIFY')
        mod.thickness=thick
        mod.offset=0
    if bevel:
        mod=obj.modifiers.new("Cut edge radii",'BEVEL')
        mod.width=bevel
        mod.segments=3
        mod.limit_method='ANGLE'
        mod.angle_limit=radians(24)
        mod.harden_normals=True
        if not sm and not thick:
            obj.modifiers.new("Face normals",'WEIGHTED_NORMAL')
    return obj

def grid(name,rows,m,sm=True,bevel=0,thick=0,flip=False,closed=False):
    h=len(rows);w=len(rows[0])
    faces=[]
    for i in range(h-1):
        for j in range(w if closed else w-1):
            a=i*w+j;b=i*w+(j+1)%w
            faces.append((a,a+w,b+w,b))
    return mesh(name,[p for row in rows for p in row],faces,m,sm,bevel,thick,flip)
def sheet(name,fn,us,vs,m,**kw):
    return grid(name,[[fn(u,v) for v in vs] for u in us],m,**kw)
def tube(name,points,rad,m,loop=False,res=3):
    data=bpy.data.curves.new(name,"CURVE")
    data.dimensions='3D'
    data.bevel_depth=rad
    data.bevel_resolution=res
    data.use_fill_caps=True
    sp=data.splines.new("POLY")
    sp.points.add(len(points)-1)
    sp.points.foreach_set("co",[c for p in points for c in (*world(p),1)])
    sp.use_cyclic_u=loop
    obj=link(data,name)
    data.materials.append(m)
    return obj
def solid(name,points,offset,m,r=0):
    n=len(points)
    second=offset if isinstance(offset[0],(tuple,list,Vector)) else [add(p,offset) for p in points]
    verts=points+second
    faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
    def test(p):
        return V(p)
    normal=(test(points[1])-test(points[0])).cross(test(points[-1])-test(points[0]))
    flip=normal.dot(test(second[0])-test(points[0]))<0
    return mesh(name,verts,faces,m,False,r,flip=flip)
def box(name,center,size,m,r=0,tilt=0):
    x,y,z=[v/2 for v in size]
    rot=Matrix.Rotation(tilt,3,'Y')
    def ring(sign):
        return [tuple(V(center)+rot@V((i*x,j*y,sign*z))) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    return solid(name,ring(-1),ring(1),m,r)
def sphere(name,center,axes,m,nu=28,nv=12):
    def globe(a,b):
        return add(center,(axes[0]*cos(a)*cos(b),axes[1]*sin(a)*cos(b),axes[2]*sin(b)))
    return sheet(name,globe,seq(-pi/2,pi/2,nv),seq(0,2*pi,nu)[:-1],m,closed=True,flip=True)
def circle(center,r,axis=(0,1,0),steps=64):
    axis=V(axis).normalized();U=V((0,0,1)) if abs(axis.z)<.8 else V((1,0,0))
    U=(U-axis*U.dot(axis)).normalized();W=axis.cross(U)
    return [tuple(V(center)+r*(U*cos(a)+W*sin(a))) for a in seq(0,2*pi,steps)[:-1]]
def cylinder(name,p,q,r,m,bevel=0,steps=48):
    axis=V(q)-V(p)
    return solid(name,circle(p,r,axis,steps),tuple(axis),m,bevel)

# Shoulder and crown station tables used by the front wings, deck, and doors.
fx,rx=-1.31,1.31
axles=[(fx,.333,.358,.338,.245,.83),(rx,.343,.366,.349,.305,.807)]
def shoulder(x):
    return C(x,(-1.89,.356),(-1.77,.477),(-1.63,.602),(-1.51,.675),(-1.31,.719),(-1.16,.697),(-.975,.648),(-.78,.621),(-.60,.619),(.42,.729),(.94,.771),(1.32,.775),(1.71,.751),(1.95,.732),(2.12,.683))
def width(x):
    return C(x,(-1.89,.906),(-1.75,.94),(-1.58,.953),(-1.31,.96),(-1.12,.951),(-.89,.932),(-.72,.920),(-.33,.916),(.32,.921),(.7,.94),(1.07,.965),(1.32,.97),(1.57,.964),(1.79,.946),(2.01,.903),(2.12,.849))
def crown(x):
    return C(x,(-1.31,.797),(-1.13,.802),(-.85,.774),(-.63,.757),(-.41,.768),(.17,.793),(.66,.836),(.99,.877),(1.36,.864),(1.70,.832),(2.12,.761))
def center(x):
    return C(x,(-1.31,.784),(-.9,.804),(-.4,.792),(.3,.793),(.98,.833),(1.7,.848),(1.97,.826),(2.12,.798))
def belt(x):
    return C(x,(-1.31,.794),(-1.13,.798),(-.99,.781),(-.79,.746),(-.565,.743),(-.2,.766),(.28,.81),(.68,.851),(.905,.88),(1.34,.87),(1.77,.831),(2.12,.779))
def midsection(x,v):
    # Broad shoulders with a distinct fold above the door skin.
    h=shoulder(x);b=belt(x);w=width(x)
    f=crown(x)
    z=C(v,(0,center(x)),(.50,center(x)-.007),(.66,b-.01),(.795,b),(.86,f),(.925,mix(f,h,.16)),(.969,mix(f,h,.47)),(.989,mix(f,h,.76)),(1,h))
    return x,v*w,z
def lip(v):
    x=C(v,(0,-2.355),(.235,-2.347),(.48,-2.303),(.72,-2.218),(.807,-2.17),(.87,-2.108),(.941,-2.005),(1,-1.89))
    z=C(v,(0,.318),(.22,.326),(.5,.35),(.72,.386),(.8,.393),(.88,.377),(.94,.363),(1,.356))
    return x,.906*v,z
# Surface chart for the forward shell. Keep a common cross-section along
# the fender and lid edges. The nose and windscreen evaluate this same chart.
def shell_height(x,v):
    v=abs(v)
    if x>=-1.115:
        return midsection(x,v)[2]
    xf,_,zf=lip(v)
    length=-1.115-xf
    t=clamp((x-xf)/length)
    end=midsection(-1.115,v)[2]
    # Cubic longitudinal rails with a broad crown. A single gradual change
    # of slope runs from the nose to the base of the windscreen.
    entry=1.011-.417*smooth((v-.014)/.629)+.055*smooth((v-.659)/.25)
    near=zf+entry*length/3
    far=end-.017+.019*smooth((v-.42)/.38)
    z=((1-t)**3*zf+3*(1-t)**2*t*near+3*(1-t)*t*t*far+t**3*end)
    # Radiused swage terminating in the cowl, with a shallow recessed
    # trough on its outer flank. Both features fade at the shut line.
    rise=smooth((x+2.14)/.24)*smooth((-1.12-x)/.29)
    dx=v-(.233+.235*(x+2.12))
    z+=rise*(.015*exp(-sqrt(dx*dx+.000121)/.127)-.0072*bell((dx-.102)/.135))
    z+=rise*.0093*bell((v-.699-.14*(x+2.08))/.124)
    # The tops of the wings crown gently above each wheel arch.
    outer=shoulder(x)
    # Match the fender to the exact leading lip and avoid a sharp ridge
    # along the upper wheel arch.
    fraction=smooth((v-.872)/.128)
    edge=outer+(zf-shoulder(xf))*(1-t)**5+(end-shoulder(-1.115))*t**5
    z=mix(z,edge,fraction)
    z-=.0064*bell((v-.943)/.058)*sin(t*pi)**2*(1-smooth((v-.957)/.043))
    return z

def surface(x,v):
    # The width ramp is tangent to the straight bumper-to-fender join.
    flare=mix(smooth((x+1.89)/.165),1,smooth((abs(v)-.793)/.207))
    return x,mix(.906,width(x),flare)*v,shell_height(x,v)

def nose(u,v):
    return surface(mix(lip(v)[0],fx,u),v)

def crownpt(x,v):
    return surface(x,v)

group('01  |  Coachwork  •  Arancio')

# Four adjacent chart regions meet along measured stations. No faces from
# the bumper or wings continue underneath the separate luggage lid.
front_v=.498
back_v=.769
def leading(q):
    a=abs(q)
    notch=.018*(1-smooth((a-.102)/.091))
    return -2.173+notch+.131*a**1.709
def trailing(q):
    return -1.446+.348*q*q
def limit(v):
    return mix(leading(1),trailing(1),clamp((v-front_v)/(back_v-front_v)))

def bonnet(t,q):
    x=mix(leading(q),trailing(q),t)
    v=mix(front_v,back_v,t)*q
    # The folded edges reveal an approximately 3.5 mm gap.
    x+=mix(.0034,-.003,t)
    v-=q*.00395
    p=surface(x,v)
    y=p[1]
    side_radius=.00123*bell((abs(q)-1)/.0051)
    end_radius=.00142*(bell(t/.0037)+bell((1-t)/.0037))
    return (x,y,p[2]-side_radius-end_radius)
edges=[0,.0018,.0043,.0082]
ut=edges+seq(.014,.986,79)+[1-t for t in edges[::-1]]
qhalf=seq(0,.982,72)+[.989,.994,.997,1]
qs=[-v for v in reversed(qhalf[1:])]+qhalf
hood=sheet("Bonnet",bonnet,ut,qs,paint)
# Thin formed panel with the entire return below the exterior surface.
mod=hood.modifiers.new("Pressed lid | inner return",'SOLIDIFY')
mod.offset=-1
mod.thickness=.0045
mod.use_even_offset=True
hood.data.materials.append(gap)
mod.material_offset_rim=1
hood["part"]="Front luggage lid"
hood["opening"]="Physical gap to front apron, fenders and windscreen scuttle"
# Place the lid's origin at its hinge instead of the vehicle centre.
hinge=Vector((-1.134,0,.784))
hood.data.transform(Matrix.Translation(-hinge))
hood.location=hinge
# A genuine well under the lid keeps the reveal dark when viewed from
# below or with the opening panel hidden for editing.
edge_front=[bonnet(0,q) for q in seq(-1,1,62)[:-1]]
edge_left=[bonnet(t,1) for t in seq(0,1,48)[:-1]]
edge_back=[bonnet(1,q) for q in seq(1,-1,62)[:-1]]
edge_right=[bonnet(t,-1) for t in seq(1,0,48)[:-1]]
edge_profile=edge_front+edge_left+edge_back+edge_right
inside=[]
for scale,zoffset,floor_level in [(1.023,.016,None),(.977,.024,None),(.929,.041,None),
                                   (.878,.051,None),(.788,.071,None),(.69,0,.358),(.628,0,.308)]:
    inside.append([(mix(-1.805,x,scale),y*scale,z-zoffset if floor_level is None else floor_level)
                   for x,y,z in edge_profile])
grid("Front boot | carpeted tub",inside,suede,closed=True)
mesh("Front boot | tub floor",inside[-1],[tuple(range(len(edge_profile)))],suede)
for s in (-1,1):
    box("Front boot | hinge block",(-1.183,s*.599,.746),(.091,.04,.037),graphite,.005,-.185)

spans=seq(0,.87,64)+seq(.871,1,28)
outer_v=seq(front_v,back_v,86)[:-1]+seq(back_v,1,54)
for s in (-1,1):
    sheet("Front apron | central",lambda t,q:side(surface(mix(lip(front_v*q)[0],leading(q),t),front_v*q),s),
          seq(0,1,29),qhalf,paint,flip=s<0)
    sheet("Front wing | outer",lambda t,v:side(surface(mix(lip(v)[0],limit(v),t),v),s),
          seq(0,1,91),outer_v,paint,flip=s<0)
    # Dark rubber in the bottom of the shut gap, below the paint.
    for label,fn in [('front',lambda a:surface(leading(a),front_v*a)),
                     ('side',lambda a:surface(mix(leading(1),trailing(1),a),mix(front_v,back_v,a))),
                     ('rear',lambda a:surface(trailing(a),back_v*a))]:
        def gasket(q,k):
            end=bonnet(q,1) if label=='side' else bonnet(int(label=='rear'),q)
            return side(add(lerp(fn(q),end,k),(0,0,-.00165)),s)
        sheet('Front boot | recessed '+label+' flange',gasket,seq(0,1,104),[-.11,1.16],gap)
    def scuttle(t,v):
        return side(surface(mix(trailing(min(1,v/back_v)),-.9,t),v),s)
    rows=[[scuttle(t,v) for v in spans] for t in seq(0,1,39)[:-1]]
    rows.extend([[side(midsection(x,v),s) for v in spans] for x in seq(-.9,2.12,147)])
    obj=grid("Scuttle, shoulders and rear quarters",rows,paint,flip=s<0)
    obj.data.materials.append(suede)
    # The central floor and scuttle are upholstered beneath the glazing.
    for v in obj.data.vertices:
        x,y,z=v.co
        k=smooth((x+1.381-.32*(y/.74)**2)/.17)*smooth((.723-abs(y))/.105)*smooth((1.09-x)/.34)
        if k>0:
            v.co.z=mix(z,.57,k)
    obj.data.update()
    for face in obj.data.polygons:
        x,y,z=face.center
        if x> -1.398+.324*(y/.74)**2 and x<1.06 and abs(y)<.756:
            face.material_index=1
    # Rounded lip underside and light-catching leading edge.
    sheet("Nose | shut return",lambda u,v:side(add(lip(v),(u*.039,0,-.013*u)),s),seq(0,1,5),spans,paint,flip=s>0)
    tube("Nose | leading radius",[side(lip(v),s) for v in spans],.0037,paint)


def sidelower(x,z):
    a=width(x)
    h=shoulder(x)
    mid=smooth((x+.98)/.24)*smooth((1.06-x)/.39)
    q=clamp((h-z)/(h-.141))
    y=a-C(q,(0,0),(.041,.004),(.32,.007),(.66,.014),(.82,.025),(1,.032))
    # Concave shoulder plane, rising lower character line and inner trailing scoop.
    y-=mid*(.025*sin(pi*q)**2+.052*smooth(q))
    d=z-(.201+(.15*(x+.89)/1.75))
    y+=mid*.022*bell((d-.026)/.064)
    y-=mid*.013*bell((d+.045)/.043)
    y-=.068*smooth((x-.025)/.59)*smooth((.98-x)/.22)*smooth((.395-z)/.11)
    for ax,cz,r,*_ in axles:
        dx=abs(x-ax)
        if dx<.57:
            dr=sqrt(dx*dx+max(z-cz,0)**2)-r
            fac=smooth((.117-dr)/.106)
            y=mix(y,width(x)+.002+.007*clamp((.32-z)/.2),fac*(1-smooth((z-h+.032)/.032)))
    if x< -1.67:
        y=mix(y,width(x)-.009*(1-smooth((z-.12)/.24)),smooth((-1.67-x)/.216))
    if x>1.68:
        y-=smooth((x-1.68)/.383)*(.023*smooth((.65-z)/.16)+.064*smooth((.46-z)/.22))
    return y
def sidept(x,z,s,delta=0):
    return x,s*(sidelower(x,z)+delta),z
def draw_side(s,xs,fn):
    sheet("Sculpted sidewall",lambda x,q:sidept(x,mix(fn(x),shoulder(x),q),s),xs,seq(0,1,50),paint,flip=s>0)
def outline(x,cz,r):
    return [(x-r,z) for z in seq(.126,cz,12)[:-1]]+[(x-r*cos(a),cz+r*sin(a)) for a in seq(0,pi,92)]+[(x+r,z) for z in seq(cz,.126,12)[1:]]
for s in (-1,1):
    draw_side(s,seq(-1.89,fx-.358,19),lambda x:.126)
    draw_side(s,seq(fx+.358,rx-.366,125),lambda x:.126)
    draw_side(s,seq(rx+.366,2.12,30),lambda x:.172+.126*smooth((x-1.695)/.35))
    grid("Tail | side return",[[add(sidept(x,.172+.126*smooth((x-1.695)/.35),s),(0,-dy*s,-dz)) for x in seq(1.68,2.12,36)] for dy,dz in [(0,0),(.005,.011),(.043,.026),(.22,.014)]],carbon)
    grid("Tail | side grille",[[sidept(x,.172+.126*smooth((x-1.695)/.35)+d,s,.004) for x in seq(1.69,2.12,43)] for d in [-.037,.004]],carbon)
    tube("Tail | cut line",[sidept(x,z,s,.001) for x,z in path_sample([(1.555,.623),(1.65,.602),(1.768,.559),(1.836,.517),(1.955,.447),(2.117,.419)],.004)],.002,gap)
    for ax,cz,r,rt,tw,tr in axles:
        arc=[ax-r*cos(t) for t in seq(0,pi,92)]
        draw_side(s,arc,lambda x:cz+sqrt(max(0,r*r-(x-ax)**2)))
        def ring(R,off):
            return [sidept(x,z,s,off) for x,z in outline(ax,cz,R)]
        grid("Wheelhouse | flared edge",[ring(r+.027,0),ring(r+.022,.002),ring(r+.018,.0028),ring(r+.003,.0038),ring(r,.0029),ring(r-.001,-.001),ring(r-.001,-.009)],paint)
        grid("Wheelhouse | dark liner",[ring(r-.001,-.008),ring(r-.002,-.028),[(x,s*.625,z) for x,z in outline(ax,cz,r+.011)]],cavity)
        mesh("Wheelhouse | tub",[(x,s*.63,z) for x,z in outline(ax,cz,r+.02)],[tuple(range(117))],cavity)
    # Cut lines around doors.
    path=[(-.835,shoulder(-.835)),(-.827,.603),(-.818,.55),(-.818,.279),(-.812,.209),(-.796,.201),(.18,.24),(.304,.252),(.389,.316),(.466,.399),(.526,.514),(.561,.63),(.556,.695),(.531,shoulder(.531))]
    tube("Door | cut line",[sidept(x,z,s,.0001) for x,z in path_sample(path,.009)],.00195,gap)
    for x0,x1 in [(-.835,-.983),(.531,.337)]:
        tube("Door | shoulder seam",[side(midsection(mix(x0,x1,t),1-.18*t),s) for t in seq(0,1,40)],.0019,gap)
    def handle(x,z,s,off):
        return sidept(x,z,s,off)
    handlepts=[(.279,.621),(.3,.65),(.452,.673),(.467,.666),(.464,.644),(.454,.635),(.302,.612),(.282,.614)]
    for sc,m,offset in [(1,gap,.003),(.942,paint,.005)]:
        points=[handle(mix(.373,x,sc),mix(.644,z,sc),s,offset) for x,z in handlepts]
        solid("Flush release | latch",points,(0,-s*.009,0),m,.002)
    tube('Latch bevel',[handle(x,z,s,.005) for x,z in [(.313,.627),(.319,.642),(.444,.66)]],.0017,black)
    # Sill, air scoop and lower blade
    sets=[
       [(-.978,.94,.119),(-.807,.931,.116),(.218,.94,.119),(.65,.964,.125),(.97,.957,.131)],
       [(-.978,.935,.127),(-.807,.928,.129),(.218,.949,.137),(.65,.957,.142),(.97,.957,.155)],
       [(-.963,.899,.161),(-.807,.897,.167),(.23,.88,.205),(.65,.923,.173),(.965,.946,.212)],
       [(-.959,.89,.185),(-.807,.841,.195),(.25,.838,.239),(.65,.848,.233),(.961,.912,.244)]]
    grid("Side skirts | folded blade",[[side(p,s) for p in row] for row in sets],paint,False,.002,.004)
    solid("Side skirts | carbon wing",[side(p,s) for p in [(-.956,.784,.12),(-.98,.94,.12),(-.83,.95,.12),(.59,.972,.123),(.969,.962,.127),(.975,.777,.127)]],(0,0,-.019),carbon,.005)
    scoop=[(.307,.912,.194),(.36,.924,.245),(.454,.927,.347),(.531,.948,.35),(.703,.955,.322),(.818,.957,.247),(.732,.949,.205),(.53,.932,.195)]
    inner=[(mix(.567,x,.89),y-.009,mix(.255,z,.87)) for x,y,z in scoop]
    back=[(mix(.6,x,.79),y-.041,mix(.255,z,.66)) for x,y,z in scoop]
    grid("Rear brake intake | rim",[[side(p,s) for p in row] for row in (scoop,inner,back)],black,False,.003,.003,closed=True)
    mesh("Rear brake intake | void",[side(p,s) for p in back],[tuple(range(8))],cavity)
    tube("Rear brake intake | perimeter",[side(p,s) for p in scoop],.006,paint,True)
    solid("Rear brake intake | fin",[side(p,s) for p in [(.350,.901,.254),(.467,.923,.254),(.77,.943,.255),(.746,.904,.258)]],(0,0,-.007),satin,.0018)
    grid("Sill | intake leading edge",[[side(p,s) for p in row] for row in [scoop[:3],[(.296,.9,.193),(.341,.905,.235),(.447,.926,.344)],[(.27,.839,.186),(.314,.826,.218),(.432,.854,.346)]]],paint,True,.002,.005)
    grid("Sill | intake fillet",[[side(p,s) for p in row] for row in [[scoop[0],scoop[7],scoop[6]],[(.264,.918,.181),(.517,.925,.181),(.742,.939,.176)],[(.259,.857,.156),(.513,.874,.16),(.735,.89,.159)]]],paint)
    grid("Haunch | air scoop surround",[[side(p,s) for p in row] for row in [scoop[2:7],[(.518,.90,.353),(.589,.914,.351),(.765,.948,.298),(.927,.953,.289),(.905,.95,.18)],[(.565,.84,.354),(.641,.864,.342),(.798,.9,.3),(.947,.941,.283),(.936,.941,.163)]]],paint,False,.002,.005)
    for i,col in enumerate([material('Verde',(.015,.19,.069),.1,.26),bright,flag_red]):
        points=[side((.86+i*.025,.96,.231),s),side((.879+i*.025,.96,.235),s),side((.875+i*.025,.96,.245),s),side((.856+i*.025,.96,.241),s)]
        solid("Tricolore | sill inlay",points,(0,-s*.012,0),col,.0015)

box("Underbody | floor",(.06,0,.137),(3.95,1.36,.071),cavity,.022)
box("Cabin | lower tub",(.001,0,.34),(1.80,1.51,.465),cavity,.076)


group("02  |  Front fascia  •  optics and trim")
def nosePoint(u,v,s,off=0):
    if v<0:return nosePoint(u,-v,-s,off)
    p=V(nose(u,v))
    if off:
        du=V(nose(u+.0001,v))-V(nose(u-.0001,v))
        dv=V(nose(u,min(1,v+.0001)))-V(nose(u,max(0,v-.0001)))
        p+=off*du.cross(dv).normalized()
    return side(p,s)
def lampcoord(a,b):
    lo=lerp((.178,.604),(.238,.823),a)
    hi=lerp((.284,.501),(.536,.846),a)
    uv=lerp(lo,hi,b)
    return uv[0]-.029*a*(1-a)*b,uv[1]
def lamp(a,b,s,h):
    u,v=lampcoord(a,b)
    return nosePoint(u,v,s,h)
def emblem(name,fn,w,m,fr):
    # Enamel crest with gold surround, bull silhouette & upper logotype marks
    border=[(-.478,.385),(-.436,.481),(-.28,.527),(0,.55),(.28,.527),(.436,.481),(.478,.385),(.419,.02),(.301,-.27),(.121,-.481),(0,-.55),(-.121,-.481),(-.301,-.27),(-.419,.02)]
    def p(a,b):
        return fn(a*w,b*w)
    def patch(pts,mt,offs):
        points=[p(x,y) for x,y in pts]
        solid(name,points,offs,mt,.0002)
    patch(border,m,fr)
    tube(name+' | gilt rim',[p(x,y) for x,y in border],w*.025,gold,True)
    beast=[(-.228,.093),(-.315,.114),(-.353,.183),(-.34,.051),(-.277,.004),(-.305,-.106),(-.26,-.199),(-.184,-.123),(-.113,-.096),(-.148,-.258),(-.18,-.303),(-.132,-.315),(-.06,-.136),(.096,-.095),(.214,-.209),(.194,-.254),(.257,-.237),(.195,-.08),(.269,.051),(.242,.158),(.138,.113),(.047,.111),(-.081,.149),(-.19,.132)]
    patch(beast,gold,tuple(-v*.48 for v in fr))
    tube(name+' | tail',[p(x,y) for x,y in [(.223,.117),(.316,.173),(.346,.119),(.355,.039),(.32,.018)]],w*.014,gold)
    for i in range(-5,6):
        a=.057*i
        tube(name+' | motto',[p(a,.343-.72*a*a),p(a,.413-.72*a*a)],w*.018,gold)

badge=material('Crest | enamel',(.003,.003,.003),.018,.387,.008)
badge.node_tree.nodes.get("Principled BSDF").inputs["Specular IOR Level"].default_value=.165
emblem("Bonnet | shield",lambda a,b:nosePoint(.101+b/1.40,a/.906,1,.004),.071,badge,(.002,0,-.002))
for s in (-1,1):
    tube("Bumper | wing seam",[nosePoint(a,b,s,.0002) for a,b in path_sample([(.536,.846),(.561,.878),(.606,.909),(.646,.93),(.675,.952),(.689,.971),(.696,1)],.003)],.0019,gap)
    # Headlight bezels are trimmed to the curved fender.
    aa=seq(0,1,38)
    bb=seq(0,1,21)
    perim=([(a,0) for a in aa[:-1]]+[(1,b) for b in bb[:-1]]+[(a,1) for a in aa[::-1][:-1]]+[(0,b) for b in bb[::-1][:-1]])
    def edge(inset,h):
        return [lamp(mix(inset,1-inset,a),mix(inset,1-inset,b),s,h) for a,b in perim]
    sheet("Lamp | light trap",lambda a,b:lamp(a,b,s,.0034),aa,bb,carbon,flip=s>0)
    grid("Lamp | black chrome bezel",[edge(-.017,-.0001),edge(-.012,.0045),edge(.005,.008),edge(.032,.007),edge(.055,.0035)],graphite,closed=True)
    tube("Lamp | gasket",edge(-.011,.0038),.0029,seal,True)
    tube("Lamp | optic trim",edge(.018,.0077),.00115,satin,True)
    tube('Indicator | front',[lamp(u,.033,s,.007) for u in seq(.67,.946,22)],.0029,amber)
    for centerA in (.26,.684):
        for inner,outer,h,mat in [(.882,1,.0047,bright),(.37,.89,.0048,black),(0,.36,.0053,chrome)]:
            def ring(a,b):
                return lamp(centerA+.102*b*cos(a),.595+.206*b*sin(a),s,h+(1-b)*.0009)
            sheet("Lamp | projector",ring,seq(0,2*pi,28),seq(inner,outer,4),mat)
    # A pair of branching light guides and metallic channels under a clear cover.
    branches=[[(.039,.096),(.233,.127),(.475,.90)],[(.233,.127),(.111,.798)],[(.404,.083),(.691,.136),(.955,.841)],[(.691,.136),(.594,.791)]]
    for pts in branches:
        for mat,h,r in [(chrome,.006,.0066),(led,.0087,.0045)]:
            tube("Lamp | bifurcated daytime running light",[lamp(a,b,s,h) for a,b in path_sample(pts,.036)],r,mat)
    sheet("Lamp | clear cover",lambda a,b:lamp(a,b,s,.0102+.005*sin(pi*a)*sin(pi*b)),aa,bb,optic,flip=s>0)
    coords=[(-1.777,.451),(-1.652,.467),(-1.665,.443),(-1.751,.429)]
    for scale,h,m in [(1,.002,satin),(.9,.0035,bright)]:
        coords2=[(mix(-1.713,x,scale),mix(.448,y,scale)) for x,y in coords]
        pp=[sidept(x,z,s,h+.001) for x,z in coords2]
        solid('Marker | side reflector',pp,(0,-s*.005,-.002),m,.001)

# Front apron with deep, open inlet tunnels.
group("03  |  Front fascia  •  aerodynamic elements")
def fbase(y):
    return C(y,(0,-2.355),(.25,-2.342),(.44,-2.298),(.61,-2.251),(.685,-2.212),(.803,-2.081),(.873,-1.99),(.906,-1.89))
def floorline(y,s,off=0):
    return fbase(y)+off,s*y,C(y,(0,.091),(.31,.088),(.421,.079),(.626,.078),(.75,.087),(.837,.112),(.906,.126))
def frontend(y,z,s,back=0):
    return (fbase(y)+back,y*s,z)

for s in (-1,1):
    # Splitter return, lower blade, and throat floor.
    ys=seq(0,.906,74)
    grid("Splitter | gloss lower lip",[[add(floorline(y,s,b),(0,0,z)) for y in ys] for b,z in [(.387,-.011),(.03,-.014),(-.016,-.009),(-.021,-.004),(-.021,.001),(-.018,.005),(.014,.01),(.27,.019)]],carbon)
    grid("Intake | top inner wall",[[add(side(lip(y/.906),s),(b,0,z)) for y in ys] for b,z in [(.025,-.008),(.071,-.018),(.17,-.025),(.258,-.024)]],black)
    grid("Intake | shadow box",[[frontend(y,z,s,.232) for y in ys] for z in (.09,.402)],cavity)
    for j in range(13):
        z=.106+.0185*j
        tube("Radiator | cooling slat",[frontend(y,z,s,.203) for y in seq(.001,.78,48)],.0034,satin)
    for y in seq(.016,.792,25):
        tube("Radiator | vertical fin",[frontend(y,z,s,.208) for z in [.101,.344]],.0027,graphite)
    # Upper centre grille, parking sensor and inverted central trapezium.
    frame=[(-2.357,0,.213),(-2.350,.248,.211),(-2.332,.272,.205),(-2.337,.404,.083)]
    back=[(-2.177,0,.209),(-2.165,.24,.205),(-2.132,.272,.198),(-2.14,.382,.11)]
    grid('Splitter | central intake brow',[[side(p,s) for p in row] for row in [frame,back]],black,False,.004,.012)
    tube("Splitter | fluted edge",[side(p,s) for p in frame],.005,graphite)
    grill=[(-2.28,.253,.313),(-2.29,.27,.214),(-2.316,.404,.085),(-2.292,.433,.105),(-2.246,.348,.304)]
    solid('Intake | diagonal bridge',[side(p,s) for p in grill],(.118,0,.01),carbon,.006)
    for i in range(2):
        p=(-2.282-i*.006,s*.277,.279)
        cylinder("Parking assist | front",p,add(p,(-.008,0,0)),.024-i*.007,satin if i==0 else black,.002)
    # Orange floating blades, buttresses, and vent frame on the corners.
    ledge=[(-2.298,.392,.142),(-2.275,.485,.140),(-2.215,.62,.138),(-2.155,.688,.122),(-2.113,.73,.102),(-2.036,.812,.119),(-1.967,.857,.135),(-1.89,.899,.126)]
    grid("Intake | blade underside",[[side(add(p,(b,0,z)),s) for p in ledge[:4]] for b,z in [(.003,-.003),(.019,-.011),(.052,-.031),(.039,-.056)]],carbon)
    grid("Intake | inlet baffle",[[side(add(p,(b,0,z)),s) for p in [(-2.205,.341,.14),(-2.166,.471,.14),(-2.115,.586,.14)]] for b,z in [(.044,0),(.059,.18)]],cavity)
    for j in range(7):
        tube("Intake | outer slat",[side(add(p,(0,0,j*.018)),s) for p in [(-2.149,.343,.152),(-2.121,.471,.156),(-2.071,.586,.162)]],.0036,graphite)
    for x,y in [(-2.232,.433),(-2.187,.525)]:
        vane=[(x,y,.136),(x+.007,y+.036,.347),(x+.095,y+.052,.342),(x+.105,y+.005,.138)]
        solid("Intake | guide vane",[side(p,s) for p in vane],(0,-.013*s,0),carbon,.002)
    grid("Intake | cantilevered blade",[[side(add(p,(b,0,z)),s) for p in ledge] for b,z in [(0,-.004),(-.002,.001),(.004,.004),(.146,.008)]],paint)
    grid("Intake | outer sill",[[side(p,s) for p in row] for row in [ledge[2:],[(fbase(y)-.001,y,floorline(y,s)[2]+.005) for x,y,z in ledge[2:]]]],paint,False,.002,.003)
    butt=[(-2.228,.591,.135),(-2.202,.634,.129),(-2.129,.757,.371),(-2.158,.723,.39)]
    solid("Intake | vertical blade",[side(p,s) for p in butt],[side(add(p,(.139,.005,0)),s) for p in butt],paint,.0075)
    vane=[(-2.135,.68,.14),(-2.102,.707,.14),(-2.081,.787,.352),(-2.109,.772,.364)]
    solid("Intake | inner vane",[side(p,s) for p in vane],(.102,0,0),black,.004)
    # Nonplanar bridge from the fender to the edge of the brake cooling opening.
    top=[lip(t) for t in seq(.82,1,24)]
    lower=[lerp(top[0],(-1.965,.837,.145),t) for t in seq(0,1,24)]
    sideedge=[(-1.89,sidelower(-1.89,z),z) for z in seq(.356,.126,24)]
    endedge=[lerp(lower[-1],sideedge[-1],t) for t in seq(0,1,24)]
    def coons(i,j):
        u=i/24;v=j/24
        a=V(lerp(top[i],endedge[i],v))
        b=V(lerp(lower[j],sideedge[j],u))
        c=V(lerp(lerp(top[0],top[-1],u),lerp(endedge[0],endedge[-1],u),v))
        p=a+b-c
        p.y+=.008*sin(pi*u)*sin(pi*v)
        p.y=mix(p.y,sidelower(-1.89,p.z)+.31*(p.x+1.89),smooth((u-.29)/.71)*smooth(v/.16))
        return side(p,s)
    grid("Bumper | corner",[[coons(i,j) for j in range(25)] for i in range(25)],paint)
    grid("Intake | corner return",[[add(coons(0,j),(b,0,0)) for j in range(25)] for b in (0,.135)],paint,False,.002,.004)
    grid("Intake | corner lip",[[side(p,s) for p in row] for row in [endedge,[lerp(ledge[-2],ledge[-1],t) for t in seq(0,1,24)]]],paint)
    grid("Intake | side closeout",[[side((x,y,z),s) for z in (.116,.36)] for x,y in [(-1.898,.891),(-1.81,.78),(-1.72,.695)]],cavity)
    tube("Intake | rolled corner",[coons(0,j) for j in range(25)],.0033,paint)
    tube("Intake | rolled ledge",[side(p,s) for p in ledge],.003,paint)
    tube("Intake | front brow",[add(side(lip(v),s),(.011,0,-.007)) for v in seq(0,.84,50)],.0031,black)


group("04  |  Glasshouse  •  body and seals")
def frontglass(t,v):
    x0=-1.434+.345*v*v
    w0=.736
    z0=crownpt(x0,abs(w0*v)/width(x0))[2]+.006
    x1=-.342+.083*v*v
    z1=1.139-.026*v*v
    return mix(x0,x1,t)-.038*sin(pi*t),v*mix(w0,.593,t),mix(z0,z1,t)+.033*sin(pi*t)
def roofx(t,v):
    return mix(-.342+.083*v*v,1.309-.085*v*v,t)
def roof(t,v):
    x=roofx(t,v)
    mid=C(t,(0,1.139),(.075,1.16),(.256,1.169),(.39,1.16),(.614,1.093),(1,.895))
    rim=C(t,(0,1.113),(.112,1.131),(.26,1.138),(.43,1.122),(.64,1.055),(1,.888))
    z=mix(mid,rim,abs(v)**2.6)+.005*sin(pi*t)*bell((abs(v)-.827)/.064)
    y=v*C(t,(0,.593),(.12,.625),(.41,.64),(.71,.68),(1,.806))
    return x,y,z
def sidewindow(a,b):
    # Shared rails ensure continuity at the A pillar and upper rain channel.
    t=.056+.665*a
    x,y,z=roof(t,1)
    top=(x,y+.021,z-.022-.029*smooth((a-.68)/.32)-.043*bell(a/.12))
    x0=mix(-.923,.786,a)
    y0=width(x0)*(.838-.019*a)
    z0=midsection(x0,y0/width(x0))[2]+.009+.019*smooth((a-.78)/.22)
    l=(x0,y0,z0)
    p=V(lerp(l,top,b))
    p.y+=.014*sin(pi*b)
    p.x-=.054*sin(pi*b)*(1-a)**3
    return tuple(p)
ts=seq(0,1,64)
vs=seq(-1,1,92)
sheet("Panoramic windscreen | laminated",frontglass,ts,vs,windscreen)
sheet("Roof | double bubble",roof,seq(0,.558,38),vs,paint,thick=.008)
for s in (-1,1):
    wind=lambda a,b:side(frontglass(a,b),s)
    win=lambda a,b:side(sidewindow(a,b),s)
    r=lambda a,b:side(roof(a,b),s)
    def trim(label,f,t0,t1,flip=False):
        sheet(label,lambda a,b:f(a,b),ts,seq(t0,t1,6),black,flip=flip)
    trim("Windscreen | lower frit",lambda a,b:add(wind(b,a),(.0004,0,-.001)),0,.067)
    trim("Windscreen | top frit",lambda a,b:add(wind(b,a),(.0004,0,-.001)),.938,1)
    trim("Windscreen | A pillar frit",lambda a,b:add(wind(a,b),(.001,-s*.001,0)),.946,1)
    tube("Gasket | cowl",[wind(0,v) for v in ts],.006,seal)
    tube("Gasket | roof",[wind(1,v) for v in ts],.005,seal)
    trim("Cowl | body bridge",lambda a,b:add(wind(0,a),(b*.018,0,-b*.035)),0,1)
    # The A pillars lean outward toward their bases, with rounded transitions.
    def apost(u,v):
        a=V(wind(u,1))
        b=V(win(0,u))
        p=a.lerp(b,v)
        p.x-=.007*sin(pi*v);p.y+=s*.007*sin(pi*v);p.z+=.004*sin(pi*v)
        return tuple(p)
    sheet("A pillar | outer",apost,ts,seq(0,1,13),paint,thick=.003)
    sheet("A pillar | foot",lambda a,b:add(apost(0,a),(0,0,-.045*b)),ts,[0,1],paint)
    tube("A pillar | rubber",[wind(t,1) for t in ts],.005,seal)
    tube("A pillar | trim",[add(apost(t,.64),(.021,-s*.029,-.029)) for t in ts],.027,suede)
    sheet("Door glass",win,ts,seq(0,1,18),sideglass,flip=s>0)
    # Clearance between upper side glass and roof.
    def rail(a,b):
        top=V(r(a*.665+.056,1))
        bottom=V(win(a,1))
        p=top.lerp(bottom,b)
        p.y+=s*.008*sin(pi*b)
        p.z+=.004*sin(pi*b)
        return tuple(p)
    sheet("Roof | cant rail",rail,ts,seq(0,1,11),paint,thick=.007)
    sheet("Roof | A pillar elbow",lambda a,b:lerp(apost(1,b),rail(0,b),a),seq(0,1,18),seq(0,1,11),paint,thick=.005)
    for f in [lambda a:win(a,0),lambda a:win(a,1),lambda a:win(0,a),lambda a:win(1,a)]:
        tube("Side glass | gloss surround",[f(t) for t in ts],.0084,black)
        tube("Side glass | flexible seal",[add(f(t),(0,s*.002,-.003)) for t in ts],.005,seal)
    for a,b in [(0,.032),(.741,.768),(.928,1)]:
        sheet('Side glass | frit',lambda u,v:add(win(u,v),(0,-s*.001,0)),seq(a,b,8),ts,black)
    sheet("Quarter light | B pillar",lambda a,b:add(win(a,b),(0,-s*.014,0)),seq(.745,.82,6),ts,suede,thick=.018)
    for a in [.144,.761]:
        tube("Window divider",[win(a,t) for t in ts],.0088,black)
        tube("Window divider | highlight",[add(win(a,t),(0,s*.007,0)) for t in ts],.0019,graphite)
    sheet("Window | lower sill",lambda a,b:add(win(a,0),(0,.012*s*b,-.036*b)),ts,[0,1],black)
    # Flying buttress and the air opening below the rear sail.
    corner=r(1,1)
    shelf=side((1.074,.788,.866),s)
    sheet("Rear quarter | inlet roof",lambda a,b:lerp(r(.721+.279*a,1),lerp(win(1,1),shelf,a),b),ts,seq(0,1,9),paint,thick=.011)
    inlet=[win(1,0),win(1,1),shelf,side((.925,.765,.871),s)]
    solid("Engine intake | C pillar opening",inlet,(.06,-s*.066,0),cavity,.01)
    tube("Engine intake | trim",inlet,.008,black,True)
    sheet("Rear quarter | sill",lambda a,b:lerp(lerp(win(1,0),shelf,a),side(midsection(mix(.647,1.155,a),.892),s),b),ts,seq(0,1,8),paint,thick=.002)
    for j in range(5):
        p0=lerp(win(1,1),shelf,(j+.25)/5)
        p1=lerp(win(1,0),shelf,(j+.25)/5)
        tube("Engine intake | strakes",[add(p0,(0,s*.008,0)),add(p1,(0,s*.008,0))],.004,graphite)
    sheet("Engine cover | rear ramp",lambda a,b:lerp(r(1,b),side(midsection(1.45,b*.89),s),a),ts,seq(.704,1,20),paint)
    # Sculpted black mirrors
    bracket=[(-.659,.862,.677),(-.559,.937,.658),(-.57,.999,.809),(-.682,.986,.822)]
    solid("Mirror | pedestal",[side(p,s) for p in bracket],(.013,-s*.025,.002),black,.009)
    base=[(-.729,.918,.815),(-.687,.963,.793),(-.625,1.118,.798),(-.611,1.128,.833),(-.631,1.111,.872),(-.682,1.067,.89),(-.745,.959,.88),(-.757,.921,.849)]
    base=[(x+.081,1.022+(y-1.022)*1.14,.856+(z-.831)*1.24) for x,y,z in base]
    root=(-.761,1.023,.846)
    def shell(t):
        return [side((mix(root[0],x,t)-.035*sin(pi*t),mix(root[1],y,t),mix(root[2],z,t)+.01*sin(pi*t)),s) for x,y,z in base]
    ob=grid("Mirror | housing",[shell(t) for t in [0,.48,.77,.95,.989,1]],black,True,closed=True)
    sub=ob.modifiers.new('Continuous fillets','SUBSURF')
    sub.levels=2;sub.render_levels=2
    solid("Mirror | rear face",shell(.936),(-.01,0,0),graphite,.008)
    sphere("Mirror | pivot",(-.622,s*.989,.803),(.033,.036,.029),black,28,14)


group("05  |  Nero Ade  •  cabin")
box("Backrest support",(.6,0,.891),(.142,1.308,.342),suede,.048)
pad=box("Dashboard | top pad",(-1.024,0,.742),(.524,1.464,.124),suede,.045)
# Keep the cockpit centre and wheel in place while tucking the corners
# under the curved lower rail of the screen.
for vertex in pad.data.vertices:
    if vertex.co.x < -1.024:
        vertex.co.x=-1.079
pad.data.update()
box("Dashboard | centre bolster",(-1.111,0,.74),(.346,.893,.111),suede,.04)
box("Dashboard | instrument cowl",(-.852,.371,.796),(.24,.341,.109),leather,.043)
box("Mirror | centre",(-.726,0,1.021),(.054,.217,.062),black,.018)
tube("Mirror | mount",[(-.729,0,1.02),(-.668,0,1.072)],.015,black)
steer=(-.587,.373,.771)
tube("Steering | handstitched leather",circle(steer,.155,(.932,0,-.362)),.018,leather,True,5)
cylinder("Steering | hub",(-.688,.373,.726),(-.544,.373,.784),.061,black,.012)
for s in (-1,1):
    box("Sport seat | shell",(.207,s*.358,.786),(.166,.423,.526),leather,.077,.228)
    box("Sport seat | integral headrest",(.231,s*.358,.98),(.159,.24,.237),suede,.073,.219)
    emblem("Sport seat | embroidery",lambda y,z:(.137+z*.222,s*.358+y,1.014+z),.047,leather,(.002,0,0))
    def insert(t):
        return [(x,s*.358+y*t,z) for x,y,z in [(.175,.06,1.071),(.153,.075,1.025),(.136,.09,.957),(.127,.147,.893),(.103,.165,.847),(.087,.153,.735),(.092,.154,.675)]]
    grid("Sport seat | bolstered insert",[insert(t) for t in seq(-1,1,12)],leather,True,.002,.017)
    for t in (-1,1):
        tube('Sport seat | piping',[add(p,(-.008,t*.0006,0)) for p in insert(t)],.0021,thread)
        grid("Sport seat | bolster return",[[add(p,(dx,t*dy,0)) for p in insert(t)]
             for dx,dy in [(-.007,0),(.007,.006),(.04,.004),(.098,-.032)]],suede,True,thick=.004)
    box('Door trim',(.022,s*.71,.697),(1.26,.08,.112),leather,.028)
    tube("Wiper | arm",[side(frontglass(.031,v),s) for v in seq(.04,.918,51)],.0044,black)


def wheel(ax,cz,r,rt,tw,tr,s):
    label="Front" if ax<0 else "Rear"
    group("06  |  "+label+" wheel  •  "+("left" if s>0 else "right"))
    outer=tr+tw*.5
    def wp(rad,a,b,flat=False):
        z=cz+rad*sin(a)
        if flat and z<.012:
            z=max(0,.012*(1-(.012-z)/.013)**2) if z>-.001 else 0
        return ax+rad*cos(a),s*(outer-b),z
    def lathe(name,path,m,flat=False,smooth=True,N=128):
        rows=[[wp(rr,a,b,flat) for a in seq(0,2*pi,N)[:-1]] for rr,b in path]
        return grid(name,rows,m,smooth,flip=s>0,closed=True)
    def bead(name,rr,b,r,m):
        tube(name,[wp(rr,a,b,True) for a in seq(0,2*pi,128)[:-1]],r,m,True)
    def column(name,rad,b0,b1,m,bevel=0,rr=0,a=0,N=64):
        return cylinder(name,wp(rr,a,b0),wp(rr,a,b1),rad,m,bevel,N)
    def poly(name,coords,a,b,m,d=.02,bevel=.001):
        pts=[wp(sqrt(x*x+z*z),a+atan2(z,x),b) for x,z in coords]
        return solid(name,pts,(0,-s*d,0),m,bevel)
    outerProfile=[(.246,.022),(.253,.008),(.26,.003),(.266,.001),(.273,.001),(.278,-.001),(.291,-.003),(.308,-.001), (rt-.015,.004),(rt-.009,.009),(rt-.004,.017),(rt-.002,.024),(rt-.0008,.031)]
    lathe("Tyre | moulded shoulder",outerProfile,tyre,True)
    lathe("Tyre | inner sidewall",[(rr,tw-b) for rr,b in outerProfile[::-1]],tyre,True)
    t=[(rt-.0008,.031),(rt,.038)]
    for widthF in [.233,.417,.583,.767]:
        b=tw*widthF
        t.extend([(rt,b-.006),(rt-.0009,b-.004),(rt-.006,b-.0031),(rt-.006,b+.0031),(rt-.0009,b+.004),(rt,b+.006)])
    t.extend([(rt,tw-.038),(rt-.0008,tw-.031)])
    lathe("Tyre | four circumferential grooves",t,rubber,True)
    # Fine lateral grooves on the shoulders and staggered sipes on the central bands.
    verts=[];faces=[]
    for j in range(68):
        angle=2*pi*j/68
        for strip in [0,1,2,3]:
            if strip in [0,1]:
                path=[(rt-.008,.01,0),(rt-.0038,.017,.0006),(rt-.0017,.024,.002),(rt-.0004,.032,.006),(rt+.0001,.042,.011),(rt+.0001,tw*.233-.004,.026)]
            else:
                path=[(rt,.233*tw+.005,.027),(rt+.0002,.29*tw,.046),(rt+.0002,.365*tw,.051),(rt,.416*tw-.004,.068)]
            start=len(verts)
            for rr,b,a in path:
                for dd in [-.0036,.0036]:
                    verts.append(wp(rr,angle+a+dd+(strip%2)*.03,tw-b if strip%2 else b,True))
            for k in range(len(path)-1):
                n=start+k*2
                faces.append((n,n+1,n+3,n+2))
    mesh("Tyre | staggered tread",verts,faces,cavity)
    for rr,b,rad in [(.265,.0006,.0011),(.271,.001,.0009),(.281,-.0018,.0008),(.306,-.0016,.00053),(.31,-.0012,.00057),(rt-.012,.0058,.0007)]:
        bead("Tyre | relief line",rr,b,rad,raised)
    def marking(text,a,fontsize):
        for i,char in enumerate(text):
            if char==' ':continue
            angle=a-(i-(len(text)-1)*.5)*fontsize*.8/.294
            d=bpy.data.curves.new("Lettering",'FONT')
            d.body=char;d.align_x="CENTER";d.align_y="CENTER";d.size=fontsize;d.extrude=.00035;d.bevel_depth=.00012;d.bevel_resolution=1
            ob=link(d,"Tyre | embossed lettering")
            ob.location=world(wp(.294,angle,-.0031))
            tangent=Vector((sin(angle),0,-cos(angle)))*s
            up=Vector((cos(angle),0,sin(angle)))
            ob.rotation_euler=Matrix((tangent,up,tangent.cross(up))).transposed().to_euler()
            ob.data.materials.append(raised)
    marking("P  ZERO",pi*.78,.026)
    marking("P I R E L L I",pi*.14,.021)
    marking(("245/30 ZR20" if ax<0 else "305/30 ZR20")+"    (Y)",pi*1.3,.012)
    # Graphite forged barrel.
    lathe("Alloy | barrel",[(.259,.012),(.262,.01),(.262,.006),(.257,.004),(.251,.004),(.245,.008),(.242,.016),(.239,.022),(.235,.027),(.235,tw-.019),(.238,tw-.012),(.25,tw-.012),(.25,.014),(.259,.012)],graphite)
    for rr,b,r,m in [(.257,.004,.0018,bright),(.25,.004,.00135,satin),(.241,.016,.0015,bright),(.237,.025,.0022,black)]:
        bead("Alloy | turned reveal",rr,b,r,m)
    # Carbon ceramic disc, cross drilling, hat fasteners, orange calipers.
    d=.195 if ax<0 else .182
    column("Disc | ceramic rotor",d,.063,.094,brake,.002,N=100)
    bead("Disc | polished edge",d-.003,.063,.001,satin)
    column("Disc | hat",.104,.052,.072,graphite,.002)
    column("Disc | hub",.075,.03,.069,black,.003)
    for j in range(12):
        column("Disc | floating pin",.0058,.049,.057,satin,.00075,.094,j*pi/6,10)
    verts=[];faces=[]
    for i in range(32):
        for j in range(4):
            a=i*2*pi/32+j*.057
            rr=d-.012-.018*j-.003*(i%2)
            n=len(verts)
            verts.extend(circle(wp(rr,a,.06276),.00385,(0,1,0),10))
            faces.append(tuple(range(n,n+10)))
    mesh("Disc | cooling holes",verts,faces,cavity)
    angle=-.176 if ax<0 else pi+.087
    cal=[(.125,-.088),(.113,-.054),(.113,.074),(.125,.101),(.15,.117),(.172,.103),(.199,.054),(.206,.007),(.202,-.038),(.187,-.078),(.154,-.11)]
    poly("Caliper | fixed six piston",cal,angle,.036,paint,.091,.009)
    for i in (-1,1):
        column("Caliper | screws",.0043,.034,.042,black,.0006,.16,angle+i*.438,12)
    line=[(.151,-.057),(.162,-.063),(.167,.066),(.155,.06)]
    poly("Caliper | plaque",line,angle,.035,black,.002,.0005)
    for j in range(-5,6):
        line=[(.154,j*.009),(.164,j*.009+.001),(.164,j*.009+.004),(.154,j*.009+.003)]
        poly("Caliper | lettering",line,angle,.034,bright,.001,.0003)
    # Five tapered split spokes. Each has a machined edge and a recessed face.
    for j in range(5):
        angle=pi*.534+j*2*pi/5
        for sign in (-1,1):
            profile=[(.039,-.005),(.139,-.002),(.219,.076),(.239,.076),(.229,.099),(.202,.085),(.127,.022),(.057,.024),(.035,.022)]
            def spoke(profile,b):
                return [wp(sqrt(x*x+z*z),angle+sign*atan2(z,x),b-.033*clamp((x-.04)/.17)) for x,z in profile]
            profile=list(reversed(profile))
            solid("Alloy | split spoke",spoke(profile,.037),spoke(profile,.06),graphite,.0034)
            face=[(.064,.003),(.137,.002),(.219,.079),(.226,.087),(.221,.092),(.133,.016),(.06,.018)]
            solid("Alloy | polished facet",spoke(face,.035),spoke(face,.038),satin,.001)
            tube("Alloy | diamond cut edge",spoke([(.061,.021),(.13,.019),(.211,.092),(.228,.098)],.035),.00165,bright)
        column("Hub | lug recess",.015,.032,.052,black,.0015,.0509,angle+pi/5,24)
        column("Hub | titanium nut",.0095,.028,.046,satin,.0008,.0509,angle+pi/5,6)
        column("Hub | socket",.0057,.0275,.029,black,0,.0509,angle+pi/5,6)
    column("Hub | alloy boss",.060,.033,.055,graphite,.005)
    column("Hub | centre lock surround",.0355,.029,.042,satin,.0025)
    column("Hub | medallion",.0309,.026,.035,black,.0018)
    emblem("Hub | enamel crest",lambda a,b:(ax+a,s*(outer-.025),cz+b),.040,black,(0,-s*.0015,0))
    bead('Hub | turned ring',.029,.026,.00091,gold)

for params in axles:
    for s in (-1,1):wheel(*params,s)


group("07  |  EVO rear  •  deck and aerofoil")
# The roof skin stops either side of the rear window. The glazed insert
# and the body-colour buttresses share the same edge coordinates.
rear_sun=thin_glass("Laminated | rear screen",1.477,(.339,.352,.369),.059)
def glass_limit(a):
    return .779-.066*smooth((a-.56)/.44)
def backglass(a,b):
    return roof(a,b*glass_limit(a))
def reartray(a,b):
    x,y,z=backglass(a,b)
    return x,y,z-.064-.079*sin(pi*(a-.558)/.442)
sheet("Rear window | engine glass",backglass,seq(.558,1,39),vs,rear_sun)
sheet("Engine | dark tray",reartray,seq(.558,1,26),seq(-1,1,39),cavity)
sheet("Engine | rear window shelf",lambda t,b:add(backglass(t,b),(0,0,-.021)),seq(.927,.999,5),seq(-1,1,43),carbon,thick=.002)
for t in [.558,1]:
    tube("Rear window | transverse seal",[backglass(t,b) for b in vs],.008,black)
    sheet("Rear window | dark border",lambda a,b:add(backglass(a,b),(0,0,-.002)),
          seq(t,t+(.024 if t<1 else -.018),3),vs,black)
    sheet("Engine | bulkhead",lambda a,b:lerp(backglass(t,b),reartray(t,b),a),[0,1],vs,suede)
for s in (-1,1):
    sheet("Buttress | roof continuation",lambda a,b:side(roof(a,mix(glass_limit(a),1,b)),s),seq(.558,1,47),seq(0,1,28),paint,thick=.006,flip=s<0)
    tube("Rear window | lateral seal",[backglass(a,s) for a in seq(.558,1,62)],.007,black)
    sheet("Engine | cooling channel",lambda a,b:lerp(backglass(a,s),reartray(a,s),b),seq(.558,1,37),[0,1],cavity)
    for i in range(5):
        a=.696+i*.051
        x,y,z=reartray(a,.526*s)
        box("V10 | plenum ribs",(x,y,z+.021),(.048,.268,.048),graphite,.01,.263)
        box("V10 | turned finish",(x,y,z+.045),(.012,.248,.005),satin,.002,.263)
    tube("Engine | cam covers",[add(reartray(t,s*.21),(0,0,.035)) for t in seq(.665,.927,38)],.024,satin)
    for j in range(3):
        t=.694+.091*j
        seqw=seq(-1,1,32) if s==1 else []
        if seqw:
            def rail(a,b):
                p=backglass(t+.048*a,b*.998)
                return add(p,(0,0,.006+.017*a))
            sheet("Engine glass | transverse louvre",rail,seq(0,1,10),seqw,carbon,thick=.006)
            tube("Engine glass | turned edge",[rail(1,b) for b in seqw],.0028,graphite)
    # Sculpted ducts on either side of the louvred deck.
    path=[(1.408,.622,.85),(1.753,.625,.833),(1.948,.574,.823),(2.12,.561,.813)]
    tube("Rear hatch | lateral cut",[side(midsection(x,y/width(x)),s) for x,y,z in path_sample(path,.009)],.00185,gap)

def vent_base(t,b):
    a=abs(b)
    x=mix(1.288-.036*a*a,1.939-.091*a**3,t)
    y=b*mix(.583,.595,t)
    base=midsection(x,abs(y)/width(x))[2]
    if x<1.45:
        ztop=roof(1,b*.73)[2]
        base=mix(ztop,base,clamp((x-(1.309-.047*a*a))/.161))
    z=base+.011+.004*bell((a-.925)/.062)
    return x,y,z

sheet("Engine cover | recessed pan",vent_base,seq(0,1,54),vs,carbon,thick=.01)
for s in (-1,1):
    tube("Engine cover | lacquered side trim",[vent_base(t,s) for t in ts],.0075,black)
    for j in range(5):
        a=.029+.1824*j
        def blade(t,b):
            x,y,z=vent_base(a+.121*t+.036*b*b,s*mix(.067,.971,b))
            return x,y,z+.008+.0155*t+.0036*sin(pi*t)
        sheet("Engine cover | swept heat extractor",blade,seq(0,1,12),seq(0,1,38),graphite,thick=.0075,flip=s<0)
        tube("Engine cover | end roll",[blade(1,b) for b in ts],.003,satin)
    for b in [.025,.995]:
        tube("Engine cover | transverse trim",[vent_base(b,t*s) for t in ts],.005,black)
box("Engine cover | spine",(1.625,0,.865),(.643,.074,.024),black,.009,.059)

# Tail coordinates use positive x towards the rear and positive y toward
# the left-hand side, the same construction convention as the cabin.
def rearpoint(y,z,d=0):
    return (2.156-.083*(y/.841)**2-.034*smooth((.52-z)/.324)+d,y,z)
def rimpoint(v):
    return midsection(2.12,abs(v)) if v>=0 else side(midsection(2.12,-v),-1)
def foils(v):
    q=abs(v)
    p=rimpoint(v)
    y=.849*v
    k=smooth((1-q)/.29)
    return [p,
            (p[0]+.011*k,y,p[2]+.002*k),
            (2.126+.061*k,y,p[2]+.024*k),
            (2.129+.069*k,y,p[2]+.023*k-.003),
            (2.129+.068*k,y,p[2]+.016*k-.007),
            (2.124+.031*k,y,.748-.070*q**4),
            (2.103+.014*k,y,.733-.064*q**4)]
def foilrow(i):
    return [foils(v)[i] for v in seq(-1,1,123)]
grid("Ducktail | integrated lip",[foilrow(i) for i in range(7)],paint,True,.002,.004)
tube("Ducktail | underside radius",foilrow(6),.004,black)
tube('Stoplight | housing',[(2.178-.007*abs(a),a*.252,.772+.003*cos(a*pi*.5)) for a in vs],.0104,black)
tube("Rear LED | high brake strip",[(2.183-.007*abs(a),a*.252,.772+.003*cos(a*pi*.5)) for a in vs],.0055,tail)
for s in (-1,1):
    tube("Rear hatch | forward joint",[lerp(vent_base(.19,s),side(midsection(1.408,.622/width(1.408)),s),t) for t in seq(0,1,10)],.00175,gap)
    # Smooth return at the very back of the quarter, from the truncated
    # body station into the shaped ends of the upper and lower bumper.
    def quarter(z,b):
        a=sidept(2.12,z,s)
        y=C(z,(.298,.691),(.373,.718),(.541,.774),(.621,.799),(.683,.814))
        p=rearpoint(s*y,z,.036)
        return add(lerp(a,p,b),(.014*sin(pi*b),s*.007*sin(pi*b),0))
    sheet("Bumper | swept corner return",quarter,seq(.298,.683,43),seq(0,1,17),paint,flip=s>0)
    tube("Bumper | corner crease",[quarter(z,1) for z in seq(.308,.592,51)],.003,paint)
    # High rear haunch and narrow recessed lamp panel.
    heights=[(.0,.707),(.24,.707),(.358,.71),(.585,.708),(.798,.684),(.849,.665)]
    sheet("Tail | bridge under spoiler",lambda t,v:lerp(foils(s*v)[6],rearpoint(s*v*.849,curve(heights,v*.849),.014),t),seq(0,1,7),ts,black,flip=s>0)
    for y in [.233]:
        solid("Tail | aerofoil stanchion",[side(p,s) for p in [(2.102,y,.713),(2.106,y,.751),(2.131,y,.754),(2.129,y,.719)]],(0,s*.024,0),graphite,.002)

# Panel and honeycomb helpers keep the lamp carriers and grilles independent.
def rear_patch(label,outline,d,m,depth=.012,r=.002,s=1):
    pts=[rearpoint(s*y,z,d) for y,z in outline]
    return solid(label,pts,(-depth,0,0),m,r)
def rear_strip(label,pts,d,r,m,s=1):
    return tube(label,[rearpoint(s*y,z,d) for y,z in path_sample(pts,.005)],r,m)
def rear_layer(label,left,right,d,m,s=1):
    def patch(i,t):
        y,z=lerp(left[i],right[i],t)
        return rearpoint(s*y,z,d)
    return grid(label,[[patch(i,t) for i in range(len(left))] for t in seq(0,1,6)],m,True,.0014,.003,flip=s>0)
def rear_text(name,message,at,height,m,slant=0,thickness=.0009):
    text=bpy.data.curves.new(name,'FONT')
    text.body=message
    text.align_x='CENTER'
    text.align_y='CENTER'
    text.shear=slant
    text.size=height
    text.extrude=thickness
    text.bevel_depth=.00032
    text.bevel_resolution=2
    text.resolution_u=5
    ob=link(text,name)
    ob.location=world(at)
    ob.rotation_euler=Matrix(((0,0,1),(1,0,0),(0,1,0))).to_euler()
    text.materials.append(m)
    return ob

def honeycomb(label,y0,y1,z0,z1,d,s,keep,pitch=.023):
    verts=[];faces=[]
    radius=pitch/sqrt(3)
    for j in range(int((z1-z0)/(1.5*radius))+1):
        z=z0+1.5*radius*j
        for k in range(int((y1-y0)/pitch)+1):
            y=y0+pitch*(k+.5*(j%2))
            if y>y1 or not keep(y,z):continue
            start=len(verts)
            for size,depth in [(1.,d),(.832,d+.0001),(.829,d-.009)]:
                for a in seq(pi/6,13*pi/6,6)[:-1]:
                    verts.append(rearpoint(s*(y+size*radius*cos(a)),z+size*radius*sin(a),depth))
            for h in range(2):
                for l in range(6):
                    i=start+h*6+l
                    b=start+h*6+(l+1)%6
                    faces.append((i,b,b+6,i+6))
    if verts:
        mesh(label,verts,faces,graphite,flip=s<0)

group("08  |  Tail  •  lamps and radiators")
# Base element of the dark glazed light band, contoured across the car.
sheet("Tail | black fascia",lambda t,v:rearpoint(.819*v,mix(.588-.021*v*v,.719-.032*v**4,t),.003),seq(0,1,9),vs,black,thick=.007,flip=True)
rear_text("Tailgate | script","Lamborghini",rearpoint(0,.653,.011),.055,bright,.28,.0018)
box("Camera | housing",(2.162,0,.604),(.019,.053,.019),carbon,.004)
cylinder("Camera | lens",(2.165,0,.605),(2.176,0,.605),.0072,black,.001)
red_glass=material("Rear lenses | ruby enamel",(.114,.0011,.0015),.31,.21,.33)
for s in (-1,1):
    housing=[(.259,.691),(.284,.698),(.586,.698),(.787,.676),(.755,.619),(.661,.605),(.356,.601),(.304,.622)]
    rear_patch("Rear lamp | moulded bezel",housing,.019,graphite,.019,.0037,s)
    centerlight=(.524,.65)
    insert=[lerp(centerlight,p,.946) for p in housing]
    rear_patch("Rear lamp | smoke lens",insert,.023,black,.019,.002,s)
    # Double branching Y signature inside each optical recess.
    for yi,yj in [(.287,.527),(.516,.772)]:
        def coord(u,v):
            y=mix(yi,yj,u)
            return y,mix(.626,.683,v)-.031*max(0,y-.499)
        for points in [[coord(.005,.969),coord(.272,.403),coord(.879,.423),coord(.978,.887)],
                       [coord(.277,.412),coord(.429,.957)]]:
            rear_strip("Rear lamp | light pipe",points,.032,.0092,red_glass,s)
            rear_strip("Rear LED | Y signature",points,.042,.0063,tail,s)
    rear_strip("Indicator | rear",[(.408,.614),(.653,.616),(.729,.624)],.035,.0038,amber,s)
    rear_strip("Lamp | outer gasket",housing+[housing[0]],.025,.0021,seal,s)
    # Black, inset screen spanning the V10 radiator and exhaust panel.
    profile=[(.003,.596),(.514,.593),(.79,.571),(.708,.411),(.582,.365),(.442,.363),(.314,.371),(.202,.406),(.003,.409)]
    rear_patch("Rear grille | shadow box",profile,-.066,cavity,.022,.004,s)
    outline0=[(.0,.578),(.301,.579),(.586,.573),(.762,.558)]
    outline1=[(.0,.611),(.323,.607),(.606,.605),(.806,.582)]
    rear_layer("Rear grille | top brow",outline0,outline1,.025,paint,s)
    rear_strip("Rear grille | top lip",outline0,.025,.0042,paint,s)
    low=[(0,.409),(.197,.411),(.277,.389),(.333,.372),(.475,.369),(.592,.383),(.701,.406),(.762,.559)]
    lower=[(0,.382),(.198,.386),(.281,.355),(.348,.314),(.497,.306),(.617,.322),(.733,.363),(.792,.577)]
    rear_layer("Rear bumper | scalloped main blade",low,lower,.034,paint,s)
    rear_strip("Rear bumper | rolled ridge",low,.035,.005,paint,s)
    for pts in [outline0,low]:
        grid("Rear grille | internal return",[[rearpoint(y*s,z,d) for y,z in path_sample(pts,.015)] for d in [.029,-.045]],carbon,False)
    def exhaust_cut(y,z):
        if (y-.41)**2+(z-.466)**2 < .096**2:return False
        if z>C(y,(0,.56),(.535,.559),(.738,.544)):return False
        return z>C(y,(0,.421),(.19,.426),(.298,.397),(.514,.383),(.687,.431),(.74,.536))
    honeycomb("Rear grille | through hex cells",.011,.742,.38,.575,-.019,s,exhaust_cut,.024)
    for y in [.226,.598]:
        rear_strip("Grille | vertical stay",[(y,.394),(y+.035,.576)],-.002,.0055,black,s)
    # Twin high-mounted round exits. Rolled metal lips and dark bores,
    # nested in a separate hexagonal carbon heat shield.
    y=.41*s;z=.466;x=2.172
    def exitpoint(a,r,offset):
        return x+offset-.010*sin(a),y+r*cos(a),z+r*sin(a)
    def exhaustlathe(name,profile,m):
        return grid(name,[[exitpoint(a,r,d) for a in seq(0,2*pi,78)[:-1]] for r,d in profile],m,closed=True)
    exhaustlathe("Exhaust | hollow carbon shield",[(.099,-.085),(.099,-.024),(.093,-.011),(.082,-.009),(.076,-.018),(.076,-.089)],carbon)
    exhaustlathe("Exhaust | titanium rim",[(.074,-.091),(.074,.008),(.071,.012),(.065,.012),(.062,.009),(.061,-.018)],satin)
    exhaustlathe("Exhaust | turned edge",[(.072,.011),(.069,.013),(.066,.013)],bright)
    exhaustlathe("Exhaust | bore",[(.062,.009),(.061,-.064),(.001,-.071)],cavity)
    # Breather openings framing the central plate area.
    recess=[(.313,.33),(.36,.324),(.513,.327),(.657,.36),(.717,.325),(.686,.256),(.563,.247),(.398,.252)]
    rear_patch("Lower vents | recess",recess,-.011,cavity,.026,.004,s)
    honeycomb("Lower vents | screen",.344,.694,.27,.343,.004,s,lambda y,z:z<.317+.025*smooth((y-.492)/.121) and y>.347+(.314-z),.019)
    rear_strip("Rear bumper | lower vent frame",recess+[recess[0]],.014,.0052,paint,s)
    rear_strip("Rear bumper | reflex strip",[(.512,.28),(.638,.289),(.658,.301)],.02,.0074,red_glass,s)

group("09  |  Tail  •  plate and diffuser")
# Plate support and undertray. The ridges converge toward a full-width,
# tapered rear valance with longitudinal air fences.
sheet("Bumper | lower panel",lambda t,v:rearpoint(.739*v,mix(.206,.391,t)+.034*v*v,-.059),seq(0,1,11),vs,cavity,flip=True)
box("Rear plate | mounting recess",(2.104,0,.312),(.043,.581,.166),black,.019)
box("Rear plate | surround",(2.126,0,.312),(.019,.522,.13),graphite,.01)
box("Rear plate | enamel",(2.137,0,.312),(.006,.501,.108),black,.0027)
rear_text("Rear plate | raised text","H U R A C A N",(2.142,0,.312),.067,bright,0,.0011)
for s in (-1,1):
    for z in [.278,.345]:
        cylinder("Plate | fastener",(2.139,s*.229,z),(2.144,s*.229,z),.004,satin,.0008,12)
    box("Plate | number light",(2.134,s*.164,.378),(.022,.069,.008),bright,.0015)
    butt=[(.257,.383),(.289,.386),(.385,.257),(.329,.232),(.266,.254)]
    rear_patch("Bumper | plate buttress",butt,.019,paint,.065,.006,s)
    rear_strip("Diffuser | plate surround",[(0,.234),(.254,.234),(.337,.213),(.523,.219),(.679,.245),(.726,.31)],.013,.008,paint,s)
    outboard=[(.665,.349),(.696,.405),(.761,.511),(.792,.55),(.754,.327),(.695,.247),(.627,.237)]
    rear_patch("Bumper | diffuser cheek",outboard,.03,paint,.07,.006,s)
    for j in range(2):
        y0=.251+.424*j
        z0=.394-.044*j
        x0=rearpoint(y0,z0,.036)[0]
        cylinder("Parking assist | rear",(x0-.008,y0*s,z0),(x0+.001,y0*s,z0),.0123,black,.0016)
        cylinder("Parking assist | cap",(x0-.001,y0*s,z0),(x0+.002,y0*s,z0),.0091,paint,.001)
def diffuser(t,b):
    q=abs(b)
    y=b*mix(.834,.737,t)
    x=mix(1.695,2.174-.082*q*q,t)
    z=.117+.075*t**2+.047*q**3+.016*bell((q-.48)/.132)
    return (x,y,z)
sheet("Diffuser | carbon apron",diffuser,seq(0,1,19),vs,carbon,thick=.012,flip=True)
grid("Diffuser | vertical return",[[add(diffuser(1,b),delta) for b in vs] for delta in [(0,0,0),(-.009,0,.009),(-.047,0,.067),(-.109,0,.098)]],carbon)
tube("Diffuser | perimeter bead",[diffuser(1,b) for b in vs],.0064,graphite)
for s in (-1,1):
    for i,b in enumerate([.236,.632,.933]):
        p=diffuser(1,s*b)
        y=p[1]
        x=p[0]
        fin=[(1.764,y,.127),(x-.133,y,.12),(x+.013,y,.129+i*.008),(x+.003,y,p[2]+.015),(x-.032,y,p[2]+.04),(1.728,y,.168)]
        solid("Diffuser | flow fence",fin,(0,s*.014,0),carbon,.0037)
        tube("Diffuser | leading radius",fin[1:4],.0024,satin)
    connector=[sidept(x,.172+.126*smooth((x-1.695)/.35),s) for x in seq(1.694,2.119,25)]
    grid("Diffuser | underbody return",[connector,[diffuser(t,s) for t in seq(0,1,25)]],carbon,True,.002,.006)
    for j in range(2):
        rail=[(1.778,s*.875,.155),(1.903,s*.854,.177),(2.048,s*.794,.212),(2.079,s*.729,.215)]
        tube("Diffuser | lateral strake",[add(p,(0,0,j*.013)) for p in rail],.006,carbon)
    grid("Diffuser | side panel",[rail,[add(p,(0,-.011*s,.061)) for p in rail]],carbon,True,.001,.005)

# Convert the construction coordinates to the fleet standard without baking
# transforms or changing wheel groups, cockpit points or local coordinates.
bpy.context.view_layer.update()
turn=Matrix.Rotation(pi,4,'Z')
for part in scene.objects:
    if part.parent is None:
        part.matrix_world=turn @ part.matrix_world
bpy.context.view_layer.update()
assert not any(im.source=='FILE' for im in bpy.data.images) and not bpy.data.cameras and not bpy.data.lights
scene['Model']='Lamborghini Huracán EVO'
scene['Vehicle axes']='+X forward, +Y driver left, +Z up, metres'
studio.finish('huracan')
