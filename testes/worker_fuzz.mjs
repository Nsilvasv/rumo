// Fuzz do Worker do Rumo: 200 casos por categoria, com IA e KV falsos.
// Uso: node worker_fuzz.mjs [caminho/worker.js] [N=200]
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
const src = process.argv[2] || new URL('../worker.js', import.meta.url).pathname;
const N = Number(process.argv[3] || 200);
const tmp = path.join(os.tmpdir(), `worker-fuzz-${process.pid}.mjs`);
fs.copyFileSync(src, tmp);
const w = (await import(tmp)).default;

let seed = 20261215; const rnd = () => (seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648;
const pick = a => a[Math.floor(rnd() * a.length)];
const ORIGEM = 'https://nsilvasv.github.io';
const ACOES = ['lancar', 'comprar', 'objetivo', 'marcar', 'guardar', 'objetivo_editar', 'apagar', 'saldo', 'fatura', 'ajustar', 'saida', 'consulta', 'abrir', 'pergunta'];
const falhas = {}; let ok = 0;
const check = (cat, nome, c, extra) => { if (c) ok++; else { const k = cat + ' :: ' + nome; (falhas[k] ||= []).push(extra); } };
let ip = 0;
const req = (body, { origin = ORIGEM, method = 'POST', headers = {} } = {}) =>
  new Request('https://rumo-ia.x.workers.dev/', { method, headers: { ...(origin === null ? {} : { Origin: origin }), 'Content-Type': 'application/json', 'CF-Connecting-IP': `10.${ip >> 16 & 255}.${ip >> 8 & 255}.${(ip++) & 255}`, ...headers }, body: method === 'GET' || method === 'HEAD' ? undefined : (typeof body === 'string' ? body : JSON.stringify(body)) });
const kvMem = () => { const m = new Map(); return { get: async k => m.get(k) ?? null, put: async (k, v) => { m.set(k, v); }, m }; };
const bom = { acao: 'lancar', itens: [{ tipo: 'gasto', valor: 45, categoria: 'Comida', pagamento: 'conta', parcelas: 1, data: '2026-12-15', descricao: 'Mercado' }] };
const AIfix = resp => ({ run: async () => resp });
const base = { frase: 'gastei 45 no mercado', categorias: ['Lazer', 'Comida'], hoje: '2026-12-15', aba: 'inicio' };
const LIXO = [null, '', 'abc', 0, -1, 1e308, [], {}, [1, 'a'], { a: { b: 1 } }, true, '<script>', 'x'.repeat(500), '😀', '__proto__', '2026-13-45', NaN];

// Invariantes de toda resposta
async function invariantes(cat, r, ctx) {
  const ac = r.headers.get('Access-Control-Allow-Origin');
  check(cat, 'sempre tem CORS', ac === ORIGEM, ctx);
  check(cat, 'nunca 500', r.status !== 500, ctx);
  check(cat, 'Content-Type JSON', /application\/json/.test(r.headers.get('Content-Type') || ''), ctx);
  let j = null; try { j = await r.json(); } catch { }
  check(cat, 'corpo é JSON', j && typeof j === 'object', ctx);
  if (r.status === 200 && j) {
    check(cat, '200 tem ok e acao válida', j.ok === true && ACOES.includes(j.acao), JSON.stringify(j).slice(0, 200));
    check(cat, '200 tem itens (lista)', Array.isArray(j.itens) && j.itens.length <= 10 && j.itens.every(x => x && typeof x === 'object' && 'valor' in x), JSON.stringify(j).slice(0, 200));
    if (j.acao === 'lancar') check(cat, 'lancar tem pelo menos 1 item', j.itens.length >= 1, JSON.stringify(j).slice(0, 200));
    else { const k = j.acao === 'comprar' ? 'compra' : j.acao; check(cat, 'bloco da ação é objeto', j[k] && typeof j[k] === 'object' && !Array.isArray(j[k]), JSON.stringify(j).slice(0, 200)); }
  } else if (j) check(cat, 'erro tem código', typeof j.erro === 'string' && j.erro.length > 0, JSON.stringify(j).slice(0, 120));
  return j;
}

// 1) corpo inválido
for (let i = 0; i < N; i++) {
  const corpo = pick([
    () => '', () => '{', () => 'null', () => '[]', () => '123', () => '"frase"', () => 'true', () => '{"frase":}',
    () => String.fromCharCode(...Array.from({ length: 50 }, () => Math.floor(rnd() * 65535))),
    () => JSON.stringify([base]), () => JSON.stringify({}), () => JSON.stringify({ frase: '' }), () => JSON.stringify({ frase: '   \n ' }),
    () => '﻿' + JSON.stringify(base), () => JSON.stringify(base) + 'lixo', () => '{"__proto__":{"frase":"x"}}'])();
  const r = await w.fetch(req(corpo), { AI: AIfix({ response: bom }) });
  const j = await invariantes('corpo inválido', r, corpo.slice(0, 40));
  check('corpo inválido', 'recusa com 400 (ou aceita se for válido)', r.status === 400 || r.status === 200, `${r.status} ${corpo.slice(0, 40)} ${JSON.stringify(j)}`);
}
// 2) tipos errados
let ultimoPrompt = '';
const AIespiao = { run: async (m, o) => { ultimoPrompt = o.messages[0].content + '\n#USER ' + o.messages[1].content; return { response: bom }; } };
for (let i = 0; i < N; i++) {
  const c = { ...base }; const campo = pick(['frase', 'categorias', 'hoje', 'aba', 'ultima', 'codigo', 'contexto']); c[campo] = pick(LIXO);
  if (rnd() < 0.3) c.categorias = Array.from({ length: Math.floor(rnd() * 60) }, () => pick(LIXO));
  const r = await w.fetch(req(c), { AI: AIespiao });
  await invariantes('tipos errados', r, `${campo}=${JSON.stringify(c[campo])?.slice(0, 30)}`);
  if (r.status === 200) {
    check('tipos errados', 'prompt sem [object Object]', !ultimoPrompt.includes('[object Object]'), `${campo}=${JSON.stringify(c[campo])?.slice(0, 30)} cats=${JSON.stringify(c.categorias).slice(0, 40)}`);
    check('tipos errados', 'data do prompt é válida', /Hoje é \d{4}-\d{2}-\d{2}[ .]/.test(ultimoPrompt), campo);
    const hj = ultimoPrompt.match(/Hoje é (\d{4}-\d{2}-\d{2})/)?.[1];
    check('tipos errados', 'data do prompt existe no calendário', hj && !isNaN(new Date(hj + 'T12:00:00Z')) && new Date(hj + 'T12:00:00Z').toISOString().slice(0, 10) === hj, `${campo}=${JSON.stringify(c[campo])} -> ${hj}`);
  }
}
// 3) tamanhos limite
for (let i = 0; i < N; i++) {
  const alvo = pick([7990, 7999, 8000, 8001, 8100, 12000, 100000]);
  const c = { ...base, frase: 'a' }; let s = JSON.stringify(c); c.frase = 'a'.repeat(Math.max(1, alvo - s.length + 1)); s = JSON.stringify(c);
  const mentira = pick([null, '10', '0', '-5', 'abc', String(s.length)]);
  const r = await w.fetch(req(s, { headers: mentira === null ? {} : { 'Content-Length': mentira } }), { AI: AIespiao });
  await invariantes('tamanhos', r, s.length);
  const bytes = Buffer.byteLength(s);
  check('tamanhos', `acima de 8000 é 413, até 8000 passa (len=${bytes})`, bytes > 8000 ? r.status === 413 : r.status === 200, `${bytes} cl=${mentira} -> ${r.status}`);
  if (r.status === 200) check('tamanhos', 'frase cortada em 300', (ultimoPrompt.split('#USER ')[1] || '').length <= 300);
}
// 3b) acentos: 6000 caracteres com acento passam de 6000 bytes?
{ const c = { ...base, frase: 'ã'.repeat(2900) }; const s = JSON.stringify(c);
  const r = await w.fetch(req(s), { AI: AIespiao }); check('tamanhos', `limite conta caracteres, não bytes (bytes=${Buffer.byteLength(s)}, chars=${s.length}) -> ${r.status}`, true); }
// 4) códigos de acesso
for (let i = 0; i < N; i++) {
  const lista = pick(['nathan123,ana456', ' nathan123 , ana456 ,', 'nathan123', ',,', '', 'NATHAN123', 'a,b,c,d,e,f,nathan123']);
  const cod = pick(['nathan123', 'ana456', ' nathan123 ', 'Nathan123', '', null, 123, ['nathan123'], { x: 1 }, 'nathan', 'nathan123x', 'x'.repeat(100), 'nathan123'.padEnd(60, ' ')]);
  const r = await w.fetch(req({ ...base, codigo: cod }), { AI: AIfix({ response: bom }), CODIGOS: lista });
  await invariantes('códigos', r, `${lista}|${JSON.stringify(cod)}`);
  const validos = lista.split(',').map(c => c.trim()).filter(Boolean);
  const esperado = !validos.length || (typeof cod === 'string' && validos.includes(cod.trim()));
  check('códigos', 'só código certo (texto) entra', esperado ? r.status === 200 : r.status === 401, `${lista}|${JSON.stringify(cod)} -> ${r.status}`);
}
// 5) KV falhando ou com lixo
for (let i = 0; i < N; i++) {
  const modo = pick(['get_erro', 'put_erro', 'get_lixo', 'lento', 'get_null', 'teto']);
  const kv = { get: async k => { if (modo === 'get_erro') throw new Error('kv'); if (modo === 'get_lixo') return pick(['abc', '-50', '1e400', '', '{}', 'NaN', '299']); if (modo === 'teto') return k.split(':').length === 2 ? '300' : '0'; if (modo === 'lento') await new Promise(r => setTimeout(r, 5)); return null; },
    put: async () => { if (modo === 'put_erro') throw new Error('limite de escrita'); } };
  const r = await w.fetch(req({ ...base, codigo: 'ana' }), { AI: AIfix({ response: bom }), CODIGOS: 'ana', RUMO_KV: kv });
  const j = await invariantes('KV', r, modo);
  if (modo === 'teto') check('KV', 'teto geral barra com 429', r.status === 429 && j?.erro === 'limite_dia', r.status);
  else if (modo === 'get_lixo') check('KV', 'lixo no KV não derruba (200 ou 429)', [200, 429].includes(r.status), r.status);
  else check('KV', `falha do KV não derruba a IA (${modo})`, r.status === 200, r.status);
}
// 6) formatos estranhos do modelo
const obj = { acao: 'comprar', compra: { descricao: 'TV', valor: 2000, parcelas: 10, pagamento: 'credito' } };
const FORMATOS = [
  () => ({ response: obj }), () => ({ response: JSON.stringify(obj) }), () => ({ response: '<think>hmm {x}</think>' + JSON.stringify(obj) }),
  () => ({ response: 'Claro! Aqui está: ' + JSON.stringify(obj) + ' Espero ter ajudado.' }),
  () => ({ response: 'Claro! ' + JSON.stringify(obj) + ' qualquer coisa {me chame}' }),
  () => ({ response: '```json\n' + JSON.stringify(obj) + '\n```' }),
  () => ({ response: [bom.itens[0], bom.itens[0]] }), () => ({ response: JSON.stringify(bom.itens) }),
  () => ({ response: '' }), () => ({ response: null }), () => ({}), () => null, () => undefined, () => 'texto solto',
  () => ({ choices: [{ message: { content: JSON.stringify(obj) } }] }), () => ({ choices: [{ message: { content: null, reasoning_content: JSON.stringify(obj) } }] }),
  () => ({ result: { response: JSON.stringify(obj) } }), () => ({ response: '<think>pensando sem fechar ' + JSON.stringify(obj) }),
  () => ({ response: { acao: 'voar' } }), () => ({ response: { acao: 'comprar' } }), () => ({ response: { acao: 'comprar', compra: [1] } }),
  () => ({ response: { acao: 'marcar', marcar: { nome: '' } } }), () => ({ response: { acao: 'lancar', itens: [] } }),
  () => ({ response: { acao: 'lancar', itens: Array(50).fill(bom.itens[0]) } }), () => ({ response: { acao: 'lancar', itens: [null, 1, 'a', { x: 1 }] } }),
  () => ({ response: { valor: 30, tipo: 'gasto' } }), () => ({ response: { acao: 'pergunta', pergunta: { tema: 'financas', resposta: 'x'.repeat(50000) } } }),
  () => ({ response: '{"acao":"saldo","saldo":{"valor":-300}}' }), () => ({ response: '{"acao": "saldo", "saldo": {"valor": -300}' }),
  () => { throw new Error('modelo fora'); }, () => ({ response: { acao: '__proto__', __proto__: { x: 1 } } })];
const contagemFmt = {};
for (let i = 0; i < N; i++) {
  const k = Math.floor(rnd() * FORMATOS.length);
  const AI = { run: async () => FORMATOS[k]() };
  const r = await w.fetch(req(base), { AI });
  const j = await invariantes('modelo estranho', r, `formato ${k}`);
  contagemFmt[k] = `${r.status}${j?.acao ? ' ' + j.acao : ''}${j?.erro ? ' ' + j.erro : ''}`;
}
// esperados por formato (o que deveria ser aproveitado)
const deveriaAproveitar = { 0: 'comprar', 1: 'comprar', 2: 'comprar', 3: 'comprar', 4: 'comprar', 5: 'comprar', 6: 'lancar', 7: 'lancar', 14: 'comprar', 15: 'comprar', 16: 'comprar', 17: 'comprar', 25: 'lancar', 26: 'pergunta', 27: 'saldo' };
for (const [k, a] of Object.entries(deveriaAproveitar)) {
  const AI = { run: async () => FORMATOS[k]() };
  const r = await w.fetch(req(base), { AI }); const j = await r.json();
  check('modelo estranho', `formato ${k} aproveitado (${a})`, r.status === 200 && j.acao === a, `${r.status} ${JSON.stringify(j).slice(0, 120)}`);
}
// 7) origem e método
for (let i = 0; i < N; i++) {
  const origin = pick([ORIGEM, 'https://nsilvasv.github.io/', 'http://nsilvasv.github.io', 'https://nsilvasv.github.io.evil.com', 'https://evil.com', 'null', null, 'HTTPS://NSILVASV.GITHUB.IO', 'https://outro.github.io']);
  const method = pick(['POST', 'POST', 'GET', 'PUT', 'DELETE', 'PATCH']);
  const r = await w.fetch(req(base, { origin, method }), { AI: AIfix({ response: bom }) });
  const certo = origin === ORIGEM && method === 'POST';
  check('origem/método', 'só o app (POST) é atendido', certo ? r.status === 200 : r.status === 403, `${origin} ${method} -> ${r.status}`);
  check('origem/método', 'CORS nunca libera outro site', r.headers.get('Access-Control-Allow-Origin') === ORIGEM);
}
// 8) limite por IP (mesmo IP, 20 seguidos)
{ let st = []; for (let i = 0; i < 20; i++) { const r = await w.fetch(new Request('https://x/', { method: 'POST', headers: { Origin: ORIGEM, 'CF-Connecting-IP': '9.9.9.9' }, body: JSON.stringify(base) }), { AI: AIfix({ response: bom }) }); st.push(r.status); }
  check('limite por IP', '12 passam e o 13º recebe 429', st.slice(0, 12).every(s => s === 200) && st.slice(12).every(s => s === 429), st.join(',')); }

const nf = Object.values(falhas).reduce((a, l) => a + l.length, 0);
console.log(`OK ${ok}  FALHAS ${nf}`);
for (const [k, l] of Object.entries(falhas)) console.log(`- ${k} x${l.length}\n    ex: ${JSON.stringify(l.slice(0, 3)).slice(0, 400)}`);
console.log('formatos do modelo (último status visto):', JSON.stringify(contagemFmt));
fs.unlinkSync(tmp);
