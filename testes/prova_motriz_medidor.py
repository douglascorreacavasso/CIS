"""Pre-registered synthetic A/B proof of real CIS API and opt-in MOTRIZ visual detector."""
import json,sys,os,hashlib,subprocess,unittest,random
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from comparar_capturas import comparar
from motriz_medidor.adaptador import DELTA_E_MAX,DELTA_E_MEAN
ROOT=Path(__file__).resolve().parents[1]

def page(seed):
    rng=random.Random(seed)
    im=Image.new("RGB",(128,128),(238,241,245));d=ImageDraw.Draw(im)
    d.rectangle((0,0,127,17),fill=(25,48,74));d.rectangle((6,5,45,11),fill=(190,212,221))
    # Synthetic form: cards, schematic text and controls; no screen captures.
    for y in (28,60,92):
        d.rounded_rectangle((8,y,119,y+22),radius=4,fill=(250,250,250),outline=(160,175,185))
        d.rectangle((12,y+3,28+rng.randrange(12),y+7),fill=(70,82,100))
        d.rectangle((12,y+12,75,y+17),outline=(133,146,155),fill=(239,242,244))
        d.rectangle((82,y+4,114,y+18),fill=(40,132,154))
    return np.asarray(im).copy()

def edit(x,kind,seed):
    y=x.copy();rng=np.random.default_rng(seed)
    # Each positive occupies known tile(s); physical rationale independent of thresholds.
    if kind=="structure":
        y[42:51,40:70]=[30,45,50]
    elif kind=="chromatic":
        q=y[64:79,86:111].astype(np.int16)+[13,-13,10];y[64:79,86:111]=np.clip(q,0,255)
    elif kind=="luminance":
        q=y[96:111,86:111].astype(np.int16)+[11,11,11];y[96:111,86:111]=np.clip(q,0,255)
    elif kind=="textform":
        y[32:36,13:28]=[250,250,250]
    elif kind=="subthreshold":
        # Counterexample: tiny low-contrast change, intended to be reported honestly.
        q=y[69:71,90:92].astype(np.int16)+[2,2,2];y[69:71,90:92]=np.clip(q,0,255)
    elif kind=="quantization":
        y=np.clip(y.astype(np.int16)+rng.integers(-1,2,size=y.shape),0,255).astype(np.uint8)
    elif kind!="identical":raise ValueError(kind)
    truth=np.any(x!=y,axis=2) if kind not in ("identical","quantization") else np.zeros(x.shape[:2],dtype=bool)
    return y,truth

def main(out):
    cases=[];notes=[];fixtures=out/"fixtures";fixtures.mkdir(exist_ok=False)
    # Frozen before scoring; no threshold fit on these cases.
    seeds=((211,"train"),(371,"holdout"),(991,"holdout"))
    kinds=("structure","chromatic","luminance","textform","subthreshold","quantization","identical")
    for seed,split in seeds:
        a=page(seed);orig=fixtures/f"ref-{seed}.png";Image.fromarray(a).save(orig)
        for kind in kinds:
            b,truth=edit(a,kind,seed);target=fixtures/f"{seed}-{kind}.png";Image.fromarray(b).save(target)
            baseline=comparar(orig,target);new=comparar(orig,target,motriz=True)
            extra=new.pop("motriz");assert new==baseline
            assert extra["estado"]=="medido" and extra["homologado"] is False
            case={"seed":seed,"split":split,"family":kind,"baseline":{"tp":0,"fp":0,"fn":0,"tn":0},"candidate":{"tp":0,"fp":0,"fn":0,"tn":0},"new_tiles":0}
            for tile in extra["tiles"]:
                x,y,w,h=tile["caixa_px"];expected=bool(truth[y:y+h,x:x+w].any())
                for label,flag in (("baseline",tile["alerta_rgb"]),("candidate",tile["alerta"])):
                    k="tp" if flag and expected else "fp" if flag else "fn" if expected else "tn";case[label][k]+=1
                assert not tile["alerta_rgb"] or tile["alerta"]
                if tile["alerta"] and not tile["alerta_rgb"]:case["new_tiles"]+=1
            cases.append(case)
            if kind=="chromatic" and seed==371:
                # Artifact proof: same reference, altered candidate and annotated heat overlay.
                overlay=Image.fromarray(b);d=ImageDraw.Draw(overlay)
                for tile in extra["tiles"]:
                    if tile["alerta"]: 
                        x,y,w,h=tile["caixa_px"];d.rectangle((x,y,x+w-1,y+h-1),outline=(245,80,20),width=2)
                sheet=Image.new("RGB",(384,148),(16,27,39));sheet.paste(Image.fromarray(a),(0,20));sheet.paste(Image.fromarray(b),(128,20));sheet.paste(overlay,(256,20))
                d=ImageDraw.Draw(sheet);d.text((4,3),"Referência",fill="white");d.text((132,3),"Alteração",fill="white");d.text((260,3),"Alertas MOTRIZ",fill="white")
                sheet.save(out/"evidencia-visual.png")
    # Native consumer CLI via __main__, same interpreter and explicit dependencies.
    ref=fixtures/"ref-371.png";cand=fixtures/"371-chromatic.png"
    cli=subprocess.check_output([sys.executable,"-B","-c",f"import sys,runpy;sys.path[:0]={sys.path[:2]!r};sys.argv=['comparar_capturas.py']+sys.argv[1:];runpy.run_path({str(ROOT/'comparar_capturas.py')!r},run_name='__main__')",str(ref),str(cand),"--motriz"],text=True)
    cli_data=json.loads(cli);assert cli_data==comparar(ref,cand,motriz=True)
    # Original default native regression and known boundaries.
    tiny=fixtures/"tiny.png";Image.new("RGB",(8,8)).save(tiny)
    assert comparar(tiny,tiny,motriz=True)["motriz"]["estado"]=="abster"
    try:comparar(tiny,cand,motriz=True);raise AssertionError("dimension mismatch accepted")
    except ValueError:pass
    suite=unittest.defaultTestLoader.discover(str(ROOT/"testes"),pattern="test_comparar_capturas.py")
    regression=unittest.TextTestRunner(stream=sys.stderr,verbosity=1).run(suite);assert regression.wasSuccessful()
    summary={}
    for split in ("train","holdout"):
        chosen=[c for c in cases if c["split"]==split]
        summary[split]={}
        for label in ("baseline","candidate"):
            counts={k:sum(q[label][k] for q in chosen) for k in ("tp","fp","fn","tn")}
            counts["recall"]=counts["tp"]/max(1,counts["tp"]+counts["fn"]);summary[split][label]=counts
        summary[split]["added_alerts"]=sum(q["new_tiles"] for q in chosen)
    h=summary["holdout"]
    # Gate predeclared: >=20 percentage points recall gain with no additional FP;
    # also no regression in legacy alerts by construction.
    gate=h["candidate"]["recall"]-h["baseline"]["recall"]>=.20 and h["candidate"]["fp"]<=h["baseline"]["fp"]
    receipt={"schema":"cis.motriz.synthetic-ab.v1","criteria":{"delta_e_max":DELTA_E_MAX,"delta_e_mean":DELTA_E_MEAN,"recall_gain_min":.2,"additional_fp_max":0,"fixed_seeds":[211,371,991]},"summary":summary,"cases":cases,"cli_parity":True,"default_report_unchanged":True,"regression_tests":regression.testsRun,"dimension_guard":True,"gate":gate,
             "limits":["synthetic raster forms only","no OCR or site semantics","no live capture or device","small low-contrast lesions can remain undetected","thresholds not universal visual standards","no promotion"]}
    (out/"receipt.json").write_text(json.dumps(receipt,indent=2),encoding="utf8")
    print(json.dumps({"summary":summary,"gate":gate,"regression":regression.testsRun}))
    return 0 if gate else 2

if __name__=="__main__":raise SystemExit(main(Path(sys.argv[1])))

