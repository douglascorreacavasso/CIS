(()=>{"use strict";
const toolbar=document.querySelector("#cis-n10-lab .n10toolbar");if(!toolbar||!window.CISGlassN10)return;
const launch=document.createElement("button");launch.type="button";launch.id="cis-n10-glass-open";launch.dataset.cisMaterial="glass";launch.textContent="Bancada de vidro óptico";toolbar.append(launch);
const dlg=document.createElement("dialog");dlg.id="cis-glass-optics-dialog";dlg.setAttribute("aria-label","Bancada de vidro N10");
const close=document.createElement("button");close.type="button";close.className="cis-glass-close";close.textContent="Fechar bancada";close.style.cssText="margin:14px 18px 0";close.addEventListener("click",()=>dlg.close());
const host=document.createElement("div");host.id="cis-glass-host";dlg.append(close,host);document.body.append(dlg);let instance=null;
launch.addEventListener("click",()=>{dlg.showModal();if(!instance)instance=CISGlassN10.mount(host);else instance.refresh()});
})();
