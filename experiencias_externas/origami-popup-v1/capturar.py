import os
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH'),args=['--no-sandbox','--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader'])
 q=b.new_page(viewport={'width':1440,'height':1000})
 q.on('pageerror',lambda e:print('ERR',e))
 q.goto(os.environ.get('ORIGAMI_URL','http://127.0.0.1:53214'),wait_until='domcontentloaded',timeout=45000)
 q.wait_for_function('window.popup3d && window.popup180',timeout=35000)
 q.locator('button[data-a="popup"]').first.evaluate('(e)=>e.click()')
 q.wait_for_timeout(1500)
 print(q.evaluate("({body: document.body.className, model:popup3d.st.nome, keys:Object.keys(popup3d.MODELOS), webgl: !!document.querySelector('#c3d').getContext('webgl')})"))
 q.evaluate("popup3d.carregar('castelo')")
 import base64,pathlib
 out=q.evaluate("""()=>{const P=popup3d,O=oficina,R=O.renderizador(),out={}; function take(k){R.render(O.cena(),O.cam());out[k]=R.domElement.toDataURL('image/png')};
 const ang=[0,45,90,135,180];ang.forEach(a=>{P.angulo(a);take('abertura-'+a)});ang.reverse().forEach(a=>{P.angulo(a);take('fechamento-'+a)});
 const a=structuredClone(P.st.pecas);let i=a.findIndex(x=>x.tipo==='caixa');i=i<0?0:i;const d=structuredClone(a[i]);d.id=Math.max(...a.map(x=>x.id||0))+1; a.push(d); P.definirPecas(a,'Controle de duplicação'); P.angulo(90); take('duplicado-90');const e=structuredClone(a);e[e.length-1].cor=0xff00ff;e[e.length-1].x=(e[e.length-1].x||0)+23;P.definirPecas(e,'Controle visível de posição e cor');P.angulo(90);take('deslocado-90');return out;}""")
 for k,v in out.items(): pathlib.Path(k+'.png').write_bytes(base64.b64decode(v.split(',')[1]))
 print("CAPTURAS:",sorted(out))
 b.close()
