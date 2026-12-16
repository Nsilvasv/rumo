"""Preço em horas de trabalho: só quando a compra não cabe bem, conta certa, e a lei da jornada no formulário da renda."""
import os, json
from playwright.sync_api import sync_playwright
RUMO_DIR=os.environ.get('RUMO_DIR','/home/claude/rumo');URL='file://'+RUMO_DIR+'/index.html';PRINTS=RUMO_DIR+'/testes/prints';os.makedirs(PRINTS,exist_ok=True)
ok=[];falhas=[];erros=[]
def check(n,c):(ok if c else falhas).append(n)
with sync_playwright() as p:
    b=p.chromium.launch();ctx=b.new_context(viewport={'width':390,'height':844});pg=ctx.new_page();pg.on('pageerror',lambda e:erros.append(str(e)))
    pg.route("**workers.dev**",lambda r:r.abort())
    pg.goto(URL);pg.wait_for_timeout(1200);pg.click('[data-a="exemplo"]');pg.wait_for_timeout(500)
    st=json.loads(pg.evaluate("localStorage.getItem('rumo.v1')"))
    # uma renda só, 8 h por dia, 5 dias
    st['rendas']=[{'id':'r1','nome':'Salário','valor':4000,'dia':5,'vinc':'clt','hd':8,'ds':5,'horas':40}];pg.evaluate("s=>localStorage.setItem('rumo.v1',s)",json.dumps(st));pg.reload();pg.wait_for_timeout(900)
    vh=4000/(40*52/12)
    pg.click('[data-t="comprar"]');pg.wait_for_timeout(600)
    def simula(v):
        pg.fill('#cv',str(v*100));pg.dispatch_event('#cv','input');pg.wait_for_timeout(300)
        return (pg.inner_text('#v .horas') if pg.locator('#v .horas').count() else ''),pg.inner_html('#v')
    t,h=simula(20);check('compra pequena que cabe: sem horas',t=='' and 'verdict g' in h)
    t,h=simula(9000);print('9000:',t)
    check('compra que não cabe: mostra horas',t!='' and 'do seu trabalho' in t)
    check('conta certa em horas',f"{round(9000/vh):,}".replace(',','.')+' horas' in t)
    check('dias de trabalho pelas horas por dia',f"do seu trabalho ({round(9000/vh/8)} dias)" in t)
    pg.screenshot(path=PRINTS+'/h_posso.png')
    # dois trabalhos: mostra cada um
    st['rendas'].append({'id':'r2','nome':'Bico','valor':800,'dia':20,'vinc':'autonomo','hd':6,'ds':2,'horas':12});pg.evaluate("s=>localStorage.setItem('rumo.v1',s)",json.dumps(st));pg.reload();pg.wait_for_timeout(900)
    pg.click('[data-t="comprar"]');pg.wait_for_timeout(600);t,h=simula(9000);print('2 trab:',t)
    vb=800/(12*52/12);check('dois trabalhos lado a lado','de Salário' in t and 'de Bico' in t and ' ou ' in t and f"{round(9000/vb):,}".replace(',','.')+' horas' in t)
    # a lei da jornada aparece no formulário da renda, conforme a data
    for data,txt in [('2026-12-14T12:00:00','cai para 42 h'),('2026-12-15T09:00:00','passou para 42 h'),('2027-12-16T09:00:00','é de 40 h')]:
        c2=b.new_context(viewport={'width':390,'height':844});pg2=c2.new_page();pg2.clock.install(time=data);pg2.goto(URL);pg2.wait_for_timeout(1200)
        pg2.click('[data-a="comecar"]');pg2.wait_for_timeout(500);pg2.click('[data-a="onbseg"][data-pular]');pg2.wait_for_timeout(500)
        pg2.click('[data-a="editar"][data-k="rendas"][data-i="-1"]');pg2.wait_for_timeout(400)
        check(f'em {data[:10]} a lei diz "{txt}"',txt in pg2.inner_text('#fHfld'));c2.close()
    b.close()
print('OK',len(ok),'FALHAS',falhas,'ERROS',erros)
