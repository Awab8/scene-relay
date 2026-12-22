"""Scene Relay. Offline VaM inspection, scene comparison and verified staging."""
from __future__ import annotations
import sys, os, json, re, time, hashlib, zipfile, stat, shutil, datetime, collections
from pathlib import Path
from varindex import Catalog
import scenecompare

DEFAULTS = []
MAX_SCENE = 64 * 1024 * 1024
UID = re.compile(r"""(?:^|["'|;<>\n\t])([^/:\\."'|;<>\n\t]{1,100}\.[^/:\\."'|;<>\n\t]{1,155}\.(?:latest|min\d+|\d+)):/""", re.I)
LOCAL = re.compile(r"^(?:Custom|Saves)/.+\.(?:cs|cslist|assetbundle|vam|vmi|vmb|vab|vaj|vap|json|jpg|jpeg|png|tga|tif|ogg|wav|mp3|mp4|webm|dll|obj|duf|dsf)$", re.I)
def token(*args):
    return hashlib.sha256(json.dumps(args,ensure_ascii=True).encode()).hexdigest()[:20]
def linked(p):
    return bool(p.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT) if os.name=='nt' else p.is_symlink()
def safe_file(root, name):
    try:
        parts=name.replace('\\','/').split('/')
        if any(k in ('','.','..') or ':' in k or k.endswith((' ','.')) for k in parts): return None
        p=Path(root)
        for part in parts:
            p=p/part
            if linked(p): return None
        if p.is_file() and p.resolve().is_relative_to(Path(root).resolve()): return p
    except (OSError, ValueError): pass
def iter_scenes(root):
    base=root/'Saves'/'scene'
    if not base.is_dir() or linked(root/'Saves') or linked(base): return
    for folder,dirs,files in os.walk(base):
        dirs[:]=[x for x in dirs if not linked(Path(folder)/x)]
        for fn in files:
            p=Path(folder)/fn
            if fn.lower().endswith('.json') and not linked(p): yield p
def extract_refs(scene):
    refs,loose,contexts={},set(),set()
    def visit(x):
        if isinstance(x,dict):
            for key,v in x.items():
                if ':/' in key: visit(key)
                visit(v)
        elif isinstance(x,list):
            for v in x: visit(v)
        elif isinstance(x,str):
            if '/' not in x and '\\' not in x: return
            v=x.strip().replace('\\','/')
            if v.lower().startswith('self:/'): contexts.add(v[6:]);return
            if ':/' in v:
                for m in UID.finditer(v):
                    name=m[1].strip()
                    sample=v[m.end():].split('\n',1)[0][:500].strip()
                    refs.setdefault(name,set()).add(sample)
            elif LOCAL.match(v): loose.add(v)
    visit(scene)
    return refs, sorted(loose), sorted(contexts)
def signature(p):
    s=Path(p).stat()
    return s.st_size,s.st_mtime_ns
def new_name(d):
    cleaned=re.sub(r'[<>:"/\\|?*\x00-\x1f]','_',d).strip('. ')[:58]
    return f"Relay - {cleaned or 'Scene'} - {datetime.datetime.now():%Y%m%d-%H%M%S}"
def size_label(n):
    return f"{n/(1024**2):.2f} MiB"
def validate_unchanged(pkg):
    if not pkg['loose'] and (signature(pkg['path'])!=(pkg['size'],pkg['mtime_ns']) or linked(Path(pkg['path']))):
        raise ValueError('A package changed on disk. Rescan before continuing. '+pkg['uid'])
def compare_unpacked(directory,archive):
    """Compare relative paths and file payloads without expanding a ZIP to disk."""
    if linked(directory) or linked(archive):raise ValueError('Skipped linked package.')
    ceiling=256*1024*1024
    files={}
    def scanerr(ex):raise ex
    for root,dirs,names in os.walk(directory,onerror=scanerr):
        for name in dirs:
            if linked(Path(root)/name):raise ValueError('Linked directory inside package.')
        for name in names:
            path=Path(root)/name
            if linked(path):raise ValueError('Linked item inside package.')
            files[path.relative_to(directory).as_posix()]=path
    with zipfile.ZipFile(archive) as z:
        entries=[e for e in z.infolist() if not e.is_dir()]
        if len(entries)!=len(files) or len({e.filename for e in entries})!=len(files):
            return 'different','Different number of files or duplicated ZIP entries.'
        if sum(e.file_size for e in entries)>ceiling:raise ValueError('Unpacked comparison exceeds 256 MiB.')
        for entry in entries:
            p=files.get(entry.filename.replace('\\','/'))
            if not p or p.stat().st_size!=entry.file_size:
                return 'different','File name or size differs at '+entry.filename
            with z.open(entry) as a,p.open('rb') as b:
                if hashlib.file_digest(a,'sha256').digest()!=hashlib.file_digest(b,'sha256').digest():
                    return 'different','Content differs at '+entry.filename
    return 'same files',f'Unpacked folder and archive. All {len(files)} relative paths and file SHA-256 digests match.'
class Relay:
    def __init__(self,data_dir):
        self.data=Path(data_dir)
        self.roots_file=self.data/'libraries.json'
        self.cats={}
        self.lib={}
        self.scenes={}
        self.byfile={}
        self.progress=lambda *a:None
    def roots(self):
        try:
            saved=json.loads(self.roots_file.read_bytes())
            if isinstance(saved,list) and all(isinstance(k,str) for k in saved): return saved
        except Exception: pass
        return [p for p in DEFAULTS if (Path(p)/'AddonPackages').is_dir()]
    def set_roots(self,roots):
        self.data.mkdir(parents=True,exist_ok=True)
        self.roots_file.write_text(json.dumps(roots),encoding='utf8')
    def add(self,folder):
        p=Path(folder)
        if p.name.lower()=='addonpackages': p=p.parent
        if not (p/'AddonPackages').is_dir(): raise ValueError("Choose a VaM directory containing AddonPackages.")
        roots=self.roots()
        if not any(Path(x).resolve()==p.resolve() for x in roots):
            self.set_roots(roots+[str(p)])
        return self.scan()
    def remove(self,lib):
        self.set_roots([x for x in self.roots() if token(x)!=lib])
        return self.scan()
    def scan(self):
        cats={};libs={};scenes={};pkgs=[];byfile={}
        roots=self.roots()
        for i,raw in enumerate(roots):
            p=Path(raw)
            lib=token(raw)
            label=p.drive or p.name
            if any(x['label']==label for x in libs.values()): label+=f' ({i+1})'
            info=dict(id=lib,label=label,name=p.name,path=raw,issues=[],count=0,size=0,online=False)
            libs[lib]=info
            if not (p/'AddonPackages').is_dir(): continue
            message=f"Indexing {label}  •  {p.name}"
            def step(n,t):self.progress(message,n,t)
            step(0,1)
            cat=Catalog(p,self.data/'cache',step)
            cats[lib]=cat
            issues=list(cat.issues)
            missing={}
            for package in cat.packages.values():
                for uid in package['deps']:
                    if not cat.resolve(uid): missing.setdefault(uid,[]).append(package)
            for uid,users in missing.items():
                issues.append(dict(kind='missing dependency',path=users[0]['path'],detail=uid+'   •   Requested by '+', '.join(u['uid'] for u in users),missing=uid))
            info.update(count=len(cat.packages),size=cat.total_bytes,issues=issues,online=True)
            def scene_item(rel,path,mod,uid='',size=0):
                key=token(lib,uid,rel)
                scenes[key]=dict(id=key,name=Path(rel).stem,rel=rel,path=str(path),mtime=mod,lib=lib,uid=uid,size=size)
            for f in iter_scenes(p):
                try:
                    s=f.stat()
                    scene_item(f.relative_to(p).as_posix(),f,s.st_mtime,size=s.st_size)
                except OSError: continue
            for pkg in cat.packages.values():
                light={key:pkg[key] for key in ('uid','group','name','version','creator','size','mtime','path','license','error','loose')}
                light.update(lib=lib,deps=len(pkg['deps']),scenes=len(pkg['scenes']))
                pkgs.append(light)
                byfile[(lib,pkg['uid'])]=pkg
                for rel in pkg['scenes']: scene_item(rel,pkg['path'],pkg['mtime'],pkg['uid'])
        self.cats=cats;self.lib=libs;self.scenes=scenes;self.byfile=byfile
        return dict(libs=list(libs.values()),scenes=sorted(scenes.values(),key=lambda s:(bool(s['uid']),-s['mtime'],s['name'])),packages=pkgs)
    def duplicates(self,lib=''):
        tasks=[]
        for key,cat in self.cats.items():
            if lib and key!=lib:continue
            for issue in cat.issues:
                if issue['kind']!='duplicate':continue
                path=Path(issue['path'])
                pkg=cat.resolve(path.stem)
                if pkg:tasks.append((key,pkg,path))
        output=[]; hashes={}
        for i,(key,pkg,path) in enumerate(tasks):
            self.progress('Comparing duplicate IDs',i,len(tasks))
            original=Path(pkg['path'])
            row=dict(lib=key,uid=pkg['uid'],path=str(path),indexed=str(original),size=0,state='unchecked',detail='')
            try:
                if original.is_dir() and path.is_file():
                    row['state'],row['detail']=compare_unpacked(original,path)
                elif path.is_dir() and original.is_file():
                    row['state'],row['detail']=compare_unpacked(path,original)
                elif not original.is_file() or not path.is_file() or linked(path) or linked(original):
                    row['detail']='Skipped links or two unpacked folders.'
                else:
                    a,b=signature(original),signature(path)
                    row['size']=b[0]
                    if a[0]!=b[0]:
                        row.update(state='different',detail='Different file sizes.')
                    else:
                        for f in (original,path):
                            if (f,signature(f)) not in hashes:
                                with f.open('rb') as io: hashes[(f,signature(f))]=hashlib.file_digest(io,'sha256').hexdigest()
                        if a!=signature(original) or b!=signature(path):raise IOError('File changed during check.')
                        h,k=hashes[(original,a)],hashes[(path,b)]
                        if h==k: row.update(state='identical',detail='Matching SHA-256   '+h)
                        else:row.update(state='different',detail='Different SHA-256 values. '+h+' / '+k)
            except (OSError,KeyError,ValueError,RuntimeError,zipfile.BadZipFile) as ex:row['detail']=str(ex)
            output.append(row)
        return output
    def read(self,key):
        s=self.scenes[key]
        if not s['uid']:
            path=safe_file(self.cats[s['lib']].root,s['rel'])
            if not path: raise ValueError("Scene moved or is linked. Rescan the library.")
        else:
            pkg=self.byfile[(s['lib'],s['uid'])]
            validate_unchanged(pkg)
            if pkg['loose']:
                path=safe_file(s['path'],s['rel'])
                if not path: raise ValueError('Scene file unavailable.')
            else:
                with zipfile.ZipFile(s['path']) as z:
                    entry=z.getinfo(s['rel'])
                    if entry.file_size>MAX_SCENE: raise ValueError("Scene exceeds 64 MiB.")
                    raw=z.read(entry)
                path=None
        if path:
            with path.open('rb') as f: raw=f.read(MAX_SCENE+1)
        if len(raw)>MAX_SCENE: raise ValueError('Scene exceeds 64 MiB.')
        obj=json.loads(raw.decode('utf-8-sig'),strict=False)
        if not isinstance(obj,dict) or not isinstance(obj.get('atoms'),list): raise ValueError('This JSON has no VaM scene atoms.')
        return obj,hashlib.sha256(raw).hexdigest()
    def diff(self,before,after):
        a,_=self.read(before);b,_=self.read(after)
        result=scenecompare.compare(a,b)
        result.update(left=scenecompare.summarize(a),right=scenecompare.summarize(b))
        return result
    def inspect(self,lib,uid):
        p=self.byfile[(lib,uid)]
        cat=self.cats[lib];related=[]
        for other in cat.packages.values():
            if other is p:continue
            if any(cat.resolve(r) is p for r in other['deps']):related.append(other['uid'])
        def check(r):
            a=cat.resolve(r)
            return dict(ref=r,uid=a['uid'] if a else None)
        return dict(deps=[check(r) for r in p['deps']],nested=p['nested'],used=related,
            versions=[x['uid'] for x in cat.versions(uid)],scenes=[s['id'] for s in self.scenes.values() if s['lib']==lib and s['uid']==uid])
    def verify(self,lib,uid):
        import verifyvar
        p=self.byfile[(lib,uid)]
        validate_unchanged(p)
        r=verifyvar.verify(p,lambda n,t:self.progress("Verifying "+uid,n,t))
        validate_unchanged(p)
        return r
    def plan(self,scene,target):
        s=self.scenes[scene];src=s['lib'];cat=self.cats[src];dst=self.cats[target]
        document,digest=self.read(scene)
        refs,loose,contexts=extract_refs(document)
        if s['uid']: refs.setdefault(s['uid'],set())
        nodes={};todo=collections.deque((r,'',0) for r in refs)
        seen=set();notes=[];reviews=[];local=[];copy_files={}
        def add_file(path,rel,kind,uid):
            if rel.casefold() in copy_files: return
            n,mtime=signature(path)
            copy_files[rel.casefold()]=dict(path=str(path),rel=rel,kind=kind,size=n,mtime=str(mtime),uid=uid)
        if not s['uid'] and src!=target:
            existing=safe_file(dst.root,s['rel'])
            if existing and (existing.stat().st_size>MAX_SCENE or hashlib.sha256(existing.read_bytes()).hexdigest()!=digest):
                reviews.append("The destination has a different scene at this path. Keep the staged copy separate.")
            add_file(s['path'],s['rel'],'Scene','')
            thumb=Path(s['rel']).with_suffix('.jpg').as_posix()
            pic=safe_file(cat.root,thumb)
            if pic:add_file(pic,thumb,'Preview','')
        if not s['uid'] and contexts:
            notes.append(f"{len(contexts)} SELF path(s) in this loose save may depend on a plugin’s package context. Check them in VaM.")
            for ctx in contexts:
                owners=[uid for uid,paths in refs.items() if ctx in paths]
                if owners:notes.append('The same path also appears under '+', '.join(owners)+':/'+ctx)
        for rel in loose:
            left=safe_file(cat.root,rel);right=safe_file(dst.root,rel)
            local.append(dict(rel=rel,source=bool(left),target=bool(right)))
        if any(not l['target'] for l in local):reviews.append("Loose Custom or Saves files are absent at the destination. Handle these separately.")
        if local:notes.append("A copy kit excludes loose asset references and files loaded dynamically by scripts.")
        while todo:
            request,parent,depth=todo.popleft()
            e=(request.casefold(),parent.casefold())
            if e in seen:continue
            seen.add(e)
            left=cat.resolve(request);right=dst.resolve(request)
            p=right or left
            uid=p['uid'] if p else request
            key=uid.casefold()
            if key not in nodes:
                state='present' if right else ('copy' if left else 'missing')
                alerts=[]
                if not p:alerts.append('No matching version in either library.')
                if p and p['error']:alerts.append('Metadata unavailable. '+p['error'])
                if p and p['loose']:alerts.append('Unpacked package. Review the folder manually.')
                if right and left and left['uid'].lower()==right['uid'].lower() and left['size']!=right['size']:
                    alerts.append('Different sizes for the same package ID. Verify both archives before choosing one.')
                if left and right and left['uid'].lower()!=right['uid'].lower():
                    alerts.append(f"Version differs. The source resolves {request} to {left['uid']}.")
                if state=='copy' and alerts: state='review'
                lib=target if right else src
                row=dict(uid=uid,lib=lib,source=left['uid'] if left else None,target=right['uid'] if right else None,
                    name=p['name'] if p else uid,creator=p['creator'] if p else '',version=p['version'] if p else '',
                    size=p['size'] if p else 0,license=p['license'] if p else '',state=state,depth=depth,alerts=alerts,
                    parents=[],requests=[],samples=[],alternatives=[x['uid'] for x in dst.versions(request)] if not right else [])
                nodes[key]=row
                if p:
                    if state=='copy':
                        validate_unchanged(p)
                        add_file(p['path'],'AddonPackages/'+Path(p['path']).name,'Package',uid)
                    for r in p['deps']:todo.append((r,uid,depth+1))
            row=nodes[key]
            if parent and parent!=uid and parent not in row['parents']: row['parents'].append(parent)
            if request not in row['requests']:row['requests'].append(request)
            if not parent:
                row['samples']+=sorted(refs[request])[:100]
                row['depth']=0
            if len(nodes)>12000:raise ValueError('Dependency tree exceeds the indexing limit.')
        rows=list(nodes.values())
        if any(r['alerts'] for r in rows):reviews.append('Some packages need review. Check the marked entries before transferring.')
        files=list(copy_files.values())
        key=token(digest,src,target,files,[ (r['uid'],r['state'],r['alerts']) for r in rows ])
        return dict(scene=scene,target=target,nodes=rows,files=files,reviews=reviews,notes=notes,
            local=local,contexts=contexts if not s['uid'] else [],digest=digest,sign=key,stats=scenecompare.summarize(document))
    def kit(self,scene,target,sign,folder):
        plan=self.plan(scene,target)
        if sign!=plan['sign']:raise ValueError("Files or dependencies changed. Refresh and review your plan again.")
        s=self.scenes[scene]
        dest=Path(folder).resolve(strict=True)
        if not dest.is_dir() or any(dest.is_relative_to(Path(lib['path']).resolve()) for lib in self.lib.values()):
            raise ValueError("Choose a staging folder outside all VaM installations.")
        files=plan['files']
        if not files or target==s['lib']: raise ValueError('There are no files to stage.')
        total=sum(x['size'] for x in files)
        if shutil.disk_usage(dest).free<total+16*1024*1024:raise ValueError('Not enough free space to make this copy.')
        final=dest/new_name(s['name'])
        temp=final.with_name(final.name+' (incomplete)')
        if final.exists():raise FileExistsError('Kit already exists. Choose another folder.')
        temp.mkdir()
        done=0;checks=[]
        for item in files:
            rel=item['rel'];source=Path(item['path']);path=temp/rel
            if not path.resolve().is_relative_to(temp.resolve()):raise ValueError('Unexpected file location.')
            if linked(source) or signature(source)!=(item['size'],int(item['mtime'])):raise ValueError('Source changed. Rescan first.')
            path.parent.mkdir(parents=True,exist_ok=True)
            h=hashlib.sha256()
            with source.open('rb') as f,path.open('xb') as out:
                while chunk:=f.read(2**20):
                    out.write(chunk);h.update(chunk);done+=len(chunk)
                    self.progress('Copying '+source.name,done,total*2)
            digest=h.hexdigest()
            if item['kind']=='Scene' and digest!=plan['digest']:raise ValueError('Scene changed during the copy.')
            with path.open('rb') as staged:
                h=hashlib.sha256()
                while chunk:=staged.read(2**20):
                    h.update(chunk);done+=len(chunk)
                    self.progress('Verifying '+source.name,done,total*2)
            if digest!=h.hexdigest() or path.stat().st_size!=item['size']:raise IOError('Hash or size mismatch. Incomplete copy.')
            checks.append(digest+'  '+rel)
        text=['SCENE RELAY    /    PRIVATE STAGING COPY','',s['name'],'Source    '+self.lib[s['lib']]['path'],'Target    '+self.lib[target]['path'],
            '',f'{len(files)} file(s) copied and checked with SHA-256. Existing destination packages are excluded.',
            'Inspect the contents before installing. Do not overwrite existing scene files. This is a partial copy for the target above.',
            'No VaM runtime test was performed. Check plugin behavior and any loose assets separately.',
            '',*plan['reviews'],*plan['notes'],'','PACKAGES','']
        for n in plan['nodes']:text.extend([n['state'].upper().ljust(9)+n['uid']+'   '+n['license'],*('  '+m for m in n['alerts'])])
        text+=['','LOOSE ASSETS (not included)',*(l['rel'] for l in plan['local']),'','CONTEXT PATHS',*plan['contexts']]
        (temp/'Transfer notes.txt').write_text('\n'.join(text),encoding='utf-8-sig')
        (temp/'SHA256SUMS.txt').write_text('\n'.join(checks)+'\n',encoding='utf8')
        temp.rename(final)
        return dict(path=str(final),count=len(checks),size=total)
def serve():
    sys.stdout.reconfigure(encoding='utf-8',newline='\n')
    sys.stdin.reconfigure(encoding='utf-8')
    app=Relay(sys.argv[1])
    def send(data): print(json.dumps(data,ensure_ascii=True,separators=(',',':'),allow_nan=False),flush=True)
    def progress(msg,n,t):
        if n!=t and n and time.monotonic()-progress.last<.09:return
        progress.last=time.monotonic()
        send(dict(id=rid,progress=dict(message=msg,done=n,total=t)))
    progress.last=0
    app.progress=progress
    for line in sys.stdin:
        rid=0
        try:
            req=json.loads(line.lstrip('\ufeff'));rid=req['id'];method=req['cmd']
            if method not in {'scan','add','remove','plan','diff','inspect','kit','verify','duplicates'}:raise ValueError('Unknown operation.')
            value=getattr(app,method)(**req.get('args',{}))
            send(dict(id=rid,data=value))
        except Exception as exc:
            send(dict(id=rid,error=f'{type(exc).__name__}  {str(exc)[:500]}'))
if __name__=='__main__':serve()
