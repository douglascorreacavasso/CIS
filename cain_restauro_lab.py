"""CAIN R24 experimental bench: inputs generated internally, never arbitrary images."""
import hashlib,json,subprocess,sqlite3,math
from contextlib import closing
from pathlib import Path
import cv2,numpy as np
import restauro_r22 as R
ENGINE=Path(__file__).resolve().parent/'cain24'
MODES=('plane','edge','texture','bend')
METHODS=R.METHODS
THRESHOLD=3.
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(o):return sha(json.dumps(o,sort_keys=True,separators=(',',':'),allow_nan=False).encode())
def fixture(seed,mode):
    if type(seed)is not int or not 0<=seed<=100000 or mode not in MODES:raise ValueError('synthetic fixture only')
    rng=np.random.default_rng(seed);y,x=np.indices((64,64));a=rng.uniform(-.4,.4);b=rng.uniform(-.4,.4)
    if mode=='plane':v=110+a*x+b*y
    elif mode=='edge':v=60+100*(x>30+rng.uniform(-2,2)+np.sin(y/10+rng.uniform(0,6))*3)
    elif mode=='texture':v=120+35*np.sin(x*.4+y*.3+rng.uniform(0,6))+10*np.cos(y*.8+rng.uniform(0,6))
    else:v=90+.025*(x-32)**2+.018*(y-32)**2+a*x+b*y
    im=np.clip(np.stack([v,v+12,v-10],axis=-1),0,255).astype(np.uint8)
    mask=(x>=27)&(x<37)&(y>=22)&(y<43);protect=(x==27)&(y==30)
    damaged=im.copy();damaged[mask&~protect]=255
    return im,damaged,mask,protect
def metric(output,truth,m):return float(np.abs(output.astype(float)-truth)[m].mean())
def plans():
    for p,h in json.loads((ENGINE/'MANIFEST.json').read_text('utf-8')).items():
        if sha((ENGINE/p).read_bytes())!=h:raise ValueError('CAIN hash')
    if sha(Path(__file__).with_name('receiver-neural.cjs').read_bytes())!='f164cc3c313c01825edbb300bd6d32657405b5c4c8b35492b36f89fe2b8b9d00':raise ValueError('adapter hash')
    pairs=['pair_01','pair_02','pair_12'];weights=['blend_25','blend_50','blend_75']
    actions=[dict(id=n,role=n,requires=[[0,0,0]],delta=[],assign=[[0,i]]) for i,n in enumerate(pairs,1)]
    actions += [dict(id=n,role=n,requires=[[0,1,3],[1,0,0]],delta=[],assign=[[1,i]]) for i,n in enumerate(weights,1)]
    q=dict(version=3,goal='plan',id='cis-lab',context=dict(domain='cis-synthetic-restoration',initial=[0,0],limits=[3,3],target=[[0,1,3],[1,1,3]],actions=actions,horizon=2),constraints=dict(budget=60,alternatives=4))
    p=subprocess.run(['node',str(ENGINE/'bridge-r24.cjs')],input=json.dumps(dict(action='request',request=q,memory={})),encoding='utf-8',capture_output=True,timeout=10,check=True)
    r=json.loads(p.stdout)
    if not r.get('ok') or r['result'].get('id')!='cis-lab' or r['result'].get('used',61)>60:raise ValueError('invalid plan')
    out=[]
    for item in r['result'].get('alternatives',[]):
        path=item.get('path')
        if not isinstance(path,list) or len(path)!=2 or path[0] not in pairs or path[1] not in weights:raise ValueError('invalid plan')
        if path not in out:out.append(path)
    return out
def benchmark(seed=17,mode='edge',memory=None):
    truth,src,mask,protect=fixture(seed,mode);m=mask&~protect;before=sha(src.tobytes());outputs={};scores={}
    for i,method in enumerate(METHODS):
        try:
            out,diag,actual=R.restore(src,mask,method,protect)
            if not np.array_equal(actual,m) or not np.array_equal(out[~m],src[~m]):raise ValueError('preservation')
            outputs[i]=out;scores[i]=metric(out,truth,m)
        except ValueError:continue
    baseline=min(scores.values(),default=255.)
    result=dict(scope='internally generated synthetic scratch only',seed=seed,mode=mode,threshold=THRESHOLD,baseline=scores,baseline_best=baseline,alternatives=[],status='normal_sufficient' if baseline<=THRESHOLD else 'abstention',source_unchanged=True,protected_unchanged=True)
    if baseline<=THRESHOLD:return result
    try:
        for path in plans():
            i,j=map(int,path[0][-2:]);w=int(path[1][-2:])/100
            if i not in outputs or j not in outputs:continue
            out=src.copy();out[m]=np.rint(w*outputs[i][m]+(1-w)*outputs[j][m]).astype(np.uint8)
            error=metric(out,truth,m);outside=bool(np.array_equal(out[~m],src[~m]))
            passed=bool(outside and error<=THRESHOLD and error+0.05<baseline)
            e=dict(path=path,baseline=baseline,mae=error,outside=outside,threshold=THRESHOLD,y=int(passed),x=[float(m.mean()),float(min(1,src[~m].std()/128)),float(min(1,scores[i]/255)),float(min(1,scores[j]/255)),w, i/2,j/2,1.])
            e['receipt']=digest(dict(seed=seed,mode=mode,entry=e));result['alternatives'].append(e)
        result['status']='validated_fixture' if any(e['y'] for e in result['alternatives']) else 'abstention'
        if memory is not None and result['alternatives']:result['profile']=record(memory,result['alternatives'])
    except (ValueError,KeyError,TypeError,OSError,sqlite3.Error,subprocess.SubprocessError):result['status']='engine_unavailable';result['alternatives']=[]
    result['source_unchanged']=sha(src.tobytes())==before
    return result
def record(path,rows):
    p=Path(path)
    if not p.name.endswith('.cis-restauro-lab.sqlite') or p.is_symlink():raise ValueError('dedicated lab profile')
    if p.exists():
        with closing(sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True)) as c:
            if c.execute('select name from profile').fetchone()!=('cis-synthetic-restoration',):raise ValueError('foreign profile')
    with closing(sqlite3.connect(p,timeout=5)) as c,c:
        c.execute('create table if not exists profile(name text primary key)');c.execute("insert or ignore into profile values ('cis-synthetic-restoration')")
        c.execute('create table if not exists observations(id text primary key, cycle int, row text)')
        c.execute('create table if not exists state(name text primary key, value text)')
        cycle=c.execute('select coalesce(max(cycle),-1)+1 from observations').fetchone()[0]
        for e in rows:c.execute('insert or ignore into observations values (?,?,?)',(e['receipt'],cycle,json.dumps(e)))
        allrows=[dict(json.loads(s),cycle=i) for i,s in c.execute('select cycle,row from observations order by cycle,id')]
        r=subprocess.run(['node',str(Path(__file__).with_name('cain_restauro_profile.cjs'))],input=json.dumps(allrows),encoding='utf-8',capture_output=True,timeout=15,check=True)
        state=json.loads(r.stdout)
        if state['neural']['receiver']!='cis-synthetic-restoration' or state['graph']['projeto']!='cis-synthetic-restoration':raise ValueError('foreign state')
        for k in ('graph','neural'):c.execute('insert into state values (?,?) on conflict(name) do update set value=excluded.value',(k,json.dumps(state[k])))
        return state['summary']
if __name__=='__main__':
    import argparse
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--seed',type=int,default=17);a.add_argument('--mode',choices=MODES,default='edge');a.add_argument('--memory',type=Path)
    v=a.parse_args();print(json.dumps(benchmark(v.seed,v.mode,v.memory)))