"""Check repeat geometry directly from the two saved meshes, with CUDA hidden."""
import hashlib,json
from pathlib import Path
import numpy as np
import open3d as o3d

root=Path('/home/jovyan/pv_scale_sap/g1_geometry_q_v1')
summary=json.loads((root/'completion.json').read_bytes())
out=[]
for name,cell in zip(('01_old_shell_8192','25_old_shell_8192'),(summary['cases'][0],summary['cases'][-1])):
 p=root/name/'res_128/vis/mesh/1000.ply'
 h=hashlib.sha256(p.read_bytes()).hexdigest()
 assert h==cell['levels'][-1]['mesh_sha256']
 mesh=o3d.io.read_triangle_mesh(str(p),enable_post_processing=False)
 v,f=np.asarray(mesh.vertices),np.asarray(mesh.triangles)
 duplicates=len(v)-len(np.unique(v,axis=0))
 first_failure='DUPLICATE_VERTICES' if duplicates else ('SELF_INTERSECTION' if mesh.is_self_intersecting() else None)
 rec=json.loads((root/name/'geometry.json').read_bytes())
 assert first_failure==rec['reason'] and len(v)==rec['evidence']['vertices'] and len(f)==rec['evidence']['triangles']
 out.append(dict(cell=name,sha256=h,vertices=len(v),triangles=len(f),duplicate_excess_rows=duplicates,first_failure=first_failure))
print(json.dumps(dict(status='PASS',open3d=o3d.__version__,meshes=out),separators=(',',':')))
