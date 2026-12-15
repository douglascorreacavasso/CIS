"""Reproduz comparação das silhuetas do ORIGAMI com função original do CIS.
Uso a partir da raiz do CIS: python ferramentas/experimento_origami_silhuetas.py
"""
import json,sys
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from comparar_capturas import _medir
def decode(s):
    if len(s)!=256:raise ValueError('Esperado 32x32 bits')
    return np.repeat(np.unpackbits(np.frombuffer(bytes.fromhex(s),dtype=np.uint8)).reshape(32,32,1).astype(np.int16)*255,3,axis=2)
def run():
    report=json.loads((root/'experiencias_externas/origami_reparo_silhuetas_20261215.json').read_text(encoding='utf8'))
    rows=[]
    for row in report['rows']:
        x,y=decode(row['before_hex']),decode(row['after_hex'])
        r,_=_medir(x,y)
        ctrl=y.copy();ctrl[0,0,:]=255-ctrl[0,0,:]
        t,_=_medir(x,ctrl)
        assert r['mae_rgb_0_255']==row['mae'] and r['pixels_diferentes_pct']==row['different_pct']
        assert t['mae_rgb_0_255']==row['control_mae'] and t['pixels_diferentes_pct']==row['control_different_pct']
        assert int((x[:,:,0]>0).sum())==row['foreground_pixels']
        rows.append(dict(id=row['id'],dir=row['dir'],foreground_pixels=row['foreground_pixels'],mae=r['mae_rgb_0_255'],different_pct=r['pixels_diferentes_pct'],control_different_pct=t['pixels_diferentes_pct']))
    return rows
if __name__=='__main__':print(json.dumps(run(),indent=2))
