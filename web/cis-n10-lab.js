(()=>{"use strict";
const tabs=document.querySelector("#cis-study .ss-tabs");if(!tabs||!window.CISN10)return;
const launch=document.createElement("button"); launch.type="button";launch.className="ss-btn";launch.id="cis-n10-open";launch.textContent="Laboratório N10";tabs.append(launch);
const dlg=document.createElement("dialog");dlg.id="cis-n10-lab";dlg.setAttribute("aria-labelledby","cis-n10-title");
dlg.innerHTML='<div class="n10top"><div><h2 id="cis-n10-title">Oficina de efeitos N10</h2><span>Vidro · metal · resina · iluminação aparente CSS. Não é ray tracing.</span></div><button type="button" id="n10-close" data-cis-material="metal">Fechar</button></div><div class="n10body"><div class="n10toolbar"><label>Site de demonstração local <select id="n10-site"><option value="login_vidro_v3">Login de vidro</option><option value="login_luminaria_neon">Luminária neon</option></select></label><button type="button" id="n10-export" data-cis-material="glass">Exportar HTML autônomo</button><button type="button" id="n10-css" data-cis-material="metal">Baixar CSS</button><button type="button" id="n10-export-neon" data-cis-material="resin" disabled>Exportar luminária</button></div><p>O N10 só atua nos controles assinalados. Os eventos, formulários, texto e outros elementos do site permanecem originais. O brilho segue o apontador, não o olhar ou a câmera.</p><div class="n10materials"><button type="button" data-cis-material="glass" id="n10-glass">Vidro azul</button><button type="button" data-cis-material="metal" id="n10-metal">Aço escovado</button><button type="button" data-cis-material="resin" id="n10-resin">Resina verde</button><button type="button" data-cis-material="glass" disabled>Indisponível</button></div><div class="n10grid"><section><h3>N1 · original</h3><iframe id="n10-original" title="Site original" sandbox="allow-scripts"></iframe></section><section><h3>N10 · material aplicado</h3><iframe id="n10-enhanced" title="Site com efeito N10" sandbox="allow-scripts"></iframe></section></div><output id="n10-status" aria-live="polite">Pronto. Nenhum site externo foi alterado.</output></div>';
document.body.append(dlg);CISN10.setLevel(dlg,10);
const $=id=>dlg.querySelector("#"+id),sites=new Set(["login_vidro_v3","login_luminaria_neon"]);
function update(){const value=$("n10-site").value;if(!sites.has(value))return;$("n10-export-neon").disabled=value!=="login_luminaria_neon";const prefix="/web/efeitos_videos/"+value+"/index.html?cis-static=1&cis-n10=";$("n10-original").src=prefix+"1";$("n10-enhanced").src=prefix+"10"}
launch.addEventListener("click",()=>{update();dlg.showModal()});
$("n10-close").addEventListener("click",()=>dlg.close());
$("n10-site").addEventListener("change",update);
dlg.addEventListener("close",()=>{$("n10-original").removeAttribute("src");$("n10-enhanced").removeAttribute("src")});
function save(name,content,type){const b=new Blob([content],{type});const a=document.createElement("a"),url=URL.createObjectURL(b);a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000)}
async function source(path){const r=await fetch(path,{credentials:"same-origin"});if(!r.ok)throw Error("Arquivo indisponível");return r.text()}
async function doExport(cssOnly){const status=$("n10-status");try{const css=await source("/web/cis-n10.css");if(cssOnly){save("cis-n10.css",css,"text/css");status.textContent="CSS exportado; adicione os atributos do exemplo HTML.";return}
 const js=await source("/web/cis-n10.js");
 const html='<!doctype html><html lang="pt-BR" data-cis-nivel="10"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>CIS N10 · efeito portátil</title><style>body{background:#0c1720;padding:24px;font:16px system-ui;color:#edf8ff}button{font:inherit;padding:14px 22px;margin:12px;cursor:pointer}'+css+'</style><h1>Materiais N10</h1><p>Exemplo autônomo. Para seu próprio site, copie CSS, script e atributos; os eventos originais permanecem.</p><button data-cis-material="glass">Vidro</button><button data-cis-material="metal">Metal</button><button data-cis-material="resin">Resina</button><script>'+js.replace(/<\/script/gi,"<\\/script")+'<\/script></html>';
 save("cis-n10-portatil.html",html,"text/html");status.textContent="HTML autônomo exportado. CSS e script incluídos."}catch(e){status.textContent=e.message}}
async function exportNeon(){
 const status=$("n10-status");
 if($("n10-site").value!=="login_luminaria_neon")return;
 try{
  const page=await source("/web/efeitos_videos/login_luminaria_neon/index.html");
  const doc=new DOMParser().parseFromString(page,"text/html");
  const resources=new Map([["../../cis-n10.css","/web/cis-n10.css"],["../../cis-n10-optics.css","/web/cis-n10-optics.css"],["../../cis-n10.js","/web/cis-n10.js"]]);
  for(const el of doc.querySelectorAll("link[href],script[src]")){
   const attr=el.tagName==="LINK"?"href":"src",rel=el.getAttribute(attr),path=resources.get(rel);
   if(!path)throw Error("Recurso não previsto: exportação cancelada.");
   const inline=doc.createElement(el.tagName==="LINK"?"style":"script");
   inline.textContent=await source(path);el.replaceWith(inline);resources.delete(rel);
  }
  if(resources.size||doc.querySelector("[src],[srcset],iframe,object,embed"))throw Error("Recursos externos ou incompletos: exportação cancelada.");
  doc.documentElement.dataset.cisExport="10";
  save("cis-luminaria-n10-autonoma.html","<!doctype html>\n"+doc.documentElement.outerHTML,"text/html");
  status.textContent="Luminária N10 exportada, com todos os recursos locais incorporados.";
 }catch(e){status.textContent=e.message}
}
$("n10-export-neon").onclick=exportNeon;
$("n10-export").onclick=()=>doExport(false);$("n10-css").onclick=()=>doExport(true);
})();
