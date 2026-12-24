'use strict';
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const data=JSON.parse(fs.readFileSync(0,'utf8'));
function harness(src,bind){
  const nodes={}, events=[];
  function $(s){
    return nodes[s] ||= {hidden:true,textContent:'',style:{},value:'',open:false,disabled:false,
      classList:{remove(){},add(){}},removeAttribute(){},
      close(){this.open=false;events.push('close');},
      showModal(){this.open=true;events.push('modal');},
      focus(){events.push('focus');}};
  }
  const ctx=vm.createContext({$,window:{},atual:null,mostrarApr(){},mostrarNota(){},mostrarRealce(){},aviso(){},
    MARCAS:[],desenharMarcas(){},verEm(){},tabela(){},desenhar(){},trocarEsquerda(){},
    fetch(url){events.push('existing-fetch:'+url);return Promise.resolve({text:()=>Promise.resolve('<html>fixture</html>')});},
    Date:{now:()=>42},setTimeout(){},console});
  vm.runInContext(bind+src,ctx);
  return {$,ctx,events,nodes};
}
function j(m){return {id:'fixture',url:'/saidas/fixture/index.html',pasta:'local',analise:{},geracao:{tamanho_kb:15,medidor_css:m}}}
const a=harness(data.old,''); const b=harness(data.new,data.bind);
let passed=0;function check(v){assert.ok(v);passed++}
a.ctx.receber(j(data.low));b.ctx.receber(j(data.low));
check(a.$('#site').src===b.$('#site').src && a.$('#info-site').textContent===b.$('#info-site').textContent);
check(b.$('#css-review-status').hidden && b.$('#css-review-open').hidden);
check(b.events.filter(e=>e.startsWith('existing-fetch:')).length===1);
b.ctx.receber(j(data.high));
check(!b.$('#css-review-status').hidden && !b.$('#css-review-open').hidden);
check(b.$('#css-review-status').textContent.includes(data.high.score+' pontos estimados / limiar 10')&&!b.$('#css-review-dialog').open);
let f=b.events.length;b.$('#css-review-open').onclick();
check(b.$('#css-review-dialog').open&&b.events.slice(f).join(',')==='modal,focus');
check(b.$('#css-review-details').textContent.includes('Proposta apenas potencial')&&b.$('#css-review-details').textContent.includes(data.high.source_sha256));
b.$('#css-review-close').onclick();check(!b.$('#css-review-dialog').open);
b.ctx.receber(j(data.unknown));b.$('#css-review-open').onclick();
check(b.$('#css-review-details').textContent.includes('blocos JS não avaliados: 1')&&b.$('#css-review-details').textContent.includes('Nenhuma camada possui proposta'));
const bad=JSON.parse(JSON.stringify(data.high));bad.counts.blur='<img src=x onerror=alert(1)>';bad.proposal.execute=true;bad.proposal.source_sha256='<script>';
b.ctx.receber(j(bad));b.$('#css-review-open').onclick();
check(!b.$('#css-review-details').textContent.includes('<')&&b.$('#css-review-details').textContent.includes('não disponível')&&b.$('#css-review-details').textContent.includes('Nenhuma camada'));
b.ctx.receber(j(undefined));check(b.$('#css-review-open').hidden&&!b.$('#css-review-dialog').open&&!b.$('#css-review-open').onclick&&b.$('#css-review-details').textContent==='');
b.ctx.receber(j(data.high));b.$('#css-review-open').onclick();b.ctx.mostrarRevisaoCSS(null);
check(b.$('#css-review-open').hidden&&!b.$('#css-review-dialog').open&&b.$('#css-review-status').textContent==='');
console.log(JSON.stringify({scope:'actual receive/review JS from source with authored mock DOM; no browser',checks:12,passed,low_no_notice:true,high_modal_only_on_click:true,unknown_notice_no_proposal:true,existing_fetch_unchanged:true,untrusted_markup_ignored:true,stale_cleared:true}));
