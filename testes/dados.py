"""Testes de DADOS e JSON do Rumo (app via file://).
Partes: 1) estado corrompido  2) backup malicioso  3) respostas da IA malformadas + JSON enviado.
Uso: python3 dados.py [N=200] [parte=123]   (semente fixa: resultado repetível)
"""
import json, random, sys, time, re, os
from playwright.sync_api import sync_playwright

URL = 'file://'+os.environ.get('RUMO_DIR','/home/claude/rumo')+'/index.html'
N = int(sys.argv[1]) if len(sys.argv) > 1 else 200
PARTES = sys.argv[2] if len(sys.argv) > 2 else '123'
rnd = random.Random(20261215)
ok = 0; falhas = []; erros = []
class _E(list):
    pass
ERROS_JS = _E(); UNICOS = {}
def ERROS_JS_TXT(): return '\n'.join(ERROS_JS)
def check(nome, cond, extra=''):
    global ok
    if not cond:
        for m in re.findall(r'(\w*Error: [^\n]{0,70})\n\s+at (\w+)', str(ERROS_JS_TXT())):
            UNICOS[f'{m[1]}: {m[0]}'] = UNICOS.get(f'{m[1]}: {m[0]}', 0) + 1
    if cond: ok += 1
    else: falhas.append(nome + (' :: ' + str(extra)[:300] if extra else ''))

RUIM = re.compile(r'\bNaN\b|\bundefined\b|Infinity|\[object Object\]|R\$\s*∞')
XSS = '<img src=x onerror="window.__x=1">'
HOJE = time.strftime('%Y-%m-%d'); MES = HOJE[:7]

# ---------- geradores ----------
def valido():
    return {'v': 1, 'setup': True, 'saldo': 1000, 'saldoData': HOJE, 'diaFatura': 10,
            'vr': {'ativo': True, 'mensal': 600, 'inicial': 300},
            'rendas': [{'id': 'r1', 'nome': 'Salário', 'valor': 4000, 'dia': 5}],
            'fixas': [{'id': 'f1', 'nome': 'Aluguel', 'valor': 900, 'dia': 10}],
            'faturas': {MES: 300},
            'cats': [{'id': 'lazer', 'nome': 'Lazer', 'teto': 300}, {'id': 'comida', 'nome': 'Comida', 'teto': 400, 'vr': True}, {'id': 'outros', 'nome': 'Outros', 'teto': 200}],
            'lanc': [{'id': 'keep', 'tipo': 'gasto', 'valor': 12.5, 'cat': 'lazer', 'pag': 'conta', 'data': HOJE, 'desc': 'KEEPME', 'ts': 9e12}],
            'objs': [{'id': 'o1', 'nome': 'Viagem', 'valor': 5000, 'guardado': 100, 'prazo': '2027-12'}],
            'parcelas': [{'id': 'p1', 'desc': 'TV', 'valor': 200, 'n': 10, 'inicio': MES}],
            'marcas': {}, 'folga': 500, 'horiz': 6, 'anuais': [{'id': 'a1', 'nome': 'IPVA', 'valor': 1200, 'mes': '2027-03'}]}

LIXO = [None, '', 'abc', '12,5', -1, 0, 1e308, -1e308, [], {}, [1, 2], {'a': 1}, True, '2026-13-45',
        '9999-99', XSS, '__proto__', 'x' * 5000, 3.14159, -0.0001, '1e9999', '  ', '\u0000', '😀💸']
CAMPOS_TOPO = ['v', 'setup', 'saldo', 'saldoData', 'saldoTs', 'diaFatura', 'vr', 'rendas', 'fixas', 'faturas', 'cats', 'lanc', 'objs',
               'parcelas', 'marcas', 'folga', 'horiz', 'anuais', 'horasSem', 'horasOn', 'iaN', 'iaCodigo', 'iaResumo', 'iaOff', 'semCartao',
               'vistos', 'tema', 'retroVisto', 'conq', 'exemplo', 'iaLog', 'jaNeg']
LISTAS = ['rendas', 'fixas', 'cats', 'lanc', 'objs', 'parcelas', 'anuais']
CAMPOS_ITEM = ['id', 'nome', 'valor', 'dia', 'teto', 'vr', 'tipo', 'cat', 'pag', 'data', 'desc', 'ts', 'guardado', 'prazo', 'n', 'inicio',
               'mes', 'desde', 'ate', 'fora', 'vinc', 'extra', 'origem', 'emp', 'parcela']

def corromper(i):
    s = valido(); r = rnd; desc = []
    k = r.randint(1, 6)
    for _ in range(k):
        m = r.choice(['tipo_topo', 'apaga_topo', 'item', 'lista_obj', 'enorme', 'dt', 'proto', 'item_tipo'])
        if m == 'tipo_topo':
            c = r.choice(CAMPOS_TOPO);
            if c == 'v': continue
            s[c] = r.choice(LIXO); desc.append(f'{c}={str(s[c])[:20]}')
        elif m == 'apaga_topo':
            c = r.choice([x for x in CAMPOS_TOPO if x != 'v']); s.pop(c, None); desc.append('-' + c)
        elif m == 'item':
            L = r.choice(LISTAS)
            if isinstance(s.get(L), list) and s[L]:
                it = r.choice(s[L])
                if isinstance(it, dict):
                    c = r.choice(CAMPOS_ITEM); it[c] = r.choice(LIXO); desc.append(f'{L}.{c}')
        elif m == 'item_tipo':
            L = r.choice(LISTAS)
            if isinstance(s.get(L), list): s[L].append(r.choice(LIXO)); desc.append(L + '+lixo')
        elif m == 'lista_obj':
            L = r.choice(LISTAS); s[L] = {'0': s.get(L)}; desc.append(L + ' como objeto')
        elif m == 'enorme':
            L = r.choice(['lanc', 'fixas', 'objs', 'cats'])
            base = valido()[L][0]
            s[L] = [dict(base, id=f'g{j}', nome=f'N{j}', desc=f'D{j}') for j in range(r.choice([300, 2000, 5000]))]; desc.append(L + ' enorme')
        elif m == 'dt':
            s['saldoData'] = r.choice(['ontem', '2026-02-30', '', 12345, '1900-01-01', '2999-12-31']); desc.append('saldoData')
        elif m == 'proto':
            s['__proto__'] = {'setup': False}; s['constructor'] = {'x': 1}; desc.append('proto')
    return s, desc

# ---------- utilidades de página ----------
def novo(b, rota=None):
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, reduced_motion='reduce')
    pg = ctx.new_page(); pg.route('**fonts.g**', lambda r: r.abort())
    if rota: pg.route('**workers.dev**', rota)
    else: pg.route('**workers.dev**', lambda r: r.abort())
    pg.__erros = ERROS_JS
    pg.on('pageerror', lambda e: pg.__erros.append('pageerror: ' + str(e)))
    pg.on('console', lambda m: pg.__erros.append('console: ' + m.text) if m.type == 'error' and 'Failed to load resource' not in m.text and 'Access to font' not in m.text else None)
    return ctx, pg

def abas(pg):
    out = []
    for t in ['inicio', 'faturas', 'comprar', 'metas', 'ajustes']:
        vis = pg.evaluate(f"(()=>{{const b=document.querySelector('[data-t=\"{t}\"]');if(!b||b.offsetParent===null)return false;b.click();return true;}})()")
        if not vis: continue
        pg.wait_for_timeout(60)
        out.append((t, pg.inner_text('#v')))
    return out

def parte1(b):
    ctx, pg = novo(b)
    pg.goto(URL); pg.wait_for_timeout(200)
    t0 = time.time()
    for i in range(N):
        s, desc = corromper(i)
        try:
            raw = json.dumps(s)
        except Exception:
            continue
        if i % 25 == 24: raw = rnd.choice(['{', 'null', '[]', '"texto"', '{"v":1,"lanc":', '\u0000', 'undefined', '{"v":"x"}'])
        pg.__erros.clear()
        pg.evaluate("s=>{localStorage.clear();localStorage.setItem('rumo.v1',s)}", raw)
        pg.reload(); pg.wait_for_timeout(80)
        if not pg.evaluate("!!document.querySelector('[data-t=\"inicio\"]')"):
            check(f'p1#{i} abre', False, desc); continue
        telas = abas(pg)
        for t, txt in telas:
            m = RUIM.search(txt)
            check(f'p1#{i} {t} sem NaN', not m, (desc, m and txt[max(0, m.start()-60):m.end()+30]))
            check(f'p1#{i} {t} sem erro de tela', 'Algo deu errado' not in txt, desc)
        check(f'p1#{i} sem erro JS', not pg.__erros, (desc, pg.__erros[:2]))
        check(f'p1#{i} sem HTML injetado', not pg.evaluate('!!window.__x'), desc)
        # dados válidos: o lançamento KEEPME some só se a lista lanc foi estragada
        lanc_ok = isinstance(s.get('lanc'), list) and any(isinstance(x, dict) and x.get('id') == 'keep' and x.get('desc') == 'KEEPME' and x.get('valor') == 12.5 and x.get('data') == HOJE for x in s['lanc']) and len(s['lanc']) < 100 and i % 25 != 24 and s.get('setup') is True
        if lanc_ok and 'lanc' not in ' '.join(desc):
            pg.evaluate("document.querySelector('[data-t=\"inicio\"]').click()"); pg.wait_for_timeout(50)
            check(f'p1#{i} lançamento válido continua', 'KEEPME' in pg.inner_text('#v'), desc)
    print(f'parte 1: {N} estados em {time.time()-t0:.0f}s'); ctx.close()

# ---------- parte 2: backup ----------
def backup(i):
    r = rnd; tipo = i % 10
    if tipo == 0: return r.choice(['', '{', 'oi', '[]', 'null', '{"lanc":[]}', '{"v":1}', '{"v":1,"lanc":{}}', '<script>alert(1)</script>', json.dumps({'v': 1, 'lanc': 'x'})]), 'invalido'
    s, d = corromper(i)
    s['v'] = 1
    if not isinstance(s.get('lanc'), list): s['lanc'] = []
    if tipo == 1:
        for L in ['rendas', 'fixas', 'cats', 'objs', 'anuais']:
            if isinstance(s.get(L), list):
                for it in s[L]:
                    if isinstance(it, dict): it['nome'] = XSS
        s['lanc'].append({'id': XSS, 'tipo': 'gasto', 'valor': 10, 'cat': XSS, 'pag': XSS, 'data': HOJE, 'desc': XSS})
    if tipo == 2: s['iaUrl'] = 'https://ladrao.example.com/'; s['iaLog'] = [{'frase': XSS}]
    if tipo == 3: s['lanc'] = [{'id': f'z{j}', 'tipo': 'gasto', 'valor': 1, 'cat': 'lazer', 'pag': 'conta', 'data': HOJE} for j in range(20000)]
    if tipo == 4: s['tema'] = XSS; s['vistos'] = [XSS]; s['conq'] = XSS
    return json.dumps(s), 'backup'

def parte2(b):
    ctx, pg = novo(b)
    pg.goto(URL); pg.wait_for_timeout(200); pg.click('[data-a="exemplo"]'); pg.wait_for_timeout(200)
    t0 = time.time()
    for i in range(N):
        txt, tipo = backup(i)
        pg.__erros.clear()
        pg.evaluate("document.querySelector('[data-t=\"ajustes\"]').click()"); pg.wait_for_timeout(60)
        if not pg.locator('[data-a="colar"]').count():
            check(f'p2#{i-1} Ajustes abre depois do backup anterior', False, pg.inner_text('#v')[:80])
            pg.evaluate("localStorage.clear()"); pg.reload(); pg.wait_for_timeout(150); pg.click('[data-a="exemplo"]'); pg.wait_for_timeout(150)
            pg.evaluate("document.querySelector('[data-t=\"ajustes\"]').click()"); pg.wait_for_timeout(60)
        pg.evaluate("document.querySelector('[data-a=\"colar\"]').click()"); pg.wait_for_timeout(60)
        pg.evaluate("t=>{document.getElementById('pc').value=t}", txt)
        pg.evaluate("document.querySelector('[data-a=\"colarok\"]').click()"); pg.wait_for_timeout(80)
        sh = pg.inner_text('#sheet') if pg.locator('#sheet.on').count() else ''
        if tipo == 'invalido':
            check(f'p2#{i} inválido recusado', 'Arquivo inválido' in sh, txt[:60])
            pg.keyboard.press('Escape'); pg.wait_for_timeout(40); continue
        if 'Substituir' in sh:
            pg.evaluate("document.querySelector('[data-a=\"impok\"]').click()"); pg.wait_for_timeout(120)
        st = json.loads(pg.evaluate("localStorage.getItem('rumo.v1')") or 'null')
        check(f'p2#{i} gravou backup saneado', isinstance(st, dict) and st.get('setup') is True, '')
        check(f'p2#{i} iaUrl nunca vem do backup', not st or 'iaUrl' not in st)
        check(f'p2#{i} guarda anterior p/ desfazer', pg.evaluate("!!localStorage.getItem('rumo.anterior')"))
        for t, tx in abas(pg):
            m = RUIM.search(tx)
            check(f'p2#{i} {t} sem NaN', not m, m and tx[max(0, m.start()-60):m.end()+30])
            check(f'p2#{i} {t} sem erro de tela', 'Algo deu errado' not in tx)
        check(f'p2#{i} sem HTML executado', not pg.evaluate('!!window.__x') and pg.locator('#v img[src="x"]').count() == 0)
        check(f'p2#{i} sem erro JS', not pg.__erros, pg.__erros[:2])
    # desfazer volta ao anterior
    pg.evaluate("document.querySelector('[data-t=\"ajustes\"]').click()"); pg.wait_for_timeout(60)
    if pg.locator('[data-a="desfazimp"]').count():
        pg.__erros.clear(); pg.evaluate("document.querySelector('[data-a=\"desfazimp\"]').click()"); pg.wait_for_timeout(150)
        check('p2 desfazer funciona', not pg.__erros)
    print(f'parte 2: {N} backups em {time.time()-t0:.0f}s'); ctx.close()

# ---------- parte 3: IA ----------
ACOES = ['lancar', 'comprar', 'objetivo', 'marcar', 'guardar', 'objetivo_editar', 'apagar', 'saldo', 'fatura', 'ajustar', 'saida', 'consulta', 'abrir', 'pergunta']
BLOCO = {'comprar': 'compra'}
def bloco_bom(a):
    return {'lancar': None,
            'comprar': {'descricao': 'TV', 'valor': 2000, 'parcelas': 10, 'pagamento': 'credito'},
            'objetivo': {'nome': 'Viagem', 'valor': 5000, 'prazo': '2027-12', 'estrangeira': False},
            'marcar': {'nome': 'aluguel', 'valor': 0}, 'guardar': {'objetivo': 'reserva', 'valor': 100},
            'objetivo_editar': {'objetivo': 'reserva', 'operacao': 'priorizar'},
            'apagar': {'descricao': 'mercado', 'valor': 0, 'data': ''}, 'saldo': {'valor': 850},
            'fatura': {'mes': MES, 'valor': 2100}, 'ajustar': {'item': 'internet', 'valor': 120},
            'saida': {'tipo': 'demitido'}, 'consulta': {'tipo': 'gastos', 'categoria': '', 'periodo': 'mes_atual'},
            'abrir': {'aba': 'metas'}, 'pergunta': {'tema': 'financas', 'resposta': 'Ok.'}}[a]
ITEM = {'tipo': 'gasto', 'valor': 45, 'categoria': 'Comida', 'pagamento': 'conta', 'parcelas': 1, 'data': HOJE, 'descricao': 'Mercado'}

def estragar(v):
    r = rnd; return r.choice([None, '', 'abc', -50, 0, 1e12, '2 mil', [], {}, True, XSS, 'x' * 3000, '1999-01-01', '2999-12-31', 'NaN', -0.5])

def resposta_ruim(a, i):
    r = rnd; modo = i % 12
    if modo == 0: return r.choice([500, 429, 401, 403, 413, 502]), json.dumps({'erro': r.choice(['ia_falhou', 'codigo_invalido', 'limite_dia', 'muitos_pedidos', XSS])})
    if modo == 1: return 200, r.choice(['', 'oi', '<html>' + XSS, '{', 'null', '[]', '"x"', '{"ok":true}'])
    if modo == 2: return 200, json.dumps({'ok': True, 'acao': r.choice(['voar', XSS, 123, None, '']), 'itens': []})
    body = {'ok': True, 'acao': a, 'itens': [dict(ITEM)]}
    b = bloco_bom(a)
    if b is not None: body[BLOCO.get(a, a)] = dict(b)
    alvo = body[BLOCO.get(a, a)] if b is not None else body['itens'][0]
    if modo == 3: body.pop(BLOCO.get(a, a), None); body['itens'] = [] if a != 'lancar' else body['itens']
    elif modo == 4 and isinstance(alvo, dict):
        for c in list(alvo): alvo[c] = estragar(alvo[c])
    elif modo == 5 and isinstance(alvo, dict): alvo[r.choice(list(alvo))] = estragar(None)
    elif modo == 6: body[BLOCO.get(a, a)] = r.choice(['texto', 42, [1], None, XSS])
    elif modo == 7: body['itens'] = [dict(ITEM, valor=estragar(0), descricao=XSS, data=estragar(0)) for _ in range(r.choice([1, 15, 200]))]
    elif modo == 8 and isinstance(alvo, dict):
        for c in alvo:
            if isinstance(alvo[c], str): alvo[c] = XSS + 'y' * 2000
    elif modo == 9 and a == 'pergunta': body['pergunta'] = {'tema': r.choice(['financas', 'app', 'outro', 'x']), 'resposta': r.choice([XSS, '**negrito** ' * 300, '', None, 12, ['a']])}
    elif modo == 10: body['itens'] = r.choice([None, 'x', [None, 1, 'a'], {}])
    elif modo == 11 and isinstance(alvo, dict):
        for c in alvo:
            if isinstance(alvo[c], (int, float)) and not isinstance(alvo[c], bool): alvo[c] = -abs(alvo[c]) - 1
    return 200, json.dumps(body)

def parte3(b):
    fila = []; enviados = []
    def rota(route):
        rq = route.request
        h = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': 'Content-Type', 'Access-Control-Allow-Methods': 'POST, OPTIONS'}
        if rq.method == 'OPTIONS': return route.fulfill(status=204, headers=h)
        enviados.append(rq.post_data or '')
        st, body = fila.pop(0) if fila else (200, json.dumps({'ok': True, 'acao': 'lancar', 'itens': [ITEM]}))
        if st == 'lento': time.sleep(10); st = 200
        route.fulfill(status=st, headers={**h, 'Content-Type': 'application/json'}, body=body)
    ctx, pg = novo(b, rota)
    pg.goto(URL); pg.wait_for_timeout(200); pg.click('[data-a="exemplo"]'); pg.wait_for_timeout(200)
    def preparar():
        if pg.locator('#retro.on, #conq.on').count() or not pg.locator('#lt').count():
            pg.evaluate("document.getElementById('retro')?.classList.remove('on');document.getElementById('conq')?.classList.remove('on')")
            pg.keyboard.press('Escape'); pg.wait_for_timeout(30)
            pg.evaluate("document.querySelector('[data-t=\"inicio\"]').click()"); pg.wait_for_timeout(30)
            pg.evaluate("document.getElementById('fab').click()"); pg.wait_for_timeout(120)
    t0 = time.time(); total = 0
    for a in ACOES:
        for i in range(N):
            preparar()
            antes = pg.evaluate("localStorage.getItem('rumo.v1')")
            st, body = resposta_ruim(a, i)
            fila.clear(); fila.append((st, body)); pg.__erros.clear()
            frase = f'frase de teste {a} {i}?' if a == 'pergunta' else f'gastei 45 no mercado {i}'
            pg.evaluate("f=>{const t=document.getElementById('lt');t.value=f;t.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true}))}", frase)
            try:
                pg.wait_for_function("()=>{const m=document.getElementById('micst');return !m||m.textContent!=='Entendendo com a IA…'}", timeout=3000)
            except Exception:
                check(f'p3 {a}#{i} responde em 3s', False, body[:120])
            pg.wait_for_timeout(30); total += 1
            depois = pg.evaluate("localStorage.getItem('rumo.v1')")
            # nada é salvo sem um toque de confirmação (iaN/iaLog/retroVisto/vistos podem mudar)
            def essencial(x):
                d = json.loads(x or '{}'); return json.dumps({k: d.get(k) for k in ['lanc', 'objs', 'saldo', 'faturas', 'fixas', 'rendas', 'cats', 'marcas', 'parcelas']}, sort_keys=True)
            check(f'p3 {a}#{i} não salva sozinho', essencial(antes) == essencial(depois), body[:150])
            check(f'p3 {a}#{i} sem HTML injetado', not pg.evaluate('!!window.__x') and pg.locator('body img[src="x"]').count() == 0, body[:150])
            check(f'p3 {a}#{i} sem erro JS', not pg.__erros, (pg.__erros[:2], body[:150]))
            vis = pg.inner_text('#sheet') if pg.locator('#sheet.on').count() else pg.inner_text('#v')
            m = RUIM.search(vis)
            check(f'p3 {a}#{i} sem NaN na tela', not m, (body[:150], m and vis[max(0, m.start()-60):m.end()+30]))
            if st != 200 and pg.locator('#micst').count():
                mt = pg.inner_text('#micst')
                check(f'p3 {a}#{i} erro HTTP vira mensagem', 'leitor simples' in mt or 'IA' in mt, (st, mt[:100]))
    print(f'parte 3: {total} respostas em {time.time()-t0:.0f}s')
    # demora > 9 s (3 casos: cada um espera 10 s)
    # limite diário de uso da IA neste aparelho esgotado: precisa avisar, sem chamar a IA
    pg.evaluate("()=>{const s=JSON.parse(localStorage.getItem('rumo.v1'));const d=new Date();s.iaUso={dia:`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`,n:150};localStorage.setItem('rumo.v1',JSON.stringify(s))}"); pg.reload(); pg.wait_for_timeout(800)
    preparar(); pg.evaluate("f=>{const t=document.getElementById('lt');t.value=f;t.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true}))}", 'uber 20 limite'); pg.wait_for_timeout(300)
    check('p3 limite do aparelho avisa', 'limite de hoje' in pg.inner_text('#micst'), pg.inner_text('#micst'))
    pg.evaluate("()=>{const s=JSON.parse(localStorage.getItem('rumo.v1'));delete s.iaUso;localStorage.setItem('rumo.v1',JSON.stringify(s))}"); pg.reload(); pg.wait_for_timeout(800)
    for i in range(3):
        preparar(); fila.clear(); fila.append(('lento', json.dumps({'ok': True, 'acao': 'lancar', 'itens': [ITEM]})))
        pg.evaluate("f=>{const t=document.getElementById('lt');t.value=f;t.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true}))}", f'uber 20 lento {i}')
        pg.wait_for_timeout(9800)
        mt = pg.inner_text('#micst') if pg.locator('#micst').count() else ''
        check(f'p3 demora >9s cai no leitor simples #{i}', 'leitor simples' in mt or 'não respondeu' in mt, mt)
        pg.wait_for_timeout(600)
    # ---- JSON enviado ----
    # zera o limite diário de uso da IA neste aparelho (as 2.800 respostas acima o esgotam)
    pg.evaluate("()=>{const s=JSON.parse(localStorage.getItem('rumo.v1'));delete s.iaUso;localStorage.setItem('rumo.v1',JSON.stringify(s))}"); pg.reload(); pg.wait_for_timeout(800)
    enviados.clear()
    frases = ['gastei 45 no mercado', 'uber 23 ontem', 'onde estou gastando mais?', 'como saio do vermelho', 'paguei a internet', 'me dá uma dica', 'x' * 7000, XSS + ' 10 reais']
    for f in frases * 3:
        preparar(); fila.clear()
        pg.evaluate("f=>{const t=document.getElementById('lt');t.value=f;t.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true}))}", f)
        pg.wait_for_timeout(350)
    st = json.loads(pg.evaluate("localStorage.getItem('rumo.v1')"))
    descs = [l.get('desc', '') for l in st['lanc'] if l.get('desc') and len(l.get('desc')) > 3]
    nomes = ' '.join(str(x.get('nome', '')) for L in ['cats', 'fixas', 'rendas', 'objs'] for x in st[L]).lower()
    print(f'JSON enviado: {len(enviados)} pedidos conferidos, maior = {max([len(x.encode()) for x in enviados] or [0])} bytes')
    check('p3 conferiu os pedidos enviados', len(enviados) >= 20, len(enviados))
    PERMITIDOS = {'frase', 'categorias', 'nomes', 'hoje', 'aba', 'ultima', 'codigo', 'contexto'}
    for raw in enviados:
        try: j = json.loads(raw)
        except Exception: check('p3 envio é JSON', False, raw[:80]); continue
        f = j.get('frase', '')
        check('p3 envio só campos conhecidos', set(j) <= PERMITIDOS, set(j) - PERMITIDOS)
        check('p3 envio tipos', isinstance(f, str) and isinstance(j.get('categorias'), list) and all(isinstance(c, str) for c in j['categorias']) and re.match(r'^\d{4}-\d{2}-\d{2}$', j.get('hoje', '')) and isinstance(j.get('ultima', ''), str) and isinstance(j.get('codigo', ''), str), j)
        check(f'p3 envio cabe no limite do Worker (<6000) [{len(raw)}] frase={f[:20]}', len(raw.encode()) <= 6000, len(raw))
        pergunta = '?' in f or f.startswith(('como', 'me dá', 'onde'))
        check(f'p3 resumo só em pergunta: {f[:25]}', ('contexto' in j) == pergunta, ('contexto' in j))
        if 'contexto' in j:
            vaz = [d for d in descs if d.lower() not in nomes and d in j['contexto']]
            check('p3 resumo sem descrições de lançamentos', not vaz, vaz)
            check('p3 resumo <= 1500', len(j['contexto']) <= 1500)
    ctx.close()

with sync_playwright() as p:
    b = p.chromium.launch()
    t = time.time()
    if '1' in PARTES: parte1(b)
    if '2' in PARTES: parte2(b)
    if '3' in PARTES: parte3(b)
    b.close()
print(f'OK {ok}  FALHAS {len(falhas)}  ({time.time()-t:.0f}s)')
print('erros de JS distintos (função: erro -> vezes):')
for k, v in sorted(UNICOS.items(), key=lambda x: -x[1]): print('  ', k, '->', v)
vistos = {}
for f in falhas:
    k = re.sub(r'#\d+', '#', f.split(' :: ')[0])
    vistos.setdefault(k, []).append(f)
for k, v in vistos.items():
    print(f'- {k}  x{len(v)}\n    ex: {v[0][:400]}')
