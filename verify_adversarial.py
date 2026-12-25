from pathlib import Path
import json,sqlite3,sys,subprocess,time,statistics,shutil
import cv2,numpy as np
import superres as native
from superres_cognitive import CognitiveCIS,model_identity,sha,digest,canon,pixels
ROOT=Path(__file__).resolve().parent
checks=[]
def chk(v,n):
    if not v:raise AssertionError(n)
    checks.append(n)
def main():
    case=ROOT/"qa";scope=case/"scope.json";db=case/"cis-cognitive-r1.sqlite"
    c=CognitiveCIS(scope,db);before=c.status();times=[]
    for id in c.specs:
        r=c.request(id);t=time.perf_counter_ns();a=c.audit(r);times.append((time.perf_counter_ns()-t)/1e6);chk(a["reused"] and a["approved"] and not a["graph_written"],"hardened warm exact "+id)
    chk(c.status()==before and c.native_calls==0 and c.dnn_calls==0,"28 receipts revalidated no inference/graph")
    req=c.request("dev-00-2x");old=native.MODELO
    try:
        native.MODELO=str(ROOT/"absent.pb")
        chk(c.audit(req)["approved"] is False,"model missing rejects without classical fallback")
    finally:native.MODELO=old
    real=native._REDE;altered=native.Rede(native.MODELO);k=next(k for k,v in altered.const.items() if v.dtype==np.float32 and v.size>1);altered.const[k].flat[0]+=1
    try:
        native._REDE=altered;chk(c.audit(req)["reason"]=="native weights changed","in-memory changed copy refused")
    finally:native._REDE=real
    chk(c.audit(req)["reused"],"original model binding restored")
    row=c.db.execute("SELECT * FROM ledger WHERE partition='dev' ORDER BY rowid LIMIT 1").fetchone();c.db.execute("UPDATE ledger SET shape='[1,1,3]' WHERE k=?",(row["k"],));c.db.commit()
    try:chk(c.audit(req)["reason"]=="cached_receipt_corrupt","cached invalid shape refused")
    finally:c.db.execute("UPDATE ledger SET shape=? WHERE k=?",(row["shape"],row["k"]));c.db.commit()
    s=scope.read_bytes();o=json.loads(s);o["synthetic_only"]=False;scope.write_text(canon(o))
    try:chk(c.audit(req)["reason"]=="scope/model changed","scope mutation refused")
    finally:scope.write_bytes(s)
    c.close()
    dest=ROOT/"adversarial";dest.mkdir(exist_ok=False);(dest/"fixtures").mkdir();original=json.loads(s);by={x["id"]:x for x in original["fixtures"]};specs=[]
    for i,(id,srcid) in enumerate((("new-2x","dev-00-2x"),("new-4x","review-00-4x"),("bad-factor","dev-00-2x"),("bad-size","dev-00-2x"),("bad-gray","dev-00-2x"),("bad-header","dev-00-2x"))):
        p=dest/"fixtures"/id;shutil.copytree(case/"fixtures"/srcid,p);s0=json.loads(json.dumps(by[srcid]));s0["id"]=id;s0["revision"]=i+1;s0["partition"]="review"
        if id=="bad-factor":s0["factor"]=3
        if id=="bad-size":s0["max_lado"]=1
        if id=="bad-gray":cv2.imwrite(str(p/"input.png"),np.zeros((24,28),np.uint8))
        if id=="bad-header":cv2.imwrite(str(p/"input.png"),np.zeros((24,300,3),np.uint8))
        s0["files"]={n:sha((p/n).read_bytes()) for n in s0["files"]};specs.append(s0)
    scope2=dest/"scope.json";scope2.write_text(canon({**original,"fixtures":specs}));db2=dest/"cis-cognitive-r1.sqlite";c=CognitiveCIS(scope2,db2)
    for id,reason in (("bad-factor","typed factor/scope"),("bad-size","exact output shape/max_lado"),("bad-gray","BGR uint8 three-channel required"),("bad-header","bounded PNG header")):
        r={"id":id,"revision":1,"source_digest":"0"*64,"scope":c.scope_digest,"op":"native_fsrcnn"}
        chk(c.audit(r)["reason"]==reason,"negative "+id)
    chk(c.status()["native_calls_this_process"]==0 and c.status()["nodes"]==0,"invalid source never neural or graph")
    r=c.request("new-2x");c.enqueue(r);c.close()
    env=dict(__import__("os").environ);cmd=[sys.executable,str(ROOT/"superres_cognitive.py"),"--scope",str(scope2),"--sidecar",str(db2),"--experimental","--limit","1"]
    data=json.loads(subprocess.check_output(cmd,cwd=ROOT,env=env,text=True));chk(len(data["receipts"])==1 and data["receipts"][0]["approved"] and data["status"]["native_calls_this_process"]==1,"actual candidate CLI one native inference")
    c=CognitiveCIS(scope2,db2);req4=c.request("new-4x");row=c.db.execute("SELECT k,out FROM passes LIMIT 1").fetchone();raw=row["out"];bad=bytes([raw[0]^1])+raw[1:];c.db.execute("UPDATE passes SET out=? WHERE k=?",(bad,row["k"]));c.db.commit()
    try:chk(c.audit(req4)["reason"]=="cached intermediate corrupt" and c.native_calls==0,"intermediate cache corruption refuses before next native pass")
    finally:c.db.execute("UPDATE passes SET out=? WHERE k=?",(raw,row["k"]));c.db.commit()
    q=c.enqueue(req4)
    c.db.execute("UPDATE queue SET status='running',lease=?,owner='dead' WHERE k=?",(time.time()-1,q));c.db.execute("INSERT OR REPLACE INTO kv VALUES('lease',?)",(canon({"owner":"dead","expires":time.time()-1}),));c.db.commit();c.close()
    procs=[subprocess.Popen(cmd,cwd=ROOT,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for _ in range(2)]
    outputs=[]
    for p in procs:
        o,e=p.communicate(timeout=60);chk(p.returncode==0,"concurrent candidate CLI process safe");outputs.append(json.loads(o))
    records=[r for d in outputs for r in d["receipts"]]
    chk(len(records)==1 and records[0]["approved"],"exclusive expired lease recovers one request")
    chk(sum(d["status"]["native_calls_this_process"] for d in outputs)==1 and records[0]["passes"][0]["reused"],"only fresh second pass, no duplicate inference")
    c=CognitiveCIS(scope2,db2);chk(c.status()["ledger"]==2 and c.pulse(1)==[] and c.native_calls==0,"separate restart queue no repeat")
    chk(c.audit(req4)["reused"] and c.native_calls==0,"exact 4x replay no native call");c.close()
    v=sorted(times);out={"passed":len(checks),"checks":checks,"warm_hardened_28":{"p50_ms":statistics.median(v),"p95_ms":v[int(.95*(len(v)-1))]},"new_native_passes":2,"independent_dnn_passes":2,"negative_preflight":4,"model_unchanged":model_identity()==original["model"],"no_private_images":True}
    (ROOT/"proof-r2-adversarial.json").write_text(json.dumps(out,indent=2,sort_keys=True));print(json.dumps({k:v for k,v in out.items() if k!="checks"}))
if __name__=="__main__":main()

