# -*- coding: utf-8 -*-
"""RECEITAS GERAIS da Oficina da Forja (Claude, 20/11/2026, pedido do doug: "regras gerais, não específicas").

De onde vêm: consertos de bug REAIS e públicos, agrupados por tipo (E:\\DADOS_BUGS_PUBLICOS\\grupos.json):
  - Python: TSSB-3M (CC BY 4.0), consertos de 1 linha de milhares de projetos do GitHub;
  - JavaScript: histórico público de 20 bibliotecas do GitHub (MIT/BSD/Apache), commits "fix" de 1 linha.
Cada grupo virou uma receita no MESMO formato das outras: (receita, descrição, início, fim, texto novo).
Quem decide se o candidato vale continua sendo o laboratório + qualificador + consenso (nada muda nisso).

Também vêm daqui os MOLDES aprendidos (troca de 1 pedaço: "is" -> "==", "items" -> "values", "<" -> "<="...):
  - nascem dos dados públicos (só a parte de TREINO; os projetos de TESTE ficam de fora para medir generalização);
  - ficam no GRAFO da Forja (E:\\NERAEL_GEP\\rip_forja.gep.sqlite), camada "moldes", sem formato novo;
  - crescem sozinhos: todo conserto aprovado (receita ou modelo) vira molde novo; o que falha perde ponto (aprender_moldes).

Regra de cada grupo (como reconhecer · o que tentar · como confirmar) está em REGRAS, logo abaixo, e no relatório.
"""
import ast
import difflib
import io
import json
import os
import re
import sqlite3
import tokenize

GRAFO = r'E:\NERAEL_GEP\rip_forja.gep.sqlite'

# grupo -> (como reconhecer, o que tentar, como confirmar). O texto é a regra; o código abaixo é a receita.
REGRAS = {
    'comparacao_trocada': ('a falha aparece só na borda (valor igual ao limite) ou com o sinal invertido',
                           'trocar < <= > >= == != is in pelos vizinhos', 'casos na borda (limite, limite±1) passam'),
    'limite_mais_menos_um': ('erra por um: último item some, índice estoura, laço dá uma volta a mais/menos',
                             'somar/tirar 1 em limites de range, índices, fatias e retornos', 'listas de 0, 1 e 2 itens'),
    'variavel_errada': ('o resultado tem a forma certa mas o valor de outra coisa', 'trocar um nome por outro do mesmo '
                        'escopo, do arquivo ou um molde aprendido (parecidos primeiro)', 'casos com valores diferentes em cada variável'),
    'atributo_ou_metodo_errado': ('chama um método/atributo vizinho do certo (keys/items/values, append/extend)',
                                  'trocar o .nome por outro usado no arquivo ou por molde aprendido', 'saída com o tipo certo'),
    'funcao_errada': ('chama a função vizinha (min/max, any/all, floor/ceil, a ajudante errada)',
                      'trocar o nome chamado por outra função do arquivo/moldes', 'propriedade do contrato'),
    'argumentos': ('ordem dos argumentos trocada, argumento a mais ou a menos', 'trocar dois argumentos de lugar; tirar o '
                   'último', 'casos assimétricos (f(a,b) != f(b,a))'),
    'caso_vazio_ou_nulo': ('quebra com lista vazia, texto vazio, None/null/undefined', 'guarda no começo: "se vazio, '
                           'devolve X"; condição com "x is not None and"; acesso protegido (?.)', 'casos vazios e nulos'),
    'condicao': ('if que pega casos demais ou de menos', 'tirar uma parte de um and/or; pôr/tirar not', 'os dois lados da condição'),
    'divisao_por_zero': ('ZeroDivisionError / Infinity / NaN', 'denominador vira (d or 1) ou max(1, d); guarda antes',
                         'casos com zero no denominador'),
    'tipo_errado': ('TypeError, texto onde devia ser número, divisão inteira x real', 'envolver com int/float/str/list/'
                    'len/abs/round/Number/String', 'tipo da saída igual ao do esperado'),
    'texto_codificacao': ('acento, maiúscula, espaço sobrando, utf-8', 'tirar acento (NFD), minúscula, strip, encode/decode',
                          'textos com acento, maiúscula e espaço'),
    'ordem_operacoes': ('conta certa com os parênteses errados ou a ordem de soma de textos/listas trocada',
                        'reagrupar a op (b op c); trocar a ordem de a + b', 'casos com 3 operandos diferentes'),
    'estado_nao_reiniciado': ('o 2º item/chamada herda lixo do 1º', 'repetir a inicialização dentro do laço; '
                              'rodar até parar de mudar (ponto_fixo)', 'rodar duas vezes / dois itens seguidos'),
    'condicao_de_parada': ('laço sem fim, recursão sem base, último pedaço não guardado', 'trocar o limite do while, '
                           'repetir o "guardar" depois do laço, pôr guarda de base', 'o VIGIA marca "travou"; listas pequenas'),
    'linha_a_mais': ('uma linha que não devia estar lá (atribuição/chamada)', 'tirar a linha (vira pass)', 'nada que passava quebra'),
    # (27/11/2026, Claude, pedido do doug) regras de INTERFACE (tela com imagem + marcações por cima)
    'marcacao_deslocada': ('a marcação desenhada por cima de uma imagem fica fora do lugar (quase sempre ACIMA, e mais longe '
                           'quanto mais para baixo) e/ou a parte de baixo da imagem não deixa marcar; ao recarregar a página fica certo',
                           'pôr a imagem, as marcações e a área de clique DENTRO do mesmo quadro (position:relative) que tem o '
                           'tamanho da imagem; marcações e área com inset:0 e caixas em %; NUNCA copiar a altura da imagem uma '
                           'vez só (img.onload / offsetHeight); se precisar de pixel, recalcular com ResizeObserver; as coordenadas '
                           'guardadas são FRAÇÕES da imagem (0..1), não pixels da tela',
                           'abrir, depois mudar a janela (crescer e diminuir), o zoom e a rolagem: a distância entre a marcação e o '
                           'ponto certo é 0 px em todos os itens e uma caixa arrastada no fim da imagem nasce no lugar'),
    'efeito_sem_scanner': ('o programa põe efeito/animação onde não cabe: em botão pequeno, em ícone, em texto lido errado como '
                           'efeito, efeito copiado de outra tela pouco parecida, efeitos demais num site simples',
                           'rodar ANTES de qualquer efeito o scanner do site: olhar a página (contagens, tamanhos, palavras), '
                           'tipo do site por fórmula de pontos, regras do tipo (pode/não pode, área mínima, cópia mínima), '
                           'receita com orçamento, conferir, aprender com o x/marcação/descrição do usuário',
                           'nos sites que o usuário já avaliou, o que ele apagaria sai sozinho e o que ele quis (o próprio efeito '
                           'manual) fica; nenhum efeito proibido sobra depois da conferência'),
    # (27/11/2026, Claude, pedido do doug) ENTREGA PARA OUTRA PESSOA (beta tester, amigo, cliente)
    'entrega_nao_portatil': ('a pessoa abre o que o doug mandou e aparece "tipo de arquivo nao suportado", pagina sem audio/'
                             'imagem, "nao encontrado", ou so funciona no PC do doug (atalho .lnk, caminho E:\\ ou file:///E:/, '
                             '.bat sem versao Mac/Linux, programa Python sem instalador)',
                             'montar um PACOTE: pasta com tudo dentro, caminhos relativos (ou midia embutida na pagina), formatos '
                             'universais (MP3, MP4 H.264, JPG/PNG, PDF, HTML), ABRIR_AQUI + LEIA-ME, instalador automatico ou '
                             'executavel portatil quando precisar de programa, e caminho de volta do feedback (arquivo + copiar '
                             'para o WhatsApp + importador do lado do doug); conferir com conferir_entrega()',
                             'descompactar o .zip em OUTRA pasta de OUTRO disco (com espaco e acento no nome) e abrir no Chrome, '
                             'Edge e Firefox, no tamanho de PC e de celular: midia toca, botoes funcionam, o envio gera o arquivo, '
                             'e o importador le esse arquivo'),
}


# (27/11/2026, Claude) passo a passo das regras de interface (formato das receitas: quando, como reconhecer, passos, prova)
RECEITAS_INTERFACE = {
    'marcacao_deslocada': dict(
        quando='qualquer tela que desenha caixas/pinos/marcações por cima de uma imagem ou de um site (aval, marca d\'água, '
               'editor de máscara, galeria com notas)',
        reconhecer=['a marcação está certa logo ao abrir e erra depois de maximizar, dar zoom ou aparecer a barra de rolagem',
                    'o erro cresce para baixo (no topo quase 0, no fim muitos px): é escala de ALTURA, não deslocamento fixo',
                    'a área de clicar termina antes do fim da imagem (não deixa marcar embaixo)',
                    'no código: el.style.height = img.offsetHeight + "px" dentro de img.onload (ou ao carregar dados)'],
        passos=['embrulhar <img> + camada das marcações + camada do clique num <div style="position:relative"> (o quadro)',
                'camadas com position:absolute; inset:0 (sem altura copiada); caixas em % (left/top/width/height)',
                'o clique converte para fração com getBoundingClientRect() DA CAMADA no momento do clique',
                'guardar as caixas sempre como fração da imagem (0..1); nunca pixels da tela',
                'se algum cálculo precisar de pixel: ResizeObserver no quadro, nunca uma vez só no onload',
                'conferir as caixas JÁ gravadas: se foram feitas com a área errada, as frações ficam maiores que o certo '
                '(corrigir multiplicando y e altura por altura_da_area_errada / altura_da_imagem, se ela foi gravada)'],
        prova='Edge sem janela pelo DevTools: abrir em 1280x720, mudar para 1920x1000 (e de 1920 para 1100), medir em cada '
              'marcação (top da caixa - top da imagem) - fração*altura_da_imagem = 0 px; arrastar uma caixa nos últimos 30 px '
              'da imagem e ver que ela nasceu ali. Exemplo real: CIS, tela de aval dos 460 (27/11): antes -863 px, depois 0.'),
    'efeito_sem_scanner': dict(
        quando='programa que gera site/tela e escolhe sozinho efeitos e animações (CIS, RIP, réplicas)',
        reconhecer=['efeito em elemento menor que 1-3% da imagem', 'efeito "herdado" de outra tela com parecença baixa (< 80%)',
                    'texto/botão que o classificador trocou por efeito (tipo_detectado = texto e tipo = pulso/aneis/sumir)',
                    'mais efeitos do que o tipo de página aguenta (site simples com 6 efeitos)'],
        passos=['1 olhar a página inteira (contagens, tamanhos, palavras-chave, preços, datas, esferas, efeitos grandes)',
                '2 fórmula de pontos por tipo; o maior vence; abaixo do mínimo = simples (pequeno) ou indefinido (grande); '
                'certeza = (1º - 2º) / 1º; baixa = perguntar',
                '3 regras do tipo: famílias de efeito permitidas, área mínima, parecença mínima de cópia, efeito em texto',
                '4 receita do tipo com orçamento, do mais importante ao menos; o efeito do próprio usuário nunca sai',
                '5 conferir: nada proibido sobrou, cabe no orçamento, caixas dentro da imagem',
                '6 aprender: x = proibição para parecidos no tipo; marcação nova = passo da receita; descrição = corrige '
                'o tipo ou cria tipo novo; grupo de indefinidos parecidos (5+) = tipo novo automático'],
        prova='CIS tipos_site.py: 460 sites -> tabela de tipos; item 1 (site simples) perde os 6 efeitos copiados que o doug '
              'reclamou; os efeitos manuais do doug ficam. Código: C:\\Users\\Douglas\\Downloads\\CIS - Clone Imagem Site\\tipos_site.py'),
}


# (27/11/2026, Claude, pedido do doug) RECEITA "ENTREGA PARA OUTRA PESSOA". Caso real: HIPNO-LAB, 27/11: a pasta de feedback
# mandada ao beta tester so tinha atalhos .lnk para E:\...; no outro sistema: "tipo de arquivo nao suportado".
RECEITA_ENTREGA = dict(
    quando='qualquer coisa que sai do PC do doug para outra pessoa: paginas de avaliacao, galerias de audio/imagem/video, '
           'programas, jogos, relatorios',
    reconhecer=['tem .lnk ou .url (atalho do Windows: so abre no Windows e so no PC que tem o destino)',
                'tem caminho absoluto: E:\\..., C:\\Users\\..., file:///E:/..., /Users/..., /home/...',
                'formato que nem todo aparelho toca: WAV pesado, WMA, OGG/WEBM no iPhone antigo, AVI/MKV/WMV, HEIC/TIFF/BMP',
                'so tem .bat/.exe/.ps1 (nada para Mac e Linux) ou tem .py sem instalador',
                'a pagina pede nota/comentario mas nao tem jeito de mandar de volta (so localStorage do navegador da pessoa)'],
    lista=['1 nada de atalho .lnk/.url: copiar o arquivo de verdade para dentro do pacote',
           '2 nada de caminho absoluto: tudo relativo a pasta do pacote; melhor ainda, midia EMBUTIDA na pagina (data:, base64): '
           'assim abre ate de dentro do .zip e no celular (Android abre por content://, que nao acha arquivo vizinho)',
           '3 formatos universais: audio MP3 (toca em Chrome, Edge, Firefox, Safari, Android e iPhone; AAC/M4A e menor mas o '
           'Firefox no Linux depende do sistema), video MP4 H.264 + AAC, imagem JPG/PNG, documento PDF/HTML/TXT',
           '4 nomes de arquivo sem acento e sem espaco dentro do pacote; ABRIR_AQUI.html + LEIA-ME.txt na raiz',
           '5 tamanho: medir o .zip; se passar de ~16 MB fazer tambem a versao LEVE (MP3 32 kbps mono, imagens menores)',
           '6 quando precisar de programa: instalador automatico (INSTALAR.bat que baixa/instala Python portatil e as '
           'dependencias numa .venv da propria pasta) ou executavel portatil (PyInstaller); para Mac e Linux: instalar.sh/'
           '.command com o mesmo passo a passo e instrucoes no LEIA-ME',
           '7 caminho de volta do feedback: notas guardadas sozinhas + botao "Enviar avaliacao" que gera UM arquivo (texto '
           'legivel + bloco de dados JSON) + "Copiar para o WhatsApp"; importador do lado do doug que le o arquivo OU o texto '
           'colado e grava no grafo GEP do programa com o nome do avaliador (sem misturar com douglas_feedback)',
           '8 teste de verdade: descompactar em outra pasta de outro disco, abrir no Chrome, Edge e Firefox, no tamanho de PC '
           'e de celular (390 px), tocar a midia, enviar a avaliacao e importar o arquivo gerado',
           '9 sem lixo: copias de teste apagadas; no C so fica o pacote'],
    passos=['rodar conferir_entrega(pasta_ou_zip) no que ia ser mandado (mostra o que esta errado)',
            'gerar o pacote com um script (nunca a mao): le os dados de origem, converte a midia, monta as paginas e o .zip',
            'rodar conferir_entrega no pacote ate dar ok', 'rodar o teste de verdade (item 8 da lista)',
            'mandar o .zip (ou a versao LEVE pelo WhatsApp) e guardar o importador junto do programa'],
    prova='HIPNO-LAB 27/11: pacote_beta_vozes.py (E:\\PROJETOS\\HEM - HIPNOSE E MEDITACAO\\PROGRAMA\\ferramentas) gerou 2 .zip '
          '(COMPLETO 33 MB e LEVE 8,5 MB); descompactados em D:\\ numa pasta com espaco e acento: Chromium, Edge e Firefox, '
          'PC e celular, 124 audios, tocou/enviou/copiou/reabriu ok; importar_avaliacao_beta.py leu o arquivo e o texto do '
          'WhatsApp e gravou no hipnolab.gep.sqlite (validador PASSOU).')


def conferir_entrega(alvo, limite_mb=16):
    """Lista de conferencia da ENTREGA PARA OUTRA PESSOA, sozinha. alvo = pasta ou .zip.
    Devolve dict(ok, erros=[...], avisos=[...], tamanho_mb). ok = nenhum erro (avisos nao bloqueiam)."""
    import zipfile
    TEXTO = ('.html', '.htm', '.js', '.css', '.json', '.md', '.txt', '.py', '.bat', '.cmd', '.sh', '.command', '.ps1', '.svg', '.csv')
    RUINS = {'.wma': 'WMA so toca no Windows', '.avi': 'AVI nao toca no navegador', '.mkv': 'MKV nao toca no Safari/iPhone',
             '.wmv': 'WMV so no Windows', '.heic': 'HEIC nao abre fora do Apple', '.tif': 'TIFF nao abre no navegador',
             '.tiff': 'TIFF nao abre no navegador', '.ogg': 'OGG nao toca em iPhone antigo', '.webm': 'WEBM nao toca em iPhone antigo',
             '.flac': 'FLAC e pesado e nao toca em todo lugar', '.wav': 'WAV toca mas e pesado (use MP3)', '.bmp': 'BMP e pesado (use PNG/JPG)',
             '.mov': 'MOV pode nao tocar no Chrome/Android (use MP4 H.264)'}
    ABS = re.compile(r'(?i)(?<![A-Za-z0-9])[a-z]:[\\/](?=[A-Za-z0-9_ .\-%]{2})|file:///|/Users/[A-Za-z]|/home/[a-z]')
    arqs = []                                     # (nome relativo, bytes, leitor)
    if os.path.isfile(alvo) and alvo.lower().endswith('.zip'):
        z = zipfile.ZipFile(alvo)
        for i in z.infolist():
            if not i.is_dir():
                arqs.append((i.filename, i.file_size, (lambda n=i.filename: z.read(n))))
        tam = os.path.getsize(alvo)
    else:
        for raiz, _, nomes in os.walk(alvo):
            for n in nomes:
                c = os.path.join(raiz, n)
                arqs.append((os.path.relpath(c, alvo).replace('\\', '/'), os.path.getsize(c), (lambda c=c: open(c, 'rb').read())))
        tam = sum(a[1] for a in arqs)
    erros, avisos = [], []
    ext = lambda n: os.path.splitext(n)[1].lower()
    nomes = [a[0] for a in arqs]
    for n, b, ler in arqs:
        e = ext(n)
        if e in ('.lnk', '.url'):
            erros.append(f'{n}: atalho do Windows (so abre no PC do doug)')
        if e in RUINS:
            (avisos if e in ('.wav', '.bmp', '.mov', '.flac', '.ogg', '.webm') else erros).append(f'{n}: {RUINS[e]}')
        if any(ord(ch) > 127 for ch in n) or ' ' in os.path.basename(n):
            avisos.append(f'{n}: nome com acento ou espaco (pode virar letra estranha em outro sistema)')
        if e in TEXTO and b < 64 * 2 ** 20:
            t = ler().decode('utf-8', 'replace')
            for m in list(ABS.finditer(t))[:3]:
                trecho = t[max(0, m.start() - 20):m.end() + 40].replace('\n', ' ')
                erros.append(f'{n}: caminho absoluto "...{trecho}..."')
            if e in ('.html', '.htm') and re.search(r'<(textarea|input)\b', t, re.I) and not re.search(
                    r'download|navigator\.share|clipboard|execCommand\(.copy', t):
                avisos.append(f'{n}: pede notas/comentarios mas nao tem caminho de volta (arquivo para baixar ou copiar)')
    so_win = [n for n in nomes if ext(n) in ('.bat', '.cmd', '.exe', '.ps1')]
    tem_unix = any(ext(n) in ('.sh', '.command') for n in nomes)
    if so_win and not tem_unix:
        avisos.append('so tem ' + ', '.join(sorted({ext(n) for n in so_win})) + ': falta instalar.sh/.command ou instrucoes '
                      'para Mac e Linux no LEIA-ME')
    if any(ext(n) == '.py' for n in nomes) and not any(os.path.basename(n).lower().startswith(('instalar', 'install', 'requirements'))
                                                      for n in nomes):
        avisos.append('tem .py sem instalador (INSTALAR.bat/instalar.sh/requirements.txt) nem executavel portatil')
    if not any(os.path.basename(n).lower().startswith(('abrir_aqui', 'leia-me', 'leiame', 'readme', 'index.html')) for n in nomes):
        avisos.append('falta ABRIR_AQUI.html ou LEIA-ME.txt na raiz')
    mb = round(tam / 2 ** 20, 1)
    if mb > limite_mb:
        avisos.append(f'{mb} MB: grande para mandar como midia no WhatsApp (faca tambem uma versao LEVE)')
    return dict(ok=not erros, erros=erros, avisos=avisos, tamanho_mb=mb, arquivos=len(arqs))

LIM = {'troca_aprendida': 60, 'argumentos': 24, 'envolver': 36, 'guarda_vazio': 14, 'condicao': 16, 'divisao_segura': 8,
       'ordem_operacoes': 16, 'bits': 10, 'remover_linha': 16, 'ultimo_pedaco': 6, 'reiniciar_estado': 6,
       'retorno_vazio': 8, 'nome_parecido': 40}
_MOLDES = {}


# ================================================================== moldes (grafo)
def _grafo_atual():
    """o mesmo grafo que a Oficina está usando (oficina.GRAFO pode ser trocado, ex.: na medição)."""
    import sys
    of = sys.modules.get('oficina')
    return os.fspath(getattr(of, 'GRAFO', GRAFO)) if of else GRAFO


def _con(grafo=None):
    c = sqlite3.connect(grafo or _grafo_atual(), timeout=30)
    return c


def carregar_moldes(ling, grafo=None, recarregar=False):
    """de -> [(para, nota)] com nota = (sucessos + contagem dos dados públicos) / (1 + falhas)."""
    k = (ling, grafo or _grafo_atual())
    if k in _MOLDES and not recarregar:
        return _MOLDES[k]
    out = {}
    try:
        c = _con(grafo)
        for (fatos,) in c.execute("SELECT fatos FROM gep_nos WHERE camada='moldes' AND estado='ativo'"):
            f = json.loads(fatos)
            if f.get('ling') != ling:
                continue
            nota = (f.get('n', 0) + 3 * f.get('ok', 0)) / (1.0 + 2 * f.get('falhou', 0))
            if nota >= 1.5:
                out.setdefault(f['de'], []).append((f['para'], nota))
        c.close()
    except Exception:
        pass
    for v in out.values():
        v.sort(key=lambda x: -x[1])
    _MOLDES[k] = out
    return out


def _id_molde(ling, de, para):
    import hashlib
    return 'rip_forja:molde.' + ling + '.' + hashlib.sha1(f'{de}\x00{para}'.encode('utf-8')).hexdigest()[:16]


def gravar_molde(c, ling, de, para, n=0, ok=0, falhou=0, fonte='', autor='oficina_forja_rip'):
    """soma no molde (cria se não existe). Formato GEP V1: nó tipo receita, camada moldes."""
    import time
    nid = _id_molde(ling, de, para)
    r = c.execute('SELECT fatos FROM gep_nos WHERE id=?', (nid,)).fetchone()
    if r:
        f = json.loads(r[0])
        f.update(n=f.get('n', 0) + n, ok=f.get('ok', 0) + ok, falhou=f.get('falhou', 0) + falhou)
        if fonte and fonte not in f.get('fontes', []):
            f['fontes'] = (f.get('fontes', []) + [fonte])[-5:]
        c.execute('UPDATE gep_nos SET fatos=?, massa=? WHERE id=?', (json.dumps(f, ensure_ascii=False),
                                                                       float(f['n'] + f['ok']), nid))
    else:
        f = {'ling': ling, 'de': de, 'para': para, 'n': n, 'ok': ok, 'falhou': falhou, 'fontes': [fonte] if fonte else []}
        c.execute('INSERT INTO gep_nos(id,texto,tipo,camada,massa,fatos,origem,autor,criado) VALUES(?,?,?,?,?,?,?,?,?)',
                  (nid, f'molde {ling}: {de[:60]} -> {para[:60]}'[:600], 'receita', 'moldes', float(n + ok),
                   json.dumps(f, ensure_ascii=False), 'claude_infraestrutura' if fonte.startswith('publico') else 'simulacao_propria',
                   autor, time.strftime('%Y-%m-%d %H:%M:%S')))


TOK = re.compile(r'''[A-Za-z_$][\w$]*|\d+\.\d+|\d+|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|===|!==|==|!=|<=|>=|&&|\|\||'''
                 r'''\*\*|//|\+\+|--|[+\-*/%]=|=>|\?\.|\?\?|\S''')


def trocas_de_um(antes, depois):
    """[(de, para)] das trocas de UM pedaço entre dois textos (a matéria-prima dos moldes)."""
    a, b = TOK.findall(antes), TOK.findall(depois)
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == 'replace' and i2 - i1 == 1 and j2 - j1 == 1 and a[i1][:1] not in '"\'`' and b[j1][:1] not in '"\'`':
            out.append((a[i1], b[j1]))
    return out


def aprender_moldes(antes, depois, ling, ok, grafo=None, fonte='conserto'):
    """laço de experimentos, passo "guardar o que funcionou": cada troca de 1 pedaço do conserto aprovado vira molde
    (ok+1); a do conserto recusado perde ponto (falhou+1). Nunca derruba o ciclo."""
    try:
        tr = trocas_de_um(antes, depois)
        if not tr or len(tr) > 6:
            return 0
        c = _con(grafo)
        for de, para in tr:
            gravar_molde(c, ling, de, para, ok=int(bool(ok)), falhou=int(not ok), fonte=fonte)
        c.commit()
        c.close()
        _MOLDES.clear()
        return len(tr)
    except Exception:
        return 0


def _parecidos(nome, opcoes, k):
    opcoes = [o for o in dict.fromkeys(opcoes) if o != nome]
    return sorted(opcoes, key=lambda o: -difflib.SequenceMatcher(None, nome, o).ratio())[:k]


# ================================================================== PYTHON
CONVERSOES = ('int', 'float', 'str', 'list', 'len', 'abs', 'round', 'sorted', 'set', 'tuple', 'bool')
BIT_TROCAS = {ast.BitXor: ('^', ['&', '|']), ast.BitAnd: ('&', ['|', '^']), ast.BitOr: ('|', ['&', '^']),
              ast.LShift: ('<<', ['>>']), ast.RShift: ('>>', ['<<'])}
VAZIOS = ('[]', '0', 'None', "''", '[[]]', '{}', 'False')
_PALAVRAS_PY = {'and', 'or', 'not', 'in', 'is', 'if', 'else', 'elif', 'for', 'while', 'return', 'def', 'class', 'lambda',
                'True', 'False', 'None', 'import', 'from', 'as', 'with', 'try', 'except', 'finally', 'raise', 'yield',
                'pass', 'break', 'continue', 'global', 'nonlocal', 'del', 'assert', 'async', 'await', 'self', 'cls'}


def _indent_de(T, linha):
    t = T.linhas[linha - 1].decode('utf-8')
    return t[:len(t) - len(t.lstrip())]


def _tokens_fn(fonte, fn, T):
    """(byte_ini, byte_fim, texto, tipo) de cada pedaço de código da função (sem comentário)."""
    linhas = fonte.splitlines(True)
    seg_txt = ''.join(linhas[fn.lineno - 1:fn.end_lineno])
    out = []
    try:
        for t in tokenize.generate_tokens(io.StringIO(seg_txt).readline):
            if t.type not in (tokenize.NAME, tokenize.OP, tokenize.NUMBER):
                continue
            (l1, c1), (l2, c2) = t.start, t.end
            L1, L2 = l1 + fn.lineno - 1, l2 + fn.lineno - 1
            b1 = T.pos(L1, len(linhas[L1 - 1][:c1].encode('utf-8')))
            b2 = T.pos(L2, len(linhas[L2 - 1][:c2].encode('utf-8')))
            out.append((b1, b2, t.string, t.type))
    except (tokenize.TokenError, IndentationError, IndexError):
        pass
    return out


def python(fonte, fn, T, seg, txt, moldes=True):
    """todas as receitas gerais para a função fn. Cada uma com limite (LIM) para não engolir o orçamento."""
    out, cont = [], {}

    def add(rec, desc, a, b, novo, chave=None):
        k = chave or rec
        if cont.get(k, 0) >= LIM.get(k, 20):
            return
        cont[k] = cont.get(k, 0) + 1
        out.append((rec, desc, a, b, novo))
    try:
        modulo = ast.parse(fonte)
    except SyntaxError:
        modulo = None
    nomes_fn = {n.id for n in ast.walk(fn) if isinstance(n, ast.Name)}
    nomes_mod = sorted({n.id for n in ast.walk(modulo or fn) if isinstance(n, ast.Name)} |
                       {n.name for n in ast.walk(modulo or fn) if isinstance(n, (ast.FunctionDef, ast.ClassDef))})
    attrs_mod = sorted({n.attr for n in ast.walk(modulo or fn) if isinstance(n, ast.Attribute)})
    params = [a.arg for a in fn.args.posonlyargs + fn.args.args if a.arg not in ('self', 'cls')]

    # 1. troca_aprendida: moldes do grafo (dados públicos + consertos aprovados antes)
    if moldes:
        M = carregar_moldes('python')
        for b1, b2, t, tipo in _tokens_fn(fonte, fn, T):
            for para, nota in M.get(t, [])[:3]:
                if para in _PALAVRAS_PY and t not in _PALAVRAS_PY and para not in ('not', 'None', 'True', 'False'):
                    continue
                add('troca_aprendida', f'linha ?: {t} -> {para} (molde, nota {nota:.1f})', b1, b2, para)
    for n in ast.walk(fn):
        # 2. argumentos: trocar dois de lugar; tirar o último
        if isinstance(n, ast.Call) and len(n.args) >= 2 and not any(isinstance(x, ast.Starred) for x in n.args):
            for i in range(len(n.args) - 1):
                a1, b1 = seg(n.args[i])
                a2, b2 = seg(n.args[i + 1])
                meio = T.b[b1:a2].decode('utf-8')
                add('argumentos', f'linha {n.lineno}: troca o argumento {i + 1} com o {i + 2}', a1, b2,
                    txt(n.args[i + 1]) + meio + txt(n.args[i]))
            a1, _ = seg(n.args[-2])
            _, b2 = seg(n.args[-1])
            add('argumentos', f'linha {n.lineno}: tira o último argumento', a1, b2, txt(n.args[-2]))
        # 3. envolver (tipo errado / limite): retorno, argumento, operando de comparação, índice
        alvos = []
        if isinstance(n, ast.Return) and n.value is not None and not isinstance(n.value, ast.Constant):
            alvos.append(n.value)
        if isinstance(n, ast.Compare):
            alvos += [n.left] + list(n.comparators)
        if isinstance(n, ast.Subscript) and not isinstance(n.slice, (ast.Slice, ast.Constant)):
            alvos.append(n.slice)
        for e in alvos:
            a, b = seg(e)
            t = txt(e)
            for f in ('int', 'len', 'abs', 'float', 'str', 'list', 'round'):
                add('envolver', f'linha {e.lineno}: {t} -> {f}({t})', a, b, f'{f}({t})')
            add('envolver', f'linha {e.lineno}: {t} -> max(0, {t})', a, b, f'max(0, {t})')
        # 4. condição: tirar uma parte de and/or (menos específica) / exigir a variável (mais específica)
        if isinstance(n, (ast.If, ast.While, ast.IfExp)):
            teste = n.test
            if isinstance(teste, ast.BoolOp):
                for i, v in enumerate(teste.values):
                    resto = [txt(x) for j, x in enumerate(teste.values) if j != i]
                    a, b = seg(teste)
                    op = ' and ' if isinstance(teste.op, ast.And) else ' or '
                    add('condicao', f'linha {n.lineno}: tira "{txt(v)[:30]}" da condição', a, b, op.join(resto))
            a, b = seg(teste)
            for nm in [x.id for x in ast.walk(teste) if isinstance(x, ast.Name) and x.id in nomes_fn][:2]:
                add('condicao', f'linha {n.lineno}: exige {nm} (not None)', a, b, f'{nm} is not None and ({txt(teste)})')
                add('condicao', f'linha {n.lineno}: exige {nm} (não vazio)', a, b, f'{nm} and ({txt(teste)})')
        # 5. divisão segura
        if isinstance(n, ast.BinOp) and isinstance(n.op, (ast.Div, ast.FloorDiv, ast.Mod)):
            a, b = seg(n.right)
            t = txt(n.right)
            add('divisao_segura', f'linha {n.lineno}: {t} -> ({t} or 1)', a, b, f'({t} or 1)')
            add('divisao_segura', f'linha {n.lineno}: {t} -> max(1, {t})', a, b, f'max(1, {t})')
        # 6. ordem de operações: a op1 b op2 c -> a op1 (b op2 c); a + b -> b + a
        if isinstance(n, ast.BinOp) and isinstance(n.left, ast.BinOp):
            a, b = seg(n)
            l = n.left
            meio1 = T.b[seg(l.left)[1]:seg(l.right)[0]].decode('utf-8')
            meio2 = T.b[seg(l)[1]:seg(n.right)[0]].decode('utf-8')
            add('ordem_operacoes', f'linha {n.lineno}: reagrupa os parênteses', a, b,
                f'{txt(l.left)}{meio1}({txt(l.right)}{meio2}{txt(n.right)})')
        if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add):
            a, b = seg(n)
            meio = T.b[seg(n.left)[1]:seg(n.right)[0]].decode('utf-8')
            add('ordem_operacoes', f'linha {n.lineno}: troca a ordem de +', a, b, txt(n.right) + meio + txt(n.left))
        # 7. operadores de bit
        if isinstance(n, (ast.BinOp, ast.AugAssign)) and type(n.op) in BIT_TROCAS:
            s, trocas = BIT_TROCAS[type(n.op)]
            esq = n.left if isinstance(n, ast.BinOp) else n.target
            dir_ = n.right if isinstance(n, ast.BinOp) else n.value
            trecho = T.b[seg(esq)[1]:seg(dir_)[0]].decode('utf-8')
            i = trecho.find(s)
            if i >= 0:
                a = seg(esq)[1] + len(trecho[:i].encode('utf-8'))
                for novo in trocas:
                    add('bits', f'linha {n.lineno}: {s} -> {novo}', a, a + len(s), novo)
        # 8. nome parecido: variável/função/atributo trocado por um parecido do arquivo
        if isinstance(n, ast.Attribute):
            a = seg(n)[1] - len(n.attr.encode('utf-8'))
            for o in _parecidos(n.attr, attrs_mod, 3):
                add('nome_parecido', f'linha {n.lineno}: .{n.attr} -> .{o}', a, seg(n)[1], o)
        elif isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id not in _PALAVRAS_PY:
            a, b = seg(n)
            for o in _parecidos(n.id, [x for x in nomes_mod if x not in _PALAVRAS_PY], 2):
                add('nome_parecido', f'linha {n.lineno}: {n.id} -> {o}', a, b, o)
        # 9. retorno vazio que devia ter algo: return [] -> [[]] / [param]
        if isinstance(n, ast.Return) and isinstance(n.value, (ast.List, ast.Tuple)) and not n.value.elts:
            a, b = seg(n.value)
            for novo in ['[[]]'] + [f'[{p}]' for p in params[:2]]:
                add('retorno_vazio', f'linha {n.lineno}: return [] -> return {novo}', a, b, novo)
    # 10. linhas: tirar uma linha; repetir o "guardar" depois do laço; reiniciar estado dentro do laço
    for n in ast.walk(fn):
        for corpo in [getattr(n, 'body', None), getattr(n, 'orelse', None)]:
            if not isinstance(corpo, list) or len(corpo) < 2:
                continue
            for st in corpo:
                if isinstance(st, (ast.Expr, ast.Assign, ast.AugAssign)) and not (isinstance(st, ast.Expr) and
                                                                                    isinstance(st.value, ast.Constant)):
                    a, b = seg(st)
                    add('remover_linha', f'linha {st.lineno}: tira a linha "{txt(st)[:40]}"', a, b, 'pass')
        if isinstance(n, (ast.For, ast.While)):
            ind = _indent_de(T, n.lineno)
            fim = T.pos(n.end_lineno, n.end_col_offset)
            for st in n.body:
                if isinstance(st, ast.Expr) and isinstance(st.value, (ast.Call, ast.Yield)) and \
                        ('append' in txt(st) or 'yield' in txt(st) or 'extend' in txt(st)):
                    add('ultimo_pedaco', f'linha {n.end_lineno}: repete "{txt(st)[:40]}" depois do laço', fim, fim,
                        '\n' + ind + txt(st))
            # estado: x = [] / 0 / {} antes do laço e usado dentro -> zera também no começo de cada volta
            pai = [p for p in ast.walk(fn) if any(c is n for c in getattr(p, 'body', []) if isinstance(getattr(p, 'body', None), list))]
            if pai:
                irmaos = pai[0].body
                for st in irmaos[:irmaos.index(n)]:
                    if isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(st.targets[0], ast.Name) and \
                            isinstance(st.value, (ast.List, ast.Dict, ast.Constant, ast.Set)) and \
                            st.targets[0].id in {x.id for x in ast.walk(n) if isinstance(x, ast.Name)}:
                        ini = T.pos(n.body[0].lineno, 0)
                        add('reiniciar_estado', f'linha {n.body[0].lineno}: zera {st.targets[0].id} a cada volta', ini, ini,
                            _indent_de(T, n.body[0].lineno) + txt(st) + '\n')
    # 11. guarda de vazio no começo da função: "se vazio, devolve X"
    if fn.body and params:
        primeiro = fn.body[1] if (len(fn.body) > 1 and isinstance(fn.body[0], ast.Expr) and
                                  isinstance(fn.body[0].value, ast.Constant) and isinstance(fn.body[0].value.value, str)) else fn.body[0]
        ini = T.pos(primeiro.lineno, 0)
        ind = _indent_de(T, primeiro.lineno)
        for p in params[:2]:
            for v in VAZIOS[:5] + (p,):
                add('guarda_vazio', f'começo: se {p} vazio devolve {v}', ini, ini, f'{ind}if not {p}:\n{ind}    return {v}\n')
    return out


# ================================================================== JAVASCRIPT (texto, como o oficina_js)
_PALAVRAS_JS = {'if', 'else', 'for', 'while', 'do', 'return', 'function', 'var', 'let', 'const', 'new', 'this', 'typeof',
                'instanceof', 'in', 'of', 'true', 'false', 'null', 'undefined', 'switch', 'case', 'break', 'continue',
                'default', 'throw', 'try', 'catch', 'finally', 'class', 'extends', 'super', 'void', 'delete', 'async',
                'await', 'yield', 'import', 'export', 'from', 'NaN', 'Infinity', 'arguments'}
RE_NOME = re.compile(r'(?<![\w$.])([A-Za-z_$][\w$]*)(?![\w$])')
RE_MEMBRO = re.compile(r'(?<=[\w$)\]])\s*(\.|\?\.)\s*([A-Za-z_$][\w$]*)')
RE_CHAMADA2 = re.compile(r'\(\s*([^(),\[\]{}]+?)\s*,\s*([^(),\[\]{}]+?)\s*\)')
RE_IF = re.compile(r'\b(if|while)\s*\(')
RE_DIV = re.compile(r'(?<=[\w$)\]])\s*/\s*([A-Za-z_$][\w$.]*|\([^()]*\))')
RE_LINHA = re.compile(r'^[ \t]*([^\n{}]*;)[ \t]*$', re.M)
RE_RET_VAZIO = re.compile(r'\breturn\s+\[\s*\]')
RE_IGUAL = re.compile(r'(?<![=!<>])(===|!==|==|!=)(?![=])')
RE_INCR = re.compile(r'(\+\+|--)')


def _fecha_par(txt, i):
    d = 0
    for j in range(i, len(txt)):
        if txt[j] == '(':
            d += 1
        elif txt[j] == ')':
            d -= 1
            if d == 0:
                return j
    return -1


def javascript(txt, fn, livre, corpo_ini, moldes=True):
    out, cont = [], {}
    nome_fn = getattr(fn, 'nome', '?')

    def add(rec, desc, a, b, novo):
        if cont.get(rec, 0) >= LIM.get(rec, 20):
            return
        cont[rec] = cont.get(rec, 0) + 1
        out.append((rec, f'{nome_fn}: {desc} (posição {a})', a, b, novo))
    corpo = txt[corpo_ini:fn.fim]
    nomes = [m.group(1) for m in RE_NOME.finditer(corpo) if m.group(1) not in _PALAVRAS_JS]
    membros_arq = [m.group(2) for m in RE_MEMBRO.finditer(txt)]
    params = re.findall(r'[A-Za-z_$][\w$]*', txt[fn.ini:corpo_ini].split('(', 1)[-1].split(')', 1)[0]) if '(' in txt[fn.ini:corpo_ini] else []
    # 1. moldes aprendidos
    if moldes:
        M = carregar_moldes('js')
        for m in TOK.finditer(txt, corpo_ini, fn.fim):
            t = m.group(0)
            if m.start() in livre and t in M:
                for para, nota in M[t][:3]:
                    add('troca_aprendida', f'{t} -> {para} (molde, nota {nota:.1f})', m.start(), m.end(), para)
    # 2. igualdade estrita/frouxa e ++/--
    for m in RE_IGUAL.finditer(txt, corpo_ini, fn.fim):
        if m.start() in livre:
            for novo in {'===': ['=='], '!==': ['!='], '==': ['==='], '!=': ['!==']}[m.group(1)]:
                add('comparacao_js', f'{m.group(1)} -> {novo}', m.start(), m.end(), novo)
    for m in RE_INCR.finditer(txt, corpo_ini, fn.fim):
        if m.start() in livre:
            add('mais_um', f'{m.group(1)} -> {"--" if m.group(1) == "++" else "++"}', m.start(), m.end(),
                '--' if m.group(1) == '++' else '++')
    # 3. argumentos trocados (chamada simples com 2 argumentos)
    for m in RE_CHAMADA2.finditer(txt, corpo_ini, fn.fim):
        if m.start() in livre and txt[m.start() - 1:m.start()].strip() and re.match(r'[\w$\])]', txt[m.start() - 1]):
            add('argumentos', 'troca os 2 argumentos', m.start(1), m.end(2), m.group(2) + txt[m.end(1):m.start(2)] + m.group(1))
            add('argumentos', 'tira o 2º argumento', m.start(1), m.end(2), m.group(1))
    # 4. condição: negar / tirar o ! / exigir a variável (nulo)
    for m in RE_IF.finditer(txt, corpo_ini, fn.fim):
        if m.start() not in livre:
            continue
        a = m.end() - 1
        b = _fecha_par(txt, a)
        if b < 0:
            continue
        cond = txt[a + 1:b]
        add('condicao', f'nega a condição do {m.group(1)}', a + 1, b, f'!({cond})')
        if cond.strip().startswith('!'):
            add('condicao', 'tira o !', a + 1, b, cond.strip()[1:])
        for parte in re.split(r'\s*(?:&&|\|\|)\s*', cond)[:3]:
            if parte != cond and ('&&' in cond or '||' in cond):
                resto = cond.replace(parte, '', 1).strip()
                resto = re.sub(r'^(&&|\|\|)\s*|\s*(&&|\|\|)$', '', resto)
                add('condicao', f'tira "{parte[:30]}" da condição', a + 1, b, resto)
        for nm in [x for x in RE_NOME.findall(cond) if x not in _PALAVRAS_JS][:2]:
            add('caso_nulo', f'exige {nm} (não nulo)', a + 1, b, f'{nm} != null && ({cond})')
    # 5. acesso protegido a membro: a.b -> a?.b ; nome de membro parecido
    for m in RE_MEMBRO.finditer(txt, corpo_ini, fn.fim):
        if m.start(1) not in livre:
            continue
        if m.group(1) == '.':
            add('caso_nulo', f'.{m.group(2)} -> ?.{m.group(2)}', m.start(1), m.end(1), '?.')
        for o in _parecidos(m.group(2), membros_arq, 3):
            add('nome_parecido', f'.{m.group(2)} -> .{o}', m.start(2), m.end(2), o)
    # 6. variável parecida do mesmo corpo
    for m in RE_NOME.finditer(txt, corpo_ini, fn.fim):
        if m.start() in livre and m.group(1) not in _PALAVRAS_JS and not txt[m.end():m.end() + 1] == ':':
            for o in _parecidos(m.group(1), nomes, 2):
                add('nome_parecido', f'{m.group(1)} -> {o}', m.start(), m.end(), o)
    # 7. divisão segura
    for m in RE_DIV.finditer(txt, corpo_ini, fn.fim):
        if m.start() in livre and txt[m.start():m.end()].lstrip().startswith('/') and not txt[m.end():m.end() + 1] in '/*':
            add('divisao_segura', f'{m.group(1)} -> ({m.group(1)} || 1)', m.start(1), m.end(1), f'({m.group(1)} || 1)')
    # 8. tirar uma linha
    for m in RE_LINHA.finditer(txt, corpo_ini, fn.fim):
        if m.start(1) in livre and not re.match(r'\s*(return|var|let|const|break|continue)\b', m.group(1)):
            add('remover_linha', f'tira "{m.group(1)[:40]}"', m.start(1), m.end(1), ';')
    # 9. retorno vazio
    for m in RE_RET_VAZIO.finditer(txt, corpo_ini, fn.fim):
        if m.start() in livre:
            for novo in ['return [[]]'] + [f'return [{p}]' for p in params[:2]]:
                add('retorno_vazio', f'return [] -> {novo}', m.start(), m.end(), novo)
    # 10. guarda de vazio/nulo no começo
    abre = txt.find('{', corpo_ini - 1 if corpo_ini else fn.ini)
    if abre >= 0 and abre < fn.fim and txt[abre] == '{':
        # 23/11 (Fable, infraestrutura): a guarda entra logo depois da chave, como antes, mas a receita agora é uma TROCA
        # do 1º caractere do corpo (guarda + o mesmo caractere) e não uma inserção de largura zero. O texto do candidato
        # é idêntico; muda só o intervalo (a < b), que é o que a lei receitas_cirurgicas do contrato_rip_oficina_js cobra
        # de toda receita (o contrato dava 0,70 desde 20/11 só por isso).
        prim = txt[abre + 1:abre + 2]
        for p in params[:2]:
            for v in ('[]', '0', 'null', "''", p):
                add('guarda_vazio', f'começo: se !{p} devolve {v}', abre + 1, abre + 1 + len(prim),
                    f'\n  if (!{p}) return {v};' + prim)
    return out
