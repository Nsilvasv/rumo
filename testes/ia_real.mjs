// Avaliação da IA de verdade: manda frases de teste para o Worker e confere o que volta.
// Uso: RUMO_CODIGO=seu-codigo node testes/ia_real.mjs [quantas]
// Respeita os limites do Worker: 1 pedido a cada 5,5 s (12 por minuto) e no máximo 40 por dia por padrão.
import { readFileSync, writeFileSync } from 'node:fs';

const URL_IA = process.env.RUMO_IA || 'https://rumo-ia.nathansilva406.workers.dev';
const CODIGO = process.env.RUMO_CODIGO || '';
const MAX = Number(process.argv[2] || process.env.RUMO_IA_MAX || 40);
const PAUSA = Number(process.env.RUMO_PAUSA ?? 5500);
let CATS = ['Lazer', 'Comida', 'Transporte', 'Outros'];
const dir = new URL('.', import.meta.url).pathname;
const arq = JSON.parse(readFileSync(dir + 'frases_ia.json', 'utf8'));
const todas = Array.isArray(arq) ? arq : arq.casos;

// Revezamento: cada dia testa um pedaço diferente da lista, para cobrir todas em poucos dias.
const dia = Math.floor(Date.now() / 864e5);
const ini = (dia * MAX) % todas.length;
const lista = [...todas.slice(ini), ...todas.slice(0, ini)].slice(0, Math.min(MAX, todas.length));
const hoje = new Date(Date.now() - 3 * 36e5).toISOString().slice(0, 10);
if (!Array.isArray(arq) && Array.isArray(arq.categorias)) CATS = arq.categorias;
const diaAntes = n => new Date(Date.parse(hoje + 'T12:00:00Z') - n * 864e5).toISOString().slice(0, 10);
const troca = v => typeof v === 'string' ? v.replace('$ONTEM', diaAntes(1)).replace('$ANTEONTEM', diaAntes(2)) : v;

const pegar = (o, caminho) => caminho.split('.').reduce((a, k) => (a == null ? a : a[k]), o);
function confere(r, espera) {
  const erros = [];
  for (const [k, v] of Object.entries(espera || {})) {
    const got = pegar(r, k);
    let ok; v = troca(v);
    if (typeof v === 'string' && v.startsWith('!~')) ok = !new RegExp(v.slice(2), 'i').test(String(got ?? ''));
    else if (typeof v === 'string' && v.startsWith('~')) ok = new RegExp(v.slice(1), 'i').test(String(got ?? ''));
    else if (typeof v === 'string' && v === '*') ok = got != null && got !== '';
    else ok = JSON.stringify(got) === JSON.stringify(v);
    if (!ok) erros.push(`${k}: esperado ${JSON.stringify(v)}, veio ${JSON.stringify(got)}`);
  }
  return erros;
}

const out = [];
let acertos = 0, falhas = 0, erros = 0, msTotal = 0;
for (let i = 0; i < lista.length; i++) {
  const t = lista[i];
  const corpo = { frase: t.frase, categorias: CATS, hoje, aba: t.aba || 'inicio', ultima: t.ultima || '', codigo: CODIGO, ...(t.passo ? { passo: t.passo } : {}) };
  if (t.contexto) corpo.contexto = t.contexto;
  const t0 = Date.now();
  let r, st;
  try {
    const resp = await fetch(URL_IA, { method: 'POST', headers: { 'Content-Type': 'application/json', Origin: 'https://nsilvasv.github.io' }, body: JSON.stringify(corpo) });
    st = resp.status; r = await resp.json().catch(() => null);
  } catch (e) { st = 0; r = { erro: String(e) }; }
  const ms = Date.now() - t0; msTotal += ms;
  if (st !== 200 || !r?.ok) { erros++; out.push({ frase: t.frase, status: st, erro: r?.erro || 'sem resposta', ms }); }
  else {
    const esp = t.espera && t.espera.campos ? { acao: t.espera.acao, ...t.espera.campos } : t.espera;
    const e = confere(r, esp);
    if (e.length) { falhas++; out.push({ frase: t.frase, nota: t.nota || '', falhou: e, modelo: r.modelo, resposta: { acao: r.acao, itens: r.itens, [r.acao === 'comprar' ? 'compra' : r.acao]: r[r.acao === 'comprar' ? 'compra' : r.acao] }, ms }); }
    else acertos++;
  }
  if (st === 401 || st === 429) break; // sem código ou limite do dia: não adianta seguir
  if (i < lista.length - 1) await new Promise(res => setTimeout(res, PAUSA));
}
const total = acertos + falhas + erros;
const rel = { data: hoje, total, acertos, falhas, erros, taxa: total ? Math.round(acertos / total * 100) : 0, ms_medio: total ? Math.round(msTotal / total) : 0, detalhes: out };
writeFileSync(dir + 'relatorio_ia.json', JSON.stringify(rel, null, 2));
console.log(`IA de verdade: ${acertos}/${total} certas (${rel.taxa}%), ${falhas} erradas, ${erros} sem resposta, ${rel.ms_medio} ms em média`);
for (const d of out) console.log('-', JSON.stringify(d));
const MIN = Number(process.env.RUMO_IA_MIN || 80);
process.exit(total > 0 && rel.taxa < MIN ? 1 : 0);
