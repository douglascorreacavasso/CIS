'use strict';
/* Calls genuine pinned RIP modules; isolates browser and graph, never executes downloaded JS. */
const fs=require('fs'),p=require('path'),crypto=require('crypto'),cp=require('child_process');
const sha=f=>crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex');
const pins={'webcapture.js':'4b75f5841bc3a069a2714a39055faafc03a09859cb3722fcacc4c7667a430783','core.js':'ff8d97a297174f1e7de9220f366e8bde1bb63d61ca7d135eccc255ad135d35f2','learning-graph.js':'54cf3eeffc2ae34b3f08c905c0aa1f261199574f931dd7b2f772305e1a7501f6'};
const argv=process.argv.slice(2),root=process.env.CIS_RIP_CORE;if(!root)throw Error('RIP real não configurado');
for(const [f,h] of Object.entries(pins))if(sha(p.join(root,f))!==h)throw Error('RIP SHA incompatível: '+f);
const web=require(p.join(root,'webcapture.js')),G=require(p.join(root,'learning-graph.js'))();
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
async function measure(html,out){
const edge=process.env.CIS_EDGE_EXE;if(!edge||!fs.existsSync(edge))throw Error('Edge indisponível');
const prof=p.join(out,'preview-profile');fs.mkdirSync(prof,{recursive:true});
const child=cp.spawn(edge,['--headless=new','--disable-gpu','--renderer-process-limit=1','--disable-background-networking','--disable-sync','--disable-extensions','--disable-component-update','--no-first-run','--no-default-browser-check','--no-proxy-server','--host-resolver-rules=MAP * ~NOTFOUND','--remote-debugging-address=127.0.0.1','--remote-debugging-port=0','--user-data-dir='+prof,'about:blank'],{windowsHide:true,stdio:'ignore'});
let ws;
try{
let port;for(let i=0;i<80;i++){try{port=Number(fs.readFileSync(p.join(prof,'DevToolsActivePort'),'utf8').split(/\r?\n/)[0]);if(port)break;}catch{}await sleep(100);}
if(!port)throw Error('Edge sem CDP');
const tabs=await (await fetch('http://127.0.0.1:'+port+'/json/list')).json();ws=new WebSocket(tabs.find(t=>t.type==='page').webSocketDebuggerUrl);
await new Promise((a,b)=>{ws.onopen=a;ws.onerror=b;});
let seq=0,wait=new Map();ws.onmessage=e=>{let d=JSON.parse(e.data);if(d.id&&wait.has(d.id)){let [a,b]=wait.get(d.id);wait.delete(d.id);d.error?b(Error(d.error.message)):a(d.result);}};
const send=(method,params={})=>new Promise((a,b)=>{let id=++seq;wait.set(id,[a,b]);ws.send(JSON.stringify({id,method,params}));setTimeout(()=>{if(wait.delete(id))b(Error('CDP timeout'));},8000).unref();});
await send('Network.enable');await send('Network.setBlockedURLs',{urls:['http://*','https://*','file://*','ws://*','wss://*','ftp://*']});await send('Emulation.setDeviceMetricsOverride',{width:1200,height:800,deviceScaleFactor:1,mobile:false});await send('Page.enable');
let nav=await send('Page.navigate',{url:'data:text/html;base64,'+fs.readFileSync(html).toString('base64')});for(let i=0;i<30;i++){let r=await send('Runtime.evaluate',{expression:'document.readyState+":"+document.querySelectorAll("header,main,h1,section,div,p").length',returnByValue:true});if(/^complete:[1-9]/.test(r.result.value))break;await sleep(120)};
const expression=String.raw`(()=>{const arr=[...document.querySelectorAll("header,nav,main,section,article,aside,footer,h1,h2,h3,p,button,a,img,form,input,div,ul")].filter(e=>{let r=e.getBoundingClientRect();return r.width>1&&r.height>1&&getComputedStyle(e).visibility!=="hidden"&&getComputedStyle(e).display!=="none"}).slice(0,60),ids=new Map(arr.map((e,i)=>[e,"e"+(i+1)]));const hex=x=>{let m=x.match(/^rgba?\((\d+),\s*(\d+),\s*(\d+)(?:,\s*([\d.]+))?\)$/);return m&&m[4]!=="0"?"#"+[m[1],m[2],m[3]].map(n=>(+n).toString(16).padStart(2,"0")).join(""):undefined};return {schema:"rip-web-group/1",viewport:{width:1200,height:800},elements:arr.map(e=>{let r=e.getBoundingClientRect(),s=getComputedStyle(e),par=e.parentElement;while(par&&!ids.has(par))par=par.parentElement;return{id:ids.get(e),parent:par?ids.get(par):null,tag:e.tagName.toLowerCase(),rect:{x:r.x,y:r.y,width:r.width,height:r.height},style:{background:hex(s.backgroundColor),foreground:hex(s.color),fontSize:parseFloat(s.fontSize),radius:parseFloat(s.borderTopLeftRadius),borderWidth:parseFloat(s.borderTopWidth),display:s.display}}})}})()`;
const res=await send('Runtime.evaluate',{expression,returnByValue:true});if(res.exceptionDetails)throw Error('falha em DOM');
const raw=res.result.value;const norm=web.normalize(raw),preview=web.preview(norm);
const img=await send('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});fs.writeFileSync(p.join(out,'preview.png'),Buffer.from(img.data,'base64'));
fs.writeFileSync(p.join(out,'rip-dom.json'),JSON.stringify({raw:norm,preview,pins}));
return {elements:norm.elements.length,proposals:preview.cells.length,skipped:preview.skipped,pins,preview_sha256:sha(p.join(out,'preview.png')),dom_sha256:sha(p.join(out,'rip-dom.json'))};
}finally{if(ws)ws.close();child.kill();await new Promise(r=>{if(child.exitCode!==null)return r();child.once('exit',r);setTimeout(r,3000).unref();});}}
async function main(){if(argv[0]==='measure')return await measure(argv[1],argv[2]);if(argv[0]==='graph'){let input=JSON.parse(fs.readFileSync(argv[1],'utf8')),state=fs.existsSync(argv[2])?G.restore(JSON.parse(fs.readFileSync(argv[2],'utf8'))):G.empty();for(const e of input.events)state=G.record(state,e);state=G.restore(state);const tmp=argv[2]+'.tmp';fs.writeFileSync(tmp,JSON.stringify(state));fs.renameSync(tmp,argv[2]);return {summary:G.summary(state),sha256:sha(argv[2]),pins};}throw Error('modo desconhecido');}
main().then(r=>console.log(JSON.stringify(r))).catch(e=>{console.error(e.message);process.exitCode=1});
