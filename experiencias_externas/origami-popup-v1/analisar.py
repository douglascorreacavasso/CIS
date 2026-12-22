from pathlib import Path
import argparse,json,hashlib
from comparar_capturas import salvar
import diario_aprendizado as diario
p=argparse.ArgumentParser(); p.add_argument('pasta');p.add_argument('saida');p.add_argument('--origami',required=True); args=p.parse_args()
root=Path(args.pasta); out=Path(args.saida); out.mkdir(parents=True,exist_ok=True)
diario.PASTA=str(out);diario.REG=str(out/'registro');diario.REDE=str(out/'rede_cis_snapshot.json')
cis="07e3182be9fc62fd3257e64cc961e58abcd5e0c5"
pares=[(f'volta-{a}',f'abertura-{a}',f'fechamento-{a}',a,'mesma_pose') for a in range(0,181,45)]
pares += [(x,'abertura-90',x,90,'controle_falha_visual') for x in ['duplicado-90','deslocado-90']]
rows=[]
for caso,x,y,ang,classe in pares:
 if not (root/(x+'.png')).is_file() or not (root/(y+'.png')).is_file(): continue
 a,b=root/(x+'.png'),root/(y+'.png')
 state=salvar(a,b,out/(caso+'.json'),out/(caso+'-mapa.png'))
 reg=dict(caso=caso,angulo=ang,comparacao=classe,referencia_sha256=hashlib.sha256(a.read_bytes()).hexdigest(),comparado_sha256=hashlib.sha256(b.read_bytes()).hexdigest(),cis_revisao=cis,origami_revisao=args.origami,dimensoes=[state['largura'],state['altura']],regioes_prioritarias=state['regioes'][:3],opcoes=dict(modo='origami_popup_visual',tela=classe),contagem=dict(popup_mae_rgb=state['mae_rgb_0_255'],popup_desvio_20_pct=state['pixels_desvio_maior_que_20_pct'],popup_pixels_diferentes_pct=state['pixels_diferentes_pct']))
 diario.registrar("origami_popup_visual_"+classe,reg);rows.append(reg)
 if classe=='mesma_pose': print(caso,reg['contagem'])
 else: print(caso,'controle',reg['contagem'])
assert rows
r=json.loads(Path(diario.REDE).read_text())
assert sum(r['eventos'].values())==len(rows) and r['nos']['analise/popup_mae_rgb']['n']==len(rows)
(out/'resultado.json').write_text(json.dumps(dict(experiencias=rows,dominio='renderizacao do canvas sob camera fixa; não certifica colisões ocultas',rede=dict(eventos=r['eventos'],numero_de_nos=len(r['nos']),natureza='digestao estatistica nativa CIS; sem treinamento neural')),ensure_ascii=False,indent=2))
