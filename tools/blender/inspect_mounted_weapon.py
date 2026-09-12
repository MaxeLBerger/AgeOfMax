import bpy,sys,json
from pathlib import Path
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
import build_animation_study as B
root=Path(__file__).resolve().parents[2]
for unit in ['knight','cavalry','dino-rider']:
 bpy.ops.wm.open_mainfile(filepath=str(root/f'art/blender/unit-{unit}.blend'),load_ui=False)
 scene=bpy.context.scene;scene.frame_set(1);rig=next(o for o in bpy.data.objects if o.type=='ARMATURE')
 for o in bpy.data.objects:o.animation_data_clear()
 for p in rig.pose.bones:p.matrix_basis=Matrix.Identity(4)
 bpy.context.view_layer.update();inv=rig.matrix_world.inverted()
 print('RIG',unit,repr([list(r) for r in rig.matrix_world]))
 for name in ['Long ash spear','Spear socket','Knapped spearhead','Carved club handle','Club leather binding','Club leather binding.001','Stone warclub head']:
  o=bpy.data.objects.get(name)
  if not o:continue
  pts=[inv@p for p in B.world_vertices(o)];axis=Vector((.16,-.005,.7) if unit=='dino-rider' else (1.1,0,.65)).normalized();grip=Vector((.34,-.345,1.15) if unit=='dino-rider' else (.40,-.35,1.31))
  print(name,json.dumps({'center':list(sum(pts,Vector())/len(pts)),'axis_extent':[min((p-grip).dot(axis) for p in pts),max((p-grip).dot(axis) for p in pts)],'object_matrix':[list(r) for r in inv@o.matrix_world]}))
