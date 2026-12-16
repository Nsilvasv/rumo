import os
RUMO_DIR=os.environ.get('RUMO_DIR','/home/claude/rumo');PRINTS=RUMO_DIR+'/testes/prints';os.makedirs(PRINTS,exist_ok=True)
import json
from playwright.sync_api import sync_playwright
URL='file://'+RUMO_DIR+'/index.html'
ok=[];falhas=[];erros=[]
def check(n,c):(ok if c else falhas).append(n)
def nova(b,clock=None):
    ctx=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2)
    pg=ctx.new_page();pg.route("**fonts.g**",lambda r:r.abort())
    pg.on('pageerror',lambda e:erros.append(str(e)))
    pg.on('console',lambda m:erros.append(m.text) if m.type=='error' and 'fonts' not in m.text and 'ERR_FAILED' not in m.text and '401' not in m.text else None)
    if clock: pg.clock.set_fixed_time(clock)
    return ctx,pg
def estado_base(pg):
    pg.goto(URL);pg.wait_for_timeout(300);pg.click('[data-a="exemplo"]');pg.wait_for_timeout(300)
    st=json.loads(pg.evaluate("localStorage.getItem('rumo.v1')"));st['exemplo']=False
    for k in ['conq','jaNeg','retroVisto','tema']:st.pop(k,None)
    return st
def carregar(pg,st):
    pg.evaluate("s=>localStorage.setItem('rumo.v1',s)",json.dumps(st));pg.reload();pg.wait_for_timeout(1400)
shot=lambda pg,n:pg.screenshot(path=PRINTS+f'/r_{n}.png')
with sync_playwright() as p:
    b=p.chromium.launch()
    # ---- retrospectiva abre sozinha no 1º acesso do mês ----
    ctx,pg=nova(b);st=estado_base(pg)
    hoje=pg.evaluate("(()=>{const d=new Date();return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')})()")
    y,m=map(int,hoje.split('-'));pm=f"{y if m>1 else y-1}-{(m-1 if m>1 else 12):02d}"
    st['lanc']+= [{"id":f"t{i}","tipo":"gasto","valor":v,"cat":c,"pag":"conta","desc":d,"data":f"{pm}-1{i}","ts":1} for i,(v,c,d) in enumerate([(120,'comida','Mercado'),(80,'lazer','Bar'),(400,'lazer','Show'),(35,'transporte','Uber')])]
    st['lanc'].append({"id":"tg","tipo":"gasto","valor":300,"cat":"_res","pag":"conta","desc":"Guardado","data":f"{pm}-20","ts":1})
    carregar(pg,st);pg.wait_for_timeout(600);shot(pg,'01_retro_capa')
    check('retro abre sozinha',pg.evaluate("document.getElementById('retro').classList.contains('on')"))
    txts=[]
    for i in range(6):
        txts.append(pg.inner_text('#retro .rs-sl'))
        if i==2: shot(pg,'02_retro_cat')
        if i==5: shot(pg,'03_retro_fim')
        if i<5: pg.click('#retro .rs-next',position={'x':200,'y':300});pg.wait_for_timeout(250)
    print('\n---\n'.join(t.replace('\n',' | ')[:220] for t in txts))
    check('6 telas',len(txts)==6 and 'Retrospectiva' in txts[0].title() or 'RETROSPECTIVA' in txts[0])
    check('dinheiro do mês','SAIU' in txts[1].upper() and ('ENTROU' in txts[1].upper() or 'NENHUMA ENTRADA' in txts[1].upper()))
    check('categoria campeã','Lazer' in txts[2])
    check('objetivo e dias','guardou' in txts[3].lower())
    check('última tem compartilhar',pg.locator('[data-a="retroshare"]').count()==1)
    pg.click('#retro .rs-prev',position={'x':40,'y':300});pg.wait_for_timeout(200);check('volta uma tela',pg.locator('.rs-bars i.a').count()==1 and pg.locator('.rs-bars i.f').count()==4)
    pg.click('#retro .rs-next',position={'x':150,'y':300});pg.wait_for_timeout(200);pg.click('#retro .rs-next',position={'x':150,'y':300});pg.wait_for_timeout(200)
    check('avançar na última fecha',not pg.evaluate("document.getElementById('retro').classList.contains('on')"))
    pg.reload();pg.wait_for_timeout(1600);check('não abre de novo no mesmo mês',not pg.evaluate("document.getElementById('retro').classList.contains('on')"))
    # pelo leitor simples
    pg.evaluate("document.getElementById('fab').click()");pg.wait_for_timeout(300);pg.fill('#lt','como foi o meu mês passado?');pg.dispatch_event('#lt','input');pg.wait_for_timeout(200)
    check('atalho no leitor simples',pg.locator('#micst [data-a="retro"]').count()==1)
    pg.click('#micst [data-a="retro"]');pg.wait_for_timeout(300);check('abre pelo atalho',pg.evaluate("document.getElementById('retro').classList.contains('on')"))
    pg.click('#retro .rs-next',position={'x':150,'y':300});pg.wait_for_timeout(200);pg.go_back();pg.wait_for_timeout(300);check('voltar do celular volta uma tela',pg.locator('.rs-bars i.a').count()==1 and pg.locator('.rs-bars i.f').count()==0);pg.go_back();pg.wait_for_timeout(300);check('voltar de novo fecha',not pg.evaluate("document.getElementById('retro').classList.contains('on')"))
    # ---- conquistas ----
    st2=json.loads(pg.evaluate("localStorage.getItem('rumo.v1')"))
    check('conquistas antigas entram em silêncio',isinstance(st2.get('conq'),list) and all(c.get('silent') for c in st2['conq']) and not pg.evaluate("document.getElementById('conq').classList.contains('on')"))
    print('conq iniciais:',[c['id'] for c in st2['conq']])
    st2['saldo']=-500;st2['saldoTs']=pg.evaluate("Date.now()")
    carregar(pg,st2);pg.wait_for_timeout(600)
    st3=json.loads(pg.evaluate("localStorage.getItem('rumo.v1')"));check('marca que esteve no vermelho',st3.get('jaNeg') is True)
    pg.click('[data-t="ajustes"]');pg.wait_for_timeout(700);check('sem Aparência em Ajustes','Aparência' not in pg.inner_text('#v') and pg.locator('[data-a="tema"]').count()==0)
    pg.click('[data-t="inicio"]');pg.wait_for_timeout(600)
    if pg.evaluate("document.getElementById('sheet').classList.contains('on')"):pg.keyboard.press('Escape')
    pg.evaluate("document.getElementById('fab').click()");pg.wait_for_timeout(300);pg.click('#lmao');pg.click('[data-a="tipo"][data-v="entrada"]') if pg.locator('[data-a="tipo"][data-v="entrada"]').count() else None
    pg.fill('#lt','recebi 3000 de um freela');pg.dispatch_event('#lt','input');pg.wait_for_timeout(200);pg.click('[data-a="salvar"]');pg.wait_for_timeout(1300)
    shot(pg,'04_conquista')
    on=pg.evaluate("document.getElementById('conq').classList.contains('on')");txt=pg.inner_text('#conq') if on else ''
    print('CONQUISTA:',txt.replace('\n',' | ')[:300])
    check('comemora sair do vermelho',on and 'Saiu do vermelho' in txt and 'Tema' not in txt)
    pg.click('[data-a="conqok"]');pg.wait_for_timeout(500)
    while pg.evaluate("document.getElementById('conq').classList.contains('on')"):pg.click('[data-a="conqok"]');pg.wait_for_timeout(500)
    if pg.evaluate("document.getElementById('sheet').classList.contains('on')"):pg.click('#sheet',position={'x':20,'y':40});pg.wait_for_timeout(400)
    check('visual continua o do app',pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--bg').trim()")=='#0a2540')
    pg.click('[data-t="metas"]');pg.wait_for_timeout(900);check('diário de bordo',pg.locator('.diario .row').count()>=3 and 'Saiu do vermelho' in pg.inner_text('.diario'))
    pg.locator('.diario').scroll_into_view_if_needed();shot(pg,'06_diario')
    # marco de objetivo
    ns=pg.locator('[data-a="guardar"]').count();pg.locator('[data-a="guardar"]').first.click();pg.wait_for_timeout(300)
    alvo=json.loads(pg.evaluate("localStorage.getItem('rumo.v1')"))
    pg.fill('#gv','100000');pg.dispatch_event('#gv','input');pg.click('[data-a="guardarok"]');pg.wait_for_timeout(1300)
    txt=pg.inner_text('#conq') if pg.evaluate("document.getElementById('conq').classList.contains('on')") else ''
    print('MARCO:',txt.replace('\n',' | ')[:200]);check('marco do objetivo comemorado','caminho' in txt or 'Reta final' in txt or 'alcançado' in txt)
    ctx.close()
    # ---- cartão da retrospectiva nos 7 primeiros dias ----
    ctx,pg=nova(b,clock='2027-01-03T10:00:00');st=estado_base(pg)
    st['lanc']+=[{"id":f"d{i}","tipo":"gasto","valor":50,"cat":"comida","pag":"conta","desc":"x","data":f"2026-12-1{i}","ts":1} for i in range(4)]
    st['retroVisto']='2026-12';carregar(pg,st)
    check('cartão da retrospectiva no começo do mês',pg.locator('.retrocard').count()==1);shot(pg,'07_card')
    pg.click('.retrocard');pg.wait_for_timeout(300);check('cartão abre dezembro','Dezembro' in pg.inner_text('#retro .rs-sl'))
    ctx.close()
    # ---- IA pede a retrospectiva ----
    ctx,pg=nova(b)
    resp=json.dumps({"ok":True,"ms":800,"acao":"consulta","itens":[],"consulta":{"tipo":"resumo","categoria":"","periodo":"mes_atual"}})
    def wk(route):
        h={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'Content-Type','Content-Type':'application/json'}
        if route.request.method=='OPTIONS':route.fulfill(status=204,headers=h);return
        route.fulfill(status=200,headers=h,body=resp)
    pg.route('**workers.dev**',wk);st=estado_base(pg);carregar(pg,st)
    if pg.evaluate("document.getElementById('retro').classList.contains('on')"):pg.click('[data-a="retrofim"]')
    pg.evaluate("document.getElementById('fab').click()");pg.wait_for_timeout(300);pg.fill('#lt','e aí, como tá indo esse mês pra mim?');pg.dispatch_event('#lt','input');pg.keyboard.press('Enter');pg.wait_for_timeout(2600)
    check('IA abre a retrospectiva do mês atual',pg.evaluate("document.getElementById('retro').classList.contains('on')") and 'até agora' in pg.inner_text('#retro .rs-sl'))
    ctx.close()
    # ---- exemplo não comemora ----
    ctx,pg=nova(b);pg.goto(URL);pg.wait_for_timeout(300);pg.click('[data-a="exemplo"]');pg.wait_for_timeout(1500)
    check('exemplo sem conquistas nem retrospectiva',not pg.evaluate("document.getElementById('conq').classList.contains('on')||document.getElementById('retro').classList.contains('on')"))
    t=pg.evaluate("(()=>{const t0=performance.now();for(let i=0;i<20;i++)document.querySelector('[data-t=\"inicio\"]').click();return (performance.now()-t0)/20})()")
    print('ms por troca de aba:',round(t,2))
    ctx.close();b.close()
print('OK',len(ok),'FALHAS',falhas);print('ERROS',erros)
