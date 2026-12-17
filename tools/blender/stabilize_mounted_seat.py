import sys
from pathlib import Path
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
import build_mounted_animation_study as B
for unit in B.SPEED:
 path=B.STAGE/unit/f'unit-{unit}.blend'
 bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
 rig=next(o for o in bpy.data.objects if o.type=='ARMATURE')
 B.ART['set_group'](bpy.data.objects['Shaped pelvis'],rig,'root')
 B.ART['save_scene'](path)
print('MOUNTED_SEAT_STABILIZED')
