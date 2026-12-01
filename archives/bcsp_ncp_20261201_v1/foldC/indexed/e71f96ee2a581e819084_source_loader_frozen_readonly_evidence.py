"""Hash-bound source-only project imports; environment/binary loaders are unchanged."""
import hashlib
import importlib.abc
import importlib.machinery
import importlib.util
import os
from pathlib import Path
import sys

def need(v,s):
 if not v:raise ValueError(s)

def key(p):return os.path.normcase(os.path.abspath(os.fspath(p)))

class VerifiedSourceLoader(importlib.machinery.SourceFileLoader):
 def __init__(self,policy,name,path):
  super().__init__(name,str(path));self.policy=policy
 def get_code(self,fullname):
  need(fullname==self.name,'source-only module name changed')
  raw=self.policy.read(self.path)
  result=compile(raw,self.path,'exec',dont_inherit=True)
  self.policy.compiled_paths.add(key(self.path))
  return result
 def get_source(self,fullname):
  need(fullname==self.name,'source-only module name changed')
  return importlib.util.decode_source(self.policy.read(self.path))

class BoundProjectFinder(importlib.abc.MetaPathFinder):
 def __init__(self,policy):self.policy=policy
 def find_spec(self,fullname,path=None,target=None):
  # Existing finite project finders run first when inserted ahead of this finder.
  spec=importlib.machinery.PathFinder.find_spec(fullname,path,target)
  if spec is None or not spec.origin or spec.origin in ('built-in','frozen'):return None
  origin=key(spec.origin)
  if not self.policy.in_project(origin):return None
  suffix=Path(origin).suffix.lower()
  need(suffix not in ('.pyc','.pyo'),'cached-only project module denied '+fullname)
  if suffix!='.py':return None  # Existing binary extension backend contract is unchanged.
  need(origin in self.policy.records,'unbound project Python source '+origin)
  spec.loader=VerifiedSourceLoader(self.policy,fullname,spec.origin)
  return spec

class SourceOnlyPolicy:
 def __init__(self,q):
  self.root=key(q['parent']['project']);self.records={};self.compiled_paths=set();self.read_paths=set();self.finder=None
  def walk(x):
   if isinstance(x,dict):
    if all(k in x for k in ('path','bytes','sha256')):
     p=x['path']
     if isinstance(p,str) and Path(p).is_absolute() and self.in_project(key(p)) and Path(p).suffix=='.py':
      need('__pycache__' not in Path(p).parts and '..' not in Path(p).parts,'invalid frozen Python path')
      r={k:x[k] for k in ('path','bytes','sha256')};k=key(p)
      need(type(r['bytes']) is int and r['bytes']>0 and len(r['sha256'])==64,'invalid source binding')
      need(k not in self.records or self.records[k]==r,'conflicting source binding')
      self.records[k]=r
    else:
     for v in x.values():walk(v)
   elif isinstance(x,list):
    for v in x:walk(v)
  walk(q);need(self.records,'no frozen project Python sources')
 def in_project(self,p):return p==self.root or p.startswith(self.root+os.sep)
 def read(self,p):
  p=Path(p);k=key(p);need(k in self.records,'unbound source-only read '+str(p))
  need(p.is_absolute() and '..' not in p.parts and not any(x.is_symlink() for x in (p,*p.parents)),'linked/noncanonical source path')
  s=p.stat();r=self.records[k];need(p.is_file() and s.st_size==r['bytes'],'source-only size mismatch')
  raw=p.read_bytes();need(len(raw)==r['bytes'] and hashlib.sha256(raw).hexdigest()==r['sha256'],'source-only SHA256 mismatch')
  t=p.stat();need((s.st_ino,s.st_size,s.st_mtime_ns)==(t.st_ino,t.st_size,t.st_mtime_ns),'source changed while reading')
  self.read_paths.add(k);return raw
 def load(self,name,path):
  need(key(path) in self.records,'unbound explicit source load '+str(path))
  loader=VerifiedSourceLoader(self,name,path)
  spec=importlib.util.spec_from_file_location(name,str(path),loader=loader)
  need(spec is not None,'source-only module spec')
  module=importlib.util.module_from_spec(spec);sys.modules[name]=module;loader.exec_module(module)
  return module
 def install(self):
  need(self.finder is None,'source-only policy already installed')
  self.finder=BoundProjectFinder(self)
  ix=next((i for i,x in enumerate(sys.meta_path) if x is importlib.machinery.PathFinder),len(sys.meta_path))
  sys.meta_path.insert(ix,self.finder);return self
 def close(self):
  if self.finder is not None and self.finder in sys.meta_path:sys.meta_path.remove(self.finder)
  self.finder=None
 def summary(self):
  return dict(bound_python_sources=len(self.records),compiled_sources=sorted(self.compiled_paths),verified_source_reads=sorted(self.read_paths),bytecode_permissions_added=False,environment_or_binary_loaders_modified=False)

def install(q):return SourceOnlyPolicy(q).install()
