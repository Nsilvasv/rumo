"""Voz: pausa no meio da fala não corta, Parar envia, texto acumulado; dois objetivos e valor que a IA não usou."""
import os, json
from playwright.sync_api import sync_playwright
RUMO_DIR=os.environ.get('RUMO_DIR','/home/claude/rumo');URL='file://'+RUMO_DIR+'/index.html'
ok=[];falhas=[];erros=[];pedidos=[]
def check(n,c):(ok if c else falhas).append(n)
# Reconhecimento de voz falso: fala em pedaços; depois de cada pedaço o "navegador" encerra a sessão (como no Android).
SR="""window.__falas=[];window.__sessoes=0;
window.SpeechRecognition=class{start(){window.__sessoes++;const p=window.__falas.shift();setTimeout(()=>{if(p){this.onresult&&this.onresult({resultIndex:0,results:[Object.assign([{transcript:p}],{isFinal:true})]});}setTimeout(()=>this.onend&&this.onend(),150);},100);}stop(){}};"""
CFG={'ok':True,'acao':'configurar','itens':[],'configurar':{'objetivos':[{'nome':'Quitar o cartão','valor':0,'meses':12}],'rendas':[],'fixas':[]}}
def worker(route):
    h={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'Content-Type'}
    if route.request.method=='OPTIONS':return route.fulfill(status=204,headers=h)
    b=json.loads(route.request.post_data);pedidos.append(b)
    body=CFG if b.get('aba')=='configurar' else {'ok':True,'acao':'lancar','itens':[{'tipo':'gasto','valor':45,'categoria':'Comida','pagamento':'conta','parcelas':1,'data':b['hoje'],'descricao':'Mercado'}]}
    route.fulfill(status=200,headers={**h,'Content-Type':'application/json'},body=json.dumps(body))
with sync_playwright() as p:
    b=p.chromium.launch();ctx=b.new_context(viewport={'width':390,'height':844});ctx.add_init_script(SR);pg=ctx.new_page()
    pg.route("**workers.dev**",worker);pg.on('pageerror',lambda e:erros.append(str(e)))
    pg.goto(URL);pg.wait_for_timeout(1200);pg.click('[data-a="comecar"]');pg.wait_for_timeout(500)
    pg.evaluate("window.__falas=['quero pagar a fatura do meu cartão em um ano','e juntar 100 mil reais']")
    pg.click('#onbmic');pg.wait_for_timeout(250)
    check('botão vira Parar enquanto ouve','Parar' in pg.inner_text('#onbmic'))
    pg.wait_for_timeout(1500)
    check('pausa no meio não envia',len(pedidos)==0)
    check('junta os pedaços da fala',pg.input_value('#onbt')=='quero pagar a fatura do meu cartão em um ano e juntar 100 mil reais')
    check('religou depois do corte do navegador',pg.evaluate('window.__sessoes')>=2)
    pg.wait_for_timeout(4200)
    check('depois de 4 s em silêncio envia uma vez',len(pedidos)==1 and pedidos[0]['frase'].endswith('100 mil reais'))
    t=pg.inner_text('#onbresp');check('avisa o valor que a IA não usou','Também ouvi R$ 100.000' in t)
    pg.click('[data-a="onbvalobj"]');pg.wait_for_timeout(300)
    check('cria o 2º objetivo com o valor',pg.input_value('#obv')=='100.000,00' and pg.input_value('#obn')=='')
    check('o 1º (sem valor) fica para completar ou sai da frente','Quitar' not in pg.input_value('#obn'))
    # Parar envia na hora
    pg.click('[data-a="onblimpaobj"]');pg.wait_for_timeout(300);pg.click('[data-a="onblimpa"]');pg.evaluate("window.__falas=['ganho 1800 no estágio']");n0=len(pedidos)
    pg.click('#onbmic');pg.wait_for_timeout(400);pg.click('#onbmic');pg.wait_for_timeout(600)
    check('Parar envia na hora',len(pedidos)==n0+1 and 'Falar' in pg.inner_text('#onbmic'))
    # sair do passo enquanto ouve não envia nada
    pg.evaluate("window.__falas=['algo','mais']");n1=len(pedidos);pg.click('#onbmic');pg.wait_for_timeout(200);pg.click('[data-a="onbseg"][data-pular]');pg.wait_for_timeout(5000)
    check('mudar de passo cancela a escuta',len(pedidos)==n1)
    # microfone do Lançar
    ctx.close();ctx=b.new_context(viewport={'width':390,'height':844});ctx.add_init_script(SR);pg=ctx.new_page();pg.route("**workers.dev**",worker);pg.on('pageerror',lambda e:erros.append(str(e)))
    pg.goto(URL);pg.wait_for_timeout(1200);pg.click('[data-a="exemplo"]');pg.wait_for_timeout(500);pg.evaluate("document.getElementById('fab').click()");pg.wait_for_timeout(300)
    pg.evaluate("window.__falas=['gastei 45','no mercado']");n2=len(pedidos);pg.click('#mic');pg.wait_for_timeout(900)
    check('Lançar: pausa curta não corta',pg.input_value('#lt')=='gastei 45 no mercado' and len(pedidos)==n2)
    check('Lançar: enquanto ouve, não preenche o formulário',pg.locator('#lform.hide').count()==1 and pg.input_value('#lv')=='')
    check('Lançar: avisa que pode falar tudo','Toque no microfone quando terminar' in pg.inner_text('#micst'))
    pg.wait_for_timeout(2000);check('Lançar: 2,5 s de silêncio ainda não envia',len(pedidos)==n2)
    pg.wait_for_timeout(1800);check('Lançar: envia depois de 3,5 s de silêncio',len(pedidos)==n2+1 and pedidos[-1]['frase']=='gastei 45 no mercado')
    pg.wait_for_timeout(1800);check('Lançar: a fala vai para a IA uma vez só',len(pedidos)==n2+1)
    pg.evaluate("window.__falas=['uber 20','até o centro']");n3=len(pedidos);pg.click('#mic');pg.wait_for_timeout(200);pg.keyboard.press('Escape');pg.wait_for_timeout(4200)
    check('fechar a janela cancela a escuta',len(pedidos)==n3)
    b.close()
print('OK',len(ok),'FALHAS',falhas,'ERROS',erros)
