"""Offline release build and verification. Python 3.11+; fail closed on inputs.
Run from any directory: python qualify.py SOURCE_DIR SETUPTOOLS_WHEEL OUTPUT_DIR
No publication, no network downloads, no real business data.
"""
import argparse, base64, csv, hashlib, io, os, shutil, subprocess, sys, tempfile, venv, zipfile
from email.parser import BytesParser
from pathlib import Path, PurePosixPath

VER='0.1.0'
BACKEND='setuptools-84.2.1-py3-none-any.whl'
BACKEND_SHA='ca140b45d5325a9478f880e351484f62fef15f336462e449ca0c03c873d589c2'
DIST=f'qiujing_claim_matrix-{VER}'
# Floors verified on 2026-12-10, not a substitute for later advisory checks.
FLOORS={11:18,12:16,13:18,14:11}

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(cond,msg):
    if not cond: raise RuntimeError(msg)
def python_for(d):return d/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
def run(args, cwd, log):
    args=[str(a) for a in args]
    with log.open('a',encoding='utf-8') as f:
        f.write('\n$ '+repr(args)+'\n'); f.flush()
        result=subprocess.run(args,cwd=cwd,stdout=f,stderr=subprocess.STDOUT,check=False,env={**os.environ,'PIP_NO_INDEX':'1','PIP_DISABLE_PIP_VERSION_CHECK':'1','PYTHONPATH':'','PYTHONNOUSERSITE':'1','PYTHONIOENCODING':'utf-8'})
    require(result.returncode==0,f'Command exited {result.returncode}; see {log}')
def members(src):
    out=[]
    for line in (src/'manifest.sha256').read_text(encoding='utf-8').splitlines():
        h, name=line.split('  ',1); p=PurePosixPath(name)
        require(not p.is_absolute() and '..' not in p.parts and '\\' not in name,'Unsafe manifest path')
        f=src/Path(*p.parts)
        require(f.is_file() and not f.is_symlink() and sha(f)==h,f'Missing or changed source: {name}')
        require(not any(x.is_symlink() for x in f.parents if x!=src.parent),'Symlinked path')
        out.append((f,Path(*p.parts)))
    require(len(out)==len(set(x[1] for x in out)),'Duplicate manifest entry')
    require(len(out)>20,'Incomplete manifest')
    require(all(x[1].as_posix().isascii() for x in out),'Non-ASCII manifest path')
    require(all(not any(part.startswith('.') and part not in ('.github','.gitignore','.gitattributes') for part in x[1].parts) for x in out),'Unexpected hidden source path')
    return out

def verify_wheel(wheel,src):
    prefix=DIST+'.dist-info/'
    with zipfile.ZipFile(wheel) as z:
        names=z.namelist();require(len(names)==len(set(names)),'Duplicate wheel member')
        runtime_names=('__init__.py','__main__.py','cli.py','demo.json','editor.py','engine.py','reference.py','ui.en.html','ui.html','ui.py','workspace.py','xlsx.py')
        code={'claim_matrix/'+n:src/'src/claim_matrix'/n for n in runtime_names}
        licenses={prefix+'licenses/'+str(p.relative_to(src)).replace(os.sep,'/'):p for p in [src/'LICENSE',src/'LICENSING.md',src/'NOTICE',*(src/'LICENSES').glob('*')] if p.is_file()}
        expected=set(code)|set(licenses)|{prefix+x for x in ['METADATA','WHEEL','RECORD','entry_points.txt']}
        allowed=expected|{prefix+'top_level.txt'}
        require(expected<=set(names)<=allowed,'Unexpected or missing wheel members: '+str(set(names)^expected))
        for n,p in {**code,**licenses}.items():require(z.read(n)==p.read_bytes(),'Source/packaged file mismatch: '+n)
        m=BytesParser().parsebytes(z.read(prefix+'METADATA'));require(m['Name']=='qiujing-claim-matrix' and m['Version']==VER,'Version/name mismatch');require(not m.get_all('Requires-Dist'),'Unexpected runtime dependency');require(m['License-Expression']=='Apache-2.0 AND CC0-1.0 AND CC-BY-4.0','License mismatch')
        require(b'claim-matrix = claim_matrix.cli:main' in z.read(prefix+'entry_points.txt'),'CLI mismatch')
        rows=list(csv.reader(io.StringIO(z.read(prefix+'RECORD').decode('utf-8'))));require(len(rows)==len(names) and set(r[0] for r in rows)==set(names),'RECORD membership mismatch')
        for n,h,s in rows:
            if n==prefix+'RECORD':require(not h and not s,'Invalid RECORD self entry');continue
            b=z.read(n);actual='sha256='+base64.urlsafe_b64encode(hashlib.sha256(b).digest()).decode().rstrip('=');require(h==actual and int(s)==len(b),'RECORD hash/size mismatch: '+n)
    return sha(wheel)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('backend',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    src=a.source.resolve();backend=a.backend.resolve();out=a.output.resolve()
    vi=sys.version_info
    require(vi.major==3 and vi.minor in FLOORS and vi.micro>=FLOORS[vi.minor] and vi.releaselevel=='final','Python security baseline not met; install a current patched Python first.')
    require(backend.name==BACKEND and backend.is_file() and sha(backend)==BACKEND_SHA,'Official backend wheel name/hash mismatch')
    require(not out.exists() and out!=src and src not in out.parents,'Output must be new and outside the source directory')
    entries=members(src);out.mkdir(parents=True);log=out/'qualification.log'
    log.write_text(f'Python {sys.version}\nBackend SHA256: {BACKEND_SHA}\nSource files: {len(entries)}\n',encoding='utf-8')
    with tempfile.TemporaryDirectory(prefix='cm-qualify-') as tmp:
        t=Path(tmp);clean=t/'source';clean.mkdir()
        for f,r in entries:
            dest=clean/r;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,dest)
        builder=t/'build-env';venv.EnvBuilder(with_pip=True).create(builder);bp=python_for(builder)
        run([bp,'-m','pip','install','--no-index','--no-deps',backend],clean,log)
        run([bp,'-c','import setuptools; assert setuptools.__version__=="84.2.1"; print(setuptools.__version__)'],clean,log)
        run([bp,'-m','pip','wheel','--no-build-isolation','--no-deps','--no-index','--wheel-dir',out,clean],clean,log)
        wheel=out/(DIST+'-py3-none-any.whl');digest=verify_wheel(wheel,clean)
        installed=t/'install-env';venv.EnvBuilder(with_pip=True).create(installed);ip=python_for(installed)
        run([ip,'-m','pip','install','--no-index','--no-deps',wheel],clean,log)
        run([ip,'-m','pip','check'],clean,log)
        run([ip,'-c',f'import claim_matrix; assert claim_matrix.__version__=="{VER}"; print(claim_matrix.__file__)'],clean,log)
        run([ip,'-m','unittest','discover','-s','tests','-v'],clean,log)
        run([ip,'baseline/validate_claim_matrix.py'],clean,log)
        (out/'SHA256SUMS').write_text(f'{digest}  {wheel.name}\n',encoding='utf-8')
        (out/'LOCAL-QUALIFICATION.txt').write_text('Local build/install and automated tests passed. Not a public-release approval. Browser/real-case/other platforms/security/name/rights/authorization gates remain independent.\n',encoding='utf-8')
    print('Local qualification passed. See',out)

if __name__=='__main__':
    try:main()
    except Exception as e:print('QUALIFICATION BLOCKED:',e,file=sys.stderr);sys.exit(1)
