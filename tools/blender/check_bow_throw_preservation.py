"""Verify saved bow/throw candidate preservation against retained original sources."""
import hashlib,json,sys
from pathlib import Path
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
import build_bow_throw_family as BUILD
import build_ranged_animation_study as RANGED

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def flat(matrix):return [round(v,8) for row in matrix for v in row]
def normalize(value):
    if isinstance(value,(str,int,float,bool)) or value is None:return value
    try:return list(value)
    except TypeError:return str(value)
def material_signature(material):
    nodes=[]
    if material.use_nodes:
        for node in material.node_tree.nodes:
            inputs={socket.name:normalize(socket.default_value) for socket in node.inputs if hasattr(socket,'default_value')}
            nodes.append({'name':node.name,'type':node.type,'inputs':inputs})
    return {'diffuse_color':list(material.diffuse_color),'use_nodes':material.use_nodes,'nodes':nodes}
def environment():
    scene=bpy.context.scene;camera=scene.camera
    lights={o.name:{'matrix':flat(o.matrix_world),'type':o.data.type,'energy':o.data.energy,'color':list(o.data.color)}
            for o in bpy.data.objects if o.type=='LIGHT'}
    return {'camera':{'matrix':flat(camera.matrix_world),'type':camera.data.type,'ortho_scale':camera.data.ortho_scale,
                      'lens':camera.data.lens,'shift_x':camera.data.shift_x,'shift_y':camera.data.shift_y},
            'lights':lights,'resolution':[scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage],
            'materials':{m.name:material_signature(m) for m in bpy.data.materials}}
results={}
for unit in BUILD.SPEED:
    for faction in ['player','enemy']:
        key=unit+('-enemy' if faction=='enemy' else '')
        directory=BUILD.STAGE/key;baseline=directory/'baseline'/f'unit-{key}.blend'
        source=directory/f'unit-{key}.blend'
        model=json.loads((directory/'model-check.json').read_text())
        bpy.ops.wm.open_mainfile(filepath=str(baseline))
        before=environment()
        original={name:RANGED.mesh_contract(bpy.data.objects[name]) for name in model['body_mesh_contracts']}
        assert original==model['body_mesh_contracts'],('baseline contracts',key)
        bpy.ops.wm.open_mainfile(filepath=str(source))
        after=environment()
        assert before==after,('camera, material or lighting change',key)
        staged={name:RANGED.mesh_contract(bpy.data.objects[name]) for name in model['body_mesh_contracts']}
        assert staged==original,('preserved geometry',key)
        scene=bpy.context.scene;actions=json.loads(scene['animation_study_actions'])
        assert set(actions)=={'walk','attack'} and set(actions['walk'])==set(actions['attack'])
        for clip,mapping in actions.items():
            for object_name,action_name in mapping.items():
                assert bpy.data.objects.get(object_name) and bpy.data.actions.get(action_name),(key,clip,object_name)
        assert json.loads(scene['animation_study_gait'])==model['gait']
        results[key]={'passed':True,'preserved_meshes':len(staged),'preserved_materials':len(before['materials']),
            'camera_lighting_resolution_unchanged':True,'action_mapping_valid':True,'gait_matches_saved_scene':True,
            'baseline_sha256':digest(baseline),'candidate_sha256':digest(source)}
BUILD.ART['write_json_atomic'](BUILD.STAGE/'preservation-check.json',results)
print(json.dumps(results,indent=2))
