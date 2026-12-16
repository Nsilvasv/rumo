"""Roda a bateria inteira do Rumo e escreve testes/relatorio.md.
Uso: python testes/rodar_tudo.py            (tudo)
     python testes/rodar_tudo.py layout     (só os testes cujo nome contém "layout")
Sai com código 1 se algum teste falhar, para o agendamento avisar por e-mail."""
import os, sys, re, glob, shutil, subprocess, time, datetime

AQUI = os.path.dirname(os.path.abspath(__file__))
RUMO_DIR = os.environ.get('RUMO_DIR') or os.path.dirname(AQUI)
env = dict(os.environ, RUMO_DIR=RUMO_DIR, PYTHONUNBUFFERED='1')
shutil.copy(os.path.join(RUMO_DIR, 'worker.js'), os.path.join(AQUI, '_worker.mjs'))
filtro = sys.argv[1] if len(sys.argv) > 1 else ''
# ia_real chama a IA de verdade e tem agendamento próprio; não entra aqui.
arquivos = sorted(f for f in glob.glob(os.path.join(AQUI, '*.py')) + glob.glob(os.path.join(AQUI, '*.mjs'))
                  if not os.path.basename(f).startswith(('_', 'rodar_tudo', 'ia_real')) and filtro in os.path.basename(f))

def contar(saida):
    """Conta acertos e falhas nos formatos usados pelos testes."""
    ok = len(re.findall(r'^OK\s', saida, re.M))
    falhas = re.findall(r'^FALHA\S*\s+(.*)$', saida, re.M)
    m = re.search(r'^OK (\d+) FALHAS (\[.*?\])(?: ERROS (\[.*\]))?\s*$', saida, re.M)
    if m:
        ok = int(m.group(1))
        lista = m.group(2)
        if lista != '[]': falhas += [lista]
        if m.group(3) and m.group(3) != '[]': falhas += ['erros no navegador: ' + m.group(3)]
    m3 = re.search(r'^OK (\d+)\s+FALHAS (\d+)', saida, re.M)
    if m3:
        ok = int(m3.group(1))
        if int(m3.group(2)): falhas += [l.strip() for l in re.findall(r'^- .*$', saida, re.M)] or [m3.group(2) + ' falhas']
    m2 = re.search(r'RESULTADO: (\d+) OK, (\d+) FALHAS', saida)
    if m2: ok = int(m2.group(1))
    return ok, falhas

linhas, total_ok, total_falhas, t0 = [], 0, 0, time.time()
for f in arquivos:
    nome = os.path.basename(f)
    cmd = [sys.executable, f] if f.endswith('.py') else ['node', f]
    ti = time.time()
    try:
        p = subprocess.run(cmd, cwd=RUMO_DIR, env=env, capture_output=True, text=True, timeout=1800)
        saida, cod = p.stdout + p.stderr, p.returncode
    except subprocess.TimeoutExpired:
        saida, cod = 'estourou 30 minutos', 1
    ok, falhas = contar(saida)
    if cod != 0 and not falhas:
        falhas = [f'saiu com código {cod}: ' + saida.strip().splitlines()[-1][:300] if saida.strip() else f'saiu com código {cod}']
    total_ok += ok; total_falhas += len(falhas)
    st = 'OK' if not falhas else 'FALHOU'
    print(f'{st:7} {nome:28} {ok:6} verificações  {time.time()-ti:5.0f} s' + (f'  -> {falhas[:3]}' if falhas else ''), flush=True)
    linhas.append((nome, st, ok, falhas, round(time.time() - ti)))

agora = datetime.datetime.now().strftime('%d/%m/%Y %H:%M')
md = [f'# Testes do Rumo · {agora}', '',
      f'**{total_ok} verificações passaram, {total_falhas} falharam** em {round((time.time()-t0)/60,1)} min.', '',
      '| Teste | Resultado | Verificações | Tempo |', '|---|---|---|---|']
md += [f'| {n} | {st} | {ok} | {s} s |' for n, st, ok, _, s in linhas]
for n, st, ok, fl, s in linhas:
    if fl:
        md += ['', f'## {n}', *[f'- {x}' for x in fl[:40]]]
open(os.path.join(AQUI, 'relatorio.md'), 'w').write('\n'.join(md) + '\n')
print(f'\nTOTAL: {total_ok} OK, {total_falhas} falhas. Relatório em testes/relatorio.md')
sys.exit(1 if total_falhas else 0)
