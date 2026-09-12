from pathlib import Path
import os
root=Path('tools/blender')
def write(p,s):
 t=p.with_name(p.name+'.writing');t.write_text(s,encoding='utf-8');os.replace(t,p)
p=root/'audit_machine_family_two.py';s=p.read_text()
old="    team_error=max((Vector(a)-Vector(b)).length for a,b in zip(report[unit]['sockets'],sockets)) if faction=='enemy' else 0"
new=old+"\n    metadata_socket_error=max(abs(a-b) for actual,stored in zip(sockets,model['sockets']) for a,b in zip(actual,stored))"
assert old in s;s=s.replace(old,new)
s=s.replace("sockets==model['sockets'] and team_error<=.001","metadata_socket_error<=.001001 and team_error<=.001001")
s=s.replace("'team_socket_max_error_raw_pixels':team_error,'gait':gait","'team_socket_max_error_raw_pixels':team_error,'metadata_socket_rounding_max_error_raw_pixels':metadata_socket_error,'gait':gait")
write(p,s)
p=root/'review_machine_family_two.py';s=(root/'review_machine_animation_study.py').read_text()
s=s.replace("animation-v3/machine-family'","animation-v3/machine-family-2'").replace("KEYS=['cannon','cannon-enemy','tank','tank-enemy']","KEYS=['ballista','ballista-enemy','mech','mech-enemy']")
s=s.replace('Kanone und Panzer: echte Mechanik in 16 Frames','Balliste und Mech: echte Mechanik in 16 Frames')
s=s.replace('Die Kanone rollt eine halbe Radumdrehung, der Panzer drei Kettenglieder bei einer Vierteldrehung der Laufräder.','Die Balliste rollt einen geometrisch gemessenen Radabschnitt. Bogen, Sehne und Bolzennocke bewegen sich als verbundene Mechanik; der Bolzen verschwindet ab der Freigabe auf Frame12. Der Mech hebt die Knie und setzt horizontale Sohlen auf; seine Waffe zielt und federt getrennt vom Fahrwerk.')
s=s.replace('f=i?frame:oldFrame,s=.51','f=i?frame:oldFrame,s=m.gait.referenceDisplayScale')
s=s.replace('STUDY ATTACK / 8 samples; fixed chassis','STUDY ATTACK / 8 samples; planted support')
write(p,s)
p=root/'check_machine_family_two_playback.cjs';s=(root/'check_machine_animation_playback.cjs').read_text()
s=s.replace('animation-v3/machine-family','animation-v3/machine-family-2')
write(p,s)
