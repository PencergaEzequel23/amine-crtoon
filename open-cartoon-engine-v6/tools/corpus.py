#!/usr/bin/env python3
"""Explicit, read-only source acquisition. No installer, model API or dependency execution."""
import argparse, hashlib, json, os, re, shutil, subprocess, tempfile
from datetime import datetime, timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
EXT=set('md rst txt adoc org tex py pyx pyi c cc cpp cxx h hh hpp hxx cs rs go java js jsx ts tsx m mm lua sh bash ps1 bat cmake glsl vert frag geom comp hlsl shader wgsl metal osl usda mtlx json toml ini cfg yaml yml xml svg html css sql f90 bvh sfg sif'.split())
NAMES={'makefile','cmakelists.txt','dockerfile','meson.build','sconstruct','sconscript'}
SKIP={'.git','.github','node_modules','__pycache__','build','dist','.venv','vendor','thirdparty','third_party','third-party','extern','external','dependencies','testdata','fixtures'}
REPO=re.compile(r'https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/?\Z')
MIB=1024**2

def license_name(path):
    return path.name.lower().split('.')[0] in {'license','licence','copying','copyright','notice','notices','authors','credits','patents','thirdpartylicenses'} or path.name.lower().startswith(('license-','copying-','notice-'))

def file_candidates(src):
    for cur,dirs,files in os.walk(src,followlinks=False):
        dirs[:]=sorted(d for d in dirs if d.lower() not in SKIP and not (Path(cur)/d).is_symlink())
        for name in sorted(files):
            p=Path(cur)/name
            if p.is_symlink() or not p.is_file(): continue
            if license_name(p) or p.suffix.lower().lstrip('.') in EXT or name.lower() in NAMES: yield p

def text_bytes(p,limit):
    try:
        if p.stat().st_size>limit: return None
        b=p.read_bytes()
        if len(b)>limit or b'\0' in b or b.startswith(b'version https://git-lfs.github.com/spec/v1'): return None
        b.decode('utf-8-sig')
        return b
    except (OSError,UnicodeError): return None

def copy_text(src,dest,limit,max_file=2*MIB):
    """Keep original bytes, prioritized license notices, not vendored/binary payloads."""
    items=sorted(file_candidates(src),key=lambda p:(not license_name(p),p.suffix.lower() not in {'.md','.rst','.txt'},len(p.relative_to(src).parts),str(p)))
    root_license=[p for p in items if p.parent==src and license_name(p) and text_bytes(p,max_file)]
    if not root_license: raise ValueError('No readable root license/notice found; manual review required')
    records=[]; used=0; skipped=0
    for p in items:
        b=text_bytes(p,max_file)
        if b is None or used+len(b)>limit: skipped+=1; continue
        rel=p.relative_to(src); target=dest/rel
        target.parent.mkdir(parents=True,exist_ok=True); target.write_bytes(b)
        records.append({'path':rel.as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}); used+=len(b)
    if not any(r['path'] in {p.name for p in root_license} for r in records): raise ValueError('Budget too small to preserve root notice')
    return records,used,skipped

def git_env():
    env=os.environ.copy()
    env.update(GIT_TERMINAL_PROMPT='0',GIT_LFS_SKIP_SMUDGE='1',GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull,GIT_NO_REPLACE_OBJECTS='1')
    return env

def clone(url,dest,timeout):
    if not REPO.fullmatch(url): raise ValueError('Only catalog HTTPS GitHub repository URLs allowed')
    cmd=['git','-c','core.hooksPath='+os.devnull,'-c','protocol.file.allow=never','-c','protocol.ext.allow=never','clone','--depth','1','--no-tags','--single-branch','--no-recurse-submodules','--',url,str(dest)]
    subprocess.run(cmd,check=True,timeout=timeout,env=git_env())
    return subprocess.check_output(['git','-C',str(dest),'rev-parse','HEAD'],text=True,timeout=30,env=git_env()).strip()

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output',type=Path,default=ROOT/'corpus')
    ap.add_argument('--text-budget-mib',type=int,default=1024,help='maximum retained source bytes, not download/storage/index size')
    ap.add_argument('--per-repo-mib',type=int,default=160)
    ap.add_argument('--max-file-mib',type=int,default=2)
    ap.add_argument('--timeout',type=int,default=1200)
    ap.add_argument('--repo',action='append',default=[],help='explicit catalog ID (repeatable); non-core requires --allow-manual')
    ap.add_argument('--allow-manual',action='store_true',help='after reviewing licensing, allow explicitly selected non-core repositories')
    ap.add_argument('--execute',action='store_true',help='actually clone; otherwise dry run')
    a=ap.parse_args()
    if min(a.text_budget_mib,a.per_repo_mib,a.max_file_mib,a.timeout)<1: ap.error('positive budgets and timeout required')
    catalog=json.loads((ROOT/'research/catalog.json').read_text(encoding='utf8'))
    known={r['id']:r for r in catalog}
    if any(i not in known for i in a.repo): ap.error('unknown repository ID')
    selected=[known[i] for i in dict.fromkeys(a.repo)] if a.repo else [r for r in catalog if r['collect']]
    if any(not r['repo'] or (not r['collect'] and not a.allow_manual) for r in selected): ap.error('manual repo needs explicit --repo and --allow-manual; web pages cannot be cloned')
    for r in selected: print(r['id'],r['name'],r['url'])
    print(f'{len(selected)} repositories; retained text cap {a.text_budget_mib} MiB. Clones and database can require more disk space. Inspect all licenses before reuse.')
    if not a.execute: print('Dry run only. Add --execute to acquire sources.');return
    if not shutil.which('git'): ap.error('Git not found')
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
    if out==ROOT or out in ROOT.parents or (out/'SKILL.md').exists(): ap.error('choose a dedicated corpus directory')
    ledger=out/'manifest.jsonl'; previous=[json.loads(x) for x in ledger.read_text(encoding='utf8').splitlines() if x.strip()] if ledger.exists() else []
    completed={r['id'] for r in previous if r['status']=='ok'}
    total=sum(r.get('text_bytes',0) for r in previous if r['status']=='ok')
    for r in selected:
        if r['id'] in completed: print('Already collected:',r['id']);continue
        remaining=a.text_budget_mib*MIB-total
        if remaining<=0: break
        if shutil.disk_usage(out).free<max(512*MIB,remaining): print('Insufficient free disk for source acquisition');break
        record={k:r[k] for k in ('id','name','url','license_note')};record['acquired_utc']=datetime.now(timezone.utc).isoformat()
        dest=out/r['id']; staging=out/(r['id']+'.partial')
        if dest.exists() or staging.exists(): print('Existing unmanaged directory, skipping:',dest);continue
        try:
            with tempfile.TemporaryDirectory(prefix='oce-clone-',dir=out) as temp:
                src=Path(temp)/'source';commit=clone(r['url'],src,a.timeout)
                records,size,skipped=copy_text(src,staging,min(remaining,a.per_repo_mib*MIB),a.max_file_mib*MIB)
                staging.rename(dest)
            record.update(status='ok',commit=commit,text_bytes=size,files=records,skipped=skipped);total+=size
        except (OSError,ValueError,subprocess.SubprocessError) as e:
            shutil.rmtree(staging,ignore_errors=True);record.update(status='failed',error=str(e));print('FAILED',r['name'],e)
        with ledger.open('a',encoding='utf8') as f: f.write(json.dumps(record,ensure_ascii=False)+'\n')
    print(f'Retained {total:,} bytes; no padding added. Build the local search index next.')
if __name__=='__main__':main()
