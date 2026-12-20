import bpy, bmesh, json
result={'file':bpy.data.filepath,'scene':bpy.context.scene.name,'scenes':[(s.name,len(s.objects)) for s in bpy.data.scenes],'objects':[]}
for o in bpy.context.scene.objects:
    if o.type!='MESH': continue
    bm=bmesh.new(); bm.from_mesh(o.data)
    result['objects'].append({'name':o.name,'location':list(o.location),'dimensions':list(o.dimensions),'boundary_edges':sum(e.is_boundary for e in bm.edges),'flipped_adjacencies':sum(e.is_manifold and not e.is_contiguous for e in bm.edges),'modifiers':[(m.name,m.type) for m in o.modifiers]})
    bm.free()
print('AUDIT_JSON:'+json.dumps(result))
