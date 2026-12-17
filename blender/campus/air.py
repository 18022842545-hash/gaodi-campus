"""Single-scattering visibility approximation on the primary ray."""
import bpy
for material in bpy.data.materials:
 if not material.node_tree or not material.users:continue
 n=material.node_tree.nodes;wire=material.node_tree.links.new
 out=next((i for i in n if i.type=='OUTPUT_MATERIAL' and i.is_active_output),None)
 if out is None or not out.inputs[0].is_linked:continue
 surface=out.inputs[0].links[0].from_socket
 camera=n.new('ShaderNodeCameraData')
 coord=n.new('ShaderNodeNewGeometry')
 split=n.new('ShaderNodeSeparateXYZ');wire(coord.outputs['Position'],split.inputs[0])
 dist=n.new('ShaderNodeMapRange')
 wire(camera.outputs['View Distance'],dist.inputs[0])
 for i,val in enumerate((115,1725,0.,.061)):dist.inputs[i+1].default_value=val
 # Keep the architectural footprint crisp. More pronounced haze beyond the grounds.
 def op(a,b,mode):
  z=n.new('ShaderNodeMath');z.operation=mode
  for i,x in enumerate((a,b)):
   if type(x) in (int,float):z.inputs[i].default_value=x
   else:wire(x,z.inputs[i])
  return z.outputs[0]
 def border(axis,q):
  diff=op(op(axis,0,'ABSOLUTE'),q,'SUBTRACT')
  return op(op(diff,0,'MAXIMUM'),.00099,'MULTIPLY')
 extra=op(border(split.outputs[0],469),border(split.outputs[1],205),'MAXIMUM')
 f=op(op(op(extra,.36,'MINIMUM'),dist.outputs[0],'ADD'),n.new('ShaderNodeLightPath').outputs['Is Camera Ray'],'MULTIPLY')
 air=n.new('ShaderNodeEmission');air.inputs[0].default_value=(.85,1.031,1.243,1)
 mix=n.new('ShaderNodeMixShader');wire(f,mix.inputs[0]);wire(surface,mix.inputs[1]);wire(air.outputs[0],mix.inputs[2]);wire(mix.outputs[0],out.inputs[0])
