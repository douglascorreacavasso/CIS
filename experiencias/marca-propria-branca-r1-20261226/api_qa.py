import os,json,base64,hashlib
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parent
os.environ['CIS_SAIDAS_DIR']=str(ROOT/'api-data')
import marca_api as A
from bench import fixture
A.OF._gravar({'ligada':False,'cenarios':0,'testes':0,'promovidas':0,'populacao':{}})
enc=lambda x:'data:image/png;base64,'+base64.b64encode(cv2.imencode('.png',x)[1]).decode()
def call(route,d):return A.tratar_serializado('/api/marca/'+route,d)
clean,obs,brush,prot,_,_,_,_=fixture(99101,'holdout',0)
upload=call('enviar',{'sessao':'synthetic_native_route','nome':'fixture-own.png','imagem':enc(obs)})
base={'sessao':upload['sessao'],'idx':upload['idx'],'pincel':enc(brush),'proteger':enc(prot)}
p=Path(A.BASE)/upload['sessao'];original=p/'00.png';sha=lambda a:hashlib.sha256(a.read_bytes()).hexdigest();before=sha(original)
scan=call('escanear',base)
try:call('previa_branco_r1',dict(base,marca_propria=False));reject=False
except ValueError:reject=True
preview=call('previa_branco_r1',dict(base,marca_propria=True))
again=call('previa_branco_r1',dict(base,marca_propria=True))
out=p/preview['previa'].split('?')[0].split('/')[-1];mask=p/preview['mascara'].split('?')[0].split('/')[-1]
J=cv2.imread(str(out));M=cv2.imread(str(mask),0)>0
source=cv2.imread(str(original));changed=np.any(J!=source,axis=2)
# No mark brush -> no output preview, no new overwrites.
blank=call('previa_branco_r1',dict(base,marca_propria=True,pincel=enc(np.zeros_like(brush))))
proof={'upload_native':upload['w']==obs.shape[1] and upload['h']==obs.shape[0],'scan_native':(p/'00_pincel.png').exists(),'rights_reject':reject,'preview_success':not preview['abstencao'],'copy_count':preview['copias'],'preview_pixels':preview['pixels'],'output_shape':J.shape==source.shape,'original_hash_exact':sha(original)==before,'protected_exact':not np.any(changed&(prot>0)),'outside_mask_exact':not np.any(changed&~M),'reported_changes_exact':int(changed.sum())==preview['pixels'],'idempotent_path':preview['previa'].split('?')[0]==again['previa'].split('?')[0],'preview_not_accepted':not any(p.glob('00_resultado*')),'no_result_history':not any(p.glob('00_resultado_historico*')),'abstention_blank':blank['abstencao'],'no_office_worker':A.OF._fio is None,'source_unchanged':np.array_equal(source,obs),'only_synthetic':True}
(ROOT/'api-proof.json').write_text(json.dumps(proof,indent=2));print(json.dumps(proof,indent=2))
