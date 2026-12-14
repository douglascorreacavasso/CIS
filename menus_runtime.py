"""Runtime local para menus de navegação declarados e estados desativados."""
import json


def html_runtime(menus, desativados):
    dados=json.dumps({"menus":menus,"desativados":desativados},ensure_ascii=False).replace("<","\\u003c")
    return """<style>
#cis-menu-popup{position:fixed;z-index:100000;max-width:calc(100vw - 16px);max-height:calc(100vh - 16px);overflow:auto;min-width:180px;padding:6px;border-radius:9px;background:#172438;color:#fff;border:1px solid #64748b;box-shadow:0 8px 28px #0006;font:14px system-ui}
#cis-menu-popup[hidden]{display:none}
#cis-menu-popup a,#cis-menu-popup button{display:block;width:100%;box-sizing:border-box;text-align:left;padding:10px 12px;color:inherit;background:transparent;border:0;text-decoration:none;border-radius:5px;font:inherit}
#cis-menu-popup a:hover,#cis-menu-popup a:focus-visible,#cis-menu-popup button:not(:disabled):hover,#cis-menu-popup button:not(:disabled):focus-visible{background:#344762;outline:2px solid white;outline-offset:-2px}
#cis-menu-popup button:disabled{opacity:.55;cursor:not-allowed}
[data-cis-disabled="1"]{cursor:not-allowed}
</style><script type="application/json" id="cis-menu-dados">""" + dados + """</script>
<script>(function(){
const cfg=JSON.parse(document.getElementById('cis-menu-dados').textContent);
const popup=document.createElement('div');popup.id='cis-menu-popup';popup.hidden=true;popup.setAttribute('role','group');popup.setAttribute('aria-label','Opções de navegação');document.body.append(popup);
let ativo=null, gatilho=null, trilha=[];
const controle=e=>e.matches('button,a,[role=button]')?e:(e.querySelector('button,a,[role=button]')||e);
function fechar(voltar){if(!ativo)return;gatilho.setAttribute('aria-expanded','false');popup.hidden=true;const anterior=gatilho;ativo=null;gatilho=null;trilha=[];if(voltar)anterior.focus({preventScroll:true});}
for(const id of cfg.desativados){const e=document.getElementById(id);if(!e)continue;e.dataset.cisDisabled='1';const c=controle(e);c.setAttribute('aria-disabled','true');if(c.matches('button,input'))c.disabled=true;else c.tabIndex=-1;}
for(const id of Object.keys(cfg.menus)){const e=document.getElementById(id);if(!e)continue;const c=controle(e);c.setAttribute('aria-expanded','false');c.setAttribute('aria-controls',popup.id);}
window.cisMenuAbrir=function(el){
 if(!Object.prototype.hasOwnProperty.call(cfg.menus,el.id))return false;
 if(ativo===el){fechar(true);return true;}
 fechar(false);ativo=el;gatilho=controle(el);gatilho.setAttribute('aria-expanded','true');
 trilha=[{itens:cfg.menus[el.id],titulo:'Opções de navegação'}];render();return true;
};
function focaveis(){return [...popup.querySelectorAll('a,button:not(:disabled)')];}
function voltar(){if(trilha.length<=1){fechar(true);return;}const anterior=trilha.pop();render(anterior.indice);}
function render(foco){
 const nivel=trilha[trilha.length-1];popup.replaceChildren();popup.setAttribute('aria-label',nivel.titulo);
 if(trilha.length>1){const b=document.createElement('button');b.type='button';b.textContent='← Voltar';b.addEventListener('click',voltar);popup.append(b);}
 for(const item of nivel.itens){
   const sub=Array.isArray(item.filhos)&&item.filhos.length&&!item.desativado;
   const a=document.createElement(item.href&&!item.desativado&&!sub?'a':'button');a.textContent=item.texto;
   if(a.tagName==='A'){a.href=item.href;a.addEventListener('click',()=>fechar(false));}
   else if(sub){a.type='button';a.textContent+=' ›';a.setAttribute('aria-label',item.texto+', submenu');a.addEventListener('click',()=>{trilha.push({itens:item.filhos,titulo:item.texto,indice:focaveis().indexOf(a)});render();});}
   else{a.type='button';a.disabled=true;a.title='Destino não reproduzido ou opção desativada';}
   popup.append(a);
 }
 popup.hidden=false;const r=gatilho.getBoundingClientRect();popup.style.left=Math.max(8,Math.min(r.left,innerWidth-popup.offsetWidth-8))+'px';
 popup.style.top=Math.max(8,Math.min(r.bottom+6,innerHeight-popup.offsetHeight-8))+'px';
 const L=focaveis();if(L.length)(L[foco]||L[0]).focus({preventScroll:true});
}
// Captura antes de render() substituir o botão do submenu. Na fase de
// bubbling, o botão antigo já saiu do DOM e contains() dava falso.
document.addEventListener('click',e=>{if(ativo&&!e.composedPath().includes(ativo)&&!e.composedPath().includes(popup))fechar(false);},true);
document.addEventListener('focusin',e=>{if(ativo&&!ativo.contains(e.target)&&!popup.contains(e.target))fechar(false);});
document.addEventListener('keydown',e=>{if(!ativo)return;if(e.key==='Escape'){e.preventDefault();fechar(true);}
 else if(popup.contains(e.target)&&e.key==='ArrowLeft'&&trilha.length>1){e.preventDefault();voltar();}
 else if(popup.contains(e.target)&&['ArrowDown','ArrowUp','Home','End'].includes(e.key)){const L=focaveis();if(!L.length)return;e.preventDefault();let i=L.indexOf(document.activeElement);i=e.key==='Home'?0:e.key==='End'?L.length-1:(i+(e.key==='ArrowDown'?1:-1)+L.length)%L.length;L[i].focus({preventScroll:true});L[i].scrollIntoView({block:'nearest',inline:'nearest'});}});
window.addEventListener('resize',()=>fechar(false));window.addEventListener('scroll',()=>fechar(false),{passive:true});
})();</script>"""
