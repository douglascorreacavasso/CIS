'use strict';
const fs=require('fs'),C=require('./creative_briefs.js');
let raw=fs.readFileSync(0,'utf8');if(raw.length>262144)throw Error('input limit');const x=JSON.parse(raw);
if(x.action==='solve'){const uniform=C.solve(x.brief,x.seed,x.budget,null,false);const guided=C.solve(x.brief,x.seed,x.budget,x.memory||null,true);process.stdout.write(JSON.stringify({uniform,guided}));}
else if(x.action==='learn'){const m=C.learn(x.memory,x.run);process.stdout.write(JSON.stringify({memory:m.memory,added:m.added,limit:m.limit||false}));}
else throw Error('unsupported request');

