"""Reopen archived and authored sources, and compare geometry/material/binding and camera contracts."""
import hashlib,json,sys
from pathlib import Path
import bpy
sys.path.insert(0,str(Path(__file__).parent))
import build_machine_family_two as BUILD
C=BUILD.COMMON
STAGE=BUILD.STAGE
report={'passed':True,'units':{},'scope':'Read-only Blender comparison of the archived original and the authored candidate; intentional animation changes and bow curve drivers are separate from preserved mesh geometry.'}
def camera(scene):
 o=scene.camera
 return {'name':o.name,'type':o.data.type,'lens':o.data.lens,'ortho_scale':o.data.ortho_scale,'sensor_width':o.data.sensor_width,'shift_x':o.data.shift_x,'shift_y':o.data.shift_y,'matrix_world':[[float(v) for v in row] for row in o.matrix_world],'resolution':[scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage]}
for key in ['ballista','ballista-enemy','mech','mech-enemy']:
 d=STAGE/key;source=d/f'unit-{key}.blend';baseline=d/'baseline'/source.name
 hashes={str(p):C.digest(p) for p in [source,baseline]}
 before={}
 for title,p in [('baseline',baseline),('candidate',source)]:
  bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;s.frame_set(1 if title=='baseline' else 0);bpy.context.view_layer.update()
  before[title]={'meshes':{o.name:C.mesh_contract(o) for o in bpy.data.objects if o.type=='MESH'},'camera':camera(s),'curve_topology':{o.name:[(c.type,len(c.bezier_points),len(c.points)) for c in o.data.splines] for o in bpy.data.objects if o.type=='CURVE'}}
 assert before['baseline']['meshes']==before['candidate']['meshes'],key+' mesh/material/binding mutation'
 assert before['baseline']['camera']==before['candidate']['camera'],key+' camera mutation'
 assert before['baseline']['curve_topology']==before['candidate']['curve_topology'],key+' curve topology mutation'
 assert all(C.digest(Path(p))==h for p,h in hashes.items())
 report['units'][key]={'passed':True,'meshes_preserved':len(before['candidate']['meshes']),'mesh_topology_material_bindings_equal':True,'curve_topology_equal':True,'camera_equal':True,'camera':before['candidate']['camera'],'read_only_hashes':hashes,'intentional_changes':'Object walk/attack actions, wheel/leg/weapon pose, and physical muzzle binding; Ballista curve coordinates are driven by its animated nock with fixed limb/string lengths.'}
C.write_json(STAGE/'source-preservation.json',report)
print('MACHINE_FAMILY2_PRESERVATION',json.dumps({k:v['meshes_preserved'] for k,v in report['units'].items()}),flush=True)
