// Banco de exemplos da IA: todo exemplo é válido no esquema, sem marcadores sobrando, e a escolha traz os parecidos.
import w from './_worker.mjs';
let ultimo = null, ip = 0;
const AI = resp => ({ run: async (m, o) => { ultimo = o; return { response: resp }; } });
const req = body => new Request('https://x.workers.dev/', { method: 'POST', headers: { Origin: 'https://nsilvasv.github.io', 'Content-Type': 'application/json', 'CF-Connecting-IP': '9.9.' + (ip++ % 250) + '.' + (ip % 250) }, body: JSON.stringify(body) });
const out = []; const ok = (n, c) => out.push((c ? 'OK  ' : 'FALHA ') + n);
const CATS = ['Lazer', 'Comida', 'Transporte', 'Outros'];
const base = { categorias: CATS, hoje: '2026-12-15', aba: 'inicio' };

// validador mínimo de JSON Schema (type, enum, required, properties, items)
function valida(v, s, cam = '$') {
  const e = [];
  if (s.type === 'object') { if (!v || typeof v !== 'object' || Array.isArray(v)) return [`${cam} não é objeto`]; for (const r of s.required || []) if (!(r in v)) e.push(`${cam}.${r} faltando`); for (const [k, sub] of Object.entries(s.properties || {})) if (k in v) e.push(...valida(v[k], sub, `${cam}.${k}`)); for (const k of Object.keys(v)) if (s.properties && !(k in s.properties)) e.push(`${cam}.${k} não existe no esquema`); }
  else if (s.type === 'array') { if (!Array.isArray(v)) return [`${cam} não é lista`]; v.forEach((x, i) => e.push(...valida(x, s.items, `${cam}[${i}]`))); }
  else if (s.type === 'string') { if (typeof v !== 'string') e.push(`${cam} não é texto`); else if (s.enum && !s.enum.includes(v)) e.push(`${cam}="${v}" fora de ${s.enum}`); }
  else if (s.type === 'number') { if (typeof v !== 'number' || !isFinite(v)) e.push(`${cam} não é número`); }
  else if (s.type === 'integer') { if (!Number.isInteger(v)) e.push(`${cam} não é inteiro`); }
  else if (s.type === 'boolean') { if (typeof v !== 'boolean') e.push(`${cam} não é booleano`); }
  return e;
}
const linhas = sis => sis.split('\n').filter(l => /^".*" -> \{/.test(l)).map(l => { const i = l.indexOf('" -> {'); return { frase: l.slice(1, i), json: l.slice(i + 5) }; });

// Junta todos os exemplos que aparecem para frases e telas variadas.
const vistos = new Map(); let esquema = null, esquemaCfg = null;
const sondas = ['gastei 45 no mercado', 'posso comprar', 'quero juntar', 'paguei a luz', 'apaga o uber', 'meu saldo', 'fatura de janeiro', 'subiu para', 'demitido', 'quanto gastei', 'abre os objetivos', 'o que você faz', 'como saio do vermelho', 'guardei 200', 'prioriza a viagem', 'recebi 200 de freela', 'emprestado do patrão', 'e em 12x', 'tênis em 4x', 'farmácia', 'gás de cozinha', 'dentista', 'vendi', 'comissão', 'devolveram', 'pila', 'pau', 'ticket', 'alelo', 'pedágio', 'mil e duzentos', 'reserva de emergência', 'disney', 'quitar o cartão', 'adiantamento', 'água', 'faculdade', 'cheque especial', 'aluguel aumentou', 'pedir as contas', 'fechamento', 'mês que vem', 'poupança', 'jogo ontem', 'ajustes', 'notebook', 'moto', 'ifood', 'shopping', 'ração', 'açaí', 'diária', 'PLR', 'doces', 'calça', 'cinema', 'bar', 'show', 'corte de cabelo', 'jantar', 'sofá', 'geladeira', 'celular', 'material de construção', 'passagem', 'estacionamento', 'remédio', 'açougue', 'bala', 'café', 'ônibus', 'presente mãe', 'cerveja'];
for (const f of sondas) {
  await w.fetch(req({ ...base, frase: f }), { AI: AI({ acao: 'abrir', abrir: { aba: 'inicio' } }) });
  esquema = ultimo.response_format.json_schema;
  for (const l of linhas(ultimo.messages[0].content)) vistos.set(l.frase, l.json);
}
for (const [f, passo] of [['quero uma moto', 'obj'], ['ganho 2800', 'rendas'], ['do bico', 'rendas'], ['pensão', 'rendas'], ['aluguel 800', 'fixas'], ['carro 500', 'fixas'], ['financiamento', 'fixas'], ['cartão vence', 'cartao'], ['não uso cartão', 'cartao'], ['fatura que vem', 'cartao'], ['juntar 100 mil e pagar a fatura', 'obj'], ['o que você faz', 'obj'], ['consignado', 'fixas'], ['segunda a sexta', 'rendas'], ['curso e celular', 'obj'], ['dívidas', 'obj'], ['estágio 6 horas', 'rendas'], ['metade dia 5', 'rendas'], ['academia faculdade', 'fixas'], ['internet luz celular', 'fixas'], ['viagem reserva', 'obj'], ['comprar um carro', 'obj'], ['mercado onde trabalho', 'rendas']]) {
  await w.fetch(req({ ...base, frase: f, aba: 'configurar', passo }), { AI: AI({ acao: 'configurar', configurar: { objetivos: [], rendas: [], fixas: [] } }) });
  esquemaCfg = ultimo.response_format.json_schema;
  for (const l of linhas(ultimo.messages[0].content)) vistos.set('CFG:' + l.frase, l.json);
}
ok(`exemplos aparecem no prompt (${vistos.size} diferentes)`, vistos.size >= 120);

let ruins = [];
for (const [f, j] of vistos) {
  if (/[$@]/.test(j.replace(/"[^"]*@[^"]*"/g, ''))) ruins.push(`${f}: marcador sobrando`);
  let o; try { o = JSON.parse(j); } catch { ruins.push(`${f}: JSON inválido`); continue; }
  const e = valida(o, f.startsWith('CFG:') ? esquemaCfg : esquema);
  if (e.length) ruins.push(`${f}: ${e.join('; ')}`);
  for (const it of o.itens || []) {
    if (it.tipo === 'gasto' && !CATS.includes(it.categoria)) ruins.push(`${f}: categoria ${it.categoria}`);
    if (!/^\d{4}-\d{2}-\d{2}$/.test(it.data)) ruins.push(`${f}: data ${it.data}`);
  }
  if (o.objetivo && !/^\d{4}-\d{2}$/.test(o.objetivo.prazo)) ruins.push(`${f}: prazo ${o.objetivo.prazo}`);
  // passa pelo Worker inteiro como se fosse a resposta do modelo
  const aba = f.startsWith('CFG:') ? 'configurar' : 'inicio';
  const r = await w.fetch(req({ ...base, frase: f.replace(/^CFG:/, ''), aba }), { AI: AI(o) });
  if (r.status !== 200) ruins.push(`${f}: Worker devolveu ${r.status}`);
}
ok('todo exemplo é válido no esquema e aceito pelo Worker' + (ruins.length ? ' -> ' + ruins.slice(0, 6).join(' | ') : ''), ruins.length === 0);

// datas e meses relativos a hoje
const j = s => vistos.get(s) && JSON.parse(vistos.get(s));
ok('ontem vira a data de ontem', j('uber 23 ontem')?.itens[0].data === '2026-12-14');
ok('"até dezembro" vira o próximo dezembro', j('quero juntar 5 mil para viajar até dezembro')?.objetivo.prazo === '2027-12');
ok('"até março" vira março do ano que vem', j('quero quitar meu cartão de 3 mil até março')?.objetivo.prazo === '2027-03');
ok('"em 2 anos" soma 24 meses', j('meta de 20 mil pro carro em 2 anos')?.objetivo.prazo === '2028-12');

// categorias da pessoa: usa as dela
await w.fetch(req({ ...base, categorias: ['Alimentação', 'Mobilidade', 'Diversão', 'Saúde', 'Diversos'], frase: 'gastei 45 no mercado e 37 na farmácia' }), { AI: AI({ acao: 'abrir', abrir: { aba: 'inicio' } }) });
const sisC = ultimo.messages[0].content;
ok('troca as categorias pelas da pessoa', sisC.includes('"categoria":"Alimentação"') && sisC.includes('"categoria":"Saúde"') && !sisC.includes('"categoria":"Comida"'));

// escolha: traz o parecido, respeita a tela e o passo, e não estoura o tamanho
await w.fetch(req({ ...base, frase: 'gastei 40 no açougue hoje' }), { AI: AI({ acao: 'abrir', abrir: { aba: 'inicio' } }) });
let sis = ultimo.messages[0].content, ls = linhas(sis);
ok('frase parecida puxa o exemplo do açougue', ls.some(l => l.frase.includes('açougue')));
ok('na tela normal, nenhum exemplo de configuração', !ls.some(l => l.json.includes('"configurar"')));
ok('entre 10 e 14 exemplos', ls.length >= 10 && ls.length <= 14);
ok('variedade: vários tipos de ação', new Set(ls.map(l => JSON.parse(l.json).acao)).size >= 4);
ok('prompt com tamanho controlado (< 16 mil caracteres)', sis.length < 16000);
await w.fetch(req({ ...base, frase: 'carro 500', aba: 'configurar', passo: 'fixas' }), { AI: AI({ acao: 'configurar', configurar: { objetivos: [], rendas: [], fixas: [] } }) });
ls = linhas(ultimo.messages[0].content);
ok('na configuração, só exemplos de configuração', ls.every(l => /"configurar"|"pergunta"/.test(l.json)));
ok('no passo das contas, puxa exemplos de contas', ls.slice(0, 4).every(l => l.json.includes('"fixas":[{')));
import { readFileSync } from 'node:fs';
const casos = JSON.parse(readFileSync(new URL('./frases_ia.json', import.meta.url))).casos;
const normal = t => t.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]/g, '');
const ex = new Set([...vistos.keys()].map(k => normal(k.replace(/^CFG:/, ''))));
const iguais = casos.filter(c => ex.has(normal(c.frase))).map(c => c.frase);
ok(`bateria de avaliação (${casos.length} frases) sem frase igual a exemplo` + (iguais.length ? ' -> ' + iguais.join(' | ') : ''), iguais.length === 0 && casos.length >= 140);
console.log(out.join('\n'));
{const o2=[];const k2=(n,c)=>o2.push((c?'OK  ':'FALHA ')+n);
let chamadas=0;const AIr={run:async(m,o)=>{chamadas++;return chamadas===1?{response:'desculpe, não entendi'}:{response:{acao:'saldo',saldo:{valor:850}}};}};
let r=await w.fetch(req({...base,frase:'tenho oitocentos e cinquenta'}),{AI:AIr});let j2=await r.json();
k2('resposta fora do formato: tenta de novo e acerta',r.status===200&&j2.acao==='saldo'&&chamadas===2);
chamadas=0;const AIr2={run:async()=>{chamadas++;return {response:'nada'};}};r=await w.fetch(req({...base,frase:'blá'}),{AI:AIr2});
k2('duas falhas: desiste com erro, sem laço infinito',r.status===502&&chamadas===2);
chamadas=0;const AIok={run:async()=>{chamadas++;return {response:{acao:'saldo',saldo:{valor:1}}};}};await w.fetch(req({...base,frase:'tenho 1 real'}),{AI:AIok});
k2('resposta boa: uma chamada só',chamadas===1);
await w.fetch(req({...base,frase:'gastei 30 sexta passada'}),{AI:AI({acao:'abrir',abrir:{aba:'inicio'}})});
const sis2=ultimo.messages[0].content;k2('calendário: hoje terça 15/12, sexta passada = 11/12',sis2.includes('hoje, terça = 2026-12-15')&&sis2.includes('sexta = 2026-12-11'));
console.log(o2.join('\n'));}
