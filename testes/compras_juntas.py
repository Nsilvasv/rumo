"""v1.37: X limpa o campo do assistente; campo cresce; duas compras na mesma frase são simuladas juntas no Posso?."""
import os, json
from playwright.sync_api import sync_playwright
RUMO_DIR=os.environ.get('RUMO_DIR','/home/claude/rumo');URL='file://'+RUMO_DIR+'/index.html'
ok=[];falhas=[];erros=[]
def check(n,c):(ok if c else falhas).append(n)
C=lambda d,v,n:{'descricao':d,'valor':v,'parcelas':n,'pagamento':'credito'}
RESP={'ok':True,'acao':'comprar','itens':[],'compra':C('Carro',50000,12),'compras':[C('Carro',50000,12),C('Moto',15000,10)]}
def worker(route):
    h={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'Content-Type'}
    if route.request.method=='OPTIONS':return route.fulfill(status=204,headers=h)
    route.fulfill(status=200,headers={**h,'Content-Type':'application/json'},body=json.dumps(RESP))
with sync_playwright() as p:
    b=p.chromium.launch();pg=b.new_page(viewport={'width':390,'height':844});pg.route("**workers.dev**",worker);pg.on('pageerror',lambda e:erros.append(str(e)))
    pg.goto(URL);pg.wait_for_timeout(1000);pg.click('[data-a="exemplo"]');pg.wait_for_timeout(400)
    pg.click('.tab[data-t="faturas"]');pg.wait_for_timeout(300);pg.click('#fab');pg.wait_for_timeout(300)
    vis=lambda: pg.evaluate("getComputedStyle(document.querySelector('.ltx')).display!=='none'")
    check('X escondido com campo vazio',not vis())
    longa='eu quero comprar um carro que custa 50 mil e dividir em 12 vezes nas próximas faturas e também uma moto de 15 mil em 10 vezes'
    pg.fill('#lt',longa);pg.dispatch_event('#lt','input');pg.wait_for_timeout(100)
    check('X aparece com texto',vis())
    h=pg.evaluate("document.getElementById('lt').getBoundingClientRect().height");check('campo cresce para mostrar a frase toda',h>60)
    check('texto não fica escondido',pg.evaluate("(()=>{const t=document.getElementById('lt');return t.scrollHeight<=t.clientHeight+2})()"))
    pg.click('.ltx');pg.wait_for_timeout(150)
    check('X limpa o campo',pg.input_value('#lt')=='' and pg.input_value('#lv')=='')
    check('X esconde o formulário de novo',pg.locator('#lform.hide').count()==1)
    check('foco volta para o campo',pg.evaluate("document.activeElement.id")=='lt')
    pg.fill('#lt',longa);pg.press('#lt','Enter');pg.wait_for_timeout(900)
    check('não pula direto: mostra a lista antes',pg.locator('#cv').count()==0 and pg.locator('#cfl .cfr').count()==2)
    t=pg.inner_text('#iaacao');check('lista diz quantas','Entendi 2 compras' in t)
    check('total das duas','65.000' in pg.inner_text('#cft'))
    check('valores editáveis',pg.input_value('#cfl .cfr:nth-child(2) .cfv')=='15.000,00' and pg.input_value('#cfl .cfr:nth-child(2) .cfn')=='10')
    pg.click('[data-a="iacomprar"]');pg.wait_for_timeout(500)
    check('vai para o Posso?',pg.locator('#cv').count()==1)
    check('1ª compra no formulário',pg.input_value('#cn')=='Carro' and pg.input_value('#cv')=='50.000,00' and pg.input_value('#cp')=='12')
    t=pg.inner_text('#cjunto');check('mostra a 2ª compra junto','Moto' in t and '15.000' in t and '10x' in t)
    r=pg.inner_text('#res');check('veredito soma as duas','Somando 2 compras' in r and '65.000' in r)
    check('botão registra tudo','Comprei tudo' in r)
    pg.click('[data-a="cjrm"]');pg.wait_for_timeout(200)
    check('X tira a moto da simulação','Moto' not in pg.inner_text('#cjunto') and 'Somando' not in pg.inner_text('#res'))
    # registrar as duas
    pg.evaluate("document.getElementById('fab').click()");pg.wait_for_timeout(300);pg.fill('#lt',longa);pg.press('#lt','Enter');pg.wait_for_timeout(900);pg.click('[data-a="iacomprar"]');pg.wait_for_timeout(500)
    n0=pg.evaluate("JSON.parse(localStorage.getItem('rumo.v1')).parcelas.length")
    pg.click('[data-a="comprei"]');pg.wait_for_timeout(300)
    n1=pg.evaluate("JSON.parse(localStorage.getItem('rumo.v1')).parcelas.length");check('registra as 2 compras',n1==n0+2)
    pg.click('[data-a="fechar"]');pg.wait_for_timeout(200)
    pg.click('.tab[data-t="metas"]');pg.wait_for_timeout(200);pg.click('.tab[data-t="comprar"]');pg.wait_for_timeout(200)
    check('trocar de aba limpa as compras juntas',pg.inner_text('#cjunto').strip()=='')
    # nome malicioso
    RESP['compras'][1]['descricao']='<img src=x onerror=alert(1)>';pg.evaluate("document.getElementById('fab').click()");pg.wait_for_timeout(300);pg.fill('#lt','quero comprar carro e moto');pg.press('#lt','Enter');pg.wait_for_timeout(900)
    check('nome escapado na lista',pg.locator('#iaacao img').count()==0);pg.click('[data-a="iacomprar"]');pg.wait_for_timeout(500)
    check('nome escapado',pg.locator('#cjunto img').count()==0)
    check('sem estouro lateral',pg.evaluate("document.documentElement.scrollWidth<=innerWidth"))
    # 4 itens, a IA errou um valor: corrige na lista sem gravar de novo
    C2=lambda d,v:{'descricao':d,'valor':v,'parcelas':10,'pagamento':'credito'}
    RESP['compra']=C2('Sofá',2000);RESP['compras']=[C2('Sofá',2000),C2('Geladeira',2000),C2('Mesa',2000),{'descricao':'Caixa de som','valor':0,'parcelas':10,'pagamento':'credito'}]
    pg.evaluate("document.getElementById('fab').click()");pg.wait_for_timeout(300);pg.fill('#lt','sofá geladeira mesa e caixa de som de 2 mil cada em 10x');pg.press('#lt','Enter');pg.wait_for_timeout(900)
    check('4 linhas',pg.locator('#cfl .cfr').count()==4)
    check('avisa valor faltando','falta valor em 1' in pg.inner_text('#cft') and '6.000' in pg.inner_text('#cft'))
    pg.click('#cfl .cfr:nth-child(4) .cfv');pg.keyboard.type('200000');pg.wait_for_timeout(150)
    check('corrige e o total vira 8 mil','8.000' in pg.inner_text('#cft') and 'falta' not in pg.inner_text('#cft'))
    pg.click('#cfl .cfr:nth-child(3) .cfx');pg.wait_for_timeout(150)
    check('tirar uma linha','6.000' in pg.inner_text('#cft') and pg.locator('#cfl .cfr').count()==3)
    check('lista sem estouro lateral',pg.evaluate("(()=>{const e=document.getElementById('cfl');return e.scrollWidth<=e.clientWidth+1})()"))
    pg.click('[data-a="iacomprar"]');pg.wait_for_timeout(500)
    check('Posso? recebe os valores corrigidos',pg.input_value('#cv')=='2.000,00' and 'Caixa de som' in pg.inner_text('#cjunto') and 'Somando 3 compras' in pg.inner_text('#res') and '6.000' in pg.inner_text('#res'))
    # todos sem valor: não sai do lugar
    RESP['compras']=[{'descricao':'A','valor':0,'parcelas':1,'pagamento':'conta'},{'descricao':'B','valor':0,'parcelas':1,'pagamento':'conta'}];RESP['compra']=RESP['compras'][0]
    pg.evaluate("document.getElementById('fab').click()");pg.wait_for_timeout(300);pg.fill('#lt','quero comprar a e b');pg.press('#lt','Enter');pg.wait_for_timeout(900)
    pg.click('[data-a="iacomprar"]');pg.wait_for_timeout(300);check('sem valor: fica e marca o campo',pg.locator('#cfl .cfv.bad').count()==1 and pg.locator('#sheet.on').count()==1)
    b.close()
print('OK',len(ok),'FALHAS',falhas,'ERROS',erros)
