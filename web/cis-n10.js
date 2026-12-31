/* CIS N10: ponteiro local, nenhuma webcam ou rede; nao substitui eventos dos controles. */
(function(root){
 "use strict";
 const selector='[data-cis-material]';
 const materials=new Set(['glass','metal','resin']);
 const motion=matchMedia('(prefers-reduced-motion: reduce)');
 let raf=0,pending=null,active=null;
 function reset(el){if(!el)return;el.style.removeProperty('--cis-luz-x');el.style.removeProperty('--cis-luz-y')}
 function eligible(el){return el&&materials.has(el.dataset.cisMaterial)&&el.closest('[data-cis-nivel="10"]')&&!el.matches(':disabled,[aria-disabled="true"]')}
 function paint(){raf=0;const p=pending;pending=null;if(!p||motion.matches||!eligible(p.el)){reset(active);active=null;return}
  if(active!==p.el){reset(active);active=p.el}
  const rect=p.el.getBoundingClientRect();if(rect.width<=0||rect.height<=0)return;
  const norm=(v)=>Math.max(0,Math.min(100,v));
  p.el.style.setProperty('--cis-luz-x',norm((p.x-rect.left)*100/rect.width).toFixed(1)+'%');
  p.el.style.setProperty('--cis-luz-y',norm((p.y-rect.top)*100/rect.height).toFixed(1)+'%');
 }
 function move(e){if(motion.matches||e.pointerType==='touch')return;const el=e.target.closest?.(selector);if(!eligible(el)){leave();return}pending={el,x:e.clientX,y:e.clientY};if(!raf)raf=requestAnimationFrame(paint)}
 function leave(){pending=null;if(raf){cancelAnimationFrame(raf);raf=0}reset(active);active=null}
 document.addEventListener('pointermove',move,{passive:true});
 document.addEventListener('pointerout',e=>{if(active&&!active.contains(e.relatedTarget))leave()},{passive:true});
 document.addEventListener('pointercancel',leave,{passive:true});
 root.addEventListener('blur',leave);motion.addEventListener?.('change',leave);
 function setLevel(scope,n){if(!scope||!(n===1||n===10))throw TypeError('Nivel invalido');leave();scope.dataset.cisNivel=String(n)}
 function tag(scope,query,material){if(!materials.has(material))throw TypeError('Material invalido');scope.querySelectorAll(query).forEach(el=>{if(el.matches('button,a,input[type=button],input[type=submit]'))el.dataset.cisMaterial=material})}
 root.CISN10=Object.freeze({setLevel,tag});
})(window);
