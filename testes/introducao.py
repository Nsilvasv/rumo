"""Introdução (v1.31): objetivo primeiro, sem saldo no começo, IA preenchendo, horas por dia em cada renda,
horas só quando a conta aperta e por trabalho, conta parcelada, horizonte de 3 meses, margem de segurança, conquistas novas."""
import os, json, datetime
from playwright.sync_api import sync_playwright
RUMO_DIR=os.environ.get('RUMO_DIR','/home/claude/rumo');URL='file://'+RUMO_DIR+'/index.html';PRINTS=RUMO_DIR+'/testes/prints';os.makedirs(PRINTS,exist_ok=True)
ok=[];falhas=[];erros=[];pedidos=[]
def check(n,c):(ok if c else falhas).append(n)
def estado(pg):return json.loads(pg.evaluate("localStorage.getItem('rumo.v1')"))
def gravar(pg,s):pg.evaluate("s=>localStorage.setItem('rumo.v1',s)",json.dumps(s));pg.reload();pg.wait_for_timeout(800)
def fechaConq(pg):
    for _ in range(4):
        if pg.locator('#conq.on').count():pg.click('[data-a="conqok"]');pg.wait_for_timeout(400)
hoje=datetime.date.today();cm=hoje.strftime('%Y-%m')
def addM(m,n):y,mm=map(int,m.split('-'));t=y*12+mm-1+n;return f'{t//12}-{t%12+1:02d}'
CFG={'acao':'configurar','itens':[],'configurar':{'objetivos':[{'nome':'Moto','valor':12000,'meses':18}],
  'rendas':[{'nome':'Estágio','valor':1800,'dias':[5],'horas_dia':6,'dias_semana':5,'trabalho':True},{'nome':'Bico','valor':1200,'dias':[10,25],'horas_dia':8,'dias_semana':2,'trabalho':True},{'nome':'Pensão','valor':500,'dias':[1],'trabalho':False}],
  'fixas':[{'nome':'Aluguel','valor':900,'dia':10,'parcelas_restantes':0},{'nome':'Empréstimo','valor':300,'dia':15,'parcelas_restantes':12}],
  'cartao':{'usa':True,'vence':16,'fecha':8,'fatura':650}}}
def worker(route):
    h={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'Content-Type'}
    if route.request.method=='OPTIONS':return route.fulfill(status=204,headers=h)
    b=json.loads(route.request.post_data);pedidos.append(b)
    if 'quem ganhou' in b['frase']:body={'ok':True,'acao':'pergunta','itens':[],'pergunta':{'tema':'outro','resposta':'Só ajudo com o seu dinheiro.'}}
    elif 'nada' in b['frase']:body={'ok':True,'acao':'configurar','itens':[],'configurar':{'objetivos':[],'rendas':[],'fixas':[]}}
    else:body={'ok':True,**CFG}
    route.fulfill(status=200,headers={**h,'Content-Type':'application/json'},body=json.dumps(body))
with sync_playwright() as p:
    b=p.chromium.launch();ctx=b.new_context(viewport={'width':390,'height':844});pg=ctx.new_page()
    pg.route("**workers.dev**",worker);pg.on('pageerror',lambda e:erros.append(str(e)))
    pg.goto(URL);pg.wait_for_timeout(1200)
    # ---------- boas-vindas ----------
    t=pg.inner_text('#v');check('boas-vindas enxuta','4 perguntas rápidas' in t and pg.locator('.oqf').count()==0)
    pg.click('[data-a="comecar"]');pg.wait_for_timeout(500)
    t=pg.inner_text('#v');check('começa pelo objetivo','Qual é o seu objetivo?' in t and '1 de 4' in t)
    check('não pergunta o saldo','Quanto tem na conta' not in t)
    check('caixa da IA no topo do passo, com texto grande e limpar',pg.locator('.ostep .onbbox textarea#onbt').count()==1 and pg.locator('[data-a="onblimpa"]').count()==1)
    check('no máximo 4 modelos',pg.locator('[data-a="onbtpl"]').count()==4)
    check('prazo em lista',pg.locator('select#obm option').count()>=10)
    # ---------- IA preenche tudo de uma vez ----------
    pg.fill('#onbt','quem ganhou o jogo?');pg.click('[data-a="onbia"]');pg.wait_for_timeout(700)
    check('pergunta fora do assunto responde sem preencher','Só ajudo' in pg.inner_text('#onbresp'))
    pg.fill('#onbt','o que você faz?');pg.press('#onbt','Enter');pg.wait_for_timeout(300);check('"o que você faz?" explica sem IA','Com a IA' in pg.inner_text('#onbresp'))
    pg.fill('#onbt','nada');pg.click('[data-a="onbia"]');pg.wait_for_timeout(600);check('nada para preencher avisa','nada novo' in pg.inner_text('#onbiast'))
    pg.fill('#onbt','quero uma moto de 12 mil em 18 meses, ganho 1800 no estágio de 6 horas dia 5 e faço bico');pg.click('[data-a="onbia"]');pg.wait_for_timeout(900)
    q=pedidos[-1];check('pede como configuração e diz o passo',q.get('aba')=='configurar' and q.get('passo')=='obj' and 'contexto' not in q)
    t=' '.join(pg.inner_text('#onbresp').split());check('mostra o que a IA entendeu','Preenchi' in t and 'Objetivo Moto' in t and 'Renda Estágio' in t and 'Conta Empréstimo' in t and 'Cartão' in t)
    check('texto falado continua visível',pg.input_value('#onbt').startswith('quero uma moto'))
    check('objetivo entra na lista',pg.locator('.onbl .row').count()==1 and 'Moto' in pg.inner_text('.onbl'))
    s=estado(pg);r={x['nome']:x for x in s['rendas']}
    check('renda com horas por dia',r['Estágio'].get('hd')==6 and r['Estágio'].get('horas')==30 and r['Estágio'].get('ia') is True)
    check('renda em dois dias dividida',r['Bico']['dia']==10 and r['Bico']['extra']==[{'dia':25,'valor':600}] and r['Bico']['valor']==600)
    check('pensão não é trabalho',r['Pensão'].get('horas')==0)
    f={x['nome']:x for x in s['fixas']};check('contas e empréstimo com prazo',f['Aluguel']['valor']==900 and f['Empréstimo'].get('ate')==addM(cm,11))
    check('cartão preenchido',s.get('diaFatura')==16 and s.get('diaFechamento')==8 and not s.get('semCartao'))
    pg.click('[data-a="onblimpa"]');check('× limpa o texto',pg.input_value('#onbt')=='')
    pg.click('[data-a="onbtpl"]>>nth=0');pg.wait_for_timeout(300);pg.fill('#onbt','quero um carro');pg.click('[data-a="onbia"]');pg.wait_for_timeout(300)
    check('modelo escolhido bloqueia a IA no objetivo','escolheu o modelo' in pg.inner_text('#onbiast'))
    pg.click('[data-a="onblimpaobj"]');pg.wait_for_timeout(300);check('limpar o objetivo',pg.input_value('#obn')=='')
    n0=len(s['rendas']);pg.fill('#onbt','de novo');pg.click('[data-a="onbia"]');pg.wait_for_timeout(700)
    check('não duplica o que já existe',len(estado(pg)['rendas'])==n0 and len(estado(pg)['fixas'])==2)
    pg.screenshot(path=PRINTS+'/intro_ia.png',full_page=True)
    # ---------- segue os passos ----------
    pg.click('[data-a="onbseg"]');pg.wait_for_timeout(500);check('passo 2 é de onde vem o dinheiro','De onde vem o seu dinheiro?' in pg.inner_text('#v'))
    check('rendas da IA marcadas para conferir','IA' in pg.inner_text('#v'))
    # renda nova pede as horas
    pg.click('[data-a="editar"][data-k="rendas"][data-i="-1"]');pg.wait_for_timeout(350)
    pg.fill('#fNome','Freela');pg.fill('#fValor','50000');pg.dispatch_event('#fValor','input');pg.click('[data-a="diar"][data-d="28"]')
    pg.click('[data-a="salvaritem"]');pg.wait_for_timeout(250);check('pede as horas por dia','horas por dia' in pg.inner_text('#fHErr'))
    pg.fill('#fHd','20');pg.click('[data-a="salvaritem"]');pg.wait_for_timeout(200);check('no máximo 16 h por dia','16' in pg.inner_text('#fHErr'))
    pg.fill('#fHd','4,5');pg.click('[data-a="fds"][data-v="6"]');pg.click('[data-a="salvaritem"]');pg.wait_for_timeout(400)
    fr=[x for x in estado(pg)['rendas'] if x['nome']=='Freela'][0];check('salva 4,5 h × 6 dias',fr.get('hd')==4.5 and fr.get('ds')==6 and fr.get('horas')==27)
    pg.click('[data-a="editar"][data-k="rendas"][data-i="-1"]');pg.wait_for_timeout(350)
    pg.fill('#fNome','Aluguel recebido');pg.fill('#fValor','30000');pg.dispatch_event('#fValor','input');pg.click('[data-a="diar"][data-d="2"]');pg.check('#fNT');pg.wait_for_timeout(100)
    check('"não é trabalho" esconde as horas',pg.locator('#fHbox.hide').count()==1)
    pg.click('[data-a="salvaritem"]');pg.wait_for_timeout(400);check('salva com 0 h',[x for x in estado(pg)['rendas'] if x['nome']=='Aluguel recebido'][0].get('horas')==0)
    pg.click('[data-a="editar"][data-k="rendas"][data-i="-1"]');pg.wait_for_timeout(350);pg.select_option('#fVinc','aposentado');pg.dispatch_event('#fVinc','input');pg.dispatch_event('#fVinc','change');pg.wait_for_timeout(150)
    check('aposentadoria marca "não é trabalho"',pg.locator('#fNT').is_checked());pg.keyboard.press('Escape');pg.wait_for_timeout(300)
    for _ in range(2):pg.click('[data-a="onbseg"]');pg.wait_for_timeout(450)
    check('cartão: fatura "se souber"','se souber' in pg.inner_text('#v') and pg.input_value('#onfat')=='650,00')
    pg.click('[data-a="onbseg"]');pg.wait_for_timeout(1300)
    s=estado(pg);check('configuração concluída com o objetivo',s.get('setup') and [o['nome'] for o in s['objs']]==['Moto'])
    check('fatura da IA salva',650 in s['faturas'].values())
    fechaConq(pg)
    t=pg.inner_text('#v');check('lembra do saldo sem obrigar','Quando puder: quanto tem na conta?' in t)
    check('já mostra "Pergunte ao Rumo"','Pergunte ao Rumo' in t)
    pg.screenshot(path=PRINTS+'/intro_inicio.png')
    # ---------- horas: só quando aperta, por trabalho ----------
    s=estado(pg);s['saldo']=20000;s['saldoTs']=int(datetime.datetime.now().timestamp()*1000);s.pop('saldoPend',None);s['folga']=100;gravar(pg,s);fechaConq(pg)
    pg.click('[data-t="comprar"]');pg.wait_for_timeout(500);pg.fill('#cv','5000');pg.dispatch_event('#cv','input');pg.wait_for_timeout(300)
    check('situação boa: sem horas',pg.locator('#v .horas').count()==0 and 'verdict g' in pg.inner_html('#v'))
    pg.fill('#cv','4000000');pg.dispatch_event('#cv','input');pg.wait_for_timeout(300)
    t=pg.inner_text('#v .horas') if pg.locator('#v .horas').count() else ''
    print('HORAS:',t)
    check('compra que não cabe mostra as horas de cada trabalho','de Estágio' in t and 'de Bico' in t and 'de Freela' in t and ' ou ' in t)
    check('pensão e aluguel recebido ficam fora','Pensão' not in t and 'Aluguel' not in t)
    vh=1800/(30*52/12);check("conta da hora do estágio",f"{round(40000/vh):,}".replace(",",".")+" horas" in t)
    pg.screenshot(path=PRINTS+'/intro_horas.png')
    pg.click('[data-t="ajustes"]');pg.wait_for_timeout(500);t=pg.inner_text('#v')
    check('sem o cartão de horas em Ajustes','Preço em horas' not in t and pg.locator('[data-hr]').count()==0)
    # gasto com conta folgada não mostra horas; com conta apertada mostra
    pg.evaluate("document.getElementById('fab').click()");pg.wait_for_timeout(300);pg.click('#lmao');pg.fill('#lv','5000');pg.dispatch_event('#lv','input')
    pg.evaluate("()=>{const t=document.getElementById('lt');t.value='lanche';t.dispatchEvent(new Event('input',{bubbles:true}))}");pg.wait_for_timeout(100);pg.click('[data-a="salvar"]');pg.wait_for_timeout(700)
    check('gasto com conta folgada: sem horas','custou' not in pg.inner_text('#panel'));pg.keyboard.press('Escape');pg.wait_for_timeout(300);fechaConq(pg)
    s=estado(pg);s['saldo']=-800;s['saldoTs']=int(datetime.datetime.now().timestamp()*1000);gravar(pg,s);fechaConq(pg)
    pg.evaluate("document.getElementById('fab').click()");pg.wait_for_timeout(300);pg.click('#lmao');pg.fill('#lv','15000');pg.dispatch_event('#lv','input')
    pg.evaluate("()=>{const t=document.getElementById('lt');t.value='tênis';t.dispatchEvent(new Event('input',{bubbles:true}))}");pg.wait_for_timeout(100);pg.click('[data-a="salvar"]');pg.wait_for_timeout(700)
    t=pg.inner_text('#panel');check('gasto com conta no vermelho: horas de cada trabalho','conta apertada' in t and 'de Estágio' in t);pg.keyboard.press('Escape');pg.wait_for_timeout(300);fechaConq(pg)
    # ---------- horizonte e margem ----------
    pg.click('[data-t="ajustes"]');pg.wait_for_timeout(500)
    check('horizonte 3, 6 e 12',pg.locator('[data-a="horiz"]').count()==3);pg.click('[data-a="horiz"][data-v="3"]');pg.wait_for_timeout(400)
    check('3 meses salvo',estado(pg)['horiz']==3)
    pg.click('[data-t="inicio"]');pg.wait_for_timeout(500);check('Início mostra 3 meses',pg.locator('[data-a="rotam"]').count()==3)
    pg.click('[data-t="ajustes"]');pg.wait_for_timeout(500);t=pg.inner_text('#v')
    check('margem de segurança explicada','Margem de segurança' in t and 'imprevistos' in t and 'amarelo' in t)
    b.close()
print('OK',len(ok),'FALHAS',falhas,'ERROS',erros)
