"""CIS cognitive R1: synthetic-only native FSRCNN x2/x4, no model training."""
import argparse,hashlib,json,math,re,sqlite3,sys,time,os
from pathlib import Path
import numpy as np
import cv2
import superres as native
ROOT=Path(__file__).resolve().parent;FACT=ROOT/"cognitive_factories"
NATIVE_REF="9ce3f8a7a2952070e3f766a3583736d5a195f8f7"
NATIVE_PINS={'superres.py': 'a3e2dd315904689259f784be14847bd16a8b17d97939d83cb6c062ae1fa6df22', 'caminhos_cis.py': '52ac8a324a1bdcd147afe126004ffbc294f781a41dc5a4677297447cf39e0cd0'}
MODEL_SHA="366b33f0084c7b3f2bf6724f0a2c77bca94fcec9d7b6d72389d330073b380d5c"
FACT_PIN="9afb2c2a2779dd04ea9afc4b691ea0731422afd1db1f925834649d78ff57e985"
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)
def digest(v):return sha(canon(v).encode())
assert sha((FACT/"factory-pins.json").read_bytes())==FACT_PIN
PIN=json.loads((FACT/"factory-pins.json").read_text())
for item in PIN["sources"]:assert sha((FACT/item["name"]).read_bytes())==item["sha256"]
for name in ("receita","formula","regras","meta"):sys.path.insert(0,str(FACT/"factories"/name))
from receitas_v32 import grafo_receita
from receitas_v31 import conformidade
from engine import compile_expr,metrics
from mre import MotorRegras,Regra,Observacao,valor_fato
import evolucao as meta
def gate(action,facts):
    obs=[Observacao(k,v,"cis-native") for k,v in sorted(facts.items())]
    rule=Regra("cis-"+action,(tuple((k,True) for k in sorted(facts)),),"permitir:"+action,1,"validado")
    m=MotorRegras();m.autorizar(rule);return m.decidir([rule],obs,action),{k:str(valor_fato(obs,k)) for k in facts}
def pixels(a):return sha(canon([list(a.shape),str(a.dtype)]).encode()+a.tobytes())
def const_digest(r):return digest({k:pixels(v) for k,v in sorted(r.const.items())})
def model_identity():
    for name,h in NATIVE_PINS.items():
        if sha((ROOT/name).read_bytes())!=h:raise ValueError("native source changed")
    path=ROOT/"modelos"/"FSRCNN_x2.pb"
    if not path.is_file() or path.is_symlink() or sha(path.read_bytes())!=MODEL_SHA or Path(native.MODELO).resolve()!=path.resolve():raise ValueError("original model missing/changed: no neural proof")
    return {"model_sha":MODEL_SHA,"native_ref":NATIVE_REF,"numpy":np.__version__,"opencv":cv2.__version__,"operation":"native-fsrcnn-x2"}
def decode(b):
    if len(b)<33 or b[:8]!=b"\x89PNG\r\n\x1a\n" or b[12:16]!=b"IHDR":raise ValueError("PNG fixture required")
    w=int.from_bytes(b[16:20],"big");h=int.from_bytes(b[20:24],"big")
    if not 16<=min(w,h) or max(w,h)>256:raise ValueError("bounded PNG header")
    x=cv2.imdecode(np.frombuffer(b,np.uint8),cv2.IMREAD_UNCHANGED)
    if x is None or x.dtype!=np.uint8 or x.ndim!=3 or x.shape[2]!=3:raise ValueError("BGR uint8 three-channel required")
    if not 16<=min(x.shape[:2]) or max(x.shape[:2])>256:raise ValueError("bounded image size")
    return x
def quality(out,truth):
    if out.shape!=truth.shape:raise ValueError("quality shape")
    d=out.astype(np.float64)-truth.astype(np.float64);mse=float(np.mean(d*d))
    return {"mae":float(np.mean(abs(d))),"psnr_db":None if mse==0 else 10*math.log10(255**2/mse),"mse":mse}
def describe(x):
    y=cv2.cvtColor(x,cv2.COLOR_BGR2GRAY).astype(float)/255
    return [float(y.mean()),float((np.abs(np.diff(y,axis=0)).mean()+np.abs(np.diff(y,axis=1)).mean())/2),float(y.std())]
class CognitiveCIS:
    def __init__(self,scope_file,sidecar):
        self.scope_file=Path(scope_file).resolve();self.root=self.scope_file.parent;self.scope=json.loads(self.scope_file.read_text())
        if self.scope.get("schema")!="cis.synthetic-scope/1" or self.scope.get("synthetic_only") is not True:raise ValueError("synthetic scope")
        self.scope_digest=digest(self.scope);self.specs={s["id"]:s for s in self.scope["fixtures"]}
        if len(self.specs)!=len(self.scope["fixtures"]) or any(not re.fullmatch("[a-z0-9-]{1,64}",k) for k in self.specs):raise ValueError("fixture id")
        self.model=model_identity()
        if self.scope["model"]!=self.model:raise ValueError("model scope mismatch")
        r=native.rede()
        if not isinstance(r,native.Rede):raise ValueError("native neural path unavailable; no classical fallback")
        fresh=native.Rede(native.MODELO);self.weights=const_digest(fresh)
        if const_digest(r)!=self.weights:raise ValueError("in-memory native weights changed")
        self.dnn=cv2.dnn_superres.DnnSuperResImpl_create();self.dnn.readModel(native.MODELO);self.dnn.setModel("fsrcnn",2)
        p=Path(sidecar)
        if p.name!="cis-cognitive-r1.sqlite" or p.is_symlink():raise ValueError("isolated sidecar required")
        self.db=sqlite3.connect(p);self.db.row_factory=sqlite3.Row
        self.db.executescript("""CREATE TABLE IF NOT EXISTS kv(k TEXT PRIMARY KEY,v TEXT);
        CREATE TABLE IF NOT EXISTS preflight(k TEXT PRIMARY KEY,r TEXT);
        CREATE TABLE IF NOT EXISTS passes(k TEXT PRIMARY KEY,input_sha TEXT,out BLOB,shape TEXT,out_sha TEXT,proof TEXT);
        CREATE TABLE IF NOT EXISTS ledger(k TEXT PRIMARY KEY,receipt TEXT,out BLOB,shape TEXT,out_sha TEXT,partition TEXT);
        CREATE TABLE IF NOT EXISTS nodes(k TEXT PRIMARY KEY,family TEXT,factor INT,weight REAL,x REAL,y REAL,z REAL);
        CREATE TABLE IF NOT EXISTS edges(a TEXT,b TEXT,kind TEXT,PRIMARY KEY(a,b,kind));
        CREATE TABLE IF NOT EXISTS queue(k TEXT PRIMARY KEY,request TEXT,status TEXT,lease REAL,owner TEXT,receipt TEXT);""")
        prev=self.db.execute("SELECT v FROM kv WHERE k='scope'").fetchone()
        if prev and prev[0]!=self.scope_digest:raise ValueError("scope drift")
        self.db.execute("INSERT OR IGNORE INTO kv VALUES('scope',?)",(self.scope_digest,));meta.setup(self.db);self.db.commit()
        self.native_calls=0;self.dnn_calls=0
    def close(self):self.db.close()
    def snapshot(self,id):
        if id not in self.specs:raise ValueError("not approved synthetic fixture")
        if digest(json.loads(self.scope_file.read_text()))!=self.scope_digest or model_identity()!=self.model:raise ValueError("scope/model changed")
        if not isinstance(native.rede(),native.Rede) or const_digest(native.rede())!=self.weights:raise ValueError("native weights changed")
        s=self.specs[id];factor=s["factor"]
        if s["family"] not in ("gradient","stripes","circles","blocks","radial","diagonal","waves","texture"):raise ValueError("unreviewed synthetic motif")
        if type(factor) is not int or factor not in (2,4) or s["partition"] not in ("dev","holdout","review") or type(s["revision"]) is not int:raise ValueError("typed factor/scope")
        folder=self.root/"fixtures"/id
        if folder.resolve()!=folder or not folder.is_relative_to(self.root/"fixtures") or not folder.is_dir():raise ValueError("fixture path")
        raw={}
        for n in ("input.png","truth.png"):
            p=folder/n
            if p.is_symlink() or not p.is_file() or p.stat().st_size>1_000_000:raise ValueError("fixture file")
            raw[n]=p.read_bytes()
            if sha(raw[n])!=s["files"][n]:raise ValueError("fixture byte digest changed")
        x,t=decode(raw["input.png"]),decode(raw["truth.png"])
        h,w=x.shape[:2]
        if t.shape!=(h*factor,w*factor,3) or type(s["max_lado"]) is not int or max(h,w)*factor>s["max_lado"] or s["max_lado"]>256:raise ValueError("exact output shape/max_lado")
        return s,x,t,digest([s,self.model,NATIVE_PINS])
    def request(self,id):
        s,_,_,source=self.snapshot(id);return {"id":id,"revision":s["revision"],"source_digest":source,"scope":self.scope_digest,"op":"native_fsrcnn"}
    def preflight(self,req,s,x):
        steps=["fsrcnn_pass_1"]+(["fsrcnn_pass_2"] if s["factor"]==4 else [])
        key=digest([req,FACT_PIN,steps]);r=self.db.execute("SELECT r FROM preflight WHERE k=?",(key,)).fetchone()
        if r:return json.loads(r[0]),True
        plan=meta.choose_recipe(limited=True);assert meta.validate(plan["escolhida"]["passos"])[0]
        decision,truth=gate("admit",{"synthetic_only":True,"model_exact":True,"typed_factor":True,"no_fallback":True})
        if decision!="permitido":raise ValueError("admission denied")
        h,w=x.shape[:2];f=s["factor"];m=metrics(compile_expr("a*f",["a","f"])([[h,f],[w,f]]),[h*f,w*f],1e-12,1e-12)
        if m["acerto"]!=1 or m["invalidos"]!=0:raise ValueError("dimension formula")
        graph=grafo_receita({"nos":steps,"arestas":[[a,b] for a,b in zip(steps,steps[1:])]})
        if graph["ordem"]!=steps:raise ValueError("recipe order")
        out={"key":key,"revision":s["revision"],"stages":["metacognition_plan","rule_gate","formula_evaluate_or_skip","recipe_graph"],"perStep":{"plan":plan["escolhida"],"rule":truth,"shape":m},"order":graph["ordem"],"steps":steps,"factory_revision":PIN["factory_revision"]}
        self.db.execute("INSERT OR IGNORE INTO preflight VALUES(?,?)",(key,canon(out)));self.db.commit();return out,False
    def stage(self,x,allow_cache):
        key=digest([pixels(x),self.model,NATIVE_PINS,"2x","edge_padding_native","dnn_interior"])
        cached=self.db.execute("SELECT * FROM passes WHERE k=?",(key,)).fetchone() if allow_cache else None
        if cached:
            y=np.frombuffer(cached["out"],np.uint8).reshape(json.loads(cached["shape"])).copy();p=json.loads(cached["proof"])
            if pixels(y)!=cached["out_sha"] or cached["input_sha"]!=pixels(x) or not p["oracle_pass"] or y.shape!=(x.shape[0]*2,x.shape[1]*2,3):raise ValueError("cached intermediate corrupt")
            return y,{**p,"reused":True,"this_pass_native_calls":0,"this_pass_dnn_calls":0},key
        r=native.rede()
        if not isinstance(r,native.Rede) or const_digest(r)!=self.weights:raise ValueError("native neural instance invalid")
        original=r.rodar;had="rodar" in r.__dict__;observed=[]
        def traced(y):
            out=original(y);observed.append((y.copy(),out.copy()));return out
        try:
            r.rodar=traced;out=native.aumentar(x,2,max_lado=256,modo="rede")
        finally:
            if had:r.rodar=original
            else:del r.rodar
        self.native_calls+=len(observed)
        if len(observed)!=1 or out.shape!=(x.shape[0]*2,x.shape[1]*2,3) or out.dtype!=np.uint8 or const_digest(r)!=self.weights:raise ValueError("actual neural call/shape required")
        y,raw=observed[0]
        gray=np.rint(y*255).clip(0,255).astype(np.uint8)
        independent=self.dnn.upsample(np.repeat(gray[...,None],3,axis=2))[...,0].astype(np.float64);self.dnn_calls+=1
        diff=np.abs(np.clip(raw.astype(float)*255,0,255)-independent);crop=diff[12:-12,12:-12]
        if not crop.size or not np.isfinite(raw).all():raise ValueError("independent oracle interior unavailable")
        p={"oracle_pass":bool(crop.max()<=.51),"interior_max_luma":float(crop.max()),"interior_mae_luma":float(crop.mean()),"border_inclusive_max_luma":float(diff.max()),"border_inclusive_mae_luma":float(diff.mean()),"margin_output_px":12,"native_rodar_calls":1,"dnn_calls":1,"this_pass_native_calls":1,"this_pass_dnn_calls":1,"shape":list(out.shape),"reused":False}
        return out,p,key
    def audit(self,req):
        if set(req)!={"id","revision","source_digest","scope","op"} or req["scope"]!=self.scope_digest or req["op"]!="native_fsrcnn":raise ValueError("typed request")
        try:s,x,t,source=self.snapshot(req["id"])
        except ValueError as e:return {"state":"abstain","reason":str(e),"approved":False,"graph_written":False}
        if s["revision"]!=req["revision"] or source!=req["source_digest"]:return {"state":"abstain","reason":"stale_source","approved":False,"graph_written":False}
        pre,hit=self.preflight(req,s,x);key=digest([req,self.model,FACT_PIN]);old=self.db.execute("SELECT * FROM ledger WHERE k=?",(key,)).fetchone()
        bic=cv2.resize(x,(t.shape[1],t.shape[0]),interpolation=cv2.INTER_CUBIC)
        if old:
            try:
                out=np.frombuffer(old["out"],np.uint8).reshape(json.loads(old["shape"])).copy();r=json.loads(old["receipt"])
                if out.shape!=t.shape:raise ValueError("cached shape")
            except (ValueError,TypeError,KeyError):return {"state":"abstain","reason":"cached_receipt_corrupt","approved":False,"graph_written":False}
            if pixels(out)!=old["out_sha"] or r["resultDigest"]!=old["out_sha"] or r["quality"]!=quality(out,t) or r["bicubic"]!=quality(bic,t) or r["preflightKey"]!=pre["key"]:return {"state":"abstain","reason":"cached_receipt_corrupt","approved":False,"graph_written":False}
            return {**r,"output":out,"reused":True,"source_fresh":True,"graph_written":False}
        # Holdout never imports/reuses semantic pass experience; final exact receipt replay still permitted.
        allowed=s["partition"]!="holdout";out=x;stages=[];passes=[];trace=[]
        try:
            for name in pre["steps"]:
                prior=out;out,p,k=self.stage(prior,allowed);stages.append(p);passes.append((prior.copy(),out.copy(),p,k));trace.append(name)
        except ValueError as e:return {"state":"abstain","reason":str(e),"approved":False,"graph_written":False}
        if self.snapshot(req["id"])[3]!=source:return {"state":"abstain","reason":"source changed during operation","approved":False,"graph_written":False}
        cf=conformidade({"variantes":[pre["steps"]],"observado":trace})
        decision,truth=gate("final",{"native_neural_oracle":all(p["oracle_pass"] for p in stages),"exact_dimensions":out.shape==t.shape,"recipe_conformity":cf["conforme"],"source_current":True})
        approved=decision=="permitido";receipt={"state":"audited","fixture":req["id"],"revision":s["revision"],"preflightKey":pre["key"],"resultDigest":pixels(out),"approved":approved,"stages":["recipe_conformity_or_skip","rule_gate","metacognition_validate/assertion_or_reflect"],"truth":truth,"passes":stages,"partition":s["partition"],"quality":quality(out,t),"bicubic":quality(bic,t),"reused":False,"source_fresh":True,"graph_written":False,"preflight_cache":hit}
        self.db.execute("BEGIN IMMEDIATE")
        try:
            if self.db.execute("SELECT 1 FROM ledger WHERE k=?",(key,)).fetchone():self.db.rollback();raise ValueError("duplicate concurrent receipt; replay required")
            if approved and allowed:
                meta.assertion(self.db,key,"native_fsrcnn_independent_oracle",True,0,None,"cis-synthetic")
                for a,b,p,k in passes:
                    if not p["reused"]:self.db.execute("INSERT OR IGNORE INTO passes VALUES(?,?,?,?,?,?)",(k,pixels(a),b.tobytes(),canon(list(b.shape)),pixels(b),canon(p)))
                n=digest([s["family"],s["factor"]]);features=describe(x);oldn=self.db.execute("SELECT * FROM nodes WHERE k=?",(n,)).fetchone();weight=1.
                if oldn:features=[(oldn["weight"]*oldn[k]+v)/(oldn["weight"]+1) for k,v in zip(("x","y","z"),features)];weight+=oldn["weight"]
                self.db.execute("INSERT OR REPLACE INTO nodes VALUES(?,?,?,?,?,?,?)",(n,s["family"],s["factor"],weight,*features))
                if s["factor"]==4 and any(p["reused"] for p in stages):
                    a=digest([s["family"],2])
                    if self.db.execute("SELECT 1 FROM nodes WHERE k=?",(a,)).fetchone():self.db.execute("INSERT OR IGNORE INTO edges VALUES(?,?,'observed_native_two_pass_composition')",(a,n))
                receipt["graph_written"]=True
            elif not approved and allowed:meta.reflect(self.db,"fsrcnn_oracle","cis-synthetic",{"key":key,"truth":truth})
            receipt["meta_valid"]=meta.validate(meta.choose_recipe(limited=True)["escolhida"]["passos"])[0]
            self.db.execute("INSERT INTO ledger VALUES(?,?,?,?,?,?)",(key,canon(receipt),out.tobytes(),canon(list(out.shape)),pixels(out),s["partition"]));self.db.commit()
        except Exception:self.db.rollback();raise
        return {**receipt,"output":out}
    def enqueue(self,request):
        key=digest(request)
        with self.db:self.db.execute("INSERT OR IGNORE INTO queue VALUES(?,?,'pending',NULL,NULL,NULL)",(key,canon(request)))
        return key
    def pulse(self,limit=4):
        if type(limit) is not int or not 1<=limit<=8:raise ValueError("bounded pulse")
        owner=sha(str(time.time_ns()).encode());out=[]
        self.db.execute("BEGIN IMMEDIATE")
        old=self.db.execute("SELECT v FROM kv WHERE k='lease'").fetchone()
        if old and json.loads(old[0])["expires"]>time.time():self.db.commit();return []
        self.db.execute("INSERT OR REPLACE INTO kv VALUES('lease',?)",(canon({"owner":owner,"expires":time.time()+180}),));self.db.commit()
        try:
            for _ in range(limit):
                self.db.execute("BEGIN IMMEDIATE");row=self.db.execute("SELECT k,request FROM queue WHERE status='pending' OR status='running' AND lease<? ORDER BY rowid LIMIT 1",(time.time(),)).fetchone()
                if not row:self.db.commit();break
                self.db.execute("UPDATE queue SET status='running',lease=?,owner=? WHERE k=?",(time.time()+180,owner,row["k"]));self.db.execute("UPDATE kv SET v=? WHERE k='lease'",(canon({"owner":owner,"expires":time.time()+180}),));self.db.commit()
                try:r=self.audit(json.loads(row["request"]))
                except (ValueError,RuntimeError) as e:r={"state":"abstain","reason":str(e),"approved":False,"graph_written":False}
                with self.db:self.db.execute("UPDATE queue SET status='done',receipt=?,lease=NULL,owner=NULL WHERE k=? AND owner=?",(canon({k:v for k,v in r.items() if k!="output"}),row["k"],owner))
                out.append(r)
            return out
        finally:
            with self.db:
                row=self.db.execute("SELECT v FROM kv WHERE k='lease'").fetchone()
                if row and json.loads(row[0])["owner"]==owner:self.db.execute("DELETE FROM kv WHERE k='lease'")
    def retrieve(self,xyz,limit=5):
        if len(xyz)!=3 or any(type(v) not in (int,float) or not math.isfinite(v) or not 0<=v<=1 for v in xyz) or type(limit) is not int or not 1<=limit<=16:raise ValueError("XYZ")
        return sorted((dict(r) for r in self.db.execute("SELECT * FROM nodes")),key=lambda r:(sum((r[k]-v)**2 for k,v in zip(("x","y","z"),xyz))/(1+r["weight"]),r["k"]))[:limit]
    def compose(self,factors):
        if factors!=[2,2]:return {"state":"abstain","reason":"typed_composition"}
        return {"state":"proposal_only","graph":grafo_receita({"nos":["fsrcnn_pass_1","fsrcnn_pass_2"],"arestas":[["fsrcnn_pass_1","fsrcnn_pass_2"]]}),"executed":False}
    def status(self):
        return {**{t:self.db.execute("SELECT count(*) FROM "+t).fetchone()[0] for t in ("ledger","passes","nodes","edges","queue","preflight")},"native_calls_this_process":self.native_calls,"dnn_calls_this_process":self.dnn_calls,"model_unchanged":model_identity()==self.model and const_digest(native.rede())==self.weights,"promoted":False}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--scope",required=True);p.add_argument("--sidecar",required=True);p.add_argument("--limit",type=int,default=4);p.add_argument("--enqueue",action="store_true");p.add_argument("--experimental",action="store_true",required=True);a=p.parse_args();c=CognitiveCIS(a.scope,a.sidecar)
    try:
        if a.enqueue:
            for id in c.specs:c.enqueue(c.request(id))
        rs=c.pulse(a.limit);print(json.dumps({"status":c.status(),"receipts":[{k:v for k,v in r.items() if k!="output"} for r in rs]},sort_keys=True))
    finally:c.close()
if __name__=="__main__":main()

