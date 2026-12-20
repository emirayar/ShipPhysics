import bpy
g=bpy.data.node_groups.new('Test','GeometryNodeTree')
g.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
g.interface.new_socket(name='Viewport Scatter',in_out='INPUT',socket_type='NodeSocketFloat')
g.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
o=bpy.context.active_object;m=o.modifiers.new('Test','NODES');m.node_group=g
print('PROPERTIES',[(p.identifier,p.type) for p in m.properties.bl_rna.properties])
print('DIR',dir(m.properties))
print('INPUTS',[(p.identifier,p.type) for p in m.properties.inputs.bl_rna.properties])
print('INPUTDIR',dir(m.properties.inputs))
for p in m.properties.inputs.bl_rna.properties:
 try:
  v=getattr(m.properties.inputs,p.identifier);print(p.identifier,repr(v));print('SUB',dir(v))
 except:pass
for p in m.properties.bl_rna.properties:
 try:print(p.identifier,repr(getattr(m.properties,p.identifier)))
 except:pass
