import os
RUMO_DIR=os.environ.get('RUMO_DIR','/home/claude/rumo');PRINTS=RUMO_DIR+'/testes/prints';os.makedirs(PRINTS,exist_ok=True)
import json
from playwright.sync_api import sync_playwright
URL='file://'+RUMO_DIR+'/index.html'
ok=[];falhas=[];erros=[];pedidos=[]
def check(n,c):(ok if c else falhas).append(n)
RESP={}
def worker(route):
    r=route.request
    h={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'Content-Type','Access-Control-Allow-Methods':'POST, OPTIONS'}
    if r.method=='OPTIONS':return route.fulfill(status=204,headers=h)
    b=json.loads(r.post_data);pedidos.append(b)
    f=b['frase']
    if f in RESP:
        st,body=RESP[f]
    else:
        st,body=200,{'ok':True,'acao':'lancar','itens':[{'tipo':'gasto','valor':45,'categoria':'Comida','pagamento':'conta','parcelas':1,'data':b['hoje'],'descricao':'Mercado'}]}
    route.fulfill(status=st,headers={**h,'Content-Type':'application/json'},body=json.dumps(body))
P=lambda tema,txt:(200,{'ok':True,'acao':'pergunta','itens':[],'pergunta':{'tema':tema,'resposta':txt}})
RESP['onde estou gastando mais?']=P('financas','Comida é onde mais sai: **R$ 900** neste mês.\nCorte R$ 100 no delivery e mande para o objetivo.')
RESP['dá pra guardar mais esse mês?']=P('financas','<img src=x onerror="window.xss=1">Dá sim.')
RESP['como você pode me dar uma força com grana']=P('app','')
RESP['quem ganhou o jogo ontem?']=P('outro','Eu só ajudo com o seu dinheiro no Rumo.')
RESP['como economizar no mercado?']=(502,{'erro':'ia_falhou'})
RESP['e no mês passado?']=P('financas','No mês passado foi Lazer.')
SPEECH="""window.__fala=[];window.__cancel=0;
const ss={speak:u=>{window.__fala.push(u.text);setTimeout(()=>u.onend&&u.onend(),400)},cancel:()=>{window.__cancel++},getVoices:()=>[{lang:'pt-BR',name:'Luciana'}]};
window.__voz='';window.SpeechRecognition=class{start(){const v=window.__voz;window.__voz='';setTimeout(()=>{if(v)this.onresult({resultIndex:0,results:[Object.assign([{transcript:v}],{isFinal:true})]});setTimeout(()=>this.onend&&this.onend(),100);},80)}stop(){}};
Object.defineProperty(window,'speechSynthesis',{value:ss,configurable:true});window.SpeechSynthesisUtterance=function(t){this.text=t};"""
with sync_playwright() as p:
    b=p.chromium.launch();ctx=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2);ctx.add_init_script(SPEECH)
    pg=ctx.new_page();pg.route("**fonts.g**",lambda r:r.abort());pg.route("**workers.dev**",worker)
    pg.on('pageerror',lambda e:erros.append(str(e)))
    pg.goto(URL);pg.wait_for_timeout(300);pg.click('[data-a="exemplo"]');pg.wait_for_timeout(400)
    st=json.loads(pg.evaluate("localStorage.getItem('rumo.v1')"))
    def abrir():
        pg.evaluate("document.getElementById('fab').click()");pg.wait_for_timeout(350)
    def digitar(t,esperar=2000):
        pg.fill('#lt',t);pg.dispatch_event('#lt','input');pg.wait_for_timeout(esperar)
    abrir()
    check('exemplo "o que você faz?" no Lançar',pg.locator('[data-a="iaex"][data-v="o que você faz?"]').count()==1)
    check('rótulo fala em pergunta','Pergunte' in pg.inner_text('label[for="lt"]'))
    n0=len(pedidos);digitar('o que você faz?',1800)
    check('ajuda aparece',pg.locator('#iaacao .ajl').count()==2)
    check('ajuda não gasta IA',len(pedidos)==n0)
    t=pg.inner_text('#iaacao');check('ajuda explica com e sem IA','Com a IA' in t and 'Sem a IA' in t and 'Respondo perguntas' in t)
    check('3 perguntas de exemplo',pg.locator('#iaacao [data-a="iaex"]').count()==3)
    check('formulário escondido',pg.locator('#lform.hide').count()==1)
    pg.screenshot(path=PRINTS+'/a_ajuda.png',full_page=False)
    for f in ['o que vc faz','O que o Rumo sabe fazer?','como você me ajuda?','ajuda','para que serve a IA?','o que dá pra perguntar?']:
        digitar(f,250);check('reconhece "'+f+'"',pg.locator('#iaacao .ajl').count()==2)
    for f in ['gastei 45 no mercado','o que eu gastei com uber?','paguei a internet']:
        digitar(f,250);check('não confunde "'+f+'"',pg.locator('#iaacao .ajl').count()==0)
    digitar('gastei 45 no mercado',2200)
    check('ao digitar gasto o formulário volta',pg.locator('#lform.hide').count()==0 and pg.locator('#iaacao .ajl').count()==0)
    ult=pedidos[-1];check('lançamento não leva resumo','contexto' not in ult)
    pg.click('#sheet',position={'x':20,'y':40});pg.wait_for_timeout(400)
    abrir();digitar('o que você faz?',600);pg.click('#iaacao [data-a="iaex"][data-v="onde estou gastando mais?"]');pg.wait_for_timeout(1200)
    q=pedidos[-1];ctxt=q.get('contexto','')
    print('RESUMO:\n'+ctxt)
    check('pergunta leva resumo','Saldo em conta agora' in ctxt and 'Gastos deste mês por categoria' in ctxt and 'Objetivos' in ctxt)
    check('resumo até 1500',0<len(ctxt)<=1500)
    descs=[l.get('desc','') for l in st['lanc'] if l.get('desc')]
    nomes=' '.join([c['nome'] for c in st['cats']]+[f['nome'] for f in st['fixas']]+[r['nome'] for r in st['rendas']]+[o['nome'] for o in st['objs']]).lower()
    vaza=[d for d in descs if d.lower() not in nomes and d in ctxt];check('resumo sem descrições de gastos',not vaza)
    t=pg.inner_text('#iaacao');print('RESP:',t.replace('\n',' | '))
    check('resposta aparece','Comida é onde mais sai' in t and 'rumo responde' in t.lower())
    check('markdown limpo','**' not in t)
    check('aviso de resumo e erro','Usei um resumo' in t and 'pode errar' in t)
    check('botão Ouvir',pg.locator('#iafala').count()==1)
    check('digitando não fala sozinho',pg.evaluate('window.__fala.length')==0)
    pg.screenshot(path=PRINTS+'/a_resposta.png')
    pg.click('#iafala');pg.wait_for_timeout(100);check('Ouvir fala',pg.evaluate('window.__fala.length')==1 and 'R$' not in pg.evaluate('window.__fala[0]'))
    check('vira Parar',pg.inner_text('#iafala')=='Parar');pg.click('#iafala');pg.wait_for_timeout(100);check('Parar cala',pg.inner_text('#iafala')=='Ouvir')
    pg.click('[data-a="iafala"]');pg.wait_for_timeout(600);check('volta a Ouvir no fim',pg.inner_text('#iafala')=='Ouvir')
    # continuação
    pg.fill('#lt','e no mês passado?');pg.press('#lt','Enter');pg.wait_for_timeout(1200)
    check('continuação leva a pergunta anterior','fez a pergunta: onde estou gastando mais?' in pedidos[-1].get('ultima',''))
    check('continuação responde','No mês passado foi Lazer' in pg.inner_text('#iaacao'))
    pg.click('[data-a="iaoutra"]');pg.wait_for_timeout(200);check('Perguntar outra limpa',pg.input_value('#lt')=='' and pg.inner_text('#iaacao')=='')
    # voz
    c0=pg.evaluate('window.__fala.length');pg.evaluate("window.__voz='onde estou gastando mais?'");pg.click('#mic');pg.wait_for_timeout(4200)
    check('por voz responde falando',pg.evaluate('window.__fala.length')==c0+1)
    c1=pg.evaluate('window.__cancel');pg.click('#sheet',position={'x':20,'y':40});pg.wait_for_timeout(400);check('fechar cala a voz',pg.evaluate('window.__cancel')>c1)
    # XSS, tema app, tema outro, erro
    abrir();digitar('dá pra guardar mais esse mês?',2400)
    check('sem injeção de HTML',pg.evaluate('!window.xss')and pg.locator('#iaacao img').count()==0)
    digitar('como você pode me dar uma força com grana',2400);check('tema app vira ajuda',pg.locator('#iaacao .ajl').count()==2)
    digitar('quem ganhou o jogo ontem?',2400);t=pg.inner_text('#iaacao');check('fora do assunto educado','só ajudo' in t and 'pode errar' not in t)
    digitar('como economizar no mercado?',2400);check('IA fora: avisa que pergunta precisa dela','para perguntas eu preciso dela' in pg.inner_text('#micst'))
    pg.click('#sheet',position={'x':20,'y':40});pg.wait_for_timeout(400)
    # resumo desligado
    pg.click('[data-t="ajustes"]');pg.wait_for_timeout(700);check('opção do resumo em Ajustes',pg.locator('[data-a="iaresumo"]').count()==2)
    check('privacidade atualizada','Só quando você faz uma pergunta' in pg.inner_text('#v'))
    pg.click('[data-a="iaresumo"][data-v="off"]');pg.wait_for_timeout(300)
    abrir();digitar('onde estou gastando mais?',2400)
    check('desligado não manda resumo','contexto' not in pedidos[-1])
    check('avisa que respondeu sem números','sem olhar seus números' in pg.inner_text('#iaacao'))
    pg.click('#sheet',position={'x':20,'y':40});pg.wait_for_timeout(400)
    pg.click('[data-t="ajustes"]');pg.wait_for_timeout(600);pg.click('[data-a="iaresumo"][data-v="on"]');pg.wait_for_timeout(300)
    s2=json.loads(pg.evaluate("localStorage.getItem('rumo.v1')"));check('religado salva',s2.get('iaResumo') is True)
    # IA desligada
    pg.click('[data-a="iaonoff"][data-v="off"]');pg.wait_for_timeout(300);n1=len(pedidos)
    abrir();digitar('onde estou gastando mais?',1800);check('IA desligada avisa','precisam da IA ligada' in pg.inner_text('#micst'))
    digitar('o que você faz?',500);check('ajuda sem IA','A IA está desligada' in pg.inner_text('#iaacao'))
    check('IA desligada não chama nada',len(pedidos)==n1)
    pg.click('#sheet',position={'x':20,'y':40});pg.wait_for_timeout(400)
    pg.click('[data-t="ajustes"]');pg.wait_for_timeout(600);pg.click('[data-a="iaonoff"][data-v="on"]');pg.wait_for_timeout(300)
    # cartão "Novo para você"
    s3=json.loads(pg.evaluate("localStorage.getItem('rumo.v1')"));s3['exemplo']=False;s3['iaN']=5;s3['vistos']=['posso','ia','saida'];s3['setup']=True
    pg.evaluate("s=>localStorage.setItem('rumo.v1',s)",json.dumps(s3));pg.reload();pg.wait_for_timeout(700)
    t=pg.inner_text('#v');check('cartão Pergunte ao Rumo','Pergunte ao Rumo' in t)
    pg.click('[data-desc="pergunta"]');pg.wait_for_timeout(1200);check('cartão abre a ajuda',pg.locator('#iaacao .ajl').count()==2)
    pg.keyboard.press('Escape');pg.wait_for_timeout(400)
    # sanear
    s4=json.loads(pg.evaluate("localStorage.getItem('rumo.v1')"));s4['iaResumo']='sim'
    pg.evaluate("s=>localStorage.setItem('rumo.v1',s)",json.dumps(s4));pg.reload();pg.wait_for_timeout(500)
    pg.evaluate("()=>{}");pg.click('[data-t="ajustes"]');pg.wait_for_timeout(500);check('sanear: valor inválido vira padrão (Mandar)',pg.locator('[data-a="iaresumo"][data-v="on"].on').count()==1)
    pg.evaluate("document.getElementById('fab').click()");pg.wait_for_timeout(300)
    for f,e in [('gastei 45 no mercado',False),('quanto falta pra sair do vermelho',True),('me dá uma dica',True),('uber 23 ontem',False),('tô gastando muito',True)]:
        pg.fill('#lt',f);pg.press('#lt','Enter');pg.wait_for_timeout(700);check(f'resumo só em pergunta: "{f}"',('contexto' in pedidos[-1])==e and pedidos[-1]['frase']==f)
    # celular pequeno e modo escuro
    ctx.close();ctx=b.new_context(viewport={'width':320,'height':640},color_scheme='dark');ctx.add_init_script(SPEECH);pg=ctx.new_page();pg.route("**fonts.g**",lambda r:r.abort());pg.route("**workers.dev**",worker);pg.on('pageerror',lambda e:erros.append(str(e)))
    pg.goto(URL);pg.wait_for_timeout(300);pg.click('[data-a="exemplo"]');pg.wait_for_timeout(400);pg.evaluate("document.getElementById('fab').click()");pg.wait_for_timeout(300)
    pg.fill('#lt','onde estou gastando mais?');pg.press('#lt','Enter');pg.wait_for_timeout(1200)
    w=pg.evaluate("document.documentElement.scrollWidth");check('320px sem rolagem lateral',w<=320)
    pg.screenshot(path=PRINTS+'/a_320.png')
    b.close()
print('OK',len(ok),'FALHAS',falhas,'ERROS',erros)
