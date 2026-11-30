#!/usr/bin/env python3
"""Non-destructive-by-default Linux file categorization with durable audit events."""
import argparse, fcntl, hashlib, json, os, stat, subprocess, time, uuid
from pathlib import Path

CATEGORIES={'image':'Images','video':'Videos','audio':'Audio','text':'Text','application/pdf':'PDF','application/zip':'Archives','application/gzip':'Archives','application/x-tar':'Archives'}

def category(p):
    mime=subprocess.run(['file','--brief','--mime-type','--',str(p)],check=True,capture_output=True,text=True).stdout.strip()
    return CATEGORIES.get(mime,CATEGORIES.get(mime.split('/')[0],'Other')),mime

def digest(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def syncdir(p):
    fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY)
    try: os.fsync(fd)
    finally: os.close(fd)

def record(f,event):
    f.write(json.dumps({'time_ns':time.time_ns(),**event})+'\n'); f.flush(); os.fsync(f.fileno())

def organize(root,apply=False):
    if not root.is_dir(): raise ValueError('Root must be a directory')
    if not apply: return [dict(source=p.name,category=category(p)[0]) for p in sorted(root.iterdir()) if not p.name.startswith('.') and stat.S_ISREG(p.lstat().st_mode)]
    if root.stat().st_uid!=os.getuid() or root.stat().st_mode & 0o022: raise ValueError('Root must be owned by you and not group/world writable')
    flags=os.O_WRONLY|os.O_CREAT|os.O_APPEND|os.O_NOFOLLOW|os.O_NONBLOCK
    fd=os.open(root/'.fileops-audit.jsonl',flags,0o600)
    with os.fdopen(fd,'a') as journal:
        if not stat.S_ISREG(os.fstat(journal.fileno()).st_mode): raise ValueError('Audit path must be regular')
        fcntl.flock(journal,fcntl.LOCK_EX); syncdir(root)
        results=[]
        for src in sorted(root.iterdir()):
            if src.name.startswith('.') or not stat.S_ISREG(src.lstat().st_mode): continue
            cat,mime=category(src); folder=root/cat; folder.mkdir(mode=0o700,exist_ok=True)
            if folder.is_symlink() or not folder.is_dir() or folder.stat().st_uid!=os.getuid() or folder.stat().st_mode & 0o022: raise ValueError(f'Unsafe category directory: {folder}')
            checksum=digest(src); s=src.stat(); dest=folder/src.name
            if dest.exists() or dest.is_symlink(): dest=folder/(src.stem+'-'+uuid.uuid4().hex+src.suffix)
            event={'id':uuid.uuid4().hex,'source':src.name,'destination':str(dest.relative_to(root)),'mime':mime,'sha256':checksum,'bytes':s.st_size}
            record(journal,{**event,'state':'planned'})
            os.link(src,dest,follow_symlinks=False); syncdir(folder); syncdir(root)
            if not stat.S_ISREG(dest.lstat().st_mode) or not os.path.samestat(src.stat(),dest.stat()) or digest(dest)!=checksum: raise RuntimeError('File changed; both paths retained for inspection')
            src.unlink(); syncdir(root); record(journal,{**event,'state':'completed'}); results.append(event)
        return results

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('directory',type=Path); p.add_argument('--apply',action='store_true'); a=p.parse_args()
    try: print(json.dumps(organize(a.directory.resolve(),a.apply),indent=2))
    except (OSError,ValueError,RuntimeError,subprocess.CalledProcessError) as e: p.exit(1,f'error: {e}\n')
if __name__=='__main__': main()
