# Testes de layout do Rumo: cada aba, folha e tela especial em 3 tamanhos, 2 temas e 3 estados.
# Rodar: timeout 900 python3 /home/claude/testes/layout.py   (opcional: RUMO_URL=https://... para testar o site publicado)
import json, os, random, sys, datetime, collections
from playwright.sync_api import sync_playwright
RUMO_DIR=os.environ.get('RUMO_DIR','/home/claude/rumo');URL=os.environ.get('RUMO_URL','file://'+RUMO_DIR+'/index.html')
SHOTS=RUMO_DIR+'/testes/prints';os.makedirs(SHOTS,exist_ok=True)
random.seed(int(os.environ.get('SEED','7')))
VPS=[(320,640),(390,844),(768,1024)]
TEMAS=['noite','sol']
ABAS=['inicio','faturas','comprar','metas','ajustes']
achados=collections.OrderedDict()   # chave -> (contagem, exemplo)
nchecks=0
def achou(chave,ex):
    c,e=achados.get(chave,(0,ex));achados[chave]=(c+1,e)

hoje=datetime.date.today()
def ym(d):return d.strftime('%Y-%m')
def addm(m,k):
    y,mm=map(int,m.split('-'));mm+=k;y+=(mm-1)//12;mm=(mm-1)%12+1;return f'{y:04d}-{mm:02d}'
cm=ym(hoje);pm=addm(cm,-1)
L40='Nome muito comprido para testar quebra X'   # 40 caracteres

def minimo():
    return {'v':1,'setup':True,'saldo':500,'saldoData':hoje.isoformat(),'vr':{'ativo':False,'mensal':0,'inicial':0},
      'rendas':[{'id':'r1','nome':'Salário','valor':2000,'dia':5}],'fixas':[],'faturas':{},
      'cats':[{'id':'lazer','nome':'Lazer','teto':300},{'id':'comida','nome':'Comida','teto':400},{'id':'transporte','nome':'Transporte','teto':150},{'id':'outros','nome':'Outros','teto':200}],
      'lanc':[],'objs':[],'parcelas':[],'marcas':{},'folga':500,'horiz':6,'anuais':[],'semCartao':True,'conq':[],'vistos':['posso','ia','pergunta','saida','resumo']}
def pesado():
    s=minimo();s['semCartao']=False;s['diaFatura']=10;s['diaFechamento']=3
    s['saldo']=-9999999
    s['rendas']=[{'id':f'r{i}','nome':L40[:40-i]+str(i),'valor':9999999,'dia':5+i} for i in range(3)]
    s['fixas']=[{'id':f'f{i}','nome':L40[:39]+str(i),'valor':9999999 if i<2 else 123.45,'dia':10+i} for i in range(6)]
    s['cats']=[{'id':'lazer','nome':L40,'teto':9999999},{'id':'comida','nome':'Comida','teto':400},{'id':'transporte','nome':'Transporte de ônibus e app muito longo','teto':150},{'id':'outros','nome':'Outros','teto':200}]
    lanc=[]
    for i in range(40):
        d=hoje-datetime.timedelta(days=i%25) if i<28 else datetime.date.fromisoformat(pm+'-10')
        lanc.append({'id':f'l{i}','tipo':'entrada' if i%9==0 else 'gasto','valor':9999999 if i%7==0 else round(1+i*13.37,2),
                     'cat':['lazer','comida','transporte','outros'][i%4],'pag':['conta','credito','conta'][i%3],'n':1,
                     'desc':(L40 if i%2 else 'Mercado')[:40],'data':d.isoformat(),'ts':1700000000000+i})
    s['lanc']=lanc
    s['parcelas']=[{'id':'p1','desc':L40,'valor':833333.25,'n':12,'inicio':cm},{'id':'p2','desc':'TV','valor':200,'n':10,'inicio':cm}]
    s['faturas']={cm:9999999,addm(cm,1):9999999}
    s['objs']=[{'id':f'o{i}','nome':(L40[:38]+f'{i:02d}'),'valor':9999999 if i%2 else 5000,'guardado':i*700,'prazo':addm(cm,3+i*6),'fora':i%3==0} for i in range(10)]
    s['anuais']=[{'id':'a1','nome':L40,'valor':9999999,'mes':int(addm(cm,1)[5:])}]
    s['conq']=[{'id':'vermelho','t':'Saiu do vermelho','data':hoje.isoformat()}]
    s['saldoTs']=1800000000000
    s['retroVisto']=''   # deixa a retrospectiva abrir sozinha (mês passado tem >=3 lançamentos)
    return s

CHECK_JS=r"""(raiz)=>{
const P=[];const W=innerWidth,H=innerHeight;const de=document.documentElement;
const R=raiz?document.querySelector(raiz):document.body;if(!R)return [['sem-raiz',raiz]];
const nome=e=>{let s=e.tagName.toLowerCase();if(e.id)s+='#'+e.id;if(e.className&&typeof e.className==='string')s+='.'+e.className.trim().split(/\s+/).slice(0,2).join('.');if(e.dataset&&e.dataset.a)s+='[a='+e.dataset.a+']';const t=(e.innerText||e.value||e.placeholder||'').trim().slice(0,30);return s+(t?' "'+t+'"':'');};
const vis=e=>{const r=e.getBoundingClientRect();if(r.width<1||r.height<1)return false;let x=e;while(x&&x!==document){const s=getComputedStyle(x);if(s.display==='none'||s.visibility==='hidden'||+s.opacity<0.05)return false;x=x.parentElement;}return true;};
const rolavelX=e=>{let x=e.parentElement;while(x&&x!==document.body){const s=getComputedStyle(x);if(/(auto|scroll|hidden|clip)/.test(s.overflowX))return x;x=x.parentElement;}return null;};
if(de.scrollWidth>W+1)P.push(['rolagem-lateral','scrollWidth '+de.scrollWidth+' > '+W]);
const todos=[...R.querySelectorAll('*')].filter(e=>!['SCRIPT','STYLE','svg','path','circle','rect','line','g','polyline','polygon','defs','stop','linearGradient','text','tspan'].includes(e.tagName)&&!(e.closest('svg')));
for(const e of todos){if(!vis(e))continue;const r=e.getBoundingClientRect();
  const cl=rolavelX(e);
  if((r.right>W+1.5||r.left<-1.5)&&!cl&&!e.closest('#sheet:not(.on)'))P.push(['fora-da-tela',nome(e)+' x '+Math.round(r.left)+'..'+Math.round(r.right)]);
  if(cl){const c=cl.getBoundingClientRect();const s=getComputedStyle(cl);if(/(hidden|clip)/.test(s.overflowX)&&(r.right>c.right+2)&&e.childElementCount===0&&(e.innerText||'').trim()&&!/(auto|scroll)/.test(s.overflowX)){const cs=getComputedStyle(e);if(cs.textOverflow!=='ellipsis')P.push(['texto-cortado-pelo-pai',nome(e)+' em '+nome(cl)]);}}
  if(e.childElementCount===0&&(e.innerText||'').trim()&&!['INPUT','SELECT','TEXTAREA','OPTION','BUTTON'].includes(e.tagName)){const cs=getComputedStyle(e);
    if(e.scrollWidth>e.clientWidth+4&&e.clientWidth>0&&cs.textOverflow!=='ellipsis'&&cs.display!=='inline')P.push(['texto-transborda',nome(e)+' '+e.scrollWidth+'>'+e.clientWidth]);}
}
// alvos de toque
for(const e of R.querySelectorAll('button,a[href],select,input[type=checkbox],input[type=radio],[data-a]')){if(!vis(e)||e.dataset.a==='versao')continue;if(e.tagName==='INPUT'&&e.closest('label')){const l=e.closest('label').getBoundingClientRect();if(Math.min(l.width,l.height)>=40)continue;}
  const r=e.getBoundingClientRect();const m=Math.min(r.width,r.height);if(m<40){const cs=getComputedStyle(e);if(cs.display==='inline'&&e.tagName!=='BUTTON')continue;P.push([m<32?'toque-pequeno(<32)':'toque-pequeno(32-39)',nome(e)+' '+Math.round(r.width)+'x'+Math.round(r.height)]);}}
// sobreposição: o centro de cada elemento interativo tem que ser ele mesmo
for(const e of R.querySelectorAll('button,a[href],select,input,textarea,[data-a]')){if(!vis(e))continue;const r=e.getBoundingClientRect();const cx=r.left+r.width/2,cy=r.top+r.height/2;if(cy<0||cy>H||cx<0||cx>W)continue;
  const h=document.elementFromPoint(cx,cy);if(!h)continue;if(h===e||e.contains(h)||h.contains(e)||(h.tagName==='LABEL'&&h.control===e))continue;
  if(h.closest('#nav,.fab,#fab,.toast,#toast'))continue;if(!R.contains(h)&&raiz)P.push(['coberto-por-fora',nome(e)+' por '+nome(h)]);else P.push(['sobreposto',nome(e)+' coberto por '+nome(h)]);}
// campos sem rótulo
for(const e of R.querySelectorAll('input,select,textarea')){if(!vis(e)||['checkbox','radio','hidden','file'].includes(e.type))continue;
  const temL=e.getAttribute('aria-label')||e.placeholder||(e.id&&document.querySelector('label[for="'+e.id+'"]'))||e.closest('label');
  let p=e;let prev=null;for(let k=0;k<3&&p&&!prev;k++){let s=p.previousElementSibling;if(s&&s.tagName==='LABEL')prev=s;p=p.parentElement;}
  if(!temL&&!prev)P.push(['campo-sem-rotulo',nome(e)]);
  if(!e.placeholder&&e.tagName!=='SELECT'&&!e.value)P.push(['campo-vazio-sem-placeholder',nome(e)]);}
// contraste
const rgb=s=>{const m=s.match(/rgba?\(([^)]+)\)/);if(!m)return null;const v=m[1].split(',').map(Number);return {r:v[0],g:v[1],b:v[2],a:v.length>3?v[3]:1};};
const lum=c=>{const f=x=>{x/=255;return x<=0.03928?x/12.92:Math.pow((x+0.055)/1.055,2.4);};return 0.2126*f(c.r)+0.7152*f(c.g)+0.0722*f(c.b);};
const fundo=e=>{let x=e;while(x){const c=rgb(getComputedStyle(x).backgroundColor);if(c&&c.a>0.5)return c;x=x.parentElement;}return rgb(getComputedStyle(document.body).backgroundColor)||{r:10,g:20,b:40,a:1};};
for(const e of todos){if(!vis(e)||e.childElementCount>0)continue;const t=(e.innerText||'').trim();if(!t||e.tagName==='INPUT')continue;
  const cs=getComputedStyle(e);let c=rgb(cs.color);if(!c)continue;let op=1;let x=e;while(x){op*=+getComputedStyle(x).opacity;x=x.parentElement;}
  const b=fundo(e);const a=c.a*op;const mix={r:c.r*a+b.r*(1-a),g:c.g*a+b.g*(1-a),b:c.b*a+b.b*(1-a)};
  const l1=lum(mix),l2=lum(b);const cr=(Math.max(l1,l2)+0.05)/(Math.min(l1,l2)+0.05);
  if(cr<3&&!e.closest('[aria-hidden=true]')&&!e.disabled&&!e.closest('#sheet:not(.on)'))P.push(['contraste-baixo',nome(e)+' '+cr.toFixed(2)]);}
// texto proibido
const txt=R.innerText||'';const m=txt.match(/\bNaN\b|\bundefined\b|\bnull\b|Infinity|R\$\s?-0(,00)?\b|−\s?R\$\s?0(,00)?(?![\d,])|\[object/);
if(m)P.push(['texto-proibido','"'+m[0]+'" perto de: '+txt.slice(Math.max(0,m.index-40),m.index+30).replace(/\n/g,' | ')]);
return P;}"""

def checar(pg,ctx_nome,raiz=None,shot=True):
    global nchecks
    pg.wait_for_timeout(120)
    probs=pg.evaluate(CHECK_JS,raiz);nchecks+=1
    for k,ex in probs:
        chave=k+' :: '+ex.split(' x ')[0].split(' coberto')[0].split(' por ')[0].split(' ')[0]
        primeira=chave not in achados
        achou(chave,f'[{ctx_nome}] {ex}')
        if primeira and shot and k in('rolagem-lateral','fora-da-tela','texto-proibido','sobreposto','texto-transborda','texto-cortado-pelo-pai'):
            fn=f"{SHOTS}/layout_{len(achados):03d}.png";pg.screenshot(path=fn);achados[chave]=(achados[chave][0],achados[chave][1]+' -> '+fn)

errs=[]
def novo(b,vp,estado,tema):
    ctx=b.new_context(viewport={'width':vp[0],'height':vp[1]},device_scale_factor=1)
    pg=ctx.new_page();pg.route('**fonts.g**',lambda r:r.abort());pg.route('**workers.dev**',lambda r:r.abort())
    nm=f'{vp[0]}x{vp[1]} {tema} {estado}'
    pg.on('pageerror',lambda e:errs.append((nm,'pageerror',str(e)[:200])))
    pg.on('console',lambda m:errs.append((nm,'console',m.text[:200])) if m.type=='error' and 'Failed to load resource' not in m.text and 'ERR_FAILED' not in m.text and 'fonts/hk-' not in m.text else None)
    pg.goto(URL);pg.wait_for_timeout(250)
    if estado=='exemplo':
        pg.click('[data-a="exemplo"]');pg.wait_for_timeout(300)
        if tema!='noite':
            st=json.loads(pg.evaluate("localStorage.getItem('rumo.v1')"));st['tema']=tema;st['conq']=[{'id':'vermelho','t':'x','data':hoje.isoformat()}]
            pg.evaluate("s=>localStorage.setItem('rumo.v1',s)",json.dumps(st));pg.reload();pg.wait_for_timeout(300)
    else:
        st=minimo() if estado=='minimo' else pesado();st['tema']=tema
        if tema!='noite' and not any(c['id']=='vermelho' for c in st['conq']):st['conq'].append({'id':'vermelho','t':'x','data':hoje.isoformat()})
        pg.evaluate("s=>localStorage.setItem('rumo.v1',s)",json.dumps(st));pg.reload();pg.wait_for_timeout(400)
    return ctx,pg,nm

def fechar_overlays(pg,nm):
    for _ in range(12):
        if pg.locator('#conq.on').count() and pg.locator('#retro.on').count():achou('dois-overlays-juntos (conquista por cima da retrospectiva)',nm)
        if pg.locator('#conq.on').count():
            pg.wait_for_timeout(700);checar(pg,nm+' conquista','#conq');pg.click('#conq [data-a="conqok"]');pg.wait_for_timeout(350);continue
        if pg.locator('#retro.on').count():
            for i in range(6):
                checar(pg,nm+f' retro {i+1}','#retro',shot=True)
                if i<5:pg.evaluate("document.querySelector('#retro .rs-next')?.click()");pg.wait_for_timeout(250)
            pg.evaluate("document.querySelector('#retro [data-a=retrofim]')?.click()");pg.wait_for_timeout(350);continue
        break

def fab(pg):
    pg.evaluate("document.getElementById('fab').click()");pg.wait_for_timeout(350)
def fecha_sheet(pg):
    pg.keyboard.press('Escape');pg.wait_for_timeout(300)

def varredura(pg,nm):
    fechar_overlays(pg,nm)
    for a in ABAS:
        loc=pg.locator(f'.tab[data-t="{a}"]')
        if not loc.count() or not loc.is_visible():continue
        fechar_overlays(pg,nm);pg.evaluate(f"document.querySelector('.tab[data-t={a}]').click()");pg.wait_for_timeout(500);fechar_overlays(pg,nm)
        if pg.locator('#retro.on,#conq.on').count():achou('overlay-aberto-na-aba',f'{nm} {a}');pg.evaluate("document.querySelectorAll('#conq.on,#retro.on').forEach(e=>e.classList.remove('on'))")
        checar(pg,f'{nm} aba {a}')
        pg.evaluate("scrollTo(0,document.body.scrollHeight)");pg.wait_for_timeout(150);checar(pg,f'{nm} aba {a} (fim)')
        pg.evaluate("scrollTo(0,0)")
        if a=='comprar' and pg.locator('#cv').count():
            for v in ['1000','99999999','1']:
                pg.fill('#cv',v);pg.dispatch_event('#cv','input');pg.wait_for_timeout(200);checar(pg,f'{nm} posso {v}')
    # folha de lançar, ajuda e resposta da IA
    fechar_overlays(pg,nm);pg.evaluate("document.querySelector('.tab[data-t=inicio]').click()");pg.wait_for_timeout(400);fechar_overlays(pg,nm)
    fab(pg);checar(pg,nm+' lançar','#sheet')
    pg.fill('#lt','o que você faz?');pg.dispatch_event('#lt','input');pg.wait_for_timeout(300);checar(pg,nm+' ajuda IA','#sheet')
    pg.fill('#lt','gastei 45 no mercado em 3x no cartão');pg.dispatch_event('#lt','input');pg.wait_for_timeout(300);checar(pg,nm+' lançar preenchido','#sheet')
    fecha_sheet(pg)

def onboarding(b,vp):
    ctx=b.new_context(viewport={'width':vp[0],'height':vp[1]});pg=ctx.new_page();pg.route('**fonts.g**',lambda r:r.abort());pg.route('**workers.dev**',lambda r:r.abort())
    nm=f'{vp[0]}x{vp[1]} configuração';pg.on('pageerror',lambda e:errs.append((nm,'pageerror',str(e)[:200])))
    pg.goto(URL);pg.wait_for_timeout(300);checar(pg,nm+' boas-vindas')
    pg.click('[data-a="comecar"]');pg.wait_for_timeout(400)
    for i in range(8):
        checar(pg,f'{nm} passo {i+1}')
        nx=pg.locator('[data-a="onbseg"]')
        if not nx.count():break
        nx.last.click();pg.wait_for_timeout(400)
    checar(pg,nm+' fim');ctx.close()

def passeio(b,vp,estado,passos):
    ctx,pg,nm=novo(b,vp,estado,'noite');nm+=' passeio';fechar_overlays(pg,nm)
    acoes=['aba']*5+['fab','ajuda','esc','rolar']
    for i in range(passos):
        a=random.choice(acoes)
        try:
            if pg.locator('#sheet.on').count() and a in('aba','fab'):a='esc'
            if a=='aba':
                t=random.choice(ABAS);loc=pg.locator(f'.tab[data-t="{t}"]')
                if loc.count() and loc.is_visible():pg.evaluate(f"document.querySelector('.tab[data-t={t}]').click()")
            elif a=='fab':fab(pg)
            elif a=='ajuda':
                if not pg.locator('#sheet.on').count():fab(pg)
                pg.fill('#lt',random.choice(['o que você faz?','45 no mercado','posso comprar uma tv de 2 mil?','ajuda','']));pg.dispatch_event('#lt','input')
            elif a=='esc':fecha_sheet(pg)
            elif a=='rolar':pg.evaluate(f"scrollTo(0,{random.randint(0,3000)})")
            pg.wait_for_timeout(random.choice([0,60,250]))
            fechar_overlays(pg,nm)
            probs=pg.evaluate(CHECK_JS,'#sheet' if pg.locator('#sheet.on').count() else None)
            global nchecks;nchecks+=1
            for k,ex in probs:
                if k in('rolagem-lateral','texto-proibido','fora-da-tela'):achou(k+' (passeio)',f'[{nm} passo {i} {a}] {ex}')
        except Exception as e:
            achou('erro-no-passeio',f'[{nm} passo {i} {a}] {str(e)[:150]}')
    ctx.close()

with sync_playwright() as p:
    b=p.chromium.launch()
    for vp in VPS:
        onboarding(b,vp)
        for estado in ['exemplo','minimo','pesado']:
            for tema in TEMAS:
                ctx,pg,nm=novo(b,vp,estado,tema)
                varredura(pg,nm);ctx.close()
        print('feito',vp,nchecks,file=sys.stderr)
    passeio(b,(390,844),'exemplo',100);passeio(b,(320,640),'pesado',100)
    b.close()

print(f'VERIFICAÇÕES: {nchecks} varreduras de tela (cada uma com ~8 tipos de checagem)')
print(f'ERROS DE CONSOLE/PÁGINA: {len(errs)}')
for e in errs[:15]:print('  ',e)
print(f'TIPOS DE PROBLEMA: {len(achados)}')
for k,(c,ex) in sorted(achados.items(),key=lambda x:x[0]):print(f'{c:4d}x {k}\n       ex: {ex[:260]}')
# Resumo para o rodar_tudo: avisos leves não reprovam; o resto vira falha.
LEVES=('toque-pequeno(32-39)','toque-pequeno(<32) :: button.q','texto-transborda :: span','overlay-aberto-na-aba','toque-pequeno(<32) :: input')
graves={k:v for k,v in achados.items() if not k.startswith(LEVES)}
for k,(c,ex) in graves.items():print(f'FALHA {k} ({c}x) ex: {ex[:200]}')
print(f'RESULTADO: {nchecks} OK, {len(graves)+len(errs)} FALHAS')
sys.exit(1 if graves or errs else 0)
