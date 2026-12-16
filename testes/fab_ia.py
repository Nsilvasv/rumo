# v1.36: um botão só para a IA no Início, ✦ no lugar do + nas outras abas, resumo novo depois que a IA preenche.
import sys,json
from playwright.sync_api import sync_playwright
URL='file:///home/claude/rumo/index.html';ok=0;ruim=[]
def check(n,c):
    global ok
    if c: ok+=1
    else: ruim.append(n);print('FALHOU',n)
with sync_playwright() as p:
    b=p.chromium.launch();pg=b.new_page(viewport={'width':390,'height':844})
    pg.goto(URL);pg.wait_for_timeout(800);pg.click('[data-a="exemplo"]');pg.wait_for_timeout(500)
    pg.evaluate("const s=JSON.parse(localStorage.getItem('rumo.v1'));s.iaOff=true;localStorage.setItem('rumo.v1',JSON.stringify(s))");pg.reload();pg.wait_for_timeout(900)
    vis=lambda:pg.evaluate("getComputedStyle(document.getElementById('fab')).display!=='none'")
    check('sem IA: + aparece no Início',vis() and pg.inner_text('#fab').strip()=='+')
    check('sem IA: sem barra de pergunta',pg.locator('.askbar').count()==0)
    pg.evaluate("const s=JSON.parse(localStorage.getItem('rumo.v1'));delete s.iaOff;localStorage.setItem('rumo.v1',JSON.stringify(s))")
    pg.reload();pg.wait_for_timeout(900)
    check('com IA: barra existe',pg.locator('.askbar .askt').count()==1)
    check('com IA: sem botão de microfone na barra',pg.locator('.askm,[data-a="abrirIAmic"]').count()==0)
    check('com IA: botão flutuante some no Início',not vis())
    for t in ['faturas','comprar','metas','ajustes']:
        if pg.locator(f'.tab[data-t="{t}"]').is_visible():
            pg.click(f'.tab[data-t="{t}"]');pg.wait_for_timeout(250)
            check(f'{t}: botão aparece com ícone da IA',vis() and pg.locator('#fab svg').count()==1 and '+' not in pg.inner_text('#fab'))
            check(f'{t}: rótulo acessível',pg.get_attribute('#fab','aria-label')=='Perguntar ou pedir ao Rumo')
    pg.click('#fab');pg.wait_for_timeout(300);check('✦ abre o assistente',pg.locator('#sheet.on #lt').count()==1)
    check('assistente tem microfone',pg.locator('#sheet.on #mic').count()==1)
    pg.keyboard.press('Escape');pg.wait_for_timeout(200);pg.click('.tab[data-t="inicio"]');pg.wait_for_timeout(250)
    check('volta ao Início: botão some',not vis())
    pg.click('.askt');pg.wait_for_timeout(300);check('barra abre o assistente',pg.locator('#sheet.on #lt').count()==1)
    pg.keyboard.press('Escape')
    # resumo depois do preenchimento
    h=pg.evaluate("okHtml([{t:'Objetivo',n:'Juntar dinheiro',d:'R$ 100.000 em 1 ano'},{t:'Objetivo',n:'Quitar o cartão',d:'R$ 3.000 em 1 ano'}],[{t:'Renda <b>Bico</b>: falta o valor',k:'rendas'}])") if pg.evaluate("typeof okHtml")=='function' else ''
    check('okHtml existe e é global',bool(h))
    pg.evaluate("document.getElementById('v').insertAdjacentHTML('afterbegin','<div id=okt>'+okHtml([{t:'Objetivo',n:'<img src=x onerror=alert(1)>Juntar',d:'R$ 1'}],[])+'</div>')")
    check('nome escapado',pg.locator('#okt img').count()==0)
    check('título 1 item',"Preenchi 1 item" in pg.inner_text('#okt'))
    check('título plural',"Preenchi 2 itens" in h and 'Completar' in h and 'Falta' in h)
    w=pg.evaluate("(()=>{const e=document.getElementById('okt');return e.scrollWidth<=e.clientWidth+1})()");check('resumo sem estouro lateral',w)
    b.close()
print(f'RESULTADO {ok} OK, {len(ruim)} falhas');sys.exit(1 if ruim else 0)
