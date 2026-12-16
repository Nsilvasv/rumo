// v1.37: várias compras na mesma frase chegam inteiras ao app.
import w from './_worker.mjs';
let ip=0;const out=[];const ok=(n,c)=>out.push((c?'OK  ':'FALHA ')+n);
const req=b=>new Request('https://x.workers.dev/',{method:'POST',headers:{Origin:'https://nsilvasv.github.io','Content-Type':'application/json','CF-Connecting-IP':'3.3.3.'+(ip++)},body:JSON.stringify(b)});
const env=resp=>({AI:{run:async()=>({response:resp})},CODIGOS:'',RUMO_KV:{get:async()=>null,put:async()=>{}}});
const body={frase:'vou comprar um carro de 50 mil em 12x e uma moto de 15 mil em 10x',categorias:['Lazer'],hoje:'2026-12-15',aba:'faturas'};
const C=(d,v,n)=>({descricao:d,valor:v,parcelas:n,pagamento:'credito'});
let r=await (await w.fetch(req(body),env(JSON.stringify({acao:'comprar',compra:C('Carro',50000,12),compras:[C('Carro',50000,12),C('Moto',15000,10)]})))).json();
ok('duas compras chegam',r.ok&&r.acao==='comprar'&&r.compras?.length===2&&r.compras[1].descricao==='Moto');
r=await (await w.fetch(req(body),env(JSON.stringify({acao:'comprar',compras:[C('Carro',50000,12),C('Moto',15000,10)]})))).json();
ok('sem "compra", usa a primeira da lista',r.ok&&r.compra?.descricao==='Carro'&&r.compras?.length===2);
r=await (await w.fetch(req(body),env(JSON.stringify({acao:'comprar',compra:C('Carro',50000,12)})))).json();
ok('uma compra: sem lista',r.ok&&!r.compras);
r=await (await w.fetch(req(body),env(JSON.stringify({acao:'comprar',compra:C('Carro',1,1),compras:[1,null,'x',[2]]})))).json();
ok('lista com lixo é ignorada',r.ok&&!r.compras);
r=await (await w.fetch(req(body),env(JSON.stringify({acao:'comprar',compras:Array.from({length:20},(_, i)=>C('X'+i,100,1))})))).json();
ok('lista limitada a 6',r.ok&&r.compras.length===6);
console.log(out.join('\n'));if(out.some(x=>x.startsWith('FALHA')))process.exit(1);
