import w from './_worker.mjs';
const kv=()=>{const m=new Map();return {get:async k=>m.get(k)??null,put:async(k,v)=>{m.set(k,v)},m};};
const AI={run:async()=>({response:{acao:'lancar',itens:[{tipo:'entrada',valor:1000,categoria:'',pagamento:'conta',parcelas:1,data:'2026-12-14',descricao:'Empréstimo do patrão',origem:'emprestimo',devolucao_parcelas:0,devolucao_valor:250,devolucao_modo:'salario'}]}})};
let ip=0;
const req=(body,origin='https://nsilvasv.github.io')=>new Request('https://x.workers.dev/',{method:'POST',headers:{Origin:origin,'Content-Type':'application/json','CF-Connecting-IP':'1.1.1.'+(ip++)},body:JSON.stringify(body)});
const b={frase:'peguei mil emprestado com meu patrão',categorias:['Lazer','Comida'],hoje:'2026-12-14',aba:'inicio'};
const out=[];const ok=(n,c)=>out.push((c?'OK  ':'FALHA ')+n);
let r=await w.fetch(req(b),{AI});ok('sem CODIGOS aceita',r.status===200);const j=await r.json();ok('origem passa',j.itens[0].origem==='emprestimo'&&j.itens[0].devolucao_valor===250);
r=await w.fetch(req({...b,codigo:'x'}),{AI,CODIGOS:'nathan123, ana456'});ok('código errado 401',r.status===401&&(await r.json()).erro==='codigo_invalido');
r=await w.fetch(req({...b}),{AI,CODIGOS:'nathan123'});ok('sem código 401',r.status===401);
r=await w.fetch(req({...b,codigo:'ana456'}),{AI,CODIGOS:'nathan123, ana456'});ok('código certo 200',r.status===200);
const K=kv();for(let i=0;i<80;i++){r=await w.fetch(req({...b,codigo:'ana456'}),{AI,CODIGOS:'ana456',RUMO_KV:K});}
ok('80 pedidos passam',r.status===200);r=await w.fetch(req({...b,codigo:'ana456'}),{AI,CODIGOS:'ana456',RUMO_KV:K});ok('81º por pessoa barra',r.status===429&&(await r.json()).erro==='limite_dia');
const K2=kv();K2.m.set('uso:'+new Date().toISOString().slice(0,10),'300');r=await w.fetch(req({...b,codigo:'ana456'}),{AI,CODIGOS:'ana456',RUMO_KV:K2});ok('teto geral barra',r.status===429);
r=await w.fetch(req(b,'https://outro.site'),{AI});ok('outro site 403',r.status===403);
r=await w.fetch(new Request('https://x/',{method:'OPTIONS',headers:{Origin:'https://nsilvasv.github.io'}}),{AI});ok('pré-teste CORS',r.status===200||r.status===204);
r=await w.fetch(req({...b,codigo:'nao'}),{AI,CODIGOS:'ana456'});ok('401 tem CORS',r.headers.get('Access-Control-Allow-Origin')==='https://nsilvasv.github.io');
console.log(out.join('\n'));
