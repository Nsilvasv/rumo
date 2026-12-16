"""Rumo: teste de validação de TODOS os campos de entrada.
Uso: python3 testes/campos.py [N]   (N valores por campo; padrão 200)
Cada campo recebe N valores gerados com semente fixa (mesmo resultado em toda execução):
números normais, milhar, negativos, zero, gigantes, 5 casas, letras, emoji, espaços, vazio,
símbolos, HTML/script, aspas, 500 caracteres, quebras de linha.
Para cada valor confere: tipo e faixa do que fica salvo, tela sem NaN/undefined/Infinity,
nenhum script executado, nenhum erro de página.
"""
import json, random, re, sys, time, datetime
from playwright.sync_api import sync_playwright

import os
URL = os.environ.get('RUMO_URL', 'file://'+os.environ.get('RUMO_DIR','/home/claude/rumo')+'/index.html')
N = int(sys.argv[1]) if len(sys.argv) > 1 else 200
HOJE = datetime.date.today().isoformat()
MES = HOJE[:7]
MASK = re.compile(r'^(\d{1,3}(\.\d{3})*,\d{2})?$')

def gerar(seed, n=N):
    """N valores variados e reproduzíveis."""
    r = random.Random(seed)
    fixos = ['', ' ', '0', '00', '0,00', '-1', '-50,00', '1', '45', '45,90', '1.234,56', '1,234.56', '1234.5',
             '999999999999999', '1e15', '1E3', '0.00001', '3,14159', 'abc', 'R$ 1.200,00', '12 reais', 'NaN',
             'Infinity', 'undefined', 'null', '🙂💰', '   12   ', '<script>window.__x=1</script>',
             '<img src=x onerror="window.__x=1">', '"><img src=x onerror=window.__x=1>', "'; DROP TABLE--",
             'a' * 500, 'linha1\nlinha2', '1\n2', '½', '١٢٣', '+55', '--5', '5-', '.', ',', '%', '$$$',
             '0x1F', '1/2', '٫', '\t9', '9' * 30, '-0', '10,', ',5', '1.000.000', '45 46', 'Aluguel', '2026-01-01']
    out = list(fixos)
    pools = ['0123456789', '0123456789,.', 'abcdefxyz ', '!@#$%^&*()_+=[]{};:<>?/|\\', 'çãéõüñ', '🙂💰🚗']
    while len(out) < n:
        k = r.random()
        if k < 0.25: v = str(r.randint(-10**r.randint(1, 12), 10**r.randint(1, 12)))
        elif k < 0.45: v = f"{r.uniform(-1e6, 1e7):.{r.randint(0, 5)}f}".replace('.', r.choice([',', '.']))
        elif k < 0.55: v = f"{r.randint(1, 999)}.{r.randint(0, 999):03d},{r.randint(0, 99):02d}"
        else: v = ''.join(r.choice(r.choice(pools)) for _ in range(r.randint(0, r.choice([5, 40, 120]))))
        out.append(v)
    return out[:n]

res = {}            # campo -> [n_verificações, [defeitos]]
erros_pagina = []
def reg(campo, ok, msg=None):
    c = res.setdefault(campo, [0, []])
    c[0] += 1
    if not ok and msg and len(c[1]) < 400: c[1].append(msg)

SNAP = None
def estado(pg): return json.loads(pg.evaluate("localStorage.getItem('rumo.v1')"))
def resetar(pg):
    pg.evaluate("s=>{localStorage.setItem('rumo.v1',s)}", SNAP); pg.reload(); pg.wait_for_timeout(150)
def aba(pg, t): pg.evaluate(f"document.querySelector('[data-t=\"{t}\"]').click()"); pg.wait_for_timeout(120)
def fab(pg): pg.evaluate("document.getElementById('fab').click()"); pg.wait_for_timeout(120); pg.evaluate("document.getElementById('lmao')?.click()")
def esc(pg): pg.keyboard.press('Escape'); pg.wait_for_timeout(60)
def setv(pg, sel, v):
    """Cola um valor (como o usuário colando) e dispara input; respeita maxlength como o navegador."""
    return pg.evaluate("""([s,v])=>{const e=document.querySelector(s);if(!e)return null;
      const ml=e.maxLength>0?e.maxLength:0;e.value=ml?v.slice(0,ml):v;
      e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}));return e.value;}""", [sel, v])
def tela_ok(pg, campo, v):
    t = pg.evaluate("document.body.innerText")
    ruim = [w for w in ('NaN', 'undefined', 'Infinity', '[object Object]') if w in t]
    reg(campo, not ruim, f'tela mostra {ruim} com {v!r:.40}')
    x = pg.evaluate("window.__x||0")
    reg(campo, not x, f'SCRIPT EXECUTOU com {v!r:.60}')
    if x: pg.evaluate("window.__x=0")
def numero_ok(x, minimo=0, maximo=1e8):
    return isinstance(x, (int, float)) and x == x and abs(x) != float('inf') and minimo <= x <= maximo

def estado_ok(pg, campo, v):
    s = estado(pg)
    for l in s['lanc']:
        if not numero_ok(l['valor'], 0.0001): reg(campo, False, f"lançamento com valor {l['valor']} ({v!r:.30})"); break
    for k in ('rendas', 'fixas', 'anuais'):
        for x in s[k]:
            if x.get('valor') is not None and not numero_ok(x['valor'], 0.0001): reg(campo, False, f"{k} valor {x['valor']} ({v!r:.30})")
    reg(campo, numero_ok(s['saldo'], -1e8), f"saldo {s['saldo']}")
    return s

def principal():
    global SNAP
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, reduced_motion='reduce')
        ctx.route("**fonts.g**", lambda r: r.abort()); ctx.route("**workers.dev**", lambda r: r.abort())
        pg = ctx.new_page(); pg.on('pageerror', lambda e: erros_pagina.append(str(e)[:200]))
        pg.on('dialog', lambda d: d.dismiss())
        pg.goto(URL); pg.wait_for_timeout(300); pg.click('[data-a="exemplo"]'); pg.wait_for_timeout(300)
        s = estado(pg); s['exemplo'] = False; s['setup'] = True; SNAP = json.dumps(s)
        resetar(pg)
        t0 = time.time()

        print('…', time.strftime('%X'), flush=True)
        # ---------- 1. Máscara de dinheiro: todos os campos R$ ----------
        mascaras = [('inicio', 'lancar', '#lv'), ('comprar', None, '#cv'), ('metas', None, '#ov'), ('faturas', None, '[data-fat]'),
                    ('ajustes', None, '[data-set="saldo"]'), ('ajustes', None, '[data-set="folga"]'),
                    ('ajustes', None, '[data-set="vr.mensal"]'), ('ajustes', None, '[data-set="vr.inicial"]')]
        for tab, extra, sel in mascaras:
            resetar(pg); aba(pg, tab)
            if extra == 'lancar': fab(pg)
            nome = 'dinheiro ' + sel
            for i, v in enumerate(gerar('m' + sel)):
                out = setv(pg, sel, v)
                if out is None: reg(nome, False, 'campo não encontrado'); break
                reg(nome, bool(MASK.match(out)), f'máscara deixou {out!r} com {v!r:.30}')
                digs = re.sub(r'[^0-9]', '', v).lstrip('0')[:10]
                esp = (int(digs) / 100) if digs else None
                got = float(out.replace('.', '').replace(',', '.')) if out else None
                reg(nome, esp == got, f'valor {got} ≠ esperado {esp} para {v!r:.30}')
                if i % 20 == 0: tela_ok(pg, nome, v)
            s = estado_ok(pg, nome, '')
            if sel == '[data-set="folga"]': reg(nome, numero_ok(s['folga']), f"folga {s['folga']}")
            if 'vr.' in sel: reg(nome, numero_ok(s['vr']['mensal']) and numero_ok(s['vr']['inicial']), f"vr {s['vr']}")
            if sel == '[data-fat]': reg(nome, all(numero_ok(x) for x in s['faturas'].values()), f"faturas {s['faturas']}")
        # colar valor com centavos no formato "1234.5" (comum ao copiar de outro app)
        resetar(pg); aba(pg, 'comprar')
        for v, esp in [('45', 45.0), ('1234.5', 1234.5), ('1.234,56', 1234.56), ('R$ 45', 45.0), ('3,5', 3.5)]:
            out = pg.evaluate("v=>{const e=document.querySelector('#cv');e.value=v;e.dispatchEvent(new InputEvent('input',{bubbles:true,inputType:'insertFromPaste'}));return e.value}", v); got = float(out.replace('.', '').replace(',', '.')) if out else 0
            reg('colar valor sem centavos', got == esp, f'colar {v!r} vira R$ {out} (esperado {esp})')

        print('…', time.strftime('%X'), flush=True)
        # ---------- 2. Lançar: parcelas, data, descrição, frase livre ----------
        resetar(pg)
        vals_n = gerar('parcelas')
        for i, v in enumerate(vals_n):
            fab(pg); setv(pg, '#lt', ''); setv(pg, '#lv', '10000')
            pg.evaluate("document.querySelector('[data-a=\"pag\"][data-v=\"credito\"]').click()")
            setv(pg, '#ln', v); antes = len(estado(pg)['lanc'])
            pg.evaluate("document.querySelector('[data-a=\"salvar\"]').click()")
            s = estado(pg)
            if len(s['lanc']) > antes:
                l = s['lanc'][-1]; n = l.get('n', 1)
                reg('Lançar parcelas (#ln)', isinstance(n, int) and 1 <= n <= 48, f'salvou {n} parcelas com {v!r:.30}')
                par = [x for x in s['parcelas'] if x['id'] == l.get('parcela')]
                reg('Lançar parcelas (#ln)', bool(par) and numero_ok(par[0]['valor'], 0.0001), f'parcela inválida {par}')
            else: reg('Lançar parcelas (#ln)', False, f'não salvou com parcelas {v!r:.30}')
            if i % 25 == 0: tela_ok(pg, 'Lançar parcelas (#ln)', v)
            esc(pg)
            if i % 50 == 49: resetar(pg)
        resetar(pg)
        r = random.Random('datas'); datas = ['', 'abc', '2030-01-01', '9999-12-31', '1900-01-01', '0001-01-01', '2026-02-30', HOJE, '2026-13-01']
        while len(datas) < N:
            d = datetime.date(2026, 12, 15) + datetime.timedelta(days=r.randint(-40000, 40000)); datas.append(d.isoformat())
        for i, v in enumerate(datas):
            fab(pg); setv(pg, '#lv', '1000'); setv(pg, '#ldt', v); antes = len(estado(pg)['lanc'])
            pg.evaluate("document.querySelector('[data-a=\"salvar\"]').click()"); s = estado(pg)
            if len(s['lanc']) > antes:
                dt = s['lanc'][-1]['data']
                okf = bool(re.match(r'^\d{4}-\d{2}-\d{2}$', dt))
                reg('Lançar data (#ldt)', okf and dt <= HOJE, f'salvou data {dt} (digitado {v})')
                reg('Lançar data (#ldt) muito antiga', not okf or dt >= '2000-01-01', f'salvou data {dt}')
            esc(pg)
            if i % 50 == 49: resetar(pg)
        resetar(pg)
        for i, v in enumerate(gerar('desc')):
            fab(pg); usa_lt = i % 2
            setv(pg, '#lt', v if usa_lt else ''); setv(pg, '#lv', '1000'); setv(pg, '#ld', '' if usa_lt else v)
            antes = len(estado(pg)['lanc']); pg.evaluate("document.querySelector('[data-a=\"salvar\"]').click()"); s = estado(pg)
            campo = 'Lançar descrição via frase (#lt)' if usa_lt else 'Lançar descrição (#ld)'
            if len(s['lanc']) > antes:
                d = s['lanc'][-1]['desc']
                reg(campo, len(d) <= 60, f'descrição salva com {len(d)} caracteres')
                reg(campo, '\n' not in d, 'descrição salva com quebra de linha')
            tela_ok(pg, campo, v); esc(pg)
            if i % 40 == 39: aba(pg, 'inicio'); tela_ok(pg, campo + ' (Início)', v); resetar(pg)
        # frase livre: o leitor simples preenche os campos sem quebrar
        resetar(pg); fab(pg)
        for i, v in enumerate(gerar('frase') + ['gastei 1e15 no mercado', 'comprei em 999x', 'em 0 vezes 50', '45 em -3x']):
            setv(pg, '#lt', v)
            lv = pg.evaluate("document.getElementById('lv').value"); ln = pg.evaluate("document.getElementById('ln').value")
            reg('Frase livre → campos', bool(MASK.match(lv)) or lv == '', f'#lv ficou {lv!r} com {v!r:.30}')
            reg('Frase livre → parcelas', ln.isdigit() and 1 <= int(ln) <= 48, f'#ln ficou {ln!r} com {v!r:.30}')
            if i % 20 == 0: tela_ok(pg, 'Frase livre → campos', v)
        esc(pg)

        print('…', time.strftime('%X'), flush=True)
        # ---------- 3. Posso comprar?: nome e parcelas ----------
        resetar(pg); aba(pg, 'comprar'); setv(pg, '#cv', '200000')
        for i, v in enumerate(gerar('cp')):
            setv(pg, '#cp', v); txt = pg.inner_text('#res')
            reg('Posso parcelas (#cp)', not re.search(r'NaN|Infinity|undefined', txt), f'veredito com {v!r:.30}: {txt[:60]!r}')
            cpr = pg.evaluate("document.getElementById('cpr')?.value")
            if cpr is not None: reg('Posso parcelas (#cp)', 1 <= int(cpr) <= 24, f'barra em {cpr}')
        for i, v in enumerate(gerar('cn')):
            setv(pg, '#cn', v); tela_ok(pg, 'Posso nome (#cn)', v)
        setv(pg, '#cp', '1000000'); txt = pg.inner_text('#res')
        reg('Posso parcelas (#cp) limite', '1000000x' not in txt and '1.000.000' not in txt, f'aceita 1.000.000 parcelas: {txt[:80]!r}')

        print('…', time.strftime('%X'), flush=True)
        # ---------- 4. Objetivos: criar (nome, valor, prazo) e guardar ----------
        resetar(pg)
        r = random.Random('obj'); nomes = gerar('objnome'); valores = gerar('objval')
        prazos = ['', 'abc', MES, '2000-01', '9999-12', '2026-13'] + [f"{r.randint(2020, 2200)}-{r.randint(1, 12):02d}" for _ in range(N)]
        for i in range(N):
            aba(pg, 'metas')
            if pg.locator('#on').count() == 0:
                pg.evaluate("document.querySelector('[data-a=\"novoobj\"],[data-a=\"addobjopen\"]')?.click()")
            if pg.locator('#on').count() == 0: reg('Objetivo novo', False, 'formulário não encontrado'); break
            setv(pg, '#on', nomes[i]); setv(pg, '#ov', valores[i]); setv(pg, '#op', prazos[i % len(prazos)])
            antes = len(estado(pg)['objs']); pg.evaluate("document.querySelector('[data-a=\"addobj\"]').click()"); s = estado(pg)
            if len(s['objs']) > antes:
                o = s['objs'][-1]
                reg('Objetivo nome (#on)', 0 < len(o['nome']) <= 40 and o['nome'] == o['nome'].strip(), f"nome salvo {o['nome']!r:.50}")
                reg('Objetivo nome (#on)', '\n' not in o['nome'], 'nome com quebra de linha')
                reg('Objetivo valor (#ov)', numero_ok(o['valor'], 0.01), f"valor {o['valor']}")
                reg('Objetivo prazo (#op)', bool(re.match(r'^\d{4}-\d{2}$', o['prazo'])) and o['prazo'] > MES, f"prazo {o['prazo']}")
                reg('Objetivo prazo (#op) longe demais', o['prazo'] <= f"{int(MES[:4]) + 50}-12", f"prazo {o['prazo']} aceito")
            tela_ok(pg, 'Objetivo novo', nomes[i])
            if len(s['objs']) > 12: resetar(pg)
        # guardar
        resetar(pg)
        for i, v in enumerate(gerar('guardar')):
            aba(pg, 'metas'); btn = pg.locator('[data-a="guardar"]').first
            if not btn.count(): reg('Guardar (#gv)', False, 'sem botão guardar'); break
            pg.evaluate("document.querySelector('[data-a=\"guardar\"]').click()"); pg.wait_for_timeout(60)
            setv(pg, '#gv', v); antes = estado(pg)
            pg.evaluate("document.querySelector('[data-a=\"guardarok\"]')?.click()"); s = estado(pg)
            o = s['objs'][0]; reg('Guardar (#gv)', numero_ok(o['guardado'], 0, 1e12), f"guardado {o['guardado']}")
            if o['guardado'] > antes['objs'][0]['guardado'] + 0.001:
                dif = o['guardado'] - antes['objs'][0]['guardado']
                falta = max(0, antes['objs'][0]['valor'] - antes['objs'][0]['guardado'])
                reg('Guardar acima do que falta no objetivo', dif <= falta + 0.01, f'guardou R$ {dif:,.2f} faltando R$ {falta:,.2f}')
                if dif > 1e6: reg('Guardar (#gv) valor enorme', False, f'aceitou guardar R$ {dif:,.2f} (saldo era {antes["saldo"]})')
            tela_ok(pg, 'Guardar (#gv)', v); esc(pg)
            if i % 40 == 39: resetar(pg)

        print('…', time.strftime('%X'), flush=True)
        # ---------- 5. Ajustes: rendas, contas fixas, anuais, categorias ----------
        for key in ('rendas', 'fixas', 'anuais', 'cats'):
            resetar(pg); nomes = gerar('n' + key); vals = gerar('v' + key)
            for i in range(N):
                aba(pg, 'ajustes')
                if not pg.evaluate(f"(()=>{{const e=document.querySelector('[data-a=\"editar\"][data-k=\"{key}\"][data-i=\"-1\"]');if(e)e.click();return !!e}})()"):
                    reg(f'Ajustes {key}', False, f'TELA DE AJUSTES NÃO RENDERIZOU depois de {nomes[i-1]!r:.40}/{vals[i-1]!r:.20}; erros: {erros_pagina[-1:]}'); resetar(pg); continue
                pg.wait_for_timeout(40)
                setv(pg, '#fNome', nomes[i]); setv(pg, '#fValor', vals[i])
                if pg.locator('#fDia').count(): pg.evaluate(f"document.querySelector('[data-a^=\"dia\"][data-d=\"{(i % 31) + 1}\"]').click()")
                if pg.locator('#fMes').count(): pg.evaluate("const s=document.getElementById('fMes');s.value=s.options[1+(%d%%12)].value" % i)
                antes = len(estado(pg)[key]); pg.evaluate("document.querySelector('[data-a=\"salvaritem\"]').click()"); pg.wait_for_timeout(30)
                s = estado(pg); campo = f'Ajustes {key}'
                if len(s[key]) > antes:
                    x = s[key][-1]; nm = x.get('nome', '')
                    reg(campo + ' nome', 0 < len(nm) <= 40 and nm == nm.strip() and '\n' not in nm, f'nome salvo {nm!r:.50}')
                    nomes_norm = [y['nome'].strip().lower() for y in s[key]]
                    reg(campo + ' nome repetido', nomes_norm.count(nm.strip().lower()) == 1, f'nome duplicado {nm!r:.40}')
                    v = x.get('teto' if key == 'cats' else 'valor')
                    reg(campo + ' valor', numero_ok(v, 0 if key == 'cats' else 0.01, 1e7), f'valor salvo {v}')
                    if 'dia' in x: reg(campo + ' dia', isinstance(x['dia'], int) and 1 <= x['dia'] <= 31, f"dia {x['dia']}")
                else:
                    # recusou: tem que mostrar o motivo
                    err = pg.evaluate("[...document.querySelectorAll('#panel .err')].map(e=>e.textContent).join('|')")
                    reg(campo + ' recusa explica', bool(err.strip('|')), f'recusou sem mensagem ({nomes[i]!r:.30} / {vals[i]!r:.20})')
                tela_ok(pg, campo, nomes[i]); esc(pg)
                if len(s[key]) > 25: resetar(pg)
            aba(pg, 'inicio'); tela_ok(pg, f'Ajustes {key} (Início)', ''); aba(pg, 'faturas'); tela_ok(pg, f'Ajustes {key} (Faturas)', '')

        print('…', time.strftime('%X'), flush=True)
        # ---------- 6. Ajustes: horas, código da IA, endereço da IA ----------
        resetar(pg); aba(pg, 'ajustes')
        for v in gerar('horas'):
            pg.evaluate("document.querySelector('[data-a=\"editar\"][data-k=\"rendas\"][data-i=\"0\"]').click()"); pg.wait_for_timeout(60)
            if pg.locator('#fNT').is_checked(): pg.evaluate("document.getElementById('fNT').click()")
            setv(pg, '#fHd', v); pg.evaluate("document.querySelector('[data-a=\"salvaritem\"]').click()"); pg.wait_for_timeout(60)
            aberto = pg.locator('#sheet.on #fHd').count() > 0
            if aberto:
                reg('Horas por dia (#fHd)', bool(pg.inner_text('#fHErr').strip()), f'recusou {v!r:.20} sem mensagem'); esc(pg)
            else:
                r = estado(pg)['rendas'][0]; hd = r.get('hd')
                reg('Horas por dia (#fHd)', isinstance(hd, (int, float)) and 0 < hd <= 16 and r.get('horas') == min(80, int(hd * r.get('ds', 5) + 0.5)), f'hd {hd} com {v!r:.20}')
        aba(pg, 'comprar'); setv(pg, '#cv', '10000'); tela_ok(pg, 'Horas por dia (#fHd)', 'fim')
        aba(pg, 'ajustes')
        for v in gerar('cod'):
            setv(pg, '#iacod', v); c = estado(pg).get('iaCodigo', '')
            reg('Código da IA (#iacod)', isinstance(c, str) and len(c) <= 40 and c == c.strip(), f'código {c!r:.50}')
            reg('Código da IA (#iacod) sem quebra', '\n' not in c, f'código com quebra de linha {c!r:.30}')
        pg.evaluate("localStorage.setItem('rumo.dev','1')"); pg.reload(); pg.wait_for_timeout(200); aba(pg, 'ajustes')
        if pg.locator('#iaurl').count():
            for v in gerar('url') + ['javascript:alert(1)', 'http://evil.com', 'https://evil.workers.dev.attacker.com']:
                setv(pg, '#iaurl', v); u = estado(pg).get('iaUrl')
                reg('Endereço da IA (#iaurl, modo dev)', u in (None, '') or bool(re.match(r'^https://[a-z0-9-]+(\.[a-z0-9-]+)*\.workers\.dev$', u, re.I)), f'aceitou {u!r:.60} até recarregar')
        pg.evaluate("localStorage.removeItem('rumo.dev')")

        print('…', time.strftime('%X'), flush=True)
        # ---------- 7. Empréstimo: número de vezes ----------
        resetar(pg)
        for i, v in enumerate(gerar('empn')):
            fab(pg); setv(pg, '#lt', ''); setv(pg, '#lv', '120000')
            pg.evaluate("document.querySelector('[data-a=\"tipo\"][data-v=\"entrada\"]').click()")
            pg.evaluate("document.querySelector('[data-a=\"orig\"][data-v=\"emprestimo\"]')?.click()")
            setv(pg, '#empn', v); antes = len(estado(pg)['fixas'])
            pg.evaluate("document.querySelector('[data-a=\"salvar\"]').click()"); s = estado(pg)
            if len(s['fixas']) > antes:
                f = s['fixas'][-1]; n = f['emp']['n']
                reg('Empréstimo vezes (#empn)', isinstance(n, int) and 1 <= n <= 48 and numero_ok(f['valor'], 0.01), f'n={n} valor={f["valor"]} com {v!r:.20}')
            else: reg('Empréstimo vezes (#empn)', False, f'não criou a conta de devolução com {v!r:.20}')
            esc(pg)
            if i % 40 == 39: resetar(pg)

        print('…', time.strftime('%X'), flush=True)
        # ---------- 8. Configuração inicial: fatura, objetivo ----------
        ctx2 = b.new_context(viewport={'width': 390, 'height': 844}, reduced_motion='reduce')
        ctx2.route("**fonts.g**", lambda r: r.abort()); ctx2.route("**workers.dev**", lambda r: r.abort())
        p2 = ctx2.new_page(); p2.on('pageerror', lambda e: erros_pagina.append('onb: ' + str(e)[:200]))
        p2.goto(URL); p2.wait_for_timeout(300); p2.click('[data-a="comecar"]'); p2.wait_for_timeout(200)
        achou = {}
        for passo in range(14):
            for sel in ('#onfat', '#obn', '#obv'):
                if sel not in achou and p2.locator(sel).count():
                    achou[sel] = 1; nome = 'Configuração ' + sel
                    for v in gerar('onb' + sel):
                        out = setv(p2, sel, v)
                        if sel != '#obn': reg(nome, bool(MASK.match(out)), f'máscara {out!r}')
                        else: reg(nome, len(out) <= 40, f'nome com {len(out)}')
                    tela_ok(p2, nome, 'fim')
            nxt = p2.locator('[data-a="onbseg"]')
            if not nxt.count(): break
            antes_txt = p2.inner_text('#v')
            p2.evaluate("document.querySelector('[data-a=\"onbseg\"]').click()"); p2.wait_for_timeout(150)
            if p2.inner_text('#v') == antes_txt and p2.locator('[data-a="editar"][data-i="-1"]').count():
                # o passo pede um item (ex.: uma renda): cadastra um e segue
                p2.evaluate("document.querySelector('[data-a=\"editar\"][data-i=\"-1\"]').click()"); p2.wait_for_timeout(80)
                setv(p2, '#fNome', 'Teste'); setv(p2, '#fValor', '300000')
                if p2.locator('#fHd').count(): setv(p2, '#fHd', '8')
                if p2.locator('#fDia').count(): p2.evaluate("document.querySelector('[data-a^=\"dia\"][data-d=\"5\"]').click()")
                p2.evaluate("document.querySelector('[data-a=\"salvaritem\"]').click()"); p2.wait_for_timeout(120)
                p2.evaluate("document.querySelector('[data-a=\"onbseg\"]')?.click()"); p2.wait_for_timeout(150)
        reg('Configuração: campos encontrados', len(achou) == 3, f'achou só {list(achou)}')

        print('…', time.strftime('%X'), flush=True)
        # ---------- 9. Varredura final: nomes maliciosos em todas as telas ----------
        resetar(pg)
        s = estado(pg); mal = '<img src=x onerror="window.__x=1">"\'<b>'
        for k in ('rendas', 'fixas', 'cats'): s[k][0]['nome'] = mal
        s['objs'][0]['nome'] = mal; s['lanc'][-1]['desc'] = mal
        pg.evaluate("s=>localStorage.setItem('rumo.v1',s)", json.dumps(s)); pg.reload(); pg.wait_for_timeout(300)
        for t in ('inicio', 'faturas', 'comprar', 'metas', 'ajustes'):
            aba(pg, t); pg.wait_for_timeout(100); tela_ok(pg, 'Nomes maliciosos em todas as abas', t)
        fab(pg); tela_ok(pg, 'Nomes maliciosos em todas as abas', 'lançar'); esc(pg)
        print(f'tempo {time.time() - t0:.0f} s')
        b.close()

principal()
total = sum(v[0] for v in res.values()); falhas = sum(len(v[1]) for v in res.values())
print(f'\n{total} verificações, {falhas} falhas, {len(erros_pagina)} erros de página\n')
for k, (n, d) in res.items():
    st = 'OK   ' if not d else 'FALHA'
    print(f'{st} {k}: {n} verificações' + (f', {len(d)} falhas' if d else ''))
    for m in list(dict.fromkeys(d))[:4]: print('        ·', m)
for e in list(dict.fromkeys(erros_pagina))[:10]: print('ERRO PÁGINA:', e)
print(f'RESULTADO: {total - falhas} OK, {falhas + len(erros_pagina)} FALHAS')
sys.exit(1 if falhas or erros_pagina else 0)
