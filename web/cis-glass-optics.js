/* Native CIS optical glass: original rounded-slab approximation. No WebGL, third-party assets, network or camera in render. */
(function(global){
 "use strict";
 const clamp=(v,a=0,b=1)=>Math.min(b,Math.max(a,v));
 const specs=[
  {id:"clear",label:"Entrar",name:"Cristal incolor",ior:1.52,through:[.98,.99,.995],frost:0},
  {id:"blue",label:"Abrir",name:"Vidro azul",ior:1.51,through:[.66,.84,.99],frost:0},
  {id:"amber",label:"Salvar",name:"Vidro âmbar",ior:1.53,through:[.99,.78,.47],frost:0},
  {id:"smoke",label:"Aplicar",name:"Vidro fumê",ior:1.50,through:[.65,.70,.76],frost:0},
  {id:"frost",label:"Exportar",name:"Vidro fosco",ior:1.51,through:[.94,.97,.99],frost:.38}
 ];
 const lin=new Float32Array(256);for(let i=0;i<256;i++){let q=i/255;lin[i]=q<=.04045?q/12.92:((q+.055)/1.055)**2.4}
 const encode=v=>{v=clamp(v);return Math.round(255*(v<=.0031308?12.92*v:1.055*Math.pow(v,1/2.4)-.055))};
 function geometry(x,y,w,h,ior){
  const r=Math.min(23,h*.28,w*.25),u=x-w/2,v=y-h/2;
  const qx=Math.abs(u)-w/2+r,qy=Math.abs(v)-h/2+r;
  const ax=Math.max(qx,0),ay=Math.max(qy,0),length=Math.hypot(ax,ay);
  const d=r-length-Math.min(Math.max(qx,qy),0);
  if(d<-.7)return null;
  let gx,gy;if(length>1e-8){gx=Math.sign(u)*ax/length;gy=Math.sign(v)*ay/length}
  else if(qx>qy){gx=Math.sign(u);gy=0}else{gx=0;gy=Math.sign(v)}
  const edge=clamp(1-d/15),slope=Math.sin(edge*Math.PI/2);
  let nx=gx*slope+u/(w/2)*.07*(1-slope),ny=gy*slope+v/(h/2)*.07*(1-slope);
  const n2=nx*nx+ny*ny;if(n2>.9999){let k=Math.sqrt(.9999/n2);nx*=k;ny*=k}
  const nz=Math.sqrt(Math.max(.0001,1-nx*nx-ny*ny)),eta=1/ior;
  const k=Math.sqrt(Math.max(0,1-eta*eta*(1-nz*nz))),factor=eta*nz-k,tz=-eta+factor*nz;
  const thickness=24,dx=factor*nx*thickness/(-tz),dy=factor*ny*thickness/(-tz);
  const f0=((ior-1)/(ior+1))**2,fresnel=f0+(1-f0)*Math.pow(1-nz,5);
  return {d,nx,ny,nz,gx,gy,edge,dx,dy,fresnel};
 }
 function scene(ctx,w,h,dpr){
  ctx.setTransform(dpr,0,0,dpr,0,0);
  const bg=ctx.createLinearGradient(0,0,w,h);bg.addColorStop(0,"#e8e6dd");bg.addColorStop(.48,"#c4d1ce");bg.addColorStop(1,"#ded2ba");ctx.fillStyle=bg;ctx.fillRect(0,0,w,h);
  ctx.save();ctx.translate(w*.42,h*.5);ctx.rotate(-.47);
  ctx.fillStyle="#97bac0aa";ctx.fillRect(-w*.65,-48,w*1.55,96);
  ctx.fillStyle="#cfae8290";ctx.fillRect(-w*.85,94,w*1.7,47);
  ctx.restore();
  ctx.lineWidth=1;ctx.strokeStyle="#193d4b25";
  for(let j=-h;j<w+h;j+=29){ctx.beginPath();ctx.moveTo(j,0);ctx.lineTo(j+h*.9,h);ctx.stroke()}
  ctx.strokeStyle="#ffffff86";for(let j=-h;j<w+h;j+=29){ctx.beginPath();ctx.moveTo(j+1.4,0);ctx.lineTo(j+h*.9+1.4,h);ctx.stroke()}
  ctx.lineWidth=1.2;ctx.strokeStyle="#355b6226";
  for(let j=20;j<h;j+=45){ctx.beginPath();ctx.moveTo(0,j);ctx.lineTo(w,j);ctx.stroke()}
  ctx.setTransform(1,0,0,1,0,0);
 }
 function sample(data,W,H,x,y,k){
  x=clamp(x,0,W-1);y=clamp(y,0,H-1);const a=Math.floor(x),b=Math.floor(y),c=Math.min(a+1,W-1),d=Math.min(b+1,H-1),u=x-a,v=y-b;
  return (lin[data[(b*W+a)*4+k]]*(1-u)+lin[data[(b*W+c)*4+k]]*u)*(1-v)+(lin[data[(d*W+a)*4+k]]*(1-u)+lin[data[(d*W+c)*4+k]]*u)*v;
 }
 function drawGlass(canvas,spec,back,W,H,dpr,rect,board){
  const w=rect.width,h=rect.height,pw=Math.max(1,Math.round(w*dpr)),ph=Math.max(1,Math.round(h*dpr));
  canvas.width=pw;canvas.height=ph;const ctx=canvas.getContext("2d");if(!ctx)throw new Error("Canvas indisponível");
  const img=ctx.createImageData(pw,ph),out=img.data;
  let maxShift=0;
  const ox=rect.left-board.left,oy=rect.top-board.top;
  for(let py=0;py<ph;py++)for(let px=0;px<pw;px++){
   const x=(px+.5)/dpr,y=(py+.5)/dpr,i=(py*pw+px)*4,g=geometry(x,y,w,h,spec.ior);if(!g)continue;
   maxShift=Math.max(maxShift,Math.hypot(g.dx,g.dy));
   const X=(ox+x+g.dx)*dpr,Y=(oy+y+g.dy)*dpr,light=clamp(-g.nx*.55-g.ny*.58+g.nz*.60),f=g.fresnel;
   const specular=Math.pow(light,24)*.55,softbox=Math.exp(-Math.pow((y/h-.19)/.065,2))*Math.sin(Math.PI*clamp(x/w))*.085;
   const edgeLite=clamp(-g.gx*.68-g.gy*.68),edgeShade=clamp(g.gx*.45+g.gy*.65);
   const thinRim=Math.exp(-Math.pow((g.d-1.6)/1.3,2)),innerRim=Math.exp(-Math.pow((g.d-9.8)/2.4,2));
   const rimSpec=thinRim*(.10+.58*edgeLite)+innerRim*.10*edgeLite,shade=thinRim*.10+innerRim*.18*edgeShade;
   for(let k=0;k<3;k++){
    const dispersion=(k-1)*g.edge*.72*dpr;
    let val=sample(back,W,H,X+dispersion*g.gx,Y+dispersion*g.gy,k);
    if(spec.frost){const rr=3.2*dpr;const bl=(sample(back,W,H,X+rr,Y,k)+sample(back,W,H,X-rr,Y,k)+sample(back,W,H,X,Y+rr,k)+sample(back,W,H,X,Y-rr,k)+val*2)/6;val=val*(1-spec.frost)+bl*spec.frost}
    const absorb=Math.pow(spec.through[k],.95+.45*g.edge);
    const reflection=(.42+.43*edgeLite-.25*edgeShade)*(k===2?1.06:1);
    let L=val*absorb*(1-f)+reflection*f+specular+softbox+rimSpec-shade;
    if(spec.frost)L=L*(1-spec.frost*.30)+.86*spec.frost*.30;
    out[i+k]=encode(L);
   }
   out[i+3]=Math.round(clamp(g.d+.7)*255);
  }
  ctx.putImageData(img,0,0);return maxShift;
 }
 function mount(host,{canExport=true,forceFallback=false}={}){
  if(!(host instanceof HTMLElement))throw TypeError("Host inválido");
  host.classList.add("cis-glass-lab");
  host.innerHTML='<div class="cis-glass-heading"><div><h2>CIS N10 · bancada de vidro</h2><p>Cinco materiais transparentes com desvio óptico aproximado. As linhas atrás se deslocam nas bordas do vidro; os rótulos são botões HTML reais.</p></div></div><div class="cis-glass-toolbar"><button type="button" data-level="1" aria-pressed="false">N1 · simples</button><button type="button" data-level="10" aria-pressed="true">N10 · vidro óptico</button>'+(canExport?'<button type="button" data-save>Exportar painel autônomo</button>':'')+'</div><div class="cis-glass-board" data-mode="10"><canvas class="cis-glass-backdrop" aria-hidden="true"></canvas><p class="cis-glass-boardtop">Fundo de teste · padrão contínuo</p><div class="cis-glass-grid"></div></div><output class="cis-glass-status" aria-live="polite">Pronto. Cinco controles de demonstração.</output><p class="cis-glass-help">Aproximação de lente e Fresnel por amostragem de um único fundo 2D. Não é ray tracing, nem refração multicamada física. Sem câmera, credenciais ou rede durante o render.</p>';
  const board=host.querySelector(".cis-glass-board"),back=host.querySelector(".cis-glass-backdrop"),grid=host.querySelector(".cis-glass-grid"),status=host.querySelector(".cis-glass-status");
  const controls=[];
  for(const spec of specs){const cell=document.createElement("div");cell.className="cis-glass-cell";const button=document.createElement("button");button.type="button";button.className="cis-glass-action";button.dataset.glass=spec.id;const c=document.createElement("canvas");c.setAttribute("aria-hidden","true");const text=document.createElement("span");text.textContent=spec.label;const caption=document.createElement("p");caption.textContent=spec.name;button.append(c,text);cell.append(button,caption);grid.append(cell);controls.push({spec,button,c});button.addEventListener("click",()=>{status.textContent='Ação de demonstração: '+spec.label;status.dataset.action=spec.id})}
  let frame=0,disposed=false,mode=10;
  function fallback(){board.dataset.optics="fallback";for(const o of controls){o.button.removeAttribute("data-rendered");o.button.removeAttribute("data-max-shift");o.c.style.display="none"}}
  function render(){
   frame=0;if(disposed)return;const b=board.getBoundingClientRect();if(!b.width||!b.height)return;
   if(forceFallback){fallback();return}
   const dpr=Math.min(1.5,Math.max(1,global.devicePixelRatio||1),Math.sqrt(1300000/(b.width*b.height)));
   try{
    const W=Math.max(1,Math.round(b.width*dpr)),H=Math.max(1,Math.round(b.height*dpr));
    back.width=W;back.height=H;const ctx=back.getContext("2d",{willReadFrequently:true});if(!ctx)throw new Error("Canvas indisponível");
    scene(ctx,b.width,b.height,dpr);const pixels=ctx.getImageData(0,0,W,H).data;
    if(mode===1){fallback();board.dataset.optics="simple";return}
    const start=performance.now();let max=0;
    for(const o of controls){o.c.style.display="";const shift=drawGlass(o.c,o.spec,pixels,W,H,dpr,o.button.getBoundingClientRect(),b);o.button.dataset.rendered="true";o.button.dataset.maxShift=shift.toFixed(2);max=Math.max(max,shift)}
    board.dataset.optics="snell-fresnel-approximation";board.dataset.maxShift=max.toFixed(2);board.dataset.renderMs=(performance.now()-start).toFixed(1);
   }catch(_){fallback()}
  }
  function request(){if(!disposed&&!frame)frame=requestAnimationFrame(render)}
  for(const b of host.querySelectorAll("[data-level]"))b.addEventListener("click",()=>{mode=Number(b.dataset.level);board.dataset.mode=String(mode);for(const x of host.querySelectorAll("[data-level]"))x.setAttribute("aria-pressed",String(x===b));request()});
  const exportButton=host.querySelector("[data-save]");if(exportButton)exportButton.addEventListener("click",async()=>{
   try{const urls=["/web/cis-glass-optics.css","/web/cis-glass-optics.js"];const assets=await Promise.all(urls.map(async u=>{const r=await fetch(u,{credentials:"same-origin"});if(!r.ok)throw Error("Recurso indisponível");return r.text()}));
    const html='<!doctype html><html lang="pt-BR"><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>CIS N10 · Vidro</title><style>body{margin:0;background:#101d28}'+assets[0]+'</style><main id="glass"></main><script>'+assets[1].replace(/<\/script/gi,"<\\/script")+'<\/script><script>CISGlassN10.mount(document.getElementById("glass"),{canExport:false});<\/script></html>';
    const url=URL.createObjectURL(new Blob([html],{type:"text/html"}));const a=document.createElement("a");a.href=url;a.download="CIS-botoes-vidro-N10.html";document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);status.textContent="Painel exportado; funciona sem rede.";
   }catch(e){status.textContent="Exportação não concluída: "+e.message}
  });
  const observer=global.ResizeObserver?new ResizeObserver(request):null;if(observer)observer.observe(board);global.addEventListener("resize",request,{passive:true});request();
  return {refresh:request,destroy(){disposed=true;observer?.disconnect();global.removeEventListener("resize",request);if(frame)cancelAnimationFrame(frame);host.replaceChildren()}};
 }
 global.CISGlassN10=Object.freeze({mount,geometry,specs:specs.map(x=>Object.freeze({...x,through:Object.freeze([...x.through])}))});
})(window);
