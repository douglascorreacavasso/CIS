"use strict";
const G=require("./cain24/R17/motores/grafo_aprendizado.js"),lab=require("./cain24/R17/motores/laboratory.js");
const {ReceiverNeural}=require("./receiver-neural.cjs");
const features=["mask_fraction","observed_std","base_a_mae","base_b_mae","blend","index_a","index_b","baseline_miss"];
let s="";process.stdin.setEncoding("utf8");process.stdin.on("data",x=>{s+=x;if(s.length>4000000)process.exit(2)});
process.stdin.on("end",()=>{const rows=JSON.parse(s),map=new Map(rows.map(e=>[e.receipt,e]));
if(map.size!==rows.length)throw Error("duplicate");
const verify=e=>{const r=map.get(e.receipt);return !!r&&r.threshold===3&&r.baseline>3&&Number.isFinite(r.mae)&&e.y===Number(r.outside&&r.mae<=3&&r.mae+.05<r.baseline)&&e.y===r.y&&e.cycle===r.cycle&&JSON.stringify(e.x)===JSON.stringify(r.x)};
const schema={receiver:"cis-synthetic-restoration",project:"generated-scratch",features,verify,seed:17},n=new ReceiverNeural(lab,schema),g=new G(schema.receiver,{armazenamento:null,tarefa:"synthetic-restoration"});
for(const e of rows){if(!/^pair_(01|02|12)$/.test(e.path[0])||!/^blend_(25|50|75)$/.test(e.path[1]))throw Error("invalid path");
n.observe({receiver:schema.receiver,project:schema.project,schema:n.schema,cycle:e.cycle,x:e.x,y:e.y,receipt:e.receipt});
g.registrar("baseline-miss",e.path[0],"pair-evaluated",!!e.y,1,null,e.receipt+"-0");g.registrar("pair-evaluated",e.path[1],"quality-checked",!!e.y,1,null,e.receipt+"-1")}
const z=n.export(),restored=new ReceiverNeural(lab,{...schema,saved:z});if(restored.export().sha!==z.sha)throw Error("restore");
console.log(JSON.stringify({graph:g.exportarJson(),neural:z,summary:{status:"cold_start_no_training",samples:rows.length,positive:rows.filter(e=>e.y===1).length,negative:rows.filter(e=>e.y===0).length,initial_sha:z.initial_sha,profile_sha:z.sha,restored:true}}))});