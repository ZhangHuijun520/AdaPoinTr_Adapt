from pathlib import Path
import hashlib
def exact(r):
 p=Path(r['path']);b=p.read_bytes();assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256'];return p
def clean(p):return Path(p)
def resources(*args,**kwargs):return dict(used_MiB=1,free_MiB=24000,rss_bytes=10000000,disk_free_bytes=10*1024**3,output_bytes=0)
