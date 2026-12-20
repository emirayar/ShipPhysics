"""Standalone rose-red mineral variants; run with --background --factory-startup."""
from pathlib import Path
source=(Path(__file__).parent/'build_neralit.py').read_text(encoding='utf-8')
exec(source.split('specs=')[0])
scene.name='Odysseyus - Neralit Rose Mineral v02'
assets.name='NERALIT - mineral only'
for mat,name,color in zip(crystal,
    ['Neralit - rose crimson','Neralit - pink cleavage','Neralit - wine red'],
    [(.43,.048,.10),(.67,.18,.26),(.22,.018,.045)]):
    mat.name=name;mat.diffuse_color=(*color,1)
    bs=mat.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*color,1)
    bs.inputs['Metallic'].default_value=.16
    bs.inputs['Roughness'].default_value=.27
    bs.inputs['Coat Weight'].default_value=.08
    ramp=next(n for n in mat.node_tree.nodes if n.type=='VALTORGB')
    ramp.color_ramp.elements[0].color=(*(c*.70 for c in color),1)
    ramp.color_ramp.elements[1].color=(*(min(c*1.17,1) for c in color),1)

specs=[('Prismatic_Cluster','PRISMATIC CLUSTER','01 / intergrown rose crystals',(-3.25,1.8)),
       ('Tabular_Fan','TABULAR FAN','02 / thin petal-like blades',(0,1.8)),
       ('Single_Monolith','SINGLE MONOLITH','03 / large asymmetric crystal',(3.25,1.8)),
       ('Radial_Rosette','RADIAL ROSETTE','04 / outward crystal growth',(-3.25,-1.8)),
       ('Broken_Fragments','BROKEN FRAGMENTS','05 / loose mineral pieces',(0,-1.8)),
       ('Branching_Aggregate','BRANCHING AGGREGATE','06 / irregular crystal branches',(3.25,-1.8))]
models=[]
for idx,(name,title,subtitle,pos) in enumerate(specs,1):
    col=make_family(idx,name,subtitle,pos)
    if idx==1:
        for j in range(15):
            a=rng.random()*math.tau;d=rng.uniform(.03,.39)
            shard(col,(math.cos(a)*d,math.sin(a)*d,0),
                  (.5*math.cos(a)*d,.5*math.sin(a)*d,1),rng.uniform(.56,1.4),rng.uniform(.13,.23))
    elif idx==2:
        for j in range(10):
            a=(j-4.5)*.20
            shard(col,(rng.uniform(-.10,.10),rng.uniform(-.12,.12),0),
                  (math.sin(a),rng.uniform(-.27,.27),math.cos(a)),rng.uniform(.95,1.55),rng.uniform(.22,.34),.20)
    elif idx==3:
        shard(col,(0,0,0),(.19,-.10,1),1.83,.44,.79,7)
        shard(col,(-.22,.11,0),(-.20,.07,1),.61,.18,.72)
    elif idx==4:
        for ring,count,length in [(0,7,.68),(1,13,.77),(2,9,.51)]:
            for j in range(count):
                a=j*math.tau/count+rng.uniform(-.16,.16)
                d=[.08,.21,.36][ring]
                direction=(math.cos(a)*[.28,.85,1.3][ring],math.sin(a)*[.28,.85,1.3][ring],1)
                shard(col,(d*math.cos(a),d*math.sin(a),.02),direction,length*rng.uniform(.78,1.15),rng.uniform(.10,.17),.64)
    elif idx==5:
        # Closed mineral chunks only, without host matrix or weathering rind.
        for j,(c,s) in enumerate([((-.44,.20,.30),(.38,.29,.40)),((.40,.16,.23),(.32,.30,.29)),((-.08,-.45,.15),(.32,.21,.18))]):
            ob=stone(col,c,s,crystal[0],2)
            ob.name='Pure Neralit fracture'
            ob.data.materials.append(crystal[1]);ob.data.materials.append(crystal[2])
            for p in ob.data.polygons:p.material_index=rng.choices([0,1,2],[7,2,1])[0]
    else:
        shard(col,(0,0,0),(.08,.02,1),1.33,.19)
        for k in range(7):
            a=k*2.399+.25; z=.18+k*.12
            direction=Vector((math.cos(a)*rng.uniform(.34,.62),math.sin(a)*rng.uniform(.27,.45),rng.uniform(.28,.45)))
            start=Vector((.04,0,z))
            shard(col,start,direction,direction.length,.115-k*.004)
            end=start+direction*.77
            shard(col,end,(direction.x*.45,direction.y*.35,1),rng.uniform(.22,.46),.063)
    bpy.ops.object.select_all(action='DESELECT')
    for ob in col.objects:ob.select_set(True)
    bpy.context.view_layer.objects.active=list(col.objects)[0]
    bpy.ops.object.join();ob=bpy.context.object;ob.name=f'NER_{idx:02d}_{name}'
    minz=min(v.co.z for v in ob.data.vertices)
    for v in ob.data.vertices:v.co.z-=minz
    ob.location=(pos[0],pos[1],.015)
    uv=ob.data.uv_layers.new(name='UVMap')
    for p in ob.data.polygons:
        axis=max(range(3),key=lambda a:abs(p.normal[a]));axes=[a for a in range(3) if a!=axis]
        for li in p.loop_indices:
            co=ob.data.vertices[ob.data.loops[li].vertex_index].co
            uv.data[li].uv=(co[axes[0]],co[axes[1]])
    ob['formation']=title
    ob['design_note']='Rose-red mineral only. Place into game rocks. No host rock, base or crust.'
    ob['purity']='Morphology and color do not assign purity.'
    ob.asset_mark();ob.asset_data.description='Odysseyus | Rose Neralit | '+title
    assert all(m in crystal for m in ob.data.materials)
    models.append(ob)

# Reuse presentation, camera and verification, omitting the specimen trays.
tail=source[source.index('def move_to_studio'):]
start=tail.index('    bpy.ops.mesh.primitive_cylinder_add')
end=tail.index('    text_obj(title',start)
tail=tail[:start]+tail[end:]
tail=tail.replace('GREY-BLUE HYDROTHERMAL MINERAL     -     SIX FORMATIONS','ROSE NERALIT     /     MINERAL ONLY     /     SIX FORMS')
tail=tail.replace('STUDIES   /   01','STUDIES   /   02')
tail=tail.replace('Odysseyus_Neralit_Study_v01.blend','Odysseyus_Neralit_Mineral_v02.blend')
tail=tail.replace('Neralit_Six_Formations.png','Neralit_Rose_Mineral_v02.png')
tail=tail.replace('model_inventory.json','model_inventory_v02.json')
tail=tail.replace("light('Large soft key',(-3,-4,9),2100,7,(.80,.90,1))","light('Large soft key',(-3,-4,9),1700,7,(1,.94,.95))")
tail=tail.replace("light('Cold edge light',(-1,6,7),2400,5,(.63,.81,1))","light('Cold edge light',(-1,6,7),1900,5,(.80,.86,1))")
exec(tail)
