"""Synthetic CIS FSRCNN tests, no sites/text/screens or private image inputs."""
import os,sys,json,time,statistics,math,shutil,sqlite3,subprocess
from pathlib import Path
import numpy as np,cv2
import superres as native
from superres_cognitive import CognitiveCIS,model_identity,pixels,sha,digest,canon,quality,describe
ROOT=Path(__file__).resolve().parent
cv2.setNumThreads(1)
def generate(family,seed,h,w):
    rng=np.random.default_rng(seed);y,x=np.mgrid[:h,:w];u=x/max(1,w-1);v=y/max(1,h-1)
    if family=="gradient":a=np.stack((u,v,(u+v)/2),2)
    elif family=="stripes":a=np.stack(((np.sin(u*math.pi*(5+seed%3))+1)/2,(np.cos(v*math.pi*7)+1)/2,(np.sin((u+v)*math.pi*4)+1)/2),2)
    elif family=="circles":
        a=np.zeros((h,w,3),float)+.12
        for j in range(5):
            c=rng.uniform(.15,.85,2);mask=((u-c[0])**2+(v-c[1])**2)<rng.uniform(.06,.22)**2;a[mask]=rng.uniform(.15,.95,3)
    elif family=="blocks":a=np.stack(((np.floor(u*5)+np.floor(v*3))%2,np.floor(u*6)%2,np.floor(v*4)%2),2)*.8+.1
    elif family=="radial":
        r=np.sqrt((u-.5)**2+(v-.5)**2);a=np.stack(((np.sin(r*math.pi*18)+1)/2,np.clip(1-r,0,1),(np.sin(r*math.pi*10)+1)/2),2)
    elif family=="diagonal":a=np.stack(((np.sin((u+v)*math.pi*11)+1)/2,(np.sin((u-v)*math.pi*9)+1)/2,(np.cos((u+v)*math.pi*7)+1)/2),2)
    elif family=="waves":a=np.stack(((np.sin(u*8+np.sin(v*5)*2)+1)/2,(np.cos(v*8+np.cos(u*7)*3)+1)/2,(np.sin(u*4+v*8)+1)/2),2)
    elif family=="texture":a=cv2.GaussianBlur(rng.random((h,w,3),dtype=np.float32),(0,0),1.2)
    else:raise ValueError("own synthetic motif")
    return np.clip(np.rint(a*255),0,255).astype(np.uint8)
def fixture(case,id,family,part,factor,input_img,truth,revision):
    p=case/"fixtures"/id;p.mkdir()
    assert cv2.imwrite(str(p/"input.png"),input_img) and cv2.imwrite(str(p/"truth.png"),truth)
    return {"id":id,"family":family,"partition":part,"factor":factor,"revision":revision,"max_lado":256,"files":{n:sha((p/n).read_bytes()) for n in ("input.png","truth.png")}}
def make():
    case=ROOT/"qa";case.mkdir(exist_ok=False);(case/"fixtures").mkdir()
    specs=[];pairs=[]
    families=["gradient","stripes","circles","blocks","radial","diagonal","waves","texture"]
    for i in range(20):
        part="dev" if i<12 else "holdout";fam=families[i%4+(0 if i<12 else 4)]
        h=24+(i%3)*4;w=28+(i%4)*4;truth4=generate(fam,100+i,h*4,w*4);inp=cv2.resize(truth4,(w,h),interpolation=cv2.INTER_AREA);truth2=cv2.resize(truth4,(w*2,h*2),interpolation=cv2.INTER_AREA)
        id=f"{part}-{i:02d}-2x";specs.append(fixture(case,id,fam,part,2,inp,truth2,len(specs)+1));pairs.append((fam,part,inp,truth4))
    # Four reuse candidates over exact dev input; four independent holdout 4x, no pass cache.
    for i in (0,1,2,3,12,13,14,15):
        fam,part,inp,truth4=pairs[i];partition="review" if part=="dev" else "holdout";id=f"{partition}-{i:02d}-4x"
        specs.append(fixture(case,id,fam,partition,4,inp,truth4,len(specs)+1))
    scope={"schema":"cis.synthetic-scope/1","synthetic_only":True,"model":model_identity(),"fixtures":specs}
    (case/"scope.json").write_text(canon(scope));(case/"holdout-freeze.json").write_text(canon({"scope_sha":sha((case/"scope.json").read_bytes()),"ids":[s["id"] for s in specs if s["partition"]=="holdout"],"families":sorted({s["family"] for s in specs if s["partition"]=="holdout"})}))
    return case,specs
def stats(xs):
    a=sorted(xs);return {"p50_ms":statistics.median(a),"p95_ms":a[int(.95*(len(a)-1))]}
def main():
    case,specs=make();checks=[]
    def chk(v,name):
        if not v:raise AssertionError(name)
        checks.append(name)
    chk(sha((case/"scope.json").read_bytes())==json.loads((case/"holdout-freeze.json").read_text())["scope_sha"],"holdout frozen")
    chk(not ({s["family"] for s in specs if s["partition"]=="dev"}&{s["family"] for s in specs if s["partition"]=="holdout"}),"held-out motif families distinct")
    c=CognitiveCIS(case/"scope.json",case/"cis-cognitive-r1.sqlite")
    native_before=model_identity();native_calls=0;rows=[];baseline=[];cold=[];warm=[]
    for s in specs:
        _,x,t,source=c.snapshot(s["id"])
        r=native.rede();old=r.rodar;had="rodar" in r.__dict__;calls=[]
        def trace(y):
            o=old(y);calls.append(1);return o
        r.rodar=trace
        try:
            t0=time.perf_counter_ns();expected=native.aumentar(x,s["factor"],max_lado=s["max_lado"],modo="rede");baseline.append((time.perf_counter_ns()-t0)/1e6)
        finally:
            if had:r.rodar=old
            else:del r.rodar
        native_calls+=len(calls);chk(len(calls)==int(math.log2(s["factor"])),"native true FSRCNN calls "+s["id"])
        req=c.request(s["id"]);t0=time.perf_counter_ns();r=c.audit(req);cold.append((time.perf_counter_ns()-t0)/1e6)
        chk(r["state"]=="audited" and np.array_equal(r["output"],expected),"exact native BGR bytes "+s["id"])
        chk(r["approved"] and all(p["oracle_pass"] for p in r["passes"]),"independent DNN oracle each pass "+s["id"])
        chk(r["quality"]==quality(expected,t),"independent reconstruction metric "+s["id"])
        t0=time.perf_counter_ns();rep=c.audit(req);warm.append((time.perf_counter_ns()-t0)/1e6)
        chk(rep["reused"] and np.array_equal(rep["output"],expected) and not rep["graph_written"],"warm exact bytes and no graph "+s["id"])
        rows.append({"id":s["id"],"partition":s["partition"],"family":s["family"],"factor":s["factor"],"approved":r["approved"],"passes":r["passes"],"native_quality":r["quality"],"bicubic":r["bicubic"]})
        if s["id"]=="dev-00-2x":
            cv2.imwrite(str(case/"sample-low.png"),x);cv2.imwrite(str(case/"sample-native-2x.png"),r["output"]);cv2.imwrite(str(case/"sample-truth.png"),t)
    status=c.status()
    chk(native_calls==36 and c.native_calls==32 and c.dnn_calls==32,"36 native baseline passes vs 32 fresh candidate passes")
    chk(sum(p["reused"] for x in rows for p in x["passes"])==4,"four exact 2x reused for 4x composition")
    chk(all(not p["reused"] for x in rows if x["partition"]=="holdout" for p in x["passes"]),"holdout never uses prior pass experience")
    chk(status["ledger"]==28 and status["passes"]==16,"distinct ledger, dev/review verified intermediate cache")
    chk(c.db.execute("SELECT count(*) FROM nodes WHERE family IN ('radial','diagonal','waves','texture')").fetchone()[0]==0,"holdout not in semantic graph")
    chk(status["edges"]==4,"four independently observed typed composition links")
    ranked=c.retrieve([.5,.1,.2],5);all_nodes=[dict(x) for x in c.db.execute("SELECT * FROM nodes")]
    want=sorted(all_nodes,key=lambda r:(sum((r[k]-v)**2 for k,v in zip(("x","y","z"),(.5,.1,.2)))/(1+r["weight"]),r["k"]))[:5]
    chk(ranked==want,"weighted XYZ retrieval same exhaustive oracle")
    chk(c.compose([2,2])["state"]=="proposal_only" and c.compose([4,2])["state"]=="abstain","typed composition and rejection")
    chk(c.status()==status,"proposal no inference or graph")
    req=c.request("dev-00-2x");c.enqueue(req);c.enqueue(req);chk(len(c.pulse(1))==1 and c.pulse(1)==[],"persistent duplicate queue no second action")
    chk(c.status()["native_calls_this_process"]==32,"queue replay no native inference")
    chk(c.audit({**req,"source_digest":"0"*64})["reason"]=="stale_source","stale source abstains")
    chk(c.audit({**req,"revision":999})["reason"]=="stale_source","stale revision abstains")
    chk(c.audit({**req,"id":"private-image"})["approved"] is False,"unknown fixture refusal")
    img=case/"fixtures"/"dev-00-2x"/"input.png";raw=img.read_bytes();img.write_bytes(raw+b"tamper")
    try:chk(c.audit(req)["reason"]=="fixture byte digest changed","changed input bytes refused")
    finally:img.write_bytes(raw)
    c.close()
    c=CognitiveCIS(case/"scope.json",case/"cis-cognitive-r1.sqlite");r=c.audit(c.request("dev-00-2x"));chk(r["reused"] and c.native_calls==0 and c.dnn_calls==0,"separate reopen exact cache no inference")
    row=c.db.execute("SELECT k,out FROM ledger WHERE partition='dev' ORDER BY rowid LIMIT 1").fetchone();raw=row["out"];changed=bytes([raw[0]^1])+raw[1:]
    c.db.execute("UPDATE ledger SET out=? WHERE k=?",(changed,row["k"]));c.db.commit()
    try:chk(c.audit(req)["reason"]=="cached_receipt_corrupt","cached output corruption refused")
    finally:c.db.execute("UPDATE ledger SET out=? WHERE k=?",(raw,row["k"]));c.db.commit()
    chk(c.audit(req)["reused"],"restored receipt")
    c.close();chk(model_identity()==native_before,"native source and model hash unchanged")
    # Observational quality comparison (not a product promotion gate).
    wins=sum(r["native_quality"]["mse"]<r["bicubic"]["mse"] for r in rows);ties=sum(r["native_quality"]["mse"]==r["bicubic"]["mse"] for r in rows)
    result={"passed":len(checks),"checks":checks,"cases":rows,"approved":sum(r["approved"] for r in rows),"holdout_approved":sum(r["approved"] and r["partition"]=="holdout" for r in rows),"native_baseline":stats(baseline),"cold_audit":stats(cold),"warm_audit":stats(warm),"native_baseline_rodar_calls":native_calls,"candidate_native_rodar_calls":32,"candidate_independent_dnn_calls":32,"observational_quality":{"fsrcnn_better_mse":wins,"tie":ties,"bicubic_better_mse":len(rows)-wins-ties},"max_interior_luma_difference":max(p["interior_max_luma"] for r in rows for p in r["passes"]),"max_border_inclusive_luma_difference":max(p["border_inclusive_max_luma"] for r in rows for p in r["passes"]),"status":status,"model":native_before,"holdout_learning":False,"model_retrained":False,"no_private_images":True,"warm_speedup_vs_native":stats(baseline)["p50_ms"]/stats(warm)["p50_ms"]}
    (ROOT/"proof-r1.json").write_text(json.dumps(result,indent=2,sort_keys=True));print(json.dumps({k:v for k,v in result.items() if k not in ("checks","cases")}))
if __name__=="__main__":main()

