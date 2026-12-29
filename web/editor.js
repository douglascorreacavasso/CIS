// Editor da imagem original: barra de ferramentas, seleção, mover/redimensionar, apagar (Delete/lixeira),
// marcar esfera/botão/área/nuvem, percursos com sentido, movimento por objeto, desfazer.
// A imagem nunca é arrastada: todo clique/arrasto cai no canvas #sobre.
(() => {
const ICONES = {
  selecionar: '<svg viewBox="0 0 24 24"><path d="M5 3l14 8-6 2-3 6z" fill="currentColor"/></svg>',
  esfera: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="8" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="9" cy="9" r="2.2" fill="currentColor" opacity=".7"/></svg>',
  botao: '<svg viewBox="0 0 24 24"><rect x="3" y="7" width="18" height="10" rx="5" fill="none" stroke="currentColor" stroke-width="2"/><path d="M9 12h6" stroke="currentColor" stroke-width="2"/></svg>',
  area: '<svg viewBox="0 0 24 24"><rect x="4" y="4" width="16" height="16" rx="2" fill="none" stroke="currentColor" stroke-width="2" stroke-dasharray="4 2"/><circle cx="12" cy="12" r="3" fill="currentColor" opacity=".7"/></svg>',
  nuvem: '<svg viewBox="0 0 24 24"><path d="M7 18h10a4 4 0 0 0 .5-8A6 6 0 0 0 6 11a3.5 3.5 0 0 0 1 7z" fill="none" stroke="currentColor" stroke-width="2"/><path d="M12 12l-2 4h3l-2 4" stroke="#ffd84d" stroke-width="2" fill="none"/></svg>',
  percurso: '<svg viewBox="0 0 24 24"><path d="M4 18c4-10 8 2 12-8" fill="none" stroke="currentColor" stroke-width="2"/><path d="M14 7l4 3-1 5" fill="none" stroke="currentColor" stroke-width="2"/></svg>',
  movimento: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="6" fill="none" stroke="currentColor" stroke-width="2"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3" stroke="currentColor" stroke-width="2"/></svg>',
  texto: '<svg viewBox="0 0 24 24"><path d="M5 6h14M12 6v13M9 19h6" stroke="currentColor" stroke-width="2" fill="none"/></svg>',
  desfazer: '<svg viewBox="0 0 24 24"><path d="M9 7H4v5" fill="none" stroke="currentColor" stroke-width="2"/><path d="M4 12a8 8 0 1 1 3 6" fill="none" stroke="currentColor" stroke-width="2"/></svg>',
  zoommais: '<svg viewBox="0 0 24 24"><circle cx="10" cy="10" r="6" fill="none" stroke="currentColor" stroke-width="2"/><path d="M15 15l5 5M7 10h6M10 7v6" stroke="currentColor" stroke-width="2"/></svg>',
  zoommenos: '<svg viewBox="0 0 24 24"><circle cx="10" cy="10" r="6" fill="none" stroke="currentColor" stroke-width="2"/><path d="M15 15l5 5M7 10h6" stroke="currentColor" stroke-width="2"/></svg>',
  lixeira: '<svg viewBox="0 0 24 24"><path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13" fill="none" stroke="currentColor" stroke-width="2"/><path d="M10 11v6M14 11v6" stroke="currentColor" stroke-width="2"/></svg>',
  seta: '<svg viewBox="0 0 24 24"><path d="M4 17c5 1 9-3 12-9" fill="none" stroke="currentColor" stroke-width="2"/><path d="M12 6h5v5" fill="none" stroke="currentColor" stroke-width="2"/></svg>',
  v3: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="8" fill="none" stroke="currentColor" stroke-width="1.6"/><circle cx="12" cy="12" r="5" fill="none" stroke="currentColor" stroke-width="1.2" opacity=".7"/><circle cx="12" cy="12" r="2" fill="currentColor"/></svg>',
  efeito: '<svg viewBox="0 0 24 24"><path d="M12 3l1.8 4.6L18 9l-4.2 1.4L12 15l-1.8-4.6L6 9l4.2-1.4z" fill="currentColor"/><path d="M18 15l.8 2 2 .8-2 .8-.8 2-.8-2-2-.8 2-.8z" fill="currentColor" opacity=".7"/><rect x="2.5" y="2.5" width="19" height="19" rx="2" fill="none" stroke="currentColor" stroke-width="1.2" stroke-dasharray="3 2"/></svg>',
};
ICONES.manter = '<svg viewBox="0 0 24 24"><rect x="3" y="12" width="18" height="8" rx="1.5" fill="currentColor" opacity=".35"/><path d="M12 3l2.2 4.6 5 .7-3.6 3.5.9 5-4.5-2.4-4.5 2.4.9-5L4.8 8.3l5-.7z" fill="currentColor"/></svg>';
ICONES.intocado = '<svg viewBox="0 0 24 24"><rect x="3" y="5" width="18" height="14" rx="2" fill="none" stroke="currentColor" stroke-width="2"/><path d="M7 15l3-3 2 2 3-4 3 5" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M15 3l6 6" stroke="currentColor" stroke-width="2"/></svg>';
ICONES.ignorartudo ='<svg viewBox="0 0 24 24"><rect x="3" y="3" width="18" height="18" rx="2" fill="none" stroke="currentColor" stroke-width="1.4" opacity=".6"/><path d="M5 5l14 14M19 5L5 19" stroke="currentColor" stroke-width="2.4"/></svg>';
ICONES.varinha ='<svg viewBox="0 0 24 24"><path d="M4 20L15 9" stroke="currentColor" stroke-width="2.2"/><path d="M15 3v3M18 6h3M15 9l2 2M19 2l-1.5 1.5M20.5 9.5L19 8" stroke="currentColor" stroke-width="1.6"/></svg>';
ICONES.laco = '<svg viewBox="0 0 24 24"><path d="M6 15c-3-3-1-9 6-9s9 4 7 7-7 3-9 2" fill="none" stroke="currentColor" stroke-width="2" stroke-dasharray="3 2"/><path d="M10 15c-1 2-1 4 1 5" fill="none" stroke="currentColor" stroke-width="2"/></svg>';
ICONES.separar = '<svg viewBox="0 0 24 24"><rect x="2.5" y="5" width="19" height="14" rx="1.5" fill="none" stroke="currentColor" stroke-width="1.4" stroke-dasharray="3 2"/><rect x="5" y="8" width="5" height="8" rx="1.5" fill="none" stroke="currentColor" stroke-width="2"/><rect x="14" y="8" width="5" height="8" rx="1.5" fill="none" stroke="currentColor" stroke-width="2"/></svg>';
ICONES.pincel = '<svg viewBox="0 0 24 24"><path d="M14 4l6 6-8 8-6-6z" fill="none" stroke="currentColor" stroke-width="2"/><path d="M6 12l-3 7 7-3" fill="currentColor" opacity=".7"/></svg>';
ICONES.estrela = '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="3.2" fill="currentColor"/><path d="M12 2v6M12 16v6M2 12h6M16 12h6M5.5 5.5l3.5 3.5M15 15l3.5 3.5M18.5 5.5L15 9M9 15l-3.5 3.5" stroke="currentColor" stroke-width="1.4" opacity=".75"/></svg>';
ICONES.fazernuvem = '<svg viewBox="0 0 24 24"><path d="M6 18h11a4 4 0 0 0 .4-8A6 6 0 0 0 5.6 11 3.6 3.6 0 0 0 6 18z" fill="currentColor" opacity=".35" stroke="currentColor" stroke-width="1.6"/><path d="M18 2v5M15.5 4.5h5" stroke="currentColor" stroke-width="1.8"/></svg>';
ICONES.nitido = '<svg viewBox="0 0 24 24"><path d="M4 20l3-1 11-11-2-2L5 17z" fill="currentColor" opacity=".35" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/><path d="M3 22h9" stroke="#ffe14d" stroke-width="3" stroke-linecap="round" opacity=".8"/></svg>';
ICONES.tirarfundo = '<svg viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="16" rx="2" fill="none" stroke="currentColor" stroke-width="1.6" stroke-dasharray="3 2"/><circle cx="12" cy="12" r="4.5" fill="#5ee08a" opacity=".85"/><path d="M15 19l5-5" stroke="#ff6a6a" stroke-width="2.4" stroke-linecap="round"/></svg>';
 ICONES.paleta = '<svg viewBox="0 0 24 24"><path d="M12 3a9 9 0 1 0 0 18c1.2 0 1.6-1 1.1-1.9-.6-1 .1-2.1 1.2-2.1H17a4 4 0 0 0 4-4c0-5.5-4-10-9-10z" fill="none" stroke="currentColor" stroke-width="1.7"/><circle cx="7.5" cy="11" r="1.4" fill="#ff5ad1"/><circle cx="10" cy="7" r="1.4" fill="#ffd84d"/><circle cx="15" cy="7.5" r="1.4" fill="#5ee0ff"/></svg>';
ICONES.sumir = '<svg viewBox="0 0 24 24"><path d="M14 3l7 7-7 7-7-7z" fill="currentColor" opacity=".3" stroke="currentColor" stroke-width="1.6"/><path d="M3 21l6-6" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/><path d="M18 17l1 2 2 1-2 1-1 2-1-2-2-1 2-1z" fill="#ff7ae0"/></svg>';
ICONES.vento = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M3 8h11a3 3 0 1 0-3-3"/><path d="M3 12h15a3 3 0 1 1-3 3"/><path d="M3 16h7"/></svg>';
ICONES.ajuda = '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="2"/><path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.7.3-1 .8-1 1.6v.6" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="12" cy="17" r="1.2" fill="currentColor"/></svg>';
// efeitos da ferramenta ✨ (direções que o site segue; viram o "manual" desta imagem)
const EFEITOS_TEXTO = {pulsar:'luz pulsante', piscar:'neon piscando (falha)', onda:'onda letra por letra', correr:'brilho correndo', digitar:'digitando (letra a letra)',
  falha:'falha / glitch', gradiente:'gradiente de cor correndo', aparecer:'aparecer (subindo)', nenhum:'sem efeito (só ação ao clicar)'};
const EFEITOS_OBJ = {girar:'girar', parado:'parado (não se mexe)', pulsar:'pulsar luz', flutuar:'flutuar (sobe/desce)', profundidade:'profundidade com o mouse',
  brilho:'brilho ao passar o mouse', aparecer:'aparecer (subindo)', teclado:'mover com as setas do teclado', lista:'LISTA com barra de rolagem (a área rola)', orbitar:'orbitar a esfera (bolinhas da área; desenhe o caminho com Percurso)'};
const GATILHOS = {sempre:'sempre', mouse:'ao passar o mouse', clique:'ao clicar', duplo:'ao dar duplo clique', tecla:'ao apertar uma tecla', rolagem:'ao aparecer na tela (rolagem)', abrir:'uma vez ao abrir'};
const SUAVE = {suave:'suave', linear:'linear (constante)', elastico:'elástico (passa e volta)', quique:'quique'};
const ACOES = {nenhuma:'nenhuma', link:'abrir link', secao:'ir para parte da página', janela:'abrir janela com texto', som:'tocar som'};
const EFEITO_PADRAO = () => ({alvo:'auto', nome:'pulsar', modo:'ciclo', pulso:1.2, espera:2.0, cor:'auto', intensidade:6, sentido:'horario', velocidade:4,
  gatilho:'sempre', suave:'suave', atraso:0, acao:'nenhuma', url:'', nova_aba:true, alvo_id:'', janela_texto:''});
// textos dos balões de ajuda (? ajuda): o que faz + como usar + dica
const AJUDA = {
  selecionar: ['Selecionar', 'Escolhe um item já marcado para mudar.', ['Clique no item: aparecem as alças.', 'Arraste para mover; arraste um canto para mudar o tamanho.', 'O painel ao lado tem tipo, texto, movimento, duplicar, frente/trás.'], 'Delete apaga; Ctrl+D duplica; Ctrl+Z desfaz.'],
  efeito: ['✨ Efeitos', 'Diz ao site o que uma parte da imagem faz.', ['Arraste um retângulo em volta do texto ou do objeto.', 'No painel escolha o efeito, o ritmo e QUANDO acontece (sempre, mouse, clique, rolagem).', 'Pode pôr uma ação ao clicar: link, ir para parte da página, janela, som.'], 'Com texto dentro, ele acha as letras sozinho. Tudo fica gravado no manual desta imagem.'],
  varinha: ['Varinha mágica', 'Seleciona a forma exata de um objeto pela cor.', ['Clique dentro do objeto.', 'Ajuste a tolerância na caixinha (mais alta = pega mais).', 'A seleção vira uma área de efeito com a forma do objeto.'], 'Bom para esferas, ícones e letras de neon: o efeito pega só o objeto, sem o fundo.'],
  separar: ['Separar objetos', 'Separa sozinho cada objeto de uma fileira ou grade.', ['Arraste um retângulo em volta da fileira de botões, dos cartões ou dos ícones.', 'Cada objeto vira um item com contorno por nós (arraste o nó; duplo clique cria/apaga).', 'Se errou: apague, mova ou marque com "Área" o que faltou e clique "🎓 ensinar esta separação".'], 'A correção fica guardada e a próxima separação, em qualquer imagem, já sai do jeito ensinado.'],
  laco: ['Laço', 'Seleciona contornando à mão.', ['Clique os pontos em volta do objeto.', 'Duplo clique fecha o contorno.', 'Vira uma área de efeito com essa forma.'], 'Use quando a varinha pegar demais (cores parecidas com o fundo).'],
  manter: ['Manter por cima', 'O desenho dentro da área vira CÓPIA EXATA da imagem, na camada mais alta (nada passa por cima dele, nada borra).', ['Arraste um retângulo em volta do ícone/símbolo/letra borrado.', 'Ou: Varinha/Laço em volta do desenho e, no painel, "↑ manter por cima".', 'Gerar de novo.'], 'Use nos ícones das esferas, nos ícones dos botões, nas letras e números.'],
  intocado: ['Intocado (por baixo)', 'A área fica exatamente como está na imagem: o programa não refaz nada ali, não apaga nada e não põe efeito automático.', ['Arraste um retângulo em volta da parte do design que deve ficar como está.', 'Gerar de novo.'], 'Bom para ilustrações (ex.: os desenhos do "Como jogar") que o programa confunde com esferas.'],
  ignorartudo: ['Ignorar tudo (X)', 'Faz um X na tela inteira: o programa esquece tudo que achou e o site fica igual à imagem.', ['Clique em "Ignorar tudo".', 'Marque só o que interessa: Botão em volta de cada botão, Esfera, ✨ Efeitos (pulsar, girar, lista com rolagem...).', 'Gerar de novo.'], 'O apagado em massa não vira aprendizado de "errado": é só a sua escolha para esta imagem.'],
  pincel: ['Pincel de efeito', 'Copia o efeito de uma área para outras.', ['Selecione a área que já tem o efeito.', 'Clique no pincel (copia).', 'Clique em outro item ou arraste uma área nova: o efeito vai igual.'], 'Igual ao pincel de formatação: economiza refazer o mesmo ajuste.'],
  esfera: ['Esfera', 'Diz: AQUI tem uma esfera — ache-a. Não é "crie".', ['Arraste do centro até a borda (pode ser torto ou pegar só metade).', 'Gerar de novo: ele procura a esfera de verdade nessa área e encaixa nela inteira.', 'Achou: a esfera vira cópia exata dela mesma (com o brilho) e o buraco é refeito com o que tem em volta.', 'Não achou: nada é criado (fica vermelho). Só cria se "se não achar, crie" estiver marcado.'], 'Esfera achada + percurso = a própria bolinha da imagem andando no caminho.'],
  botao: ['Botão', 'Marca um botão.', ['Arraste um retângulo em volta do botão inteiro.', 'Escreva o texto (vazio = só ícone).'], 'Depois use ✨ Efeitos para pôr ação ao clicar.'],
  area: ['Área', 'Marca um objeto ou grupo.', ['Arraste um retângulo.'], 'O que está dentro continua sendo o que é.'],
  nuvem: ['Raios', 'Liga raios (relâmpagos) numa nuvem.', ['Arraste em volta da nuvem.'], 'O raio é desenhado dentro dela e a nuvem acende por dentro.'],
  seta: ['Seta', 'Cria uma seta animada.', ['Arraste da cauda até a ponta.', 'Puxe a bolinha do meio para curvar.'], 'No painel: espessura, cor e velocidade da luz.'],
  percurso: ['Percurso', 'Cria um CAMINHO separado (imaginário) para esferas andarem. Mexer na esfera não mexe no caminho.', ['(Opcional) selecione a(s) esfera(s): Shift + clique pega várias.', 'Clique os pontos do caminho na ordem do movimento.', 'Duplo clique termina: o caminho vira um item e as esferas selecionadas já ficam ligadas.', 'Clique na linha do caminho: ⭕ arredondar, trechos ocultos (passa por trás), tempo da volta, vincular esferas.', 'Nós (como no CorelDRAW): com o caminho selecionado, duplo clique na LINHA cria um nó; duplo clique num NÓ apaga; arraste o nó para curvar só aquele trecho.'], 'Pontos tortos? ⭕ arredondar acha a circunferência que você quis desenhar. Trecho oculto: a esfera some e volta sem o tempo parar.'],
  v3: ['Esfera 3D', 'NÃO marca esfera: só ajusta as camadas 3D da esfera selecionada (para ela ser refeita em 3D). Para a esfera andar com a imagem real dela, use aparência “cópia exata”.', ['Selecione uma esfera.', 'Mude cores, borda, vidro, núcleo, glow.'], 'Aceita colar o JSON do Editor V3.'],
  movimento: ['Movimento', 'Escolhe como o item selecionado se move.', ['Selecione o item.', 'Escolha: parado, flutuar, girar, pulsar, percurso.'], 'Para sentido e velocidade do giro, use ✨ Efeitos.'],
  texto: ['Texto', 'Edita o texto do item.', ['Selecione e clique aqui (ou duplo clique no item).'], ''],
  desfazer: ['Desfazer', 'Volta a última mudança.', ['Clique, ou Ctrl+Z.'], 'Guarda as últimas 60 mudanças.'],
  zoommais: ['Zoom +', 'Aproxima a imagem.', ['Clique, ou Ctrl + roda do mouse.'], ''],
  zoommenos: ['Zoom −', 'Afasta a imagem.', ['Clique, ou Ctrl + roda do mouse.'], ''],
  lixeira: ['Apagar', 'Apaga o item.', ['Selecione e clique, ou arraste o item até aqui.'], 'O que você apaga vira aprendizado do detector.'],
  ajuda: ['? Ajuda', 'Explica cada ferramenta num balão.', ['Com a ajuda ligada, clique em qualquer ferramenta para ver o balão.', 'Ou use "Passeio" para ver todas em sequência.'], 'Clique no ? de novo para desligar.'],
};
window.NOMES = window.NOMES || {}; if (!window.NOMES.texto_editado) window.NOMES.texto_editado = 'texto trocado (mesmo estilo)'; window.NOMES.deslizante = 'controle de arrastar'; window.NOMES.chave = 'chave liga/desliga'; window.NOMES.barra_jogo = 'barra de nível do jogo'; window.NOMES.pulso_raio = 'raio de pulso'; window.NOMES.vaga = 'vaga da fila (soltar aqui)'; window.NOMES.aneis = 'anéis de luz (água)'; window.NOMES.plasma = 'pulso de plasma'; if (!window.NOMES.efeito) window.NOMES.efeito = 'efeito (direção)';
if (!window.NOMES.manter) window.NOMES.manter = 'manter por cima (cópia exata)'; if (!window.NOMES.intocado) window.NOMES.intocado = 'intocado (como na imagem)';
const FERR = [
  ['selecionar', 'Selecionar', 'Clique num item para selecionar. Arraste para mover; arraste o canto (ou a borda da esfera) para mudar o tamanho. Delete apaga. Duplo clique edita o texto.'],
  ['esfera', 'Esfera', 'Arraste do centro até a borda de uma esfera da imagem (pode ser torto). Ao Gerar de novo ele procura a esfera de verdade nessa área e encaixa nela inteira. Se não houver esfera ali, nada é criado, a não ser que "se não achar, crie" esteja marcado.'],
  ['botao', 'Botão', 'Arraste um retângulo em volta do botão inteiro (com o ícone).'],
  ['area', 'Área', 'Arraste um retângulo: é um objeto/grupo. O que estiver dentro continua sendo o que é (ex.: uma esfera).'],
  ['separar', 'Separar objetos', 'Arraste um retângulo em volta de uma FILEIRA ou GRADE (botões, cartões, ícones): ele separa cada objeto, já com contorno por nós. Corrigiu? Clique "🎓 ensinar esta separação" e ele aprende para as próximas imagens.'],
  ['deslizante', 'Deslizante', 'Arraste um retângulo em volta de um CONTROLE DE ARRASTAR (volume, brilho, tamanho). No site a bolinha anda com o mouse e o valor (ex.: 80%) muda, com o MESMO desenho da imagem. Ele entra no catálogo: nas próximas imagens o CIS acha os parecidos sozinho.'],
  ['chave', 'Chave', 'Arraste em volta de uma CHAVE LIGA/DESLIGA (pílula com bolinha). No site o clique troca de lado; desligada fica sem cor. Entra no catálogo de controles.'],
  ['pulso_raio', 'Raio de pulso', 'Arraste da ORIGEM até a PONTA do raio de luz (a direção e o tamanho são o arrasto). No site um pulso de luz corre por esse caminho. No painel: usar o raio da própria imagem (escaneado) ou criar do zero, cor, largura, vários feixes em leque, tempo.'],
  ['aneis', 'Anéis de luz', 'Arraste em volta de um ANEL / CÍRCULO de luz da imagem (pode ser oval, como anel na água). Ele pega o mesmo tom do anel na imagem. No site: pulsar (o anel acende devagar, sutil, por cima) ou ondas (anéis nascem no centro e crescem, como água).'],
  ['plasma', 'Plasma', 'Arraste em volta da área (nuvem, montanha) onde nascem PULSOS DE PLASMA: bolha de luz com filamentos que se abre e some, de tempos em tempos. Cor roxa por padrão.'],
  ['vaga', 'Vaga da fila', 'Arraste em volta de UMA vaga vazia da fila de combinação (quadradinho com +). O CIS acha as outras iguais na mesma fileira; no site os cartões do catálogo se arrastam até elas (a esfera do cartão vai para a vaga, sem o nome).'],
  ['nuvem', 'Raios', 'Arraste em volta de uma nuvem para ela ganhar RAIOS (relâmpagos). Para criar uma nuvem nova, use "Fazer nuvem".'],
  ['estrela', 'Estrela', 'Arraste do centro até a borda de uma ESTRELA do fundo (bolinha com raios de luz). No site ela pisca dando pulsos de energia usando o próprio raio de luz desenhado: o programa acha a direção dos raios e refaz cada um num feixe que estica e volta. No painel: tamanho do pulso, frequência, força, forma e fase; aplicar a todas as estrelas.'],
  ['nitido', 'Anti-borrão', 'Pinte (como marca-texto) por cima de um desenho que ficou BORRADO no site. Ao "Gerar de novo" ele recorta esse desenho da imagem original, nítido, acha o contorno dele, tira o fundo (transparência) e põe numa camada por cima, sem borrar. Teclas [ e ] mudam a grossura do pincel; pintar com o item selecionado soma no mesmo.'],
  ['treino', 'Treino focado', 'Caneta: passe por cima ou circule o que NÃO ficou bom no site (botão cortado, borrão, borda sobrando). O CIS compara o site com a imagem ali, corrige esse ponto e guarda o caso para aprender.'],
  ['sumir', 'Pincel mágico', 'Pinte por cima de um OBJETO que você quer tirar da imagem (ex.: a marca que ficou no lugar de uma peça que agora anda). Ao "Gerar de novo" ele some e o lugar é refeito com a textura de verdade da vizinhança (nuvem continua nuvem, céu continua céu), como o preenchimento inteligente do Photoshop. Teclas [ e ] mudam a grossura; pintar com ele selecionado soma no mesmo.'],
  ['paleta', 'Paleta na área', 'Arraste em volta de uma ÁREA (ou de um objeto) para dar a ela uma paleta própria: pronta (neon, pôr do sol, oceano, floresta, fogo, gelo, ouro, galáxia...), de uma imagem de referência, de uma cor, ou harmonizar com o resto da imagem. Também põe um PADRÃO (listras, pontos, xadrez, hexágonos, ondas, grade...). Cada área tem a sua; "contorno livre" deixa a área com qualquer forma. 👁 prévia mostra antes de gerar.'],
  ['tirarfundo', 'Tirar fundo', 'Como no Word: ele já mostra o que acha que é objeto (VERDE, fica) e o que é fundo (APAGADO, sai). Pinte com o marca-texto MANTER (verde) o que deve ficar e com o REMOVER (vermelho) o que deve sair; ele refaz a seleção na hora. Tecla X troca manter/remover; [ e ] mudam a ponta (até 1 px). No painel: o fundo novo (importado, cor, degradê, borrado), fundo inteligente (as cores do fundo iluminam a borda dos objetos) e paleta de uma imagem de referência.'],
  ['vento', 'Vento', 'DESENHE o caminho do vento: aperte onde ele NASCE (longe) e arraste até a PONTA (perto); solte para terminar. Pode ser só uma linha reta. No painel escolha o estilo (astral, purpurina, colorido, prisma), as curvas, as cores, a distância (3D) e o tempo da onda.'],
  ['fazernuvem', 'Fazer nuvem', 'Arraste um retângulo onde quer uma NUVEM NOVA (feita pelo programa, no estilo das nuvens realistas): clara (pêssego/rosa), escura (violeta), mista, branca, tempestade ou pôr do sol; formato, detalhe, luz e 🎲 sortear outra. Dá para baixar o PNG para usar em qualquer site.'],
  ['seta', 'Seta', 'Arraste da cauda até a ponta para criar uma seta. Depois, com "Selecionar", puxe a bolinha do meio para curvar, e as pontas para mover. No painel: espessura, cor e velocidade.'],
  ['percurso', 'Percurso', 'Clique os pontos do caminho (item separado); duplo clique termina. Esferas selecionadas antes (Shift + clique pega várias) já ficam ligadas. Clique na linha do caminho para arredondar, marcar trechos ocultos (passar por trás sem o tempo parar), mudar o tempo da volta e vincular outras esferas.'],
  ['v3', 'Esfera 3D', 'NÃO marca esfera. Ajusta as camadas da esfera selecionada (mesmos controles do seu Editor de Esfera V3): cores, borda branca, dissoluções, faixas, vidro, núcleo, glow. Aceita colar o JSON do V3.'],
  ['efeito', 'Efeitos', 'Arraste um retângulo em volta do que vai ganhar efeito. Com TEXTO dentro (ex.: o nome NERAEL), o programa acha as letras e aplica: luz pulsante, neon piscando, onda, brilho correndo; aleatório ou em ciclo (pulsa X s, espera Y s). Com OBJETO dentro (esfera, ícone): girar (sentido e velocidade), parado, pulsar, flutuar. Cor automática ou a sua. Fica gravado como direção desta imagem.'],
  ['manter', 'Manter por cima', 'Arraste em volta de um DESENHO (ícone, símbolo, letra) que saiu borrado: ele vira cópia exata da imagem na camada mais alta, por cima de tudo. Com a Varinha ou o Laço, a forma selecionada também pode virar "manter por cima" (botão no painel).'],
  ['intocado', 'Intocado', 'Arraste em volta de uma parte que deve ficar EXATAMENTE como na imagem, por baixo: nada é refeito nem apagado ali (sem esfera recriada, sem preenchimento, sem relâmpago).'],
  ['ignorartudo', 'Ignorar tudo', 'Ignora TUDO que o programa achou (a imagem fica como está, parada). Depois você marca só o que quer: botões, esferas, efeitos. Desfazer volta.'],
  ['varinha', 'Varinha', 'Clique dentro de um objeto: pega a forma exata pela cor (tolerância na caixinha). Vira área de efeito com essa forma.'],
  ['laco', 'Laço', 'Clique os pontos em volta do objeto; duplo clique fecha. Vira área de efeito com essa forma.'],
  ['pincel', 'Pincel', 'Copia o efeito da área selecionada; depois clique em outro item (ou arraste uma área nova) para colar o mesmo efeito.'],
  ['movimento', 'Movimento', 'Escolhe como o item selecionado se move: parado, flutuar, esfera 3D girando devagar, girar, pulsar, percurso.'],
  ['texto', 'Texto', 'Edita o texto do item selecionado.'],
  ['desfazer', 'Desfazer', 'Volta a última mudança (Ctrl+Z).'],
  ['zoommais', 'Zoom +', 'Aproxima a imagem (Ctrl + roda do mouse também).'],
  ['zoommenos', 'Zoom −', 'Afasta a imagem.'],
  ['lixeira', 'Apagar', 'Apaga o item selecionado (Delete) — ou arraste um item até aqui e solte. O que você apaga vira aprendizado.'],
  ['ajuda', 'Ajuda', 'Liga a ajuda: clique em qualquer ferramenta para ver um balão explicando como funciona. Tem também o passeio guiado.'],
];
const MOVS = window.MOVS;
const $ = s => document.querySelector(s);
let trechoFoco = null, _pulsoT = null; window._trecho = () => trechoFoco;
function pulsarTrecho(){ if (_pulsoT) return; const passo = () => { if (!trechoFoco || pperc.hidden) { _pulsoT = null; window.desenhar(); return; } window.desenhar(); _pulsoT = requestAnimationFrame(passo); }; _pulsoT = requestAnimationFrame(passo); }
// o que NÃO é estilo: lugar, tamanho, texto, contorno, identidade e marcas da análise
const ESTILO_FORA = new Set(['id', 'caixa', 'cx', 'cy', 'r', 'texto', 'texto_conf', 'contorno', 'tracos', 'pontos', 'percurso_id', 'de', 'ate', 'marcado', 'deteccao',
  'revisao', 'sugestao', 'herdado_de', 'herdado_corr', 'versao_de', 'travado', 'fixado', 'manual', 'ignorar', 'grupo', 'escolhido', 'separado_de', 'recorte_info', 'apagado_com', 'altura_texto', 'cor_auto', 'estilo_de']);
try { const e_ = JSON.parse(localStorage.getItem('cis_estilo_copiado') || 'null'); if (e_ && e_.estilo) window.CIS_ESTILO = e_; } catch (e) {}
let estrelaCopiada = null, nuvemCopiada = null, mostrarAlcas = true, editandoContorno = null, areaTransf = null, ultimoMouse = null;
let ferramenta = 'selecionar', arrasto = null, pega = null, novoPercurso = null, pilha = [], zoom = 1, sobreLixeira = false;
window.selecionado = null;

// ---------- barra
const barra = document.createElement('div'); barra.id = 'ferramentas';
barra.innerHTML = FERR.map(([k, n, d]) => `<button data-f="${k}" title="${d.replace(/"/g, '&quot;')}"><span class="ic">${ICONES[k]}</span><span class="nm">${n}</span></button>`).join('');
$('#area-esq').prepend(barra);
const dica = document.createElement('div'); dica.id = 'dica-ferr'; $('#area-esq').appendChild(dica);
barra.querySelectorAll('button').forEach(b => {
  b.onclick = () => usar(b.dataset.f);
  b.onmouseenter = () => { dica.textContent = FERR.find(f => f[0] === b.dataset.f)[2]; dica.classList.add('ver'); };
  b.onmouseleave = () => dica.classList.remove('ver');
});
function marcarBarra(){ document.querySelectorAll('button[data-f]').forEach(b => b.classList.toggle('on', b.dataset.f === ferramenta)); }   // (12/11) botões também nos grupos ▾ e na paleta CIS
// ---------- ? AJUDA: balão explicando cada ferramenta + passeio guiado
let modoAjuda = false, passeio = -1;
const balao = document.createElement('div'); balao.id = 'balao-ajuda'; balao.hidden = true; document.body.appendChild(balao);
const estiloB = document.createElement('style'); estiloB.textContent = `
#balao-ajuda{position:fixed;z-index:99999;max-width:330px;padding:12px 14px 10px;border-radius:12px;background:#1c1840;color:#fff;font:13px/1.45 'Segoe UI',system-ui;
  border:1px solid #8f7bff;box-shadow:0 8px 30px rgba(0,0,0,.5),0 0 18px rgba(143,123,255,.35)}
#balao-ajuda::before{content:"";position:absolute;left:-8px;top:var(--seta,18px);border:8px solid transparent;border-left:0;border-right-color:#8f7bff}
#balao-ajuda h4{margin:0 0 4px;font-size:14px;color:#ffd84d}#balao-ajuda ol{margin:6px 0 6px 18px;padding:0}#balao-ajuda li{margin:2px 0}
#balao-ajuda .dica{color:#bfe6ff;font-size:12px;border-top:1px solid #ffffff22;padding-top:6px;margin-top:4px}
#balao-ajuda .nav{display:flex;gap:6px;justify-content:flex-end;margin-top:8px}#balao-ajuda button{background:#ffffff14;color:#fff;border:1px solid #ffffff33;border-radius:999px;padding:3px 10px;cursor:pointer;font-size:12px}
#ferramentas button.ajuda-on{outline:2px solid #ffd84d;outline-offset:1px}#ferramentas.modo-ajuda button{cursor:help}
#opc-ferr{position:absolute;z-index:30;left:64px;top:6px;padding:6px 10px;border-radius:10px;background:#141230ee;color:#fff;font:12px 'Segoe UI';border:1px solid #ffffff2a}
#props .q{display:inline-flex;align-items:center;justify-content:center;width:18px;height:18px;border-radius:50%;border:1px solid #ffd84d;color:#ffd84d;font-size:11px;cursor:help;padding:0;background:none}`;
document.head.appendChild(estiloB);
function mostrarBalao(chave, ancora, extra){
  const a = AJUDA[chave] || [chave, (FERR.find(f => f[0] === chave) || [0, 0, ''])[2], [], ''];
  balao.innerHTML = `<h4>${a[0]}</h4><div>${a[1]}</div>${a[2].length ? '<ol>' + a[2].map(p => `<li>${p}</li>`).join('') + '</ol>' : ''}${a[3] ? `<div class="dica">💡 ${a[3]}</div>` : ''}
    <div class="nav">${extra || ''}<button data-b="fechar">fechar</button></div>`;
  balao.hidden = false;
  const r = (ancora || barra).getBoundingClientRect();
  let top = Math.max(8, r.top - 6); balao.style.left = (r.right + 12) + 'px'; balao.style.top = top + 'px';
  const bb = balao.getBoundingClientRect(); if (bb.bottom > innerHeight - 8) { top = Math.max(8, innerHeight - 8 - bb.height); balao.style.top = top + 'px'; }
  balao.style.setProperty('--seta', Math.max(8, Math.min(bb.height - 24, r.top + r.height / 2 - top - 8)) + 'px');
  balao.querySelector('[data-b="fechar"]').onclick = () => { balao.hidden = true; passeio = -1; };
  const ant = balao.querySelector('[data-b="ant"]'), prox = balao.querySelector('[data-b="prox"]');
  if (ant) ant.onclick = () => passo(passeio - 1); if (prox) prox.onclick = () => passo(passeio + 1);
}
window.mostrarBalao = mostrarBalao;
function passo(i){ const lista = FERR.map(f => f[0]); if (i < 0 || i >= lista.length) { balao.hidden = true; passeio = -1; return; }
  passeio = i; const k = lista[i], bt = document.querySelector(`button[data-f="${k}"]`); if (bt) bt.scrollIntoView({block:'nearest'});
  barra.querySelectorAll('button').forEach(b => b.classList.toggle('ajuda-on', b === bt || (modoAjuda && b.dataset.f === 'ajuda')));
  mostrarBalao(k, bt,
    `<span style="opacity:.7;align-self:center">${i + 1}/${lista.length}</span><button data-b="ant">◀ anterior</button><button data-b="prox">próxima ▶</button>`); }
function alternarAjuda(){ modoAjuda = !modoAjuda; barra.classList.toggle('modo-ajuda', modoAjuda);
  barra.querySelector('[data-f="ajuda"]').classList.toggle('ajuda-on', modoAjuda);
  if (modoAjuda) mostrarBalao('ajuda', barra.querySelector('[data-f="ajuda"]'), '<button data-b="prox">▶ passeio guiado</button>'), passeio = -1,
    balao.querySelector('[data-b="prox"]').onclick = () => passo(0);
  else balao.hidden = true; }
// ---------- opções da ferramenta (tolerância da varinha)
const opc = document.createElement('div'); opc.id = 'opc-ferr'; opc.hidden = true;
opc.innerHTML = `<span id="opc-varinha">tolerância <input type="range" min="5" max="160" value="60" id="tol-varinha" style="width:110px;vertical-align:middle"> <b id="tol-v">60</b>
  <label style="margin-left:8px" title="pega também a aura em volta (borda mais larga)"><input type="checkbox" id="varinha-aura" checked> com aura</label></span>
  <span id="opc-esfera" hidden>
  <label title="procura a esfera de verdade da imagem dentro da marcação e encaixa nela inteira (não recorta pela metade). Desmarcado = cria exatamente onde você marcou"><input type="checkbox" id="esfera-encaixar" checked> procurar a esfera da imagem</label>
  <label style="margin-left:8px" title="só marque se NÃO houver esfera ali na imagem: manda o programa criar uma"><input type="checkbox" id="esfera-criar"> se não achar, crie</label></span>`;
$('#area-esq').appendChild(opc);
opc.querySelector('#tol-varinha').oninput = e => opc.querySelector('#tol-v').textContent = e.target.value;
let efeitoCopiado = null, laco = null;
function usar(f){
  if (f === 'ajuda') return alternarAjuda();
  if (modoAjuda) { const lista = FERR.map(x => x[0]); passeio = lista.indexOf(f); return passo(passeio); }
  if (!window.atual) {
    // (13/11, Douglas) sem imagem: o botão que falta PISCA (importar). Com imagem: marca à mão já (sem Analisar). Do zero: cria a página
    const modo = document.body.classList.contains('modo-zero') ? 'zero' : document.body.classList.contains('modo-site') ? 'site' : 'imagem';
    if (window.temImagem && window.temImagem()) { window.esperarRascunho().then(a => { if (a) usar(f); else window.aviso('Não consegui preparar a imagem para marcar: clique em Analisar.', true); }); return; }
    if (modo === 'zero' && window.CIS_criarEmBranco) { window.CIS_criarEmBranco(); window.aviso('Criei a página em branco: já pode usar as ferramentas.'); return; }
    if (window.CIS_pulsar) window.CIS_pulsar('entrada');
    window.aviso(modo === 'site' ? 'Primeiro escolha a pasta do site (o botão que está piscando).' : 'Primeiro importe a imagem: clique no botão "Importar imagem" que está piscando (ou arraste a imagem para cá).', true); return; }
  if (f === 'ignorartudo') { guardar(); let n = 0;
    window.atual.analise.elementos.forEach(e => { if (!e.manual && !e.ignorar) { e.ignorar = true; e.ignorado_em_massa = true; n++; } });
    window.selecionado = null; mudou(`${n} itens ignorados: a imagem fica como está. Agora marque só o que você quer (Botão, Esfera, ✨ Efeitos, Nuvem...). Desfazer (Ctrl+Z) volta.`); return; }
  if (f === 'pincel') { const s = window.selecionado;
    if (s && (s.efeito || s.tipo === 'efeito')) { efeitoCopiado = JSON.parse(JSON.stringify(s.efeito || {})); window.aviso('Efeito copiado. Clique em outro item (ou arraste uma área nova) para colar.'); }
    else if (!efeitoCopiado) return window.aviso('Selecione primeiro uma área ✨ que já tem efeito.', true); }
  opc.hidden = !(f === 'varinha' || f === 'esfera');
  opc.querySelector('#opc-varinha').hidden = f !== 'varinha';
  opc.querySelector('#opc-esfera').hidden = f !== 'esfera';
  laco = f === 'laco' ? [] : null;
  if (f === 'desfazer') return desfazer();
  if (f === 'zoommais') return setZoom(zoom * 1.25);
  if (f === 'zoommenos') return setZoom(zoom / 1.25);
  if (f === 'lixeira') { if (window.selecionado) apagar(window.selecionado); else window.aviso('Selecione um item primeiro (ou arraste um item até a lixeira).'); return; }
  if (f === 'movimento') { if (!window.selecionado) return window.aviso('Selecione um item primeiro.', true); return painelMov(); }
  if (f === 'texto') { if (!window.selecionado) return window.aviso('Selecione um item primeiro.', true); return editarTexto(window.selecionado); }
  if (f === 'v3') { const el = window.selecionado; if (!el || el.tipo !== 'esfera') return window.aviso('Selecione uma esfera primeiro.', true); return painelV3(el); }
  if (f === 'percurso') { const s_ = window.selecionado; alvosNovoPercurso = [...new Set([...multi].concat(s_ && s_.tipo !== 'percurso' ? [s_.id] : []))]; }
  ferramenta = f; window.ferramentaAtual = f; novoPercurso = f === 'percurso' ? [] : null; marcarBarra();
  if (f === 'tirarfundo') { const el = tfEl(true); window.selecionado = el; painelProps(); tfPrevia(el); }
  $('#sobre').style.cursor = f === 'selecionar' ? 'default' : 'crosshair';
  window.aviso(FERR.find(x => x[0] === f)[2]);
}
window.usarFerramenta = usar;

// ---------- zoom (10/11, Douglas: "dando zoom as marcações e as barrinhas não ficam com o tamanho real")
// A imagem fica num VISOR próprio com rolagem (a barra de ferramentas não rola junto). O zoom mira no ponto do mouse,
// as barras de rolagem alcançam a imagem inteira (sem pedaço cortado à esquerda/em cima), e dá para arrastar a vista
// com o botão do meio do mouse ou segurando ESPAÇO. Um mini mapa no canto mostra onde você está (arraste nele para ir).
const visor = document.createElement('div'); visor.id = 'visor';
$('#quadro').parentNode.insertBefore(visor, $('#quadro')); visor.appendChild($('#quadro'));
{ const st = document.createElement('style'); st.textContent = `
#area-esq{overflow:hidden!important}
/* (13/11, Douglas) a imagem fica SEMPRE no centro da área (antes uma imagem estreita encostava à direita) */
#area-esq{grid-template-columns:minmax(0,62px) minmax(0,1fr)!important}
#visor{grid-column:1/-1;grid-row:1;align-self:stretch;justify-self:stretch;min-width:0;min-height:0;overflow:auto;position:relative;display:grid;place-items:safe center;height:100%;width:100%}
#visor.zoom{place-items:start}#visor.zoom #quadro{margin:24px}
#visor.pan,#visor.pan #sobre{cursor:grab!important}#visor.pan.arrastando,#visor.pan.arrastando #sobre{cursor:grabbing!important}
#minimapa{position:absolute;right:12px;bottom:12px;z-index:11;border:1px solid #fff6;border-radius:8px;background:#000c;box-shadow:0 4px 16px #000a;cursor:pointer}
#minimapa[hidden]{display:none}
#zoom-ind{position:absolute;right:12px;top:8px;z-index:11;padding:3px 8px;border-radius:999px;background:#000b;border:1px solid #fff4;font-size:11px;color:#fff;cursor:pointer}
#zoom-ind[hidden]{display:none}`; document.head.appendChild(st); }
let base = null;            // tamanho da imagem no zoom 1 (cabendo no visor)
function medirBase(){ const im = $('#img-orig'); if (zoom === 1 && im.clientWidth) base = [im.clientWidth, im.clientHeight]; return base; }
function setZoom(z, ax, ay){
  const im = $('#img-orig'); if (!im.naturalWidth) return; if (zoom === 1) medirBase(); if (!base) return;
  const novo = Math.max(1, Math.min(8, z)); const r0 = im.getBoundingClientRect(), vr = visor.getBoundingClientRect();
  if (ax === undefined) { ax = vr.left + vr.width / 2; ay = vr.top + vr.height / 2; }
  const fx = (ax - r0.left) / r0.width, fy = (ay - r0.top) / r0.height;
  zoom = novo;
  if (zoom === 1) { im.style.width = ''; im.style.maxWidth = ''; im.style.maxHeight = ''; visor.classList.remove('zoom'); }
  else { im.style.maxWidth = 'none'; im.style.maxHeight = 'none'; im.style.width = Math.round(base[0] * zoom) + 'px'; visor.classList.add('zoom'); }
  $('#quadro').style.width = ''; $('#quadro').style.maxWidth = zoom > 1 ? 'none' : '';
  const r1 = im.getBoundingClientRect();
  visor.scrollLeft += (r1.left + fx * r1.width) - ax; visor.scrollTop += (r1.top + fy * r1.height) - ay;
  window.desenhar(); mini(); }
window.setZoom = setZoom;
visor.addEventListener('wheel', e => { if (!e.ctrlKey) return; e.preventDefault(); setZoom(zoom * (e.deltaY < 0 ? 1.15 : 1 / 1.15), e.clientX, e.clientY); }, {passive:false});
// Ctrl + roda em cima de um painel do editor (ou da barra) também é o zoom da IMAGEM, nunca o zoom do navegador
// (o zoom do navegador mexia em tudo e os painéis pareciam travados)
document.addEventListener('wheel', e => { if (!e.ctrlKey || !window.atual) return; const t = e.target;
  if (t.closest && t.closest('#area-esq, #props, #ferramentas')) { if (visor.contains(t)) return; e.preventDefault();
    const v = visor.getBoundingClientRect(); setZoom(zoom * (e.deltaY < 0 ? 1.15 : 1 / 1.15), v.left + v.width / 2, v.top + v.height / 2); } }, {passive: false});
// arrastar a vista: botão do meio, ou ESPAÇO + botão esquerdo
let espaco = false, panI = null;
addEventListener('keydown', e => { if (e.code === 'Space' && !/input|textarea|select/i.test(e.target.tagName) && zoom > 1) { espaco = true; visor.classList.add('pan'); e.preventDefault(); } });
addEventListener('keyup', e => { if (e.code === 'Space') { espaco = false; visor.classList.remove('pan'); } });
addEventListener('keydown', e => { if ((e.ctrlKey || e.metaKey) && e.key === '0' && !/input|textarea/i.test(e.target.tagName)) { e.preventDefault(); setZoom(1); } });
visor.addEventListener('pointerdown', e => { if (!(e.button === 1 || (espaco && e.button === 0))) return; e.preventDefault(); e.stopPropagation();
  panI = {x: e.clientX, y: e.clientY, sl: visor.scrollLeft, st: visor.scrollTop}; visor.setPointerCapture(e.pointerId); visor.classList.add('pan', 'arrastando'); }, true);
visor.addEventListener('pointermove', e => { if (!panI) return; e.stopPropagation(); visor.scrollLeft = panI.sl - (e.clientX - panI.x); visor.scrollTop = panI.st - (e.clientY - panI.y); }, true);
const fimPan = e => { if (!panI) return; e.stopPropagation(); panI = null; visor.classList.remove('arrastando'); if (!espaco) visor.classList.remove('pan'); };
visor.addEventListener('pointerup', fimPan, true); visor.addEventListener('pointercancel', fimPan, true);
visor.addEventListener('auxclick', e => { if (e.button === 1) e.preventDefault(); });
// mini mapa + indicador de zoom (clique no indicador = voltar a caber na tela)
const mm = document.createElement('canvas'); mm.id = 'minimapa'; mm.hidden = true; $('#area-esq').appendChild(mm);
const zi = document.createElement('div'); zi.id = 'zoom-ind'; zi.hidden = true; zi.title = 'clique para voltar a caber na tela (Ctrl+0)'; zi.onclick = () => setZoom(1); $('#area-esq').appendChild(zi);
function mini(){
  const im = $('#img-orig'); mm.hidden = zi.hidden = zoom <= 1 || !im.naturalWidth; if (mm.hidden) return;
  zi.textContent = `🔍 ${Math.round(zoom * 100)}% · arraste com o botão do meio ou espaço`;
  const W = 170, H = Math.round(W * im.naturalHeight / im.naturalWidth); mm.width = W; mm.height = H; const g = mm.getContext('2d');
  try { g.drawImage(im, 0, 0, W, H); } catch (e) {}
  const r = im.getBoundingClientRect(), v = visor.getBoundingClientRect();
  const x0 = Math.max(0, (v.left - r.left) / r.width), y0 = Math.max(0, (v.top - r.top) / r.height), x1 = Math.min(1, (v.right - r.left) / r.width), y1 = Math.min(1, (v.bottom - r.top) / r.height);
  g.fillStyle = 'rgb(0 0 0 / .45)'; g.fillRect(0, 0, W, H); try { g.drawImage(im, x0 * im.naturalWidth, y0 * im.naturalHeight, (x1 - x0) * im.naturalWidth, (y1 - y0) * im.naturalHeight, x0 * W, y0 * H, (x1 - x0) * W, (y1 - y0) * H); } catch (e) {}
  g.strokeStyle = '#ffd84d'; g.lineWidth = 2; g.strokeRect(x0 * W + 1, y0 * H + 1, (x1 - x0) * W - 2, (y1 - y0) * H - 2); mmVp = [x0, y0, x1, y1]; if (mmPos) mmAplicar(); }
// (13/11, Douglas) MINIMAPA que não atrapalha:
//  - clicar num ponto = ir para lá; segurar no quadrado AMARELO e arrastar = mover a vista pela miniatura;
//  - segurar FORA do amarelo e arrastar = mover o minimapa inteiro para outro lugar (fica guardado);
//  - chegar nele com o botão apertado (pintando/arrastando na imagem) = ele pula para o outro lado sozinho.
let mmArr = null, mmVp = [0, 0, 1, 1];
let mmPos = null; try { mmPos = JSON.parse(localStorage.getItem('cis_minimapa_pos') || 'null'); } catch (e_) {}
const mmAplicar = () => { if (mmPos) { Object.assign(mm.style, {right: 'auto', bottom: 'auto'}); const a = $('#area-esq').getBoundingClientRect();
    mm.style.left = Math.max(2, Math.min(a.width - mm.offsetWidth - 2, mmPos.x * a.width)) + 'px'; mm.style.top = Math.max(2, Math.min(a.height - mm.offsetHeight - 2, mmPos.y * a.height)) + 'px'; }
  else ['left', 'top', 'right', 'bottom'].forEach(k => mm.style[k] = ''); };
const irPara = e => { const b = mm.getBoundingClientRect(), im = $('#img-orig'), r = im.getBoundingClientRect(), v = visor.getBoundingClientRect();
  const fx = (e.clientX - b.left) / b.width - (mmArr && mmArr.gx || 0), fy = (e.clientY - b.top) / b.height - (mmArr && mmArr.gy || 0);
  visor.scrollLeft += (r.left + fx * r.width) - (v.left + v.width / 2); visor.scrollTop += (r.top + fy * r.height) - (v.top + v.height / 2); mini(); };
mm.addEventListener('pointerdown', e => { if (e.button !== 0) return; e.stopPropagation(); e.preventDefault(); const b = mm.getBoundingClientRect();
  const fx = (e.clientX - b.left) / b.width, fy = (e.clientY - b.top) / b.height, [x0, y0, x1, y1] = mmVp;
  const noAmarelo = fx >= x0 - 0.02 && fx <= x1 + 0.02 && fy >= y0 - 0.02 && fy <= y1 + 0.02;
  // no amarelo: arrasta a vista mantendo o ponto onde pegou; fora: espera para ver se é clique (ir) ou arrasto (mover o painel)
  mmArr = noAmarelo ? {modo: 'vista', gx: fx - (x0 + x1) / 2, gy: fy - (y0 + y1) / 2} : {modo: 'talvez', x0: e.clientX, y0: e.clientY, l: mm.offsetLeft, t: mm.offsetTop};
  mm.style.cursor = noAmarelo ? 'grabbing' : 'move'; mm.setPointerCapture(e.pointerId); });
mm.addEventListener('pointermove', e => {
  if (!mmArr) { const b = mm.getBoundingClientRect(), fx = (e.clientX - b.left) / b.width, fy = (e.clientY - b.top) / b.height, [x0, y0, x1, y1] = mmVp;
    mm.style.cursor = fx >= x0 && fx <= x1 && fy >= y0 && fy <= y1 ? 'grab' : 'pointer'; return; }
  if (mmArr.modo === 'vista') return irPara(e);
  if (mmArr.modo === 'talvez' && Math.hypot(e.clientX - mmArr.x0, e.clientY - mmArr.y0) > 5) mmArr.modo = 'painel';
  if (mmArr.modo === 'painel') { const a = $('#area-esq').getBoundingClientRect();
    mmPos = {x: (mmArr.l + e.clientX - mmArr.x0) / a.width, y: (mmArr.t + e.clientY - mmArr.y0) / a.height}; mmAplicar(); } });
const mmSolta = e => { if (!mmArr) return; const m = mmArr; mmArr = null; mm.style.cursor = '';
  if (m.modo === 'talvez') irPara(e);
  if (m.modo === 'painel') try { localStorage.setItem('cis_minimapa_pos', JSON.stringify(mmPos)); } catch (e_) {} };
mm.addEventListener('pointerup', mmSolta); mm.addEventListener('pointercancel', mmSolta);
mm.addEventListener('dblclick', () => { mmPos = null; try { localStorage.removeItem('cis_minimapa_pos'); } catch (e_) {} mmAplicar(); });
// chegou com o botão apertado (estava mexendo na imagem embaixo): sai da frente, para o lado oposto
mm.addEventListener('pointerenter', e => { if (!e.buttons || mmArr) return; const a = $('#area-esq').getBoundingClientRect(), b = mm.getBoundingClientRect();
  const cx = (b.left + b.width / 2 - a.left) / a.width, cy = (b.top + b.height / 2 - a.top) / a.height;
  mmPos = {x: cx > 0.5 ? 12 / a.width : (a.width - b.width - 12) / a.width, y: cy > 0.5 ? (b.top - a.top) / a.height : (b.top - a.top) / a.height};
  // se mesmo assim ficaria embaixo do cursor, troca também em cima/embaixo
  const nx = a.left + mmPos.x * a.width; if (e.clientX >= nx && e.clientX <= nx + b.width) mmPos.y = cy > 0.5 ? 12 / a.height : (a.height - b.height - 12) / a.height;
  mmAplicar(); });
mm.title = 'clique = ir para o ponto · segure no amarelo e arraste = mover a vista · segure fora do amarelo e arraste = mover o minimapa · duplo clique = canto de volta';
visor.addEventListener('scroll', () => { mini(); if (window.selecionado && !props.hidden) posProps(); }, {passive: true});
addEventListener('resize', () => { const z = zoom; if (z > 1) { zoom = 1; const im = $('#img-orig'); im.style.width = ''; im.style.maxWidth = ''; im.style.maxHeight = ''; visor.classList.remove('zoom');
  requestAnimationFrame(() => { medirBase(); setZoom(z); }); } });
$('#img-orig').draggable = false; $('#img-orig').addEventListener('dragstart', e => e.preventDefault());
$('#area-esq').addEventListener('dragstart', e => e.preventDefault());

function novoIdM(){ const els = window.atual.analise.elementos; let n = els.filter(q => String(q.id).startsWith('m')).length + 1; while (els.some(q => q.id === 'm' + n)) n++; return 'm' + n; }
// ---------- histórico
function guardar(){ if (!window.atual) return; pilha.push(JSON.stringify(window.atual.analise.elementos)); if (pilha.length > 60) pilha.shift(); }
function desfazer(){ if (!pilha.length) return window.aviso('Nada para desfazer.'); window.atual.analise.elementos = JSON.parse(pilha.pop()); window.selecionado = null; mudou('Desfeito.'); }
function mudou(msg){ if (window.autoSalvar) window.autoSalvar(); window.tabela(); window.desenhar(); $('#btn-regerar').classList.add('prim'); if (msg) window.aviso(msg); }
window.marcarMudou = () => mudou(); window.guardarHist = () => guardar();

// ---------- apagar
function apagar(el){ if (el && el.travado) return window.aviso(`${el.id} está fixado (🔒). Solte o cadeado para apagar.`, true); guardar(); const els = window.atual.analise.elementos;
  if (el.tipo === 'percurso') { els.filter(q => q.percurso_id === el.id).forEach(q => { delete q.percurso_id; if (q.movimento === 'percurso') q.movimento = 'auto'; }); pperc.hidden = true; }
  if (el.manual) els.splice(els.indexOf(el), 1); else { el.ignorar = true; el.apagado = true; }
  if (window.selecionado === el) window.selecionado = null; novoPercurso = null; props.hidden = true;
  mudou(`Apagado: ${window.NOMES[el.tipo] || el.tipo} ${el.id}. Ao "Gerar de novo" isso vira aprendizado.`); }
document.addEventListener('keydown', e => {
  // (17/11, doug: "selecionei e apertei Delete, não apagou") o painel do item deixava o foco numa caixa de escolha;
  // Delete só fica com a caixa quando ela é de DIGITAR texto (campo de texto/número)
  const digitando = e.target && e.target.matches && (e.target.matches('textarea,[contenteditable="true"]') || (e.target.matches('input') && /^(text|number|search|email|url|password|)$/i.test(e.target.type || '')));
  if ((e.key === 'Delete' || e.key === 'Backspace') && window.selecionado && !digitando) { e.preventDefault(); if (e.target && e.target.blur) e.target.blur(); apagar(window.selecionado); return; }
  if (e.target && e.target.matches && e.target.matches('input,textarea,select')) return;
  if (e.key === 'Escape') { escolhendoCentro = null; editandoContorno = null; window.selecionado = null; novoPercurso = ferramenta === 'percurso' ? [] : null; modoVincular = null; marcandoOculto = null; pintandoOculto = null; multi = new Set(); pperc.hidden = true; usar('selecionar'); window.desenhar(); }
  if (e.ctrlKey && e.key.toLowerCase() === 'z') { e.preventDefault(); desfazer(); }
});

// ---------- painel de propriedades do item selecionado
const props = document.createElement('div'); props.id = 'props'; props.hidden = true; $('#area-esq').appendChild(props);
// camadas do site (iguais às dos trechos ocultos do percurso): número maior = mais na frente
const CAMADAS = {'': 'automática (pelo tipo)', 1: '1 · fundo (atrás de tudo)', 3: '3 · painéis e áreas', 4: '4 · cartões', 5: '5 · textos e partículas', 6: '6 · esferas',
  7: '7 · setas', 8: '8 · ícones e campos', 9: '9 · botões', 12: '12 · por cima de tudo'};
window.CAMADAS = CAMADAS;
function painelProps(){
  const el = window.selecionado; if (!el) { props.hidden = true; return; }
  const tipos = Object.keys(window.NOMES);
  if (el.tipo === 'seta') curvaDe(el);
  const extraSeta = el.tipo === 'seta' ? `<label title="espessura">▬ <input type="range" data-k="espessura" min="1" max="12" step=".5" value="${el.espessura || 3}" style="width:70px"></label>
    <input type="color" data-k="cor_seta" value="${el.cor_seta || '#ffd84d'}" title="cor da seta">
    <label title="velocidade da luz que corre pela seta">⚡ <input type="range" data-k="velocidade" min="1" max="9" step="1" value="${el.velocidade || 5}" style="width:60px"></label>
    <button data-a="reta" title="tirar a curva (deixar reta)">⟋ reta</button>` : '';
  if (el.tipo === 'percurso') return painelCaminho(el);
  const det = el.deteccao || null, cam = el.percurso_id ? caminhoPorId(el.percurso_id) : null;
  const extraEsfera = el.tipo === 'esfera' ? `<button data-a="v3" title="camadas da esfera 3D (Editor V3)">${ICONES.v3} 3D</button>
    ${el.manual ? `<br><span class="estado-esf ${det ? (det.achou ? 'ok' : 'nao') : ''}" title="a marcação diz: AQUI tem uma esfera. Ao Gerar de novo ele procura a esfera de verdade nessa área">${det ? (det.achou ? '✓ esfera achada na imagem (marcação encaixada nela inteira)' : '✗ não achei esfera aqui' + (el.criar_se_nao_achar ? ' — vai ser criada' : ' — nada será criado')) : '⌛ vou procurar a esfera nessa área ao "Gerar de novo"'}</span>
    <label title="só marque se NÃO existe esfera na imagem aqui e você quer que ele crie uma"><input type="checkbox" data-k="criar_se_nao_achar" ${el.criar_se_nao_achar ? 'checked' : ''}> se não achar, crie</label>
    ${el.recorte_info ? `<br><span title="recorte que vai andar: halo ${el.recorte_info.halo}× o raio, nível de precisão ${el.recorte_info.nivel}">✂ recorte nível ${el.recorte_info.nivel}</span> <button data-a="recorte_ruim" title="o recorte (ou o lugar onde ela estava) ainda não ficou bom: ele refaz com mais precisão e aprende esse nível para as próximas esferas">🔁 ainda não ficou bom</button>` : ''}
    <label title="como a esfera aparece no site">aparência <select data-k="aparencia">${Object.entries({auto:'automático (a que anda vira esfera limpa)', limpa:'esfera 3D limpa (só a esfera, sem recorte em volta)', copia:'cópia exata da imagem (recorte)', '3d':'refazer em 3D'}).map(([k, n]) => `<option value="${k}" ${(el.aparencia || 'auto') === k ? 'selected' : ''}>${n}</option>`).join('')}</select></label>` : ''}
    <br>${cam ? `<span title="esta esfera anda no percurso ${cam.id}">🔗 percurso <b>${cam.id}</b></span>
      <label title="onde ela começa no caminho: auto = onde ela está desenhada na imagem">fase <select data-k="fase_modo"><option value="auto" ${(el.percurso_fase ?? 'auto') === 'auto' ? 'selected' : ''}>onde está na imagem</option><option value="num" ${(el.percurso_fase ?? 'auto') !== 'auto' ? 'selected' : ''}>escolher %</option></select></label>
      ${(el.percurso_fase ?? 'auto') !== 'auto' ? `<input type="number" data-k="fase_num" min="0" max="100" step="1" value="${Math.round((+el.percurso_fase || 0) * 100)}" style="width:52px">%` : ''}
      <button data-a="vercam" title="abrir as configurações do percurso">⚙ percurso</button><button data-a="desvincular" title="esta esfera deixa de andar no percurso">⛓ desvincular</button>
      <label title="por padrão ela passa POR TRÁS dos botões, textos e das outras esferas que estiverem no caminho"><input type="checkbox" data-k="percurso_na_frente" ${el.percurso_na_frente ? 'checked' : ''}> passar NA FRENTE dos botões e objetos</label>`
    : `<button data-a="vincular" title="liga esta esfera (e as outras selecionadas com Shift) a um percurso que já existe: depois clique na linha do percurso">🔗 vincular a um percurso</button>`}
    <button data-a="orbita" title="cria um caminho em volta desta esfera (centro de gravidade): as esferas menores selecionadas com Shift já entram nele. A parte de trás passa por trás dela.">🪐 criar órbita em volta dela</button>` : '';
  const podeContorno = ['paleta', 'botao', 'botao_icone', 'area', 'manter', 'cartao', 'painel', 'info', 'campo', 'nuvem'].includes(el.tipo);
  const extraContorno = podeContorno ? (editandoContorno === el ? `<button data-a="cont_ok" title="terminar de editar o contorno">✓ pronto (contorno)</button><button data-a="cont_ret" title="volta para o retângulo">▭ retângulo</button>`
    : `<button data-a="cont" title="deixa a marcação com QUALQUER formato: arraste os nós; duplo clique cria/apaga nó">✏ contorno livre${(el.contorno || []).length >= 3 ? ' •' : ''}</button>`) : '';
  // (15/11) objeto que veio do "Separar objetos": ensinar a separação corrigida
  const extraSeparar = el.separado_de ? `<br><span class="estado-esf">✂ separado no grupo ${el.separado_de} (${elsAt().filter(q => q.separado_de === el.separado_de && !q.ignorar).length} objeto(s))</span><br><button data-a="sep_ensinar" title="depois de corrigir (apagar, mover, marcar com Área o que faltou), guarda como o certo e o programa aprende para as próximas">🎓 ensinar esta separação</button><button data-a="sep_todos" title="seleciona todos os objetos deste grupo (para mover, vincular, dar efeito)">⬚ selecionar o grupo</button>` : '';
  const extraBotao = (el.tipo === 'botao' || el.tipo === 'botao_icone') ? `<label title="mantém o desenho, o texto e o brilho do botão exatamente como na imagem; desmarque para refazer em CSS"><input type="checkbox" data-k="manter_desenho" ${el.manter_desenho !== false ? 'checked' : ''}> manter desenho/texto</label>` : '';
  if (el.tipo === 'efeito') return painelEfeito(el);
  // (10/11) estrela pulsando e nuvem feita pelo programa
  const es = el.tipo === 'estrela' ? (el.estrela = el.estrela || {}) : null, ng = el.tipo === 'nuvem_gerada' ? (el.nuvem = el.nuvem || {}) : null;
  const rgE = (k, n, a, b, st, d, un, t) => `<label title="${t || ''}">${n} <input type="range" data-es="${k}" min="${a}" max="${b}" step="${st}" value="${es[k] ?? d}" style="width:80px"><span>${es[k] ?? d}${un}</span></label>`;
  const extraEstrela = es ? `<br><span class="estado-esf">✦ estrela: pulsa com o próprio raio de luz</span><br>
    ${rgE('amplitude', 'tamanho do pulso', 0, 10, .5, 5, '', 'quanto a luz e os raios crescem a cada pulso')}
    ${rgE('periodo', 'tempo de um pulso', .4, 8, .1, 2.4, 's', 'menor = pisca mais rápido (frequência maior)')}
    ${rgE('intensidade', 'força da luz', 1, 10, .5, 6, '', '')}
    <label title="como é a piscada">forma <select data-es="forma">${Object.entries({pulso: 'pulso (acende rápido, apaga devagar)', suave: 'suave (respira)', batida: 'batida dupla', cintilar: 'cintilar (irregular)'}).map(([k, n]) => `<option value="${k}" ${(es.forma || 'pulso') === k ? 'selected' : ''}>${n}</option>`).join('')}</select></label>
    <label title="quando começa: aleatória = cada estrela num momento; junto = todas ao mesmo tempo">fase <select data-es="fase">${Object.entries({aleatoria: 'aleatória', 0: 'junto (0%)', .25: '25%', .5: '50%', .75: '75%'}).map(([k, n]) => `<option value="${k}" ${String(es.fase ?? 'aleatoria') === k ? 'selected' : ''}>${n}</option>`).join('')}</select></label>
    <label title="refaz cada raio de luz da estrela como um feixe que estica e volta"><input type="checkbox" data-es="raios" ${es.raios !== false ? 'checked' : ''}> feixes nos raios</label>
    <label title="cor dos feixes (automática = a cor do núcleo da estrela)"><input type="checkbox" data-es="cor_auto" ${!es.cor || es.cor === 'auto' ? 'checked' : ''}> cor automática</label>${es.cor && es.cor !== 'auto' ? `<input type="color" data-es="cor" value="${es.cor}">` : ''}
    <br><button data-a="es_todas" title="todas as estrelas marcadas ficam com este pulso">aplicar a todas as estrelas</button><button data-a="es_freq" title="cada estrela ganha um tempo de pulso diferente (±40%) e fase aleatória">🎲 frequências diferentes</button><button data-a="es_copiar" title="as próximas estrelas marcadas já nascem com este pulso">usar nas próximas</button>` : '';
  // (10/11 21:28) astros: planeta com luz de "nascer do Sol" e galáxia (atividade / luz girando nos braços)
  const ehPlaneta = el.tipo === 'planeta' || (el.tipo === 'esfera' && (el.planeta || /planeta/i.test(el.texto || '')));
  const axK = ehPlaneta ? 'pl_fx' : (el.tipo === 'galaxia' ? 'galaxia' : null), ax = axK ? (el[axK] = el[axK] || {}) : null;
  const rgA = (k, n, a, b, st, d, un, t) => `<label title="${t || ''}">${n} <input type="range" data-ax="${k}" min="${a}" max="${b}" step="${st}" value="${ax[k] ?? d}" style="width:80px"><span>${ax[k] ?? d}${un}</span></label>`;
  const selA = (k, op, d, n, t) => `<label title="${t || ''}">${n} <select data-ax="${k}">${Object.entries(op).map(([v, tt]) => `<option value="${v}" ${String(ax[k] ?? d) === v ? 'selected' : ''}>${tt}</option>`).join('')}</select></label>`;
  const extraAstro = !ax ? '' : ehPlaneta ? `<br><span class="estado-esf">🪐 planeta: fica a imagem real; a luz vai por cima</span><br>
    ${selA('efeito', {nenhum: 'nenhum', nascer_sol: '🌅 nascer do Sol (lado aceso pulsa de leve)'}, 'nenhum', 'luz', 'o lado iluminado do planeta respira devagar, como Sol batendo e refletindo (mais sutil que as estrelas)')}
    ${ax.efeito && ax.efeito !== 'nenhum' ? rgA('intensidade', 'força', 1, 10, .5, 5, '', '') + rgA('periodo', 'tempo', 3, 16, .5, 7, 's', 'quanto mais tempo, mais calmo') : ''}
    <br>${selA('luzinhas', {nenhuma: 'nenhuma', poucas: '✦ poucas', medias: '✦✦ médias', muitas: '✦✦✦ muitas'}, 'nenhuma', '✨ luzinhas piscando', 'mini piscadas de luz em lugares aleatórios, SÓ dentro do planeta (a parte que aparece: fora da imagem e atrás de nuvem/botão não pisca)')}
    ${(ax.luzinhas || 'nenhuma') !== 'nenhuma' ? selA('luzinhas_onde', {escuro: 'no lado escuro (cidades)', todo: 'no planeta todo'}, 'escuro', 'onde') : ''}`
    : `<br><span class="estado-esf">🌌 galáxia: a imagem continua nítida; a luz dela ganha vida por cima</span><br>
    ${selA('modo', {distante: 'distante: partes acendem alternando (atividade)', proxima: 'próxima: luz girando nos braços + miolo respira + cintilar'}, 'distante', 'jeito')}
    ${rgA('intensidade', 'força', 1, 10, .5, 5, '', 'bem sutil = 2 a 4')}
    ${rgA('periodo', 'tempo', 3, 20, .5, 9, 's', 'tempo de uma volta das partes (distante) ou da respiração do miolo (próxima)')}
    ${(ax.modo || 'distante') === 'distante' ? rgA('partes', 'partes', 2, 6, 1, 3, '', 'em quantas partes a luz se divide (o miolo é uma delas)')
      : rgA('giro', 'volta da luz', 10, 120, 5, 40, 's', 'tempo da faixa de luz dar uma volta nos braços') + `<label><input type="checkbox" data-ax="cintilar" ${ax.cintilar !== false ? 'checked' : ''}> pontinhos cintilando</label>`}`;
  // (10/11 21:25) anti-borrão e vento
  const nt = el.tipo === 'nitido' ? (el.nitido = el.nitido || {}) : null, vt = el.tipo === 'vento' ? (el.vento = el.vento || {}) : null;
  const extraSumir = el.tipo === 'sumir' ? `<br><span class="estado-esf">🪄 pincel mágico: ${(el.tracos || []).length} traço(s) — o que está pintado SOME no site e o lugar é refeito com a textura em volta</span><br>
    <label title="grossura do pincel (teclas [ e ])">pincel <input type="range" data-nt="raio" min="0.0005" max="0.08" step="0.0005" value="${el.raio || raioNit}" style="width:80px"></label>
    <label title="ponta do pincel em pixels da imagem (1 = bem fininho, para detalhes; com zoom fica mais fácil acertar)"><input type="number" data-nt="raio_px" min="1" max="200" step="1" value="${Math.max(1, Math.round((el.raio || raioNit) * larguraImg()))}" style="width:56px"> px</label>
    <button data-a="nt_desfazer" title="tira o último traço">↶ último traço</button> <span style="opacity:.7">(com este selecionado, pintar soma traços nele)</span>
    <br><label title="ligado: se a pincelada passar por boa parte de um objeto (planeta, esfera, estrela ou outra coisa destacada do fundo), ele some INTEIRO, mesmo a parte que o pincel não pegou"><input type="checkbox" data-k="sumir_inteiro" ${el.inteiro !== false ? 'checked' : ''}> apagar o objeto inteiro (não só o risco)</label>` : '';
  // (12/11) componente de site: os campos vêm do catálogo (web/componentes.json)
  const cpT = el.tipo === 'componente' && CAT_COMP ? CAT_COMP.tipos[(el.comp || {}).tipo] : null, cp = cpT ? el.comp : null;
  const cpCampo = ([k, n, tp, d, op]) => { const v = cp[k] ?? d;
    if (tp === 'area') return `<label style="display:block">${n}<br><textarea data-cp="${k}" rows="3" style="width:100%;min-width:300px">${String(v).replace(/</g, '&lt;')}</textarea></label>`;
    if (tp === 'sel') return `<label>${n} <select data-cp="${k}">${Object.entries(op).map(([a, b]) => `<option value="${a}" ${String(v) === a ? 'selected' : ''}>${b}</option>`).join('')}</select></label>`;
    if (tp === 'chk') return `<label><input type="checkbox" data-cp="${k}" ${v ? 'checked' : ''}> ${n}</label>`;
    if (tp === 'num') return `<label>${n} <input type="number" data-cp="${k}" value="${v}" style="width:64px"></label>`;
    if (tp === 'cor') return `<label>${n} <input type="color" data-cp="${k}" value="${v}"></label>`;
    return `<label>${n} <input type="text" data-cp="${k}" value="${String(v).replace(/"/g, '&quot;')}" style="width:180px"></label>`; };
  const extraComp = cpT ? `<br><span class="estado-esf">🧩 ${cpT.nome}: ${cpT.desc}</span><br>${cpT.campos.map(cpCampo).join(' ')}
    <br>${cpCampo(['entrada', 'entrada (ao rolar até ele)', 'sel', 'subir', CAT_COMP.entrada])} ${cpCampo(['reacao', 'reação (mouse/clique)', 'sel', 'levantar', CAT_COMP.reacoes])}
    ${cpCampo(['cor1', 'cor 1', 'cor', '#b48aff'])} ${cpCampo(['cor2', 'cor 2', 'cor', '#5ee0ff'])} <label title="tamanho do texto">letra <input type="range" data-cp="escala" min=".5" max="2.5" step=".05" value="${cp.escala || 1}" style="width:70px"></label>
    ${cp.tipo === 'janelas' ? '<br><button data-a="cp_paginas" title="uma janela para cada página do projeto (cada uma mostra a página e leva para ela)">📑 usar as páginas do projeto</button>' : ''}
    ${(cpT.compat || []).length ? `<br><span style="color:#ffd84d" title="o site continua funcionando nos outros navegadores; só esse recurso muda">⚠ navegadores: ${cpT.compat.join('; ')}</span>` : ''}` : '';
  const pl = el.tipo === 'paleta' ? (el.paleta = el.paleta || {}) : null;
  const selP = (k, op, d, n) => `<label>${n} <select data-pl="${k}">${Object.entries(op).map(([a, b]) => `<option value="${a}" ${String(pl[k] ?? d) === a ? 'selected' : ''}>${b}</option>`).join('')}</select></label>`;
  const rgP = (k, n, a, b, st, d) => `<label>${n} <input type="range" data-pl="${k}" min="${a}" max="${b}" step="${st}" value="${pl[k] ?? d}" style="width:70px"><span>${pl[k] ?? d}</span></label>`;
  const extraPal = pl ? `<br><span class="estado-esf">🎨 paleta desta área (cada área tem a sua)</span><br>
    ${selP('fonte', {preset: 'paleta pronta', imagem: 'de uma imagem de referência', cor: 'de uma cor', fundo: 'harmonizar com o resto da imagem', motriz: 'MOTRIZ: cores ou perfil autorizado'}, 'preset', 'cores')}
    ${(pl.fonte || 'preset') === 'preset' ? selP('preset', {neon: 'neon', por_do_sol: 'pôr do sol', oceano: 'oceano', floresta: 'floresta', pastel: 'pastel', fogo: 'fogo', gelo: 'gelo', ouro: 'ouro', galaxia: 'galáxia', retro: 'retrô', mono_frio: 'monocromático frio', mono_quente: 'monocromático quente'}, 'neon', 'paleta') : ''}
    ${pl.fonte === 'cor' ? `<input type="color" data-pl="cor" value="${pl.cor || '#ff5ad1'}">` : ''}
    ${pl.fonte === 'imagem' ? `<label class="botao-arq" style="cursor:pointer">📥 imagem de referência${pl.img ? ' •' : ''}<input type="file" accept="image/*" data-a="pl_ref" style="display:none"></label>` : ''}
    ${pl.fonte === 'motriz' ? `<br><label>cores RGB hex <input type="text" maxlength="240" data-pl="motriz_cores" value="${String(pl.motriz_cores || '#123456 #F0B323 #FFFFFF').replace(/[^#0-9a-fA-F ,;]/g,'')}" style="width:240px"></label><br><label class="botao-arq">Perfil MOTRIZ JSON (opcional)${pl.motriz_perfil ? ' • carregado' : ''}<input type="file" accept=".json,application/json" data-a="pl_motriz_perfil" style="display:none"></label>${pl.motriz_perfil ? '<button data-a="pl_motriz_limpar">Limpar perfil</button>' : ''}<small>Perfil protegido: preserva pixels RGB exatamente iguais aos tokens cromáticos bloqueados; não é garantia de marca no resultado.</small>` : ''}
    ${rgP('forca', 'força', 0, 10, 1, 7)} ${selP('onde', {objetos: 'só nos objetos da área', tudo: 'na área inteira'}, 'objetos', 'onde')}
    <br>${selP('padrao', {nenhum: 'sem padrão', listras: 'listras', diagonal: 'diagonais', pontos: 'pontos', circulos: 'círculos', xadrez: 'xadrez', grade: 'grade', hexagonos: 'hexágonos', ondas: 'ondas', ruido: 'textura (ruído)'}, 'nenhum', 'padrão')}
    ${(pl.padrao || 'nenhum') !== 'nenhum' ? rgP('padrao_forca', 'força', 0, 10, 1, 4) + rgP('padrao_tam', 'tamanho', 4, 60, 1, 14) + rgP('padrao_ang', 'ângulo', 0, 180, 5, 0) + `<input type="color" data-pl="padrao_cor" value="${pl.padrao_cor || '#ffffff'}" title="cor do padrão">` : ''}
    <button data-a="pl_previa" title="mostra como a área fica, antes de gerar">👁 prévia</button>${el._previa ? '<button data-a="pl_tirar_previa">✕ prévia</button>' : ''}` : '';
  const tfE = el.tipo === 'tirar_fundo';
  const extraTF = tfE ? `<br><span class="estado-esf">✂ tirar fundo: ${(el.tracos || []).length} traço(s) — VERDE fica, APAGADO sai (a seleção é refeita a cada traço)</span><br>
    <button data-a="tf_manter" style="${tfModo === '+' ? 'background:#1f6b3a;color:#fff' : ''}" title="o que você pintar FICA (tecla X troca)">🟩 manter</button><button data-a="tf_remover" style="${tfModo === '-' ? 'background:#7a2323;color:#fff' : ''}" title="o que você pintar SAI (tecla X troca; Alt + pintar também)">🟥 remover</button>
    <label title="ponta do marca-texto (teclas [ e ])">ponta <input type="range" data-nt="raio" min="0.0005" max="0.08" step="0.0005" value="${raioNit}" style="width:80px"></label>
    <label title="ponta em pixels da imagem (1 = bem fininho; com zoom fica mais fácil)"><input type="number" data-nt="raio_px" min="1" max="200" step="1" value="${Math.max(1, Math.round(raioNit * larguraImg()))}" style="width:56px"> px</label>
    <button data-a="tf_desfazer" title="tira o último traço">↶ último traço</button><button data-a="tf_ver" title="alternar entre ver as marcas (verde/apagado) e ver como fica">${tfVer === 'resultado' ? '🖍 ver marcas' : '👁 ver resultado'}</button>
    <br><label>fundo novo <select data-tf="novo">${Object.entries({importado: 'imagem importada', borrado: 'o mesmo, borrado', escuro: 'o mesmo, escuro', cor: 'cor lisa', gradiente: 'degradê'}).map(([v, t]) => `<option value="${v}" ${(el.novo || 'borrado') === v ? 'selected' : ''}>${t}</option>`).join('')}</select></label>
    <label class="botao-arq" style="cursor:pointer" title="imagem que vira o fundo novo">📥 importar fundo${el.fundo_img ? ' •' : ''}<input type="file" accept="image/*" data-a="tf_fundo" style="display:none"></label>
    <input type="color" data-tf="cor" value="${el.cor || '#101830'}" title="cor (lisa / começo do degradê)"><input type="color" data-tf="cor2" value="${el.cor2 || '#3a1060'}" title="fim do degradê">
    <br><label title="FUNDO INTELIGENTE: as cores do fundo novo iluminam a borda dos objetos e puxam um pouco o tom deles (parece que estão no mesmo lugar)">fundo inteligente <input type="range" data-tf="inteligente" min="0" max="10" step="1" value="${el.inteligente || 0}" style="width:70px"><span>${el.inteligente || 0}</span></label>
    <label title="o brilho que os objetos tinham em volta vem junto para o fundo novo"><input type="checkbox" data-tf="brilho_volta" ${el.brilho_volta !== false ? 'checked' : ''}> levar o brilho em volta</label>
    <br><label class="botao-arq" style="cursor:pointer" title="passa as cores de uma imagem de referência para os objetos que ficam">🎨 paleta de uma imagem${el.paleta ? ' •' : ''}<input type="file" accept="image/*" data-a="tf_paleta" style="display:none"></label>
    ${el.paleta ? `<label title="quanto das cores da referência entra">força <input type="range" data-tf="paleta_forca" min="0" max="10" step="1" value="${el.paleta_forca ?? 7}" style="width:70px"><span>${el.paleta_forca ?? 7}</span></label><button data-a="tf_sem_paleta">✕ paleta</button>` : ''}` : '';
  const extraNitido = nt ? `<br><span class="estado-esf">🖍 anti-borrão: ${(el.tracos || []).length} traço(s) — o que está pintado volta nítido, por cima</span><br>
    <label title="grossura do pincel (teclas [ e ])">pincel <input type="range" data-nt="raio" min="0.0005" max="0.08" step="0.0005" value="${el.raio || raioNit}" style="width:80px"></label>
    <label title="ponta do pincel em pixels da imagem (1 = bem fininho, para detalhes; com zoom fica mais fácil acertar)"><input type="number" data-nt="raio_px" min="1" max="200" step="1" value="${Math.max(1, Math.round((el.raio || raioNit) * larguraImg()))}" style="width:56px"> px</label>
    <label title="quanto do fundo em volta ele tira (mais = recorte mais justo no desenho)">recorte justo <input type="range" data-nt="forca" min="1" max="10" step="1" value="${nt.forca ?? 5}" style="width:70px"><span>${nt.forca ?? 5}</span></label>
    <label title="deixar o desenho um pouco mais nítido que a imagem (realce de borda)">realçar <input type="range" data-nt="realce" min="0" max="10" step="1" value="${nt.realce ?? 3}" style="width:70px"><span>${nt.realce ?? 3}</span></label>
    <button data-a="nt_desfazer" title="tira o último traço">↶ último traço</button> <span style="opacity:.7">(com este selecionado, pintar soma traços nele)</span>` : '';
  const selV = (k, op, d, n) => `<label>${n} <select data-vt="${k}">${Object.entries(op).map(([v, t]) => `<option value="${v}" ${String(vt[k] ?? d) === v ? 'selected' : ''}>${t}</option>`).join('')}</select></label>`;
  const rgV = (k, n, a, b, st, d, un, t) => `<label title="${t || ''}">${n} <input type="range" data-vt="${k}" min="${a}" max="${b}" step="${st}" value="${vt[k] ?? d}" style="width:76px"><span>${vt[k] ?? d}${un}</span></label>`;
  const extraVento = vt ? `<br><span class="estado-esf">🌬 vento no site (por cima, não mexe na imagem)</span><br>
    ${selV('tipo', {normal: 'normal (fios de ar)', cosmico: 'cósmico 3D (poeira vindo de longe)', rajada: 'rajadas (vai e volta)', espiral: 'redemoinho leve', eterea: '🌫 Brisa Etérea do Horizonte (fitas suaves, discreta)', nevoa: '🪶 Névoa de Seda Astral (véus largos, bem suave)', espirais: '🌀 Correntes Espirais Luminosas (filamentos + redemoinhos)', asas: '🪽 Asas de Vento Cósmico (abre do centro de baixo em V)', brisa: '🍃 brisa sutil (uma ou outra poeira/folha vindo de longe)', magico: '✨ mágico 3D (purpurina em massa)', replica: '🧬 RÉPLICA de uma imagem com vento (fica igual à do GPT)', pincel: '🖌 ESTILO das imagens, animado no SEU percurso (astral · purpurina · colorido · prisma)'}, 'normal', 'tipo')}
    ${vt.tipo === 'pincel' ? `<br><b>🖌 Estilo do vento</b> (tirado das 4 imagens de referência, com as fitas de verdade delas)<br>
      ${selV('estilo', {astral: '🌙 astral suave (brisa de luz)', purpurina: '✨ purpurina + linhas brancas', colorido: '🌈 linhas coloridas', prisma: '🔮 auras de prisma'}, 'astral', 'estilo')}
      ${selV('curva', {auto: 'automático: faz as curvas do estilo (uma reta já basta)', reta: 'seguir exatamente o meu traço', forte: 'curvas mais fortes'}, 'auto', 'curvas')}
      ${selV('cores', {auto: 'automático (cores da própria imagem do estilo)', paleta: 'paleta de cores deste site', cor: 'uma cor que eu escolho (abaixo)'}, 'auto', 'cores')}
      <br><b>🔭 profundidade</b> <label title="o começo do caminho fica LONGE (fita pequena, junta e mais apagada) e vai crescendo até a ponta (perto)"><input type="checkbox" data-vt="prof" ${vt.prof !== false ? 'checked' : ''}> vem de longe (3D)</label>
      ${rgV('longe', 'distância', 1, 10, 1, 6, '', '1 = quase do mesmo tamanho; 10 = nasce bem lá no fundo, minúsculo, e chega enorme na ponta')}
      ${rgV('tempo', 'tempo da onda', 0, 20, .5, 0, 's', 'quanto uma onda leva do começo até a ponta; 0 = automático (pela força)')}
      <button data-a="vt_inverter" title="troca o começo (longe) pela ponta (perto)">⇄ inverter começo/ponta</button>
      <br><span style="opacity:.75">${el.percurso_id ? '● bolinha = onde nasce (longe) · ▶ seta = a ponta (perto) · para mudar o desenho do caminho, clique na linha dele e arraste os nós' : 'sem caminho: ele sobe do meio de baixo para os lados · use a ferramenta Vento para DESENHAR o caminho'} · quantidade = fitas no feixe · espalhar = largura do feixe</span><br>` : rgV('direcao', 'direção', -180, 180, 5, 0, '°', '0 = para a direita, 90 = para baixo, -90 = para cima, 180 = para a esquerda (no cósmico: para onde a poeira vai)')}
    ${rgV('lento', 'tempo da animação', 0.5, 12, 0.25, 1, '×', '1 = normal · 2 = leva o dobro do tempo (mais suave e delicado) · 6 = brisa bem lenta · 12 = quase parando · 0,5 = mais rápido. Não muda a força, só o tempo.')}
    ${rgV('variacao', 'brisa alternada', 0, 10, 0.5, 0, '', '0 = velocidade sempre igual · 4 a 6 = sopra, acalma e volta (natural) · 10 = bem irregular, quase para e depois vem de novo. Nunca repete certinho.')}
    ${rgV('forca', 'força', 0.1, 10, 0.1, 5, '', 'velocidade e comprimento dos fios (pode ir abaixo de 1: 0,5 / 0,2 / 0,1 = bem fraquinho)')}
    ${rgV('quantidade', 'quantidade', 1, 10, 1, 5, '', '1 = bem espaçado (uma ou outra), 10 = muitas')}
    ${rgV('opacidade', 'visível', 1, 10, 1, 4, '', 'bem sutil = 2 a 4')}
    ${rgV('largura', 'espalhar', 1, 10, 1, 5, '', 'largura da faixa de vento em volta do caminho (na brisa: quanto ela abre ao chegar perto)')}
    ${vt.tipo === 'brisa' ? rgV('folhas', 'folhas', 0, 10, 1, 1, '', 'quantas folhas no ar (0 = só poeira, 1 = uma ou outra)') : ''}
    ${vt.tipo === 'pincel' ? '' : selV('ritmo', {suave: 'acelera no começo e depois vem suave', constante: 'velocidade constante'}, 'suave', 'ritmo')}
    <label ${vt.tipo === 'pincel' ? 'hidden' : ''} title="profundidade pelo caminho: começa pequeno e junto (longe) e chega grande e aberto (perto, na cara de quem olha)"><input type="checkbox" data-vt="prof" ${(vt.prof ?? (vt.tipo === 'brisa' || (el.percurso_id && !((window.atual?.analise?.elementos || []).find(q => q.id === el.percurso_id) || {}).fechado))) ? 'checked' : ''}> vem de longe (3D)</label>
    <br><span style="opacity:.75">${el.percurso_id ? '↪ seguindo o percurso ' + el.percurso_id + ' — o começo do caminho é o "longe"' : 'dica: desenhe o caminho do vento com ↗ novo percurso (comece onde ele nasce, longe)'}</span>
    ${vt.tipo === 'replica' ? `<br><b>🧬 Réplica:</b> mande a MESMA imagem com o vento desenhado (do GPT). Ele separa o vento, deixa igual e anima pelas fitas.
      <label class="botao-arq" style="cursor:pointer">📥 escolher a imagem com vento<input type="file" accept="image/*" data-a="vt_ref" style="display:none"></label>
      ${vt.ref ? `<span class="estado-esf">✔ ${vt.ref}${el.replica_info ? ' · alinhou ' + Math.round((el.replica_info.alinhamento || 0) * 100) + '% · vento em ' + Math.round((el.replica_info.area || 0) * 100) + '% da tela' : ''}</span>` : '<span style="opacity:.75">(ainda sem imagem)</span>'}
      <br><span style="opacity:.75">força = velocidade dos pulsos · visível = força dos pulsos · espalhar = ondulação · quantidade = purpurina piscando (com "reduzir movimento" do sistema fica parado, idêntico)</span><br>` : ''}
    <label title="cor base do vento">cor <input type="color" data-vt="cor" value="${vt.cor || '#dfefff'}"></label>
    <label title="cada fio ganha um tom levemente diferente (em volta da cor base)"><input type="checkbox" data-vt="tons" ${vt.tons !== false ? 'checked' : ''}> tons leves</label>` : '';
  const rgN = (k, n, a, b, st, d, t) => `<label title="${t || ''}">${n} <input type="range" data-ng="${k}" min="${a}" max="${b}" step="${st}" value="${ng[k] ?? d}" style="width:80px"><span>${ng[k] ?? d}</span></label>`;
  const selN = (k, op, d, n) => `<label>${n} <select data-ng="${k}">${Object.entries(op).map(([v, t]) => `<option value="${v}" ${String(ng[k] ?? d) === v ? 'selected' : ''}>${t}</option>`).join('')}</select></label>`;
  const extraNuvemG = ng ? `<br><span class="estado-esf">☁ nuvem feita pelo programa (aparece por cima do fundo)</span><br>
    ${selN('tom', {claro: 'clara (pêssego/rosa)', escuro: 'escura (violeta)', misto: 'mista (clara em cima, escura embaixo)', branco: 'branca', tempestade: 'tempestade (cinza)', por_do_sol: 'pôr do sol'}, 'claro', 'tom')}
    ${selN('forma', {cumulo: 'cúmulo (domo)', torre: 'torre (alta)', faixa: 'faixa (comprida)', monte: 'banco subindo de baixo', bolinhas: 'bolinhas soltas'}, 'cumulo', 'formato')}
    ${rgN('detalhe', 'detalhe', 1, 10, 1, 6, '1 = simples e lisa, 10 = muito detalhada (couve-flor)')}
    ${rgN('luz', 'luz vem de', -180, 0, 5, -60, '-90 = de cima, -150 = da esquerda, -30 = da direita')}
    ${rgN('suavidade', 'borda macia', 1, 10, 1, 5, '')}
    ${rgN('brilho_borda', 'brilho na borda', 0, 10, 1, 5, '')}
    ${selN('mover', {deriva: 'deriva devagar', respirar: 'respira', parado: 'parada'}, 'deriva', 'no site')}
    ${rgN('velocidade', 'velocidade', 1, 10, 1, 5, '')}
    <br><button data-a="ng_sortear" title="mesmo estilo, outra nuvem">🎲 outra nuvem</button><button data-a="ng_baixar" title="baixar esta nuvem como PNG transparente para usar em qualquer site">⬇ PNG</button><button data-a="ng_copiar" title="as próximas nuvens feitas usam este jeito">usar nas próximas</button>` : '';
  // (17/11, doug) painel dos efeitos de tela, com prévia animada pequena do jeito escolhido
  const fxT = el.tipo === 'pulso_raio' ? (el.raio = el.raio || {}) : el.tipo === 'aneis' ? (el.aneis = el.aneis || {}) : el.tipo === 'plasma' ? (el.plasma = el.plasma || {}) : null;
  const sF = (k, op, d, n, t) => `<label title="${t || ''}">${n} <select data-fxt="${k}">${Object.entries(op).map(([v, tt]) => `<option value="${v}" ${String(fxT[k] ?? d) === v ? 'selected' : ''}>${tt}</option>`).join('')}</select></label>`;
  const rF = (k, n, a, b, st, d, un, t) => `<label title="${t || ''}">${n} <input type="range" data-fxt="${k}" data-un="${un}" min="${a}" max="${b}" step="${st}" value="${fxT[k] ?? d}" style="width:76px"><span>${fxT[k] ?? d}${un}</span></label>`;
  const cF = (k, d, n) => `<label>${n} <input type="color" data-fxt="${k}" value="${/^#[0-9a-f]{6}$/i.test(fxT[k] || '') ? fxT[k] : d}"></label>`;
  const extraFxTela = !fxT ? '' : `<br><span class="estado-esf">${el.tipo === 'pulso_raio' ? '⚡ raio de pulso' : el.tipo === 'aneis' ? '◎ anéis de luz' : '🟣 pulso de plasma'} (por cima, só no site)</span>
    <canvas class="fxt-previa" width="150" height="70" title="prévia do jeito escolhido" style="display:block;margin:6px 0;border-radius:8px;background:#0d0b22;border:1px solid #ffffff22"></canvas>
    ${el.tipo === 'pulso_raio' ? `${sF('fonte', {imagem: 'acender o raio da própria imagem (escaneado)', zero: 'criar do zero (feixe novo)'}, 'imagem', 'fonte', 'imagem: o pulso acende o raio que já está desenhado; zero: desenha um feixe novo na cor escolhida')}
      ${sF('sentido', {sai: 'sai da origem para a ponta', volta: 'volta da ponta para a origem'}, 'sai', 'sentido')}<br>
      ${cF('cor', '#ffffff', 'cor')} ${rF('largura', 'largura', 1, 10, 1, 5, '')} ${rF('forca', 'força', 1, 10, 1, 6, '')}<br>
      ${rF('periodo', 'pulso dura', 0.4, 6, 0.1, 2.5, 's')} ${rF('pausa', 'pausa', 0, 6, 0.1, 0.6, 's')} ${rF('atraso', 'começa depois', 0, 5, 0.1, 0, 's', 'para vários raios não pulsarem juntos')}<br>
      ${rF('feixes', 'feixes', 1, 12, 1, 1, '', 'vários feixes em leque em volta da direção')} ${rF('abertura', 'leque', 0, 360, 5, 0, '°', 'ângulo do leque (360 = em volta toda, como estrela)')}
      <br><small style="opacity:.75">Origem e ponta: arraste o item para mover; para mudar a direção ou o tamanho, marque de novo com a ferramenta.</small>`
    : el.tipo === 'aneis' ? `${sF('modo', {pulsar: 'pulsar este anel (sutil, mesmo tom)', ondas: 'ondas (anéis crescem do centro, como água)'}, 'pulsar', 'jeito')}<br>
      ${sF('cor', {auto: 'mesmo tom da imagem' + (el.cor_auto ? ' (' + el.cor_auto + ')' : ''), personalizada: 'outra cor (abaixo)'}, 'auto', 'tom')} ${fxT.cor && fxT.cor !== 'auto' ? cF('cor', '#bfe6ff', '') : ''}<br>
      ${rF('forca', 'força', 1, 10, 1, 4, '')} ${rF('espessura', 'espessura', 1, 10, 1, 4, '')} ${rF('periodo', 'tempo', 1, 10, 0.5, 4, 's')} ${fxT.modo === 'ondas' ? rF('n', 'anéis', 1, 6, 1, 3, '') : ''}`
    : `${cF('cor', '#b46bff', 'cor')} ${rF('tamanho', 'tamanho', 1, 10, 1, 5, '')} ${rF('forca', 'força', 1, 10, 1, 6, '')}<br>
      ${rF('intervalo', 'de quanto em quanto', 0.5, 10, 0.5, 2.5, 's')} ${rF('pulsos', 'pulsos de cada vez', 1, 4, 1, 1, '')}`}`;
  props.innerHTML = `<b>${el.id}</b> <select data-k="tipo">${tipos.map(t => `<option value="${t}" ${t === el.tipo ? 'selected' : ''}>${window.NOMES[t]}</option>`).join('')}</select>
    <input data-k="texto" type="text" placeholder="texto" value="${(el.texto || '').replace(/"/g, '&quot;')}">
    <select data-k="movimento" title="movimento">${Object.entries(MOVS).map(([k, n]) => `<option value="${k}" ${(el.movimento || 'auto') === k ? 'selected' : ''}>${n}</option>`).join('')}</select>
    ${el.sugestao ? `<br><span class="estado-esf" title="ele achou sozinho; aceite para virar sua ou apague (Delete)">✨ achado por ele</span> <button data-a="sug_ok" title="fica como marcação sua">✓ aceitar</button><button data-a="sug_todas" title="apaga TODAS as sugestões deste tipo">✕ apagar todas as sugestões deste tipo</button>` : ''}
    ${extraSeta}${extraEsfera}${extraBotao}${extraContorno}${extraSeparar}${extraEstrela}${extraNuvemG}${extraAstro}${extraNitido}${extraSumir}${extraTF}${extraComp}${extraPal}${extraVento}${extraFxTela}
    ${el.tipo === 'nuvem' ? '<button data-a="raio" title="como os raios desta nuvem funcionam (tamanho, tempo, intervalo, só brilho, ordem)">⚡ raio desta nuvem</button>' : ''}
    <button data-a="fxo" title="efeitos deste objeto: ao passar o mouse, ao clicar, o tempo todo, seguir o mouse, reagir ao site">✨ efeitos${el.fxo && Object.keys(el.fxo).some(k => ['passar','clicar','sempre','mouse','site'].includes(k) && el.fxo[k]) ? ' •' : ''}</button>
    <button data-a="percurso" title="desenhar um percurso NOVO para este item (fica ligado a ele)">${ICONES.percurso} novo percurso</button>
    <button data-a="dup" title="duplicar (Ctrl+D)">⧉</button>${el.percurso_id || multi.size > 1 ? '<button data-a="cp_grupo" title="copia este item JUNTO com o caminho dele (e os outros selecionados com Shift)">⧉ copiar com percurso</button>' : ''}<button data-a="cp_espelho" title="faz uma cópia ESPELHADA do outro lado da imagem (com o caminho, se tiver)">⇋ cópia espelhada</button><button data-a="espelhar" title="vira este item (e o caminho dele) para o outro lado, no mesmo lugar">⇋ espelhar</button><button data-a="frente" title="trazer à frente">⬆</button><button data-a="tras" title="mandar para trás">⬇</button>
    <button data-a="cp_estilo" title="COPIAR ESTILO: guarda os efeitos, movimento, cores, camada e configurações deste item (não a posição nem o texto)">🎨 copiar estilo</button>${window.CIS_ESTILO ? `<button data-a="colar_estilo" title="COLAR ESTILO: aplica o estilo copiado (${window.CIS_ESTILO.de}) neste item e nos outros selecionados com Shift — também em outra página">🖌 colar estilo</button>` : ''}<button data-a="fixar" title="FIXAR: está do jeito que você quer; o CIS não mexe e não move sem querer">${el && el.travado ? '🔒' : '📌'}</button><button data-a="apagar" title="apagar (Delete)">${ICONES.lixeira}</button>
    <label title="em que camada o objeto fica no site: objetos de camada mais alta ficam por cima">camada <select data-k="camada">${Object.entries(CAMADAS).map(([k, n]) => `<option value="${k}" ${String(el.camada || '') === k ? 'selected' : ''}>${n}</option>`).join('')}</select></label>
    ${(() => { const ms = [...multi].map(id => elsAt().find(q => q.id === id)).filter(q => q && q.tipo === 'esfera'); if (el.tipo === 'esfera' && !ms.includes(el)) ms.push(el);
      return ms.length > 1 ? `<br><span class="estado-esf">${ms.length} esferas selecionadas</span> <button data-a="todas_copia" title="todas viram a imagem real delas (cópia exata, com o brilho), sem 3D — mais leve">🖼 converter as ${ms.length} para cópia exata</button><button data-a="todas_3d" title="todas viram esfera 3D refeita">🌐 converter para 3D</button>` : ''; })()}`;
  props.hidden = false;
  ligarOrdem(el);
  const conv = ap => { const ms = [...new Set([...multi].map(id => elsAt().find(q => q.id === id)).filter(q => q && q.tipo === 'esfera').concat(el.tipo === 'esfera' ? [el] : []))];
    guardar(); ms.forEach(q => { q.aparencia = ap; q.editado = true; if (ap === 'copia') { delete q.v3_editado; delete q.v3_sats_editado; } });
    mudou(`${ms.length} esferas → ${ap === 'copia' ? 'cópia exata da imagem (sem 3D)' : 'refeitas em 3D'}.`); painelProps(); };
  props.querySelectorAll('[data-es]').forEach(i => { const k = i.dataset.es;
    i.oninput = () => { if (i.type === 'range') { const sp = i.parentElement.querySelector('span'); if (sp) sp.textContent = i.value + (k === 'periodo' ? 's' : ''); } };
    i.onchange = () => { guardar();
      if (k === 'raios') es.raios = i.checked; else if (k === 'cor_auto') { es.cor = i.checked ? 'auto' : '#fff2c0'; }
      else if (i.type === 'range') es[k] = +i.value; else if (k === 'fase') es.fase = i.value === 'aleatoria' ? 'aleatoria' : +i.value; else es[k] = i.value;
      el.editado = true; mudou(); if (['cor_auto'].includes(k)) painelProps(); }; });
  const estrelas = () => elsAt().filter(q => q.tipo === 'estrela' && !q.ignorar);
  const bE = (k, fn) => { const q = props.querySelector(`[data-a="${k}"]`); if (q) q.onclick = fn; };
  // (17/11, doug: "copiar estilo / colar estilo" entre elementos e entre páginas) o estilo fica guardado no navegador
  bE('cp_estilo', () => { const st = {}; Object.keys(el).forEach(k => { if (!ESTILO_FORA.has(k)) st[k] = JSON.parse(JSON.stringify(el[k])); });
    window.CIS_ESTILO = {de: `${el.id} · ${(window.NOMES || {})[el.tipo] || el.tipo}`, tipo: el.tipo, estilo: st};
    try { localStorage.setItem('cis_estilo_copiado', JSON.stringify(window.CIS_ESTILO)); } catch (e_) {}
    window.aviso(`Estilo de ${el.id} copiado (${Object.keys(st).length} configuração(ões)). Selecione outro item (pode ser em outra página) e clique 🖌 colar estilo.`); painelProps(); });
  bE('colar_estilo', () => { const E = window.CIS_ESTILO; if (!E) return; guardar();
    const alvos = new Set([el, ...[...multi].map(id => elsAt().find(q => q.id === id)).filter(Boolean)]); let n = 0;
    alvos.forEach(q => { if (q.travado) return; Object.entries(E.estilo).forEach(([k, v]) => { if (k === 'tipo' && q.tipo !== v && !confirm(`Trocar o tipo de ${q.id} para ${(window.NOMES || {})[v] || v}?`)) return; q[k] = JSON.parse(JSON.stringify(v)); });
      q.editado = true; q.estilo_de = E.de; n++; });
    mudou(`Estilo de ${E.de} colado em ${n} item(ns). Fixados (🔒) não mudam.`); });
  bE('cont', () => iniciarContorno(el));
  bE('sep_ensinar', () => ensinarSeparacao(el.separado_de));
  bE('sep_todos', () => { const L = elsAt().filter(q => q.separado_de === el.separado_de && !q.ignorar); multi = new Set(L.map(q => q.id)); window.desenhar(); window.aviso(`${L.length} objeto(s) do grupo ${el.separado_de} selecionados (arrastar um leva todos).`); });
  bE('cont_ok', () => { editandoContorno = null; window.desenhar(); painelProps(); mudou('Contorno pronto. No site o objeto fica com esse formato.'); });
  bE('cont_ret', () => { guardar(); delete el.contorno; editandoContorno = null; window.desenhar(); painelProps(); mudou('Voltou para o retângulo.'); });
  bE('sug_ok', () => { guardar(); delete el.sugestao; el.editado = true; window.desenhar(); painelProps(); mudou('Sugestão aceita.'); });
  bE('sug_todas', () => { guardar(); const A = window.atual.analise.elementos, n0 = A.length; for (let k = A.length - 1; k >= 0; k--) if (A[k].sugestao && A[k].tipo === el.tipo) A.splice(k, 1);
    window.selecionado = null; props.hidden = true; if (window.tabela) window.tabela(); window.desenhar(); mudou(`${n0 - A.length} sugestões apagadas.`); });
  bE('recorte_ruim', () => { guardar(); const n = (el.recorte_info ? el.recorte_info.nivel : (el.precisao_recorte || 0)) + 1; el.precisao_recorte = n; el.editado = true;
    fetch('/api/recorte_ruim', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({nivel: n, id: el.id, info: el.recorte_info || {}})}).catch(() => {});
    mudou(`Recorte da ${el.id} vai para o nível ${n}. Gerando de novo…`); const b = document.getElementById('btn-regerar'); if (b && !b.disabled) setTimeout(() => b.click(), 150); });
  bE('es_todas', () => { guardar(); const L = estrelas(); L.forEach(q => { q.estrela = Object.assign({}, es); q.editado = true; }); mudou(`${L.length} estrelas com este pulso.`); });
  bE('es_freq', () => { guardar(); const L = estrelas(), P = +(es.periodo || 2.4); L.forEach(q => { q.estrela = Object.assign({}, q.estrela || es, {periodo: Math.round(P * (0.6 + Math.random() * 0.8) * 10) / 10, fase: 'aleatoria'}); q.editado = true; });
    mudou(`${L.length} estrelas com frequências diferentes (em volta de ${P}s).`); painelProps(); });
  bE('es_copiar', () => { estrelaCopiada = Object.assign({}, es); window.aviso('As próximas estrelas marcadas já nascem com este pulso.'); });
  props.querySelectorAll('[data-nt]').forEach(i => { const k = i.dataset.nt;
    i.oninput = () => { const sp = i.parentElement.querySelector('span'); if (sp) sp.textContent = i.value; if (k === 'raio') { el.raio = +i.value; caixaNitido(el); window.desenhar(); } };
    i.onchange = () => { guardar(); if (k === 'raio' || k === 'raio_px') { el.raio = k === 'raio_px' ? Math.max(1, +i.value || 1) / larguraImg() : +i.value; raioNit = el.raio; try { localStorage.setItem('cis_raio_nitido', raioNit); } catch (e_) {} caixaNitido(el); } else nt[k] = +i.value; el.editado = true; mudou(); }; });
  if (pl) { props.querySelectorAll('[data-pl]').forEach(i => { const k = i.dataset.pl;
      i.oninput = () => { const sp = i.parentElement.querySelector('span'); if (sp && i.type === 'range') sp.textContent = i.value; };
      i.onchange = () => { guardar(); pl[k] = i.type === 'range' ? +i.value : i.value; el.editado = true; mudou(); if (el._previa) plPrevia(el); painelProps(); }; });
    const rf = props.querySelector('[data-a="pl_ref"]'); if (rf) rf.onchange = () => { const f = rf.files && rf.files[0]; if (!f) return; tfEnviarImagem('paleta_' + String(el.id).replace(/[^A-Za-z0-9]/g, ''), f, img => { guardar(); pl.img = img; el.editado = true; mudou(); painelProps(); plPrevia(el); }); };
    const mf = props.querySelector('[data-a="pl_motriz_perfil"]'); if (mf) mf.onchange = async () => { try { const f=mf.files && mf.files[0]; if (!f) return; if (f.size > 64000) throw Error('Perfil acima de 64 KB'); const j=JSON.parse(await f.text()), v=j.resultado || j; if (!v.profile || typeof v.profile_sha256 !== 'string') throw Error('JSON requer profile e profile_sha256'); guardar(); pl.motriz_perfil={profile:v.profile,profile_sha256:v.profile_sha256}; el.editado=true; mudou(); painelProps(); plPrevia(el); } catch(e) { window.aviso(String(e.message || e), true); } };
    bE('pl_motriz_limpar', () => { guardar(); delete pl.motriz_perfil; el.editado=true; mudou(); painelProps(); plPrevia(el); });
    bE('pl_previa', () => plPrevia(el)); bE('pl_tirar_previa', () => { delete el._previa; window.desenhar(); painelProps(); }); }
  if (cp && cp.tipo === 'janelas') bE('cp_paginas', () => { const P = (window.CIS_paginas ? window.CIS_paginas() : []).filter(p => p.id && (!window.atual || p.id !== window.atual.id));
    if (!P.length) return window.aviso('O projeto ainda não tem outras páginas com imagem (crie em "Nova página").', true);
    guardar(); cp.itens = P.map(p => `${p.nome} | ${p.id}`).join('\n'); el.editado = true; mudou(`${P.length} janela(s): uma para cada página do projeto.`); painelProps(); });
  if (cp) props.querySelectorAll('[data-cp]').forEach(i => { const k = i.dataset.cp;
    i.onchange = () => { guardar(); cp[k] = i.type === 'checkbox' ? i.checked : (i.type === 'number' || i.type === 'range') ? +i.value : i.value; el.editado = true; mudou(); }; });
  if (tfE) {
    bE('tf_manter', () => { tfModo = '+'; ferramenta === 'tirarfundo' || usar('tirarfundo'); painelProps(); });
    bE('tf_remover', () => { tfModo = '-'; ferramenta === 'tirarfundo' || usar('tirarfundo'); painelProps(); });
    bE('tf_ver', () => { tfVer = tfVer === 'resultado' ? 'marcas' : 'resultado'; painelProps(); window.desenhar(); });
    bE('tf_desfazer', () => { if (!(el.tracos || []).length) return; guardar(); el.tracos.pop(); el.modos.pop(); el.raios.pop(); if (el.tracos.length) caixaNitido(el); else el.caixa = [0, 0, 0, 0]; mudou(); painelProps(); tfPrevia(el); });
    bE('tf_sem_paleta', () => { guardar(); delete el.paleta; el.editado = true; mudou(); painelProps(); tfPrevia(el); });
    [['tf_fundo', 'tf_fundo', 'fundo_img'], ['tf_paleta', 'paleta_ref', 'paleta']].forEach(([a, nome, campo]) => { const i = props.querySelector(`[data-a="${a}"]`);
      if (i) i.onchange = () => { const f = i.files && i.files[0]; if (!f) return; tfEnviarImagem(nome, f, img => { guardar(); el[campo] = img; if (campo === 'fundo_img') el.novo = 'importado'; el.editado = true; mudou(); painelProps(); tfPrevia(el); }); }; });
    props.querySelectorAll('[data-tf]').forEach(i => { const k = i.dataset.tf;
      i.oninput = () => { const sp = i.parentElement.querySelector('span'); if (sp && i.type === 'range') sp.textContent = i.value; };
      i.onchange = () => { guardar(); el[k] = i.type === 'checkbox' ? i.checked : i.type === 'range' ? +i.value : i.value; el.editado = true; mudou(); tfPrevia(el); }; }); }
  bE('nt_desfazer', () => { if (!(el.tracos || []).length) return; guardar(); el.tracos.pop(); if (!el.tracos.length) { apagar(el); return; } caixaNitido(el); mudou(); painelProps(); });
  bE('vt_inverter', () => { const p = el.percurso_id && elsAt().find(q => q.id === el.percurso_id); if (!p) return window.aviso('Este vento não está ligado a um caminho.', true);
    guardar(); p.pontos.reverse(); p.editado = true; el.editado = true; window.desenhar(); mudou('Começo e ponta trocados: agora ele nasce do outro lado.'); });
  const vtRef = props.querySelector('[data-a="vt_ref"]');
  if (vtRef) vtRef.onchange = () => { const f = vtRef.files && vtRef.files[0]; if (!f) return; const rd = new FileReader();
    rd.onload = () => { window.aviso && window.aviso('Separando o vento da imagem… (alguns segundos)');
      fetch('/api/vento_ref', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({id: window.atual && window.atual.id, el: el.id, dados: rd.result})})
        .then(r => r.json()).then(j => { if (j.erro) { window.aviso && window.aviso(j.erro, true); return; } guardar(); vt.ref = j.ref; el.replica_info = {alinhamento: j.alinhamento, area: j.area}; el.editado = true;
          mudou(j.alinhamento !== undefined ? 'Vento separado: alinhou ' + Math.round(j.alinhamento * 100) + '%, vento em ' + Math.round((j.area || 0) * 100) + '% da tela. Gere o site.' : 'Imagem guardada.'); painelProps(); })
        .catch(() => window.aviso && window.aviso('Não consegui enviar a imagem.', true)); };
    rd.readAsDataURL(f); };
  if (fxT) { props.querySelectorAll('[data-fxt]').forEach(i => { const k = i.dataset.fxt;
      i.oninput = () => { if (i.type === 'range') { const sp = i.parentElement.querySelector('span'); if (sp) sp.textContent = i.value + (i.dataset.un || ''); fxT[k] = +i.value; } };
      i.onchange = () => { guardar(); let v = i.type === 'range' ? +i.value : i.value; if (k === 'cor' && i.tagName === 'SELECT') v = v === 'auto' ? 'auto' : (el.cor_auto || '#bfe6ff');
        fxT[k] = v; el.editado = true; if (el.tipo === 'pulso_raio') try { localStorage.setItem('cis_pulso_ultimo', JSON.stringify(fxT)); } catch (e_) {}
        mudou(); if (i.tagName === 'SELECT') painelProps(); }; });
    const pv = props.querySelector('.fxt-previa'); if (pv) previaFxTela(pv, el); }
  props.querySelectorAll('[data-vt]').forEach(i => { const k = i.dataset.vt;
    i.oninput = () => { if (i.type === 'range') { const sp = i.parentElement.querySelector('span'); if (sp) sp.textContent = i.value + (k === 'direcao' ? '°' : k === 'tempo' ? 's' : k === 'lento' ? '×' : ''); } };
    i.onchange = () => { guardar(); vt[k] = i.type === 'checkbox' ? i.checked : i.type === 'range' ? +i.value : i.value; el.editado = true; mudou(); if (i.tagName === 'SELECT') painelProps();
      if (vt.tipo === 'pincel') try { const { tipo, ...resto } = vt; localStorage.setItem('cis_vento_ultimo', JSON.stringify(resto)); } catch (e_) {} }; });
  props.querySelectorAll('[data-ax]').forEach(i => { const k = i.dataset.ax;
    i.oninput = () => { if (i.type === 'range') { const sp = i.parentElement.querySelector('span'); if (sp) sp.textContent = i.value + (['periodo', 'giro'].includes(k) ? 's' : ''); } };
    i.onchange = () => { guardar(); ax[k] = i.type === 'checkbox' ? i.checked : i.type === 'range' ? +i.value : i.value; el.editado = true; mudou(); if (i.tagName === 'SELECT') painelProps(); }; });
  props.querySelectorAll('[data-ng]').forEach(i => { const k = i.dataset.ng;
    i.oninput = () => { if (i.type === 'range') { const sp = i.parentElement.querySelector('span'); if (sp) sp.textContent = i.value; } };
    i.onchange = () => { guardar(); ng[k] = i.type === 'range' ? +i.value : i.value; el.editado = true; mudou(); }; });
  bE('ng_sortear', () => { guardar(); ng.semente = 1 + Math.floor(Math.random() * 9999); el.editado = true; mudou('Outra nuvem no mesmo estilo.'); });
  bE('ng_baixar', () => { const im = $('#img-orig'), W_ = Math.round(el.caixa[2] * im.naturalWidth), H_ = Math.round(el.caixa[3] * im.naturalHeight);
    const a = document.createElement('a'); a.href = urlNuvem(ng, Math.min(2400, W_ * 2), Math.min(2400, H_ * 2)) + '&baixar=1'; a.download = ''; document.body.appendChild(a); a.click(); a.remove(); });
  bE('ng_copiar', () => { nuvemCopiada = Object.assign({}, ng); delete nuvemCopiada.semente; window.aviso('As próximas nuvens feitas usam este jeito (cada uma sai diferente).'); });
  const btc = props.querySelector('[data-a="todas_copia"]'); if (btc) btc.onclick = () => conv('copia');
  const bt3 = props.querySelector('[data-a="todas_3d"]'); if (bt3) bt3.onclick = () => conv('3d');
  props.querySelectorAll('[data-k]').forEach(i => i.onchange = () => { guardar(); const k = i.dataset.k;
    if (k === 'manter_desenho') el.manter_desenho = i.checked;
    else if (k === 'criar_se_nao_achar') el.criar_se_nao_achar = i.checked;
    else if (k === 'sumir_inteiro') { if (i.checked) delete el.inteiro; else el.inteiro = false; el.editado = true; }
    else if (k === 'percurso_na_frente') { if (i.checked) el.percurso_na_frente = true; else delete el.percurso_na_frente; el.editado = true; }
    else if (k === 'aparencia') el.aparencia = i.value;
    else if (k === 'camada') { if (i.value) el.camada = +i.value; else delete el.camada; el.editado = true; }
    else if (k === 'fase_modo') el.percurso_fase = i.value === 'auto' ? 'auto' : 0;
    else if (k === 'fase_num') el.percurso_fase = Math.max(0, Math.min(100, parseFloat(i.value) || 0)) / 100;
    else if (k === 'tipo') { el.tipo = i.value; el.editado = true;
      if (['esfera', 'planeta', 'estrela', 'particula'].includes(el.tipo) && el.cx === undefined) { const [x_, y_, w_, h_] = el.caixa; el.cx = x_ + w_ / 2; el.cy = y_ + h_ / 2; el.r = Math.min(w_, h_ * aspImg()) / 2; }
      if (el.tipo === 'planeta' || el.tipo === 'imagem') window.aviso(el.tipo === 'planeta' ? 'Planeta: fica como está na imagem e entra no aprendizado (ele aprende a reconhecer planetas).' : 'Imagem: faz parte do desenho (não vira item no site) e entra no aprendizado.'); } else if (k === 'movimento') el.movimento = i.value;
    else if (k === 'espessura' || k === 'velocidade') el[k] = parseFloat(i.value); else if (k === 'cor_seta') el.cor_seta = i.value;
    else { el.texto = i.value; el.editado = true; } mudou(); if (['fase_modo', 'criar_se_nao_achar'].includes(k)) painelProps(); });
  const br = props.querySelector('[data-a="reta"]'); if (br) br.onclick = () => { guardar(); const c = el.curva; c[1] = [(c[0][0] + c[2][0]) / 2, (c[0][1] + c[2][1]) / 2]; mudou(); };
  const bv = props.querySelector('[data-a="v3"]'); if (bv) bv.onclick = () => painelV3(el);
  props.querySelector('[data-a="percurso"]').onclick = () => usar('percurso');
  props.querySelector('[data-a="fxo"]').onclick = () => painelFxo(el);
  const brz = props.querySelector('[data-a="raio"]'); if (brz) brz.onclick = () => painelRaios(el);
  const bvc = props.querySelector('[data-a="vincular"]'); if (bvc) bvc.onclick = () => iniciarVincular();
  const bvr = props.querySelector('[data-a="vercam"]'); if (bvr) bvr.onclick = () => { const c = caminhoPorId(el.percurso_id); if (c) window.selecionar(c); };
  const borb = props.querySelector('[data-a="orbita"]'); if (borb) borb.onclick = () => criarOrbita(el);
  const bdv = props.querySelector('[data-a="desvincular"]'); if (bdv) bdv.onclick = () => { guardar(); delete el.percurso_id; if (el.movimento === 'percurso') el.movimento = 'auto'; mudou(`${el.id} não anda mais no percurso.`); painelProps(); };
  props.querySelector('[data-a="apagar"]').onclick = () => apagar(el);
  { const bf = props.querySelector('[data-a="fixar"]'); if (bf) bf.onclick = () => { guardar(); el.travado = !el.travado; bf.textContent = el.travado ? '🔒' : '📌'; mudou(el.travado ? `${el.id} fixado: o CIS não mexe mais nele e ele não se move sem querer.` : `${el.id} solto: o CIS pode ajustar de novo.`); }; }
  posProps();
}
// (10/11) o painel do item fica SEMPRE dentro do que você está vendo (mesmo com zoom/rolagem): ao lado do item se couber,
// senão encostado na borda visível mais perto dele
// (10/11, Douglas) o painel do item também é SOLTO: arraste pelo ⠿ (ou pelo fundo do painel) e ele fica onde você
// largar, com ou sem zoom; 📌 volta a seguir o item. A posição solta fica lembrada.
let propsSolto = null; try { propsSolto = JSON.parse(localStorage.getItem('cis_props_solto') || 'null'); } catch (e_) {}
const salvarSolto = () => { try { localStorage.setItem('cis_props_solto', JSON.stringify(propsSolto)); } catch (e_) {} };
function aplicarSolto(){ if (propsSolto) { if (props.parentElement !== document.body) document.body.appendChild(props);
    props.classList.add('solto'); const pw = props.offsetWidth || 420, ph = props.offsetHeight || 80;
    props.style.left = Math.max(6, Math.min(innerWidth - pw - 6, propsSolto.left)) + 'px'; props.style.top = Math.max(6, Math.min(innerHeight - ph - 6, propsSolto.top)) + 'px'; }
  else { if (props.parentElement !== $('#area-esq')) $('#area-esq').appendChild(props); props.classList.remove('solto'); } }
new MutationObserver(() => { if (props.querySelector(':scope > .pega-props')) return;
  const pg = document.createElement('span'); pg.className = 'pega-props'; pg.textContent = '⠿'; pg.title = 'arraste para soltar este painel onde quiser (fica lá mesmo com zoom)';
  props.insertBefore(pg, props.firstChild);
  if (propsSolto) { const b = document.createElement('button'); b.className = 'pp-prender'; b.textContent = '📌'; b.title = 'voltar a ficar perto do item selecionado';
    b.onclick = () => { propsSolto = null; salvarSolto(); aplicarSolto(); posProps(); props.querySelector('.pp-prender') && props.querySelector('.pp-prender').remove(); }; props.insertBefore(b, pg.nextSibling); } })
  .observe(props, {childList: true});
{ let arr = null;
  props.addEventListener('pointerdown', e => { const t = e.target; if (!(t.classList.contains('pega-props') || t === props)) return;
    const r = props.getBoundingClientRect(); arr = {dx: e.clientX - r.left, dy: e.clientY - r.top}; props.setPointerCapture(e.pointerId); e.preventDefault(); });
  props.addEventListener('pointermove', e => { if (!arr) return; if (!propsSolto) { propsSolto = {left: 0, top: 0}; aplicarSolto(); }
    propsSolto = {left: e.clientX - arr.dx, top: e.clientY - arr.dy}; aplicarSolto(); });
  const fim = () => { if (!arr) return; arr = null; salvarSolto(); if (!props.querySelector('.pp-prender')) painelProps(); };
  props.addEventListener('pointerup', fim); props.addEventListener('pointercancel', fim);
  addEventListener('resize', () => { if (propsSolto && !props.hidden) aplicarSolto(); }); }
{ const st = document.createElement('style'); st.textContent = `#props .pega-props{cursor:grab;user-select:none;touch-action:none;color:#8fb0ff;font-size:16px;padding:0 4px;line-height:1}
#props.solto{position:fixed!important;z-index:45!important}#props .pp-prender{padding:2px 5px!important}`; document.head.appendChild(st); }
function posProps(){ const el = window.selecionado; if (!el || props.hidden || !el.caixa) return;
  if (propsSolto) return aplicarSolto();
  const r = $('#sobre').getBoundingClientRect(), a = $('#area-esq').getBoundingClientRect(), v = $('#visor').getBoundingClientRect(), [x, y, w, h] = el.tipo === 'tirar_fundo' ? [0, 0, 1, 1] : el.caixa;   // tirar fundo mexe na imagem toda: painel vai para o lado
  const pw = props.offsetWidth || 420, ph = props.offsetHeight || 80;
  const vx0 = v.left - a.left + 4, vy0 = v.top - a.top + 4, vx1 = v.right - a.left - 4, vy1 = v.bottom - a.top - 4;
  // (19:55) o painel NUNCA cobre o item: tenta direita, esquerda, embaixo e em cima; se nada couber, vai para cima do site
  const ix0 = r.left - a.left + x * r.width - 10, iy0 = r.top - a.top + y * r.height - 10, ix1 = ix0 + w * r.width + 20, iy1 = iy0 + h * r.height + 20;
  const cl = (px, py) => [Math.max(vx0, Math.min(vx1 - pw, px)), Math.max(vy0, Math.min(vy1 - ph, py))];
  const cand = [cl(ix1 + 2, iy0 + 10), cl(ix0 - pw - 2, iy0 + 10), cl(ix0, iy1 + 2), cl(ix0, iy0 - ph - 2)];
  const sob = ([px, py]) => Math.max(0, Math.min(ix1, px + pw) - Math.max(ix0, px)) * Math.max(0, Math.min(iy1, py + ph) - Math.max(iy0, py));
  let best = cand[0], bo = 1e12; cand.forEach(c => { const o = sob(c); if (o < bo - 1) { bo = o; best = c; } });
  if (bo > 0) { const d = $('#dir') && $('#dir').getBoundingClientRect(); if (d && d.width > pw * 0.6) {
      props.style.position = 'fixed'; props.style.left = Math.max(6, Math.min(innerWidth - pw - 6, d.left + 10)) + 'px'; props.style.top = (d.top + 46) + 'px'; props.classList.add('ao-lado'); return; } }
  props.style.position = ''; props.classList.remove('ao-lado');
  props.style.left = best[0] + 'px'; props.style.top = best[1] + 'px'; }
window.posProps = posProps;
// duplicar e ordem das camadas (frente/trás)
function duplicar(el){ if (!el) return; guardar(); const els = window.atual.analise.elementos, id = novoIdM();
  const c = JSON.parse(JSON.stringify(el)); c.id = id; c.manual = true; c.editado = true; const dx = 0.02;
  c.caixa = [c.caixa[0] + dx, c.caixa[1] + dx, c.caixa[2], c.caixa[3]]; if (c.cx !== undefined) { c.cx += dx; c.cy += dx; }
  if (c.curva) c.curva = c.curva.map(p => [p[0] + dx, p[1] + dx]); if (c.percursos) c.percursos = c.percursos.map(pp => pp.map(p => [p[0] + dx, p[1] + dx]));
  els.push(c); window.selecionar(c); mudou(`Duplicado: ${c.id} (cópia de ${el.id}). Arraste para o lugar.`); }
function ligarOrdem(el){
  const b = (k, fn) => { const x = props.querySelector(`[data-a="${k}"]`); if (x) x.onclick = fn; };
  b('dup', () => duplicar(el)); b('cp_grupo', () => copiarGrupo(el, false)); b('cp_espelho', () => copiarGrupo(el, true)); b('espelhar', () => espelharGrupo(el));
  b('frente', () => { guardar(); el.z = (el.z || 0) + 1; mudou(`${el.id} um nível à frente (${el.z}).`); });
  b('tras', () => { guardar(); el.z = (el.z || 0) - 1; mudou(`${el.id} um nível para trás (${el.z}).`); }); }
document.addEventListener('keydown', e => { if (e.target && e.target.matches && e.target.matches('input,textarea,select')) return;
  if (e.ctrlKey && e.key.toLowerCase() === 'd' && window.selecionado) { e.preventDefault(); duplicar(window.selecionado); }
  // (10/11, Douglas) Ctrl+C / Ctrl+V copia e cola a MARCAÇÃO (não a imagem): a cópia cai onde está o mouse
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'c' && window.selecionado && window.atual && !String(getSelection()).trim()) {
    const ids = new Set([...multi, window.selecionado.id]); const L = elsAt().filter(q => ids.has(q.id) && !q.ignorar);
    areaTransf = JSON.parse(JSON.stringify(L)); window.aviso(`Copiado: ${L.map(q => q.id).join(', ')}. Ctrl+V cola onde o mouse estiver.`); } });
$('#sobre').addEventListener('pointermove', e => { const [x, y] = posNorm(e); ultimoMouse = [x, y]; });
$('#sobre').addEventListener('pointerleave', () => { ultimoMouse = null; });
function deslocar(q, dx, dy){ q.caixa = [q.caixa[0] + dx, q.caixa[1] + dy, q.caixa[2], q.caixa[3]]; if (q.cx !== undefined) { q.cx += dx; q.cy += dy; }
  ['curva', 'contorno', 'pontos', 'marcado'].forEach(k => { if (Array.isArray(q[k]) && Array.isArray(q[k][0])) q[k] = q[k].map(p => [p[0] + dx, p[1] + dy]); });
  if (Array.isArray(q.tracos)) q.tracos = q.tracos.map(t => t.map(p => [p[0] + dx, p[1] + dy]));
  if (q.percursos) q.percursos = q.percursos.map(pp => pp.map(p => [p[0] + dx, p[1] + dy])); }
// (12/11, Douglas) COPIAR EFEITO + PERCURSO JUNTOS e ESPELHAR: o vento (ou a esfera que anda) leva o caminho dele;
// a cópia espelhada cai do outro lado da imagem, já virada. Arrastar o vento arrasta o caminho junto.
const CAMPOS_PTS = ['curva', 'contorno', 'pontos', 'marcado'];
function grupoDe(el){ const ids = new Set([...multi, el.id]); const L = elsAt().filter(q => ids.has(q.id) && !q.ignorar);
  L.slice().forEach(q => { if (q.percurso_id) { const p = elsAt().find(z => z.id === q.percurso_id); if (p && !L.includes(p)) L.push(p); } });
  return L; }
function espelharQ(q, c){ if (q.caixa) q.caixa = [2 * c - q.caixa[0] - q.caixa[2], q.caixa[1], q.caixa[2], q.caixa[3]]; if (q.cx !== undefined) q.cx = 2 * c - q.cx;
  CAMPOS_PTS.forEach(k => { if (Array.isArray(q[k]) && Array.isArray(q[k][0])) q[k] = q[k].map(p => [2 * c - p[0], p[1]]); });
  if (Array.isArray(q.tracos)) q.tracos = q.tracos.map(t => t.map(p => [2 * c - p[0], p[1]]));
  if (q.percursos) q.percursos = q.percursos.map(pp => pp.map(p => [2 * c - p[0], p[1]]));
  if (Array.isArray(q.alcas)) q.alcas = q.alcas.map(a => a ? {o: [-a.o[0], a.o[1]], i: [-a.i[0], a.i[1]]} : a);
  if (q.orbita && q.orbita.ang !== undefined) q.orbita.ang = -q.orbita.ang;
  if (q.efeito && q.efeito.sentido) q.efeito.sentido = q.efeito.sentido === 'horario' ? 'antihorario' : q.efeito.sentido === 'antihorario' ? 'horario' : q.efeito.sentido;
  if (q.tipo === 'percurso' && typeof caixaDosPontos === 'function' && (q.pontos || []).length) caixaDosPontos(q); }
function centroGrupo(L){ const x0 = Math.min(...L.map(q => q.caixa[0])), x1 = Math.max(...L.map(q => q.caixa[0] + q.caixa[2])); return (x0 + x1) / 2; }
function copiarGrupo(el, espelho){ const L = grupoDe(el); if (!L.length) return; guardar(); const els = elsAt(), mapa = {}, novos = [];
  L.forEach(o => { const q = JSON.parse(JSON.stringify(o)); q.id = q.tipo === 'percurso' ? novoIdCaminho() : novoIdM(); q.manual = true; q.editado = true; delete q.deteccao; delete q.nao_achada; delete q.sugestao;
    if (q.tipo === 'esfera') q.sem_conferir = false; mapa[o.id] = q.id; els.push(q); novos.push(q); });
  novos.forEach(q => { if (q.percurso_id && mapa[q.percurso_id]) q.percurso_id = mapa[q.percurso_id];
    if (q.depois && q.depois.id && mapa[q.depois.id]) q.depois.id = mapa[q.depois.id]; if (q.orbita && q.orbita.centro && mapa[q.orbita.centro]) q.orbita.centro = mapa[q.orbita.centro]; });
  if (espelho) { const c = centroGrupo(L), alvo = 1 - c; novos.forEach(q => espelharQ(q, c)); const d = alvo - c; novos.forEach(q => deslocar(q, d, 0)); novos.forEach(q => { if (q.tipo === 'percurso' && (q.pontos || []).length) caixaDosPontos(q); }); }
  else novos.forEach(q => { deslocar(q, .03, .03); if (q.tipo === 'percurso' && (q.pontos || []).length) caixaDosPontos(q); });
  multi = new Set(novos.filter(q => q.tipo !== 'percurso').map(q => q.id)); window.selecionar(novos.find(q => q.tipo !== 'percurso') || novos[0]);
  mudou(`${espelho ? 'Cópia espelhada' : 'Cópia'}: ${novos.map(q => q.id).join(', ')} (de ${L.map(q => q.id).join(', ')})${espelho ? ', do outro lado da imagem' : ''}. O caminho foi junto; arraste para ajustar.`); }
function espelharGrupo(el){ const L = grupoDe(el); if (!L.length) return; guardar(); const c = centroGrupo(L); L.forEach(q => { espelharQ(q, c); q.editado = true; });
  mudou(`Espelhado: ${L.map(q => q.id).join(', ')} (virou para o outro lado, no mesmo lugar).`); }
window.colarMarcacao = () => { if (!areaTransf || !areaTransf.length || !window.atual) return false;
  guardar(); const els = elsAt(), novos = [];
  const x0 = Math.min(...areaTransf.map(q => q.caixa[0])), y0 = Math.min(...areaTransf.map(q => q.caixa[1])), x1 = Math.max(...areaTransf.map(q => q.caixa[0] + q.caixa[2])), y1 = Math.max(...areaTransf.map(q => q.caixa[1] + q.caixa[3]));
  const [mx, my] = ultimoMouse || [(x0 + x1) / 2 + 0.02, (y0 + y1) / 2 + 0.02], dx = mx - (x0 + x1) / 2, dy = my - (y0 + y1) / 2;
  areaTransf.forEach(o => { const q = JSON.parse(JSON.stringify(o)); q.id = q.tipo === 'percurso' ? novoIdCaminho() : novoIdM(); q.manual = true; q.editado = true; delete q.percurso_id; delete q.deteccao; delete q.nao_achada;
    if (q.tipo === 'esfera') q.sem_conferir = false; deslocar(q, dx, dy); els.push(q); novos.push(q); });
  multi = new Set(novos.map(q => q.id)); window.selecionar(novos[novos.length - 1]);
  mudou(`Colado: ${novos.map(q => q.id).join(', ')} (cópia de ${areaTransf.map(q => q.id).join(', ')}). Arraste para ajustar; Ctrl+Z desfaz.`); return true; };
function painelMov(){ painelProps(); props.querySelector('[data-k="movimento"]').focus(); }
// ---------- painel da ferramenta ✨ Efeitos (direção: o que esta área faz no site)
function painelEfeito(el){
  const f = el.efeito = Object.assign(EFEITO_PADRAO(), el.efeito || {});
  const ehTexto = f.alvo === 'texto' || (f.alvo === 'auto' && (f.tem_texto !== false));
  const lista = ehTexto ? EFEITOS_TEXTO : EFEITOS_OBJ;
  if (!(f.nome in lista)) f.nome = Object.keys(lista)[0];
  const op = (o, v) => Object.entries(o).map(([k, n]) => `<option value="${k}" ${v === k ? 'selected' : ''}>${n}</option>`).join('');
  const ritmo = ['pulsar', 'piscar', 'onda', 'correr', 'falha', 'gradiente', 'digitar'].includes(f.nome) && ehTexto ? `
    <label title="como repete">ritmo <select data-e="modo">${op({ciclo:'ciclo (pulsa e espera)', aleatorio:'aleatório (cada letra no seu tempo)', continuo:'contínuo'}, f.modo)}</select></label>
    ${f.modo === 'ciclo' ? `<label title="quanto tempo dura a pulsação">pulsa <input data-e="pulso" type="number" min=".1" max="20" step=".1" value="${f.pulso}" style="width:54px">s</label>
    <label title="quanto tempo espera apagado antes de pulsar de novo">espera <input data-e="espera" type="number" min="0" max="60" step=".1" value="${f.espera}" style="width:54px">s</label>` : ''}` : '';
  const giro = (f.nome === 'girar' || f.nome === 'orbitar') ? `
    <label title="sentido do giro">sentido <select data-e="sentido">${op({horario:'↻ horário', anti:'↺ anti-horário'}, f.sentido)}</select></label>` +
    (f.nome === 'orbitar' ? ` <button data-a="caminho" title="clique os pontos EM CIMA da linha de órbita da imagem; duplo clique termina">${ICONES.percurso} caminho ${(el.percursos || []).length ? '(' + el.percursos[0].length + ' pontos)' : ''}</button>` : '') : '';
  const vel = ['girar', 'flutuar', 'onda', 'correr', 'pulsar'].includes(f.nome) && f.modo !== 'ciclo' || f.nome === 'girar' || f.nome === 'orbitar' ? `
    <label title="velocidade (1 = bem devagar, 10 = rápido)">velocidade <input data-e="velocidade" type="range" min="1" max="10" step="1" value="${f.velocidade}" style="width:70px"></label>` : '';
  props.innerHTML = `<b>✨ ${el.id}</b>
    <label title="o que está dentro da área">alvo <select data-e="alvo">${op({auto:'automático', texto:'texto (letras)', objeto:'objeto'}, f.alvo)}</select></label>
    <label>efeito <select data-e="nome">${op(lista, f.nome)}</select></label>${ritmo}${giro}${vel}
    ${f.nome !== 'parado' && f.nome !== 'nenhum' ? `<label title="força do efeito">força <input data-e="intensidade" type="range" min="1" max="10" step="1" value="${f.intensidade}" style="width:60px"></label>
    <label title="cor do brilho: automática (tirada da própria imagem, sem quebrar o estilo) ou a sua"><input data-e="cor_auto" type="checkbox" ${f.cor === 'auto' ? 'checked' : ''}> cor auto</label>
    ${f.cor !== 'auto' ? `<input data-e="cor" type="color" value="${f.cor}">` : ''}` : ''}
    <br><label title="quando o efeito acontece">quando <select data-e="gatilho">${op(GATILHOS, f.gatilho)}</select></label>
    <label title="curva do movimento">suavização <select data-e="suave">${op(SUAVE, f.suave)}</select></label>
    <label title="segundos antes de começar">atraso <input data-e="atraso" type="number" min="0" max="30" step=".1" value="${f.atraso || 0}" style="width:48px">s</label>
    ${f.gatilho === 'tecla' ? `<label title="tecla que dispara (ex.: Enter, Espaço, a, 1, ArrowUp)">tecla <input data-e="tecla" type="text" value="${(f.tecla || 'Enter').replace(/"/g, '&quot;')}" style="width:70px"></label>` : ''}
    ${f.nome === 'lista' ? `<label title="linhas a mais na lista, no mesmo desenho da última linha (a imagem só mostra as linhas visíveis)">linhas a mais <input data-e="linhas_extra" type="number" min="0" max="20" step="1" value="${f.linhas_extra ?? 1}" style="width:44px"></label>` : ''}
    <br><label title="o que acontece ao clicar nesta área (o site funcionando)">ao clicar <select data-e="acao">${op(ACOES, f.acao)}</select></label>
    ${f.acao === 'link' ? `<input data-e="url" type="text" placeholder="https://…" value="${(f.url || '').replace(/"/g, '&quot;')}" style="width:150px">
      <label><input data-e="nova_aba" type="checkbox" ${f.nova_aba ? 'checked' : ''}> nova aba</label>` : ''}
    ${f.acao === 'secao' ? `<select data-e="alvo_id"><option value="">escolha a parte…</option>${window.atual.analise.elementos.filter(q => !q.ignorar && q.id !== el.id && q.tipo !== 'efeito').map(q =>
      `<option value="${q.id}" ${f.alvo_id === q.id ? 'selected' : ''}>${q.id} · ${(window.NOMES[q.tipo] || q.tipo)}${q.texto ? ' · ' + q.texto.slice(0, 18) : ''}</option>`).join('')}</select>` : ''}
    ${f.acao === 'janela' ? `<input data-e="janela_texto" type="text" placeholder="texto da janela" value="${(f.janela_texto || '').replace(/"/g, '&quot;')}" style="width:170px">` : ''}
    <br><input data-k="texto" type="text" placeholder="anotação (opcional)" value="${(el.texto || '').replace(/"/g, '&quot;')}" style="width:130px">
    <button data-a="copiar" title="copiar este efeito (pincel)">${ICONES.pincel} copiar</button>
    ${efeitoCopiado ? '<button data-a="colar" title="colar o efeito copiado aqui">colar</button>' : ''}
    <button data-a="dup" title="duplicar (Ctrl+D)">⧉</button><button data-a="frente" title="trazer à frente">⬆</button><button data-a="tras" title="mandar para trás">⬇</button>
    <button class="q" data-a="q" title="como funciona">?</button>
    ${el.forma ? `<button data-a="paramanter" title="esta forma vira cópia exata da imagem na camada mais alta">↑ manter por cima</button>` : ''}
    <button data-a="fixar" title="FIXAR: está do jeito que você quer; o CIS não mexe e não move sem querer">${el && el.travado ? '🔒' : '📌'}</button><button data-a="apagar" title="apagar (Delete)">${ICONES.lixeira}</button>`;
  props.hidden = false;
  props.querySelector('[data-a="q"]').onclick = ev => mostrarBalao('efeito', ev.currentTarget);
  const bpm = props.querySelector('[data-a="paramanter"]'); if (bpm) bpm.onclick = () => { guardar(); el.tipo = 'manter'; delete el.efeito; mudou('Essa forma vai como cópia exata da imagem por cima de tudo.'); painelProps(); };
  const bcam = props.querySelector('[data-a="caminho"]'); if (bcam) bcam.onclick = () => { window.selecionado = el; usar('percurso'); window.aviso('Clique os pontos em cima da linha de órbita, na ordem do movimento. Duplo clique termina.'); };
  props.querySelector('[data-a="copiar"]').onclick = () => { efeitoCopiado = JSON.parse(JSON.stringify(f)); window.aviso('Efeito copiado: use o Pincel ou "colar" em outra área.'); painelEfeito(el); };
  const bc = props.querySelector('[data-a="colar"]'); if (bc) bc.onclick = () => { guardar(); el.efeito = JSON.parse(JSON.stringify(efeitoCopiado)); mudou('Efeito colado.'); painelEfeito(el); };
  ligarOrdem(el);
  props.querySelectorAll('[data-e]').forEach(i => i.onchange = () => { guardar(); const k = i.dataset.e;
    if (k === 'cor_auto') f.cor = i.checked ? 'auto' : '#ff4fd8';
    else if (k === 'nova_aba') f.nova_aba = i.checked;
    else if (['pulso', 'espera', 'velocidade', 'intensidade', 'atraso', 'linhas_extra'].includes(k)) f[k] = parseFloat(i.value);
    else f[k] = i.value;
    if (k === 'alvo') f.tem_texto = i.value !== 'objeto';
    el.editado = true; mudou(); painelEfeito(el); });
  const tx = props.querySelector('[data-k="texto"]'); tx.onchange = () => { guardar(); el.texto = tx.value; mudou(); };
  props.querySelector('[data-a="apagar"]').onclick = () => apagar(el);
  { const bf = props.querySelector('[data-a="fixar"]'); if (bf) bf.onclick = () => { guardar(); el.travado = !el.travado; bf.textContent = el.travado ? '🔒' : '📌'; mudou(el.travado ? `${el.id} fixado: o CIS não mexe mais nele e ele não se move sem querer.` : `${el.id} solto: o CIS pode ajustar de novo.`); }; }
  posProps();
}
function editarTexto(el){ if (window.abrirEditorTexto && el.caixa) return window.abrirEditorTexto(el); const t = prompt('Texto do item:', el.texto || ''); if (t === null) return; guardar(); el.texto = t; el.editado = true; mudou(); }   // (12/11) caixinha no estilo da imagem
window.selecionar = el => { window.selecionado = el; window.realce = el ? el.id : null; if (!el || el.tipo !== 'percurso') pperc.hidden = true; painelProps(); window.desenhar();
  const P_ = document.getElementById('painel-fxo'); if (P_ && !P_.hidden && el && el.tipo !== 'percurso' && el.caixa && window.painelFxo) window.painelFxo(el); };

// ---------- painel Esfera 3D (parâmetros do Editor V3, medidos da imagem e ajustáveis)
const pv3 = document.createElement('div'); pv3.id = 'painel-v3'; pv3.hidden = true; $('#area-esq').appendChild(pv3);
let camposV3 = null;
async function painelV3(el){
  if (!camposV3) camposV3 = await (await fetch('/api/v3_campos')).json();
  if (!el.v3) { el.v3 = Object.assign({}, camposV3.padrao); window.aviso('Esta esfera ainda não foi gerada: começando com os valores padrão do V3. Clique em "Gerar de novo" para medir da imagem.'); }
  const p = el.v3;
  const umCampo = ([k, nome, tipo, mn, mx, st]) => {
    const v = p[k] !== undefined ? p[k] : camposV3.padrao[k];
    if (tipo === 'range') return `<label><span>${nome}</span><input type="range" data-k="${k}" min="${mn}" max="${mx}" step="${st}" value="${v}"><input type="number" data-k="${k}" min="${mn}" max="${mx}" step="${st}" value="${v}"></label>`;
    if (tipo === 'color') return `<label><span>${nome}</span><input type="color" data-k="${k}" value="${v}"></label>`;
    return `<label><span>${nome}</span><input type="text" data-k="${k}" value="${String(v).replace(/"/g, '&quot;')}"></label>`;
  };
  // (17/11, doug) grupos com o que cada um faz e uma amostra; abre só o que você quer mexer
  const GRUPOS = [
    ['letra', '🔤 Letra no meio', 'tamanho, peso, cor e brilho da letra/ícone desenhado dentro da esfera', /letra/i, 'v3a-letra'],
    ['cores', '🎨 Cores do corpo', 'cor principal, clara, profunda e branca que pintam a esfera', /^cor /i, 'v3a-cores'],
    ['borda', '⚪ Borda branca', 'o anel branco da beira: espessura, opacidade, brilho e desfoque dele', /borda|branco|dissolu/i, 'v3a-borda'],
    ['faixa', '🌈 Faixa colorida', 'o anel de cor entre a borda branca e o centro', /faixa/i, 'v3a-faixa'],
    ['brilho', '✨ Brilho em volta (glow)', 'a luz que a esfera solta para fora', /glow/i, 'v3a-brilho'],
    ['vidro', '🫧 Vidro', 'o reflexo de vidro por cima', /vidro/i, 'v3a-vidro'],
    ['corpo', '🔵 Centro e profundidade', 'núcleo escuro, passagem de cor, profundidade e onde fica a borda', /n[uú]cleo|transi|profund|corpo|camadas|onde fica/i, 'v3a-corpo'],
  ];
  const usados = new Set(), blocos = [];
  GRUPOS.forEach(([id, tit, desc, rx, amostra]) => {
    const cs = camposV3.campos.filter(c => !usados.has(c[0]) && rx.test(c[1]));
    if (!cs.length) return; cs.forEach(c => usados.add(c[0]));
    blocos.push(`<details class="v3g" ${id === 'cores' ? 'open' : ''}><summary><i class="v3a ${amostra}"></i><b>${tit}</b><small>${desc}</small><em>${cs.length}</em></summary>${cs.map(umCampo).join('')}</details>`);
  });
  const resto = camposV3.campos.filter(c => !usados.has(c[0]));
  if (resto.length) blocos.push(`<details class="v3g"><summary><i class="v3a v3a-corpo"></i><b>⚙ Outros</b><small>ajustes finos</small><em>${resto.length}</em></summary>${resto.map(umCampo).join('')}</details>`);
  const linhas = blocos.join('');
  if (!document.getElementById('v3g-css')) { const st = document.createElement('style'); st.id = 'v3g-css'; st.textContent = `
#painel-v3 .v3g{border:1px solid #ffffff1c;border-radius:10px;margin:6px 0;background:#ffffff06}
#painel-v3 .v3g summary{display:flex;align-items:center;gap:8px;padding:7px 9px;cursor:pointer;list-style:none}
#painel-v3 .v3g summary::-webkit-details-marker{display:none}
#painel-v3 .v3g summary b{white-space:nowrap}#painel-v3 .v3g summary small{color:#c9c6e6;flex:1;font-size:12px;line-height:1.25}
#painel-v3 .v3g summary em{font-style:normal;font-size:11px;color:#b9b4e8;background:#ffffff12;border-radius:8px;padding:1px 7px}
#painel-v3 .v3g[open] summary{border-bottom:1px solid #ffffff14}#painel-v3 .v3g label{padding:0 9px}
#painel-v3 .v3a{width:22px;height:22px;border-radius:50%;flex:none;display:inline-block;position:relative}
.v3a-letra{background:radial-gradient(circle,#3b4fd0 55%,#9fb6ff 100%)}.v3a-letra::after{content:'A';position:absolute;inset:0;display:grid;place-items:center;color:#fff;font:700 12px sans-serif}
.v3a-cores{background:conic-gradient(#3b4fd0,#9fb6ff,#0a0f2e,#cfe2ff,#3b4fd0)}
.v3a-borda{background:radial-gradient(circle,#2a3a9a 58%,#fff 62%,#fff 70%,transparent 74%)}
.v3a-faixa{background:radial-gradient(circle,#1d2b78 46%,#7a8cff 52%,#c08cff 64%,#fff 70%,transparent 74%)}
.v3a-brilho{background:radial-gradient(circle,#9fb6ff 40%,#5b6cff 58%,transparent 72%);box-shadow:0 0 8px 2px #8ea2ff66}
.v3a-vidro{background:radial-gradient(circle at 35% 30%,#ffffffcc 0 18%,transparent 30%),radial-gradient(circle,#3b4fd0 60%,#9fb6ff 100%)}
.v3a-corpo{background:radial-gradient(circle,#05081c 25%,#3b4fd0 60%,#9fb6ff 100%)}`; document.head.appendChild(st); }
  pv3.innerHTML = `<div class="cab"><b>Esfera 3D (camadas do Editor V3) — ${el.id}</b><span style="flex:1"></span>
      <label class="chk"><input type="checkbox" data-k="sem_detalhe" ${el.sem_detalhe ? 'checked' : ''}> sem o detalhe vetorizado (rede/ícone)</label>
      <button data-a="medir" title="Jogar fora os ajustes e medir de novo da imagem">↺ medir da imagem</button>
      <button data-a="json" title="Copiar/colar o JSON no formato do Editor V3">{ } JSON</button>
      <button data-a="fechar">✕</button></div>
    <div class="campos">${linhas}</div>
    <div class="json" hidden><textarea rows="6" placeholder='Cole aqui o JSON do Editor V3 ({"sphere":{...},"satellites":[...]}) ou só o objeto sphere'></textarea><button data-a="importar">Importar</button><button data-a="copiar">Copiar o desta esfera</button></div>`;
  pv3.hidden = false;
  const aplicar = (k, v) => { guardar(); el.v3[k] = v; el.v3_editado = true; pv3.querySelectorAll(`[data-k="${k}"]`).forEach(i => { if (i.type !== 'color' || /^#/.test(v)) i.value = v; }); $('#btn-regerar').classList.add('prim'); };
  pv3.querySelectorAll('.campos [data-k]').forEach(i => i.oninput = () => aplicar(i.dataset.k, i.type === 'range' || i.type === 'number' ? parseFloat(i.value) : i.value));
  pv3.querySelector('[data-k="sem_detalhe"]').onchange = e => { guardar(); el.sem_detalhe = e.target.checked; $('#btn-regerar').classList.add('prim'); };
  pv3.querySelector('[data-a="fechar"]').onclick = () => pv3.hidden = true;
  pv3.querySelector('[data-a="medir"]').onclick = () => { guardar(); delete el.v3; el.v3_editado = false; el.v3_sats_editado = false; pv3.hidden = true; mudou('Vai medir de novo da imagem ao "Gerar de novo".'); };
  pv3.querySelector('[data-a="json"]').onclick = () => { const j = pv3.querySelector('.json'); j.hidden = !j.hidden; j.querySelector('textarea').value = JSON.stringify({sphere: el.v3, satellites: el.v3_sats || []}, null, 1); };
  pv3.querySelector('[data-a="copiar"]').onclick = () => navigator.clipboard.writeText(JSON.stringify({sphere: el.v3, satellites: el.v3_sats || []}, null, 2)).then(() => window.aviso('JSON copiado (formato do Editor V3).'));
  pv3.querySelector('[data-a="importar"]').onclick = () => { try { const o = JSON.parse(pv3.querySelector('textarea').value); const sp = o.sphere || o;
      guardar(); el.v3 = Object.assign({}, el.v3, sp); el.v3_editado = true; if (o.satellites) { el.v3_sats = o.satellites; el.v3_sats_editado = true; }
      painelV3(el); mudou('JSON do V3 aplicado nesta esfera. Clique em "Gerar de novo".'); } catch (e) { window.aviso('JSON inválido: ' + e.message, true); } };
}

// ---------- PERCURSO = item separado (caminho imaginário) + esferas VINCULADAS a ele (10/11, Douglas)
// Mexer/redimensionar a esfera não mexe no caminho; mexer no caminho não mexe na esfera. Várias esferas no mesmo
// caminho andam no mesmo relógio, cada uma com a sua fase. Trechos ocultos = passa por trás sem o tempo parar.
const pperc = document.createElement('div'); pperc.id = 'painel-perc'; pperc.hidden = true; $('#area-esq').appendChild(pperc);
let multi = new Set(), modoVincular = null, alvosNovoPercurso = [], marcandoOculto = null, pintandoOculto = null;
window.NOMES.percurso = 'percurso (caminho)'; if (window.CORES) window.CORES.percurso = '#ffe14d';
const elsAt = () => (window.atual ? window.atual.analise.elementos : []);
function caminhoPorId(id){ return elsAt().find(q => q.id === id && q.tipo === 'percurso' && !q.ignorar) || null; }
function esferasDo(c){ return elsAt().filter(q => q.percurso_id === c.id && !q.ignorar); }
function novoIdCaminho(){ let n = 1; while (elsAt().some(q => q.id === 'p' + n)) n++; return 'p' + n; }
function larguraImg(){ const im = $('#img-orig'); return im && im.naturalWidth || 1672; }
function aspImg(){ const im = $('#img-orig'); return (im.naturalHeight || 9) / (im.naturalWidth || 16); }
function caixaDosPontos(c){ const xs = c.pontos.map(p => p[0]), ys = c.pontos.map(p => p[1]);
  c.caixa = [Math.min(...xs), Math.min(...ys), Math.max(0.005, Math.max(...xs) - Math.min(...xs)), Math.max(0.005, Math.max(...ys) - Math.min(...ys))]; }
// curva igual à do site (Catmull-Rom; fechado = dá a volta) com comprimento medido em pixels (proporção da imagem)
function amostrar(c){
  const pts = c.pontos, n = pts.length, fech = !!c.fechado && n >= 3, asp = aspImg(), K = 20, xs = [], ys = [], s = [0];
  const md = (a, m) => ((a % m) + m) % m, g = k => fech ? pts[md(k, n)] : pts[Math.max(0, Math.min(n - 1, k))];
  const bz = (a, b, c_, d, t) => { const u = 1 - t; return u * u * u * a + 3 * u * u * t * b + 3 * u * t * t * c_ + t * t * t * d; };
  if (n < 2) return {xs: pts.map(p => p[0]), ys: pts.map(p => p[1]), s: pts.map(() => 0)};
  for (let i = 0; i < (fech ? n : n - 1); i++) { const P0 = g(i), P3 = g(i + 1), o = alcaNo(c, md(i, n)).o, e = alcaNo(c, md(i + 1, n)).i;
    for (let j = 0; j < K; j++) { const t = j / K;
      xs.push(bz(P0[0], P0[0] + o[0], P3[0] + e[0], P3[0], t)); ys.push(bz(P0[1], P0[1] + o[1], P3[1] + e[1], P3[1], t)); } }
  const u = fech ? pts[0] : pts[n - 1]; xs.push(u[0]); ys.push(u[1]);
  for (let i = 1; i < xs.length; i++) s.push(s[i - 1] + Math.hypot(xs[i] - xs[i - 1], (ys[i] - ys[i - 1]) * asp));
  const L = s[s.length - 1] || 1; return {xs, ys, s: s.map(v => v / L)}; }
// (10/11, Douglas) ALÇAS estilo CorelDRAW: cada nó tem uma alça para frente (o) e uma para trás (i). A direção controla
// a inclinação da linha no nó e o comprimento controla quanto ela estica. Sem alça própria = curva automática.
// (10/11, Douglas) CONTORNO LIVRE: botão (ou área/efeito) de qualquer formato. Nós arrastáveis; duplo clique na borda cria
// um nó, duplo clique no nó apaga. No site o objeto é recortado nesse formato (clip-path) e só reage dentro dele.
function caixaDoContorno(el){ const xs = el.contorno.map(p => p[0]), ys = el.contorno.map(p => p[1]);
  el.caixa = [Math.min(...xs), Math.min(...ys), Math.max(0.003, Math.max(...xs) - Math.min(...xs)), Math.max(0.003, Math.max(...ys) - Math.min(...ys))]; el.editado = true; }
function contornoInicial(el){ const [x, y, w, h] = el.caixa, rx = w * 0.12, ry = h * 0.12;
  return [[x + rx, y], [x + w / 2, y], [x + w - rx, y], [x + w, y + ry], [x + w, y + h / 2], [x + w, y + h - ry], [x + w - rx, y + h], [x + w / 2, y + h], [x + rx, y + h], [x, y + h - ry], [x, y + h / 2], [x, y + ry]]; }
function iniciarContorno(el){ if (!el.contorno || el.contorno.length < 3) { guardar(); el.contorno = contornoInicial(el); el.editado = true; }
  editandoContorno = el; window.desenhar(); painelProps();
  window.aviso('Contorno livre: arraste os nós para dar a forma do botão. Duplo clique na borda cria um nó; duplo clique num nó apaga. "✓ pronto" termina.'); }
function alcaNo(c, k){ const p = c.pontos, n = p.length, fech = !!c.fechado && n >= 3;
  const g = j => fech ? p[((j % n) + n) % n] : p[Math.max(0, Math.min(n - 1, j))];
  const a = (c.alcas || [])[k], d = [(g(k + 1)[0] - g(k - 1)[0]) / 6, (g(k + 1)[1] - g(k - 1)[1]) / 6];
  return {o: a && a.o ? a.o : d, i: a && a.i ? a.i : [-d[0], -d[1]], auto: !(a && a.o)}; }
function pontoEm(A, u){ let i = 0; while (i < A.s.length - 2 && A.s[i + 1] < u) i++; const t = (u - A.s[i]) / Math.max(1e-9, A.s[i + 1] - A.s[i]);
  return [A.xs[i] + (A.xs[i + 1] - A.xs[i]) * t, A.ys[i] + (A.ys[i + 1] - A.ys[i]) * t]; }
function uMaisPerto(A, x, y, w, h){ let m = 1e9, u = 0; for (let i = 0; i < A.xs.length; i++) { const d = Math.hypot((A.xs[i] - x) * w, (A.ys[i] - y) * h); if (d < m) { m = d; u = A.s[i]; } } return [u, m]; }
// (17/11, doug) o que está escondido da TELA (olho da aba Camadas) não é pego pelo clique
const oculto = q => !!(window.ocultoNaTela && window.ocultoNaTela(q));
const CIRC = ['esfera', 'particula', 'estrela', 'planeta'];
// (17/11, doug) borda que muda o TAMANHO de um círculo: fina e proporcional. Antes era 12 a 22 px fixos: numa esfera
// pequena a borda ocupava quase tudo e "clicar e arrastar" puxava o tamanho em vez de mover.
const bordaCirc = R => Math.max(4, Math.min(12, R * 0.2));
function acharLinha(x, y, w, h){   // clique perto da linha de um percurso (6 px)
  let melhor = null, dm = 7; elsAt().filter(q => q.tipo === 'percurso' && !q.ignorar && !oculto(q) && (q.pontos || []).length >= 2).forEach(c => {
    const [, d] = uMaisPerto(amostrar(c), x, y, w, h); if (d < dm) { dm = d; melhor = c; } });
  return melhor ? {el: melhor, modo: 'mover'} : null; }
function criarCaminho(pts, alvos){
  if (pts.length < 2) return null; guardar();
  const asp = aspImg(), a = pts[0], b = pts[pts.length - 1];
  const fechado = pts.length >= 4 && Math.hypot(a[0] - b[0], (a[1] - b[1]) * asp) < 0.02;
  if (fechado) pts = pts.slice(0, -1);
  const c = {id: novoIdCaminho(), tipo: 'percurso', pontos: pts.map(p => p.slice()), fechado, tempo_volta: 8, suavidade: 0.5, ocultos: [], manual: true, editado: true, texto: ''};
  caixaDosPontos(c); elsAt().push(c);
  (alvos || []).forEach(el => vincular(el, c));
  window.selecionar(c);
  mudou(`Percurso ${c.id} criado${fechado ? ' (fechado: dá a volta)' : ''}${(alvos || []).length ? ' e ligado a ' + alvos.map(q => q.id).join(', ') : ''}. ${alvos && alvos.length ? '' : 'Agora vincule as esferas (painel do percurso).'}`);
  return c; }
function vincular(el, c){ if (!el || el.tipo === 'percurso' || el.tipo === 'efeito') return; el.percurso_id = c.id; el.movimento = 'percurso'; el.editado = true;
  if (el.percurso_fase === undefined || el.percurso_fase === null) el.percurso_fase = 'auto'; delete el.percursos; }
function iniciarVincular(){
  const alvo = [...new Set([...multi].map(id => elsAt().find(q => q.id === id)).concat([window.selecionado]).filter(q => q && q.tipo !== 'percurso'))];
  if (!alvo.length) return window.aviso('Selecione a(s) esfera(s) primeiro (Shift + clique pega várias).', true);
  modoVincular = {ids: alvo.map(q => q.id)}; usar('selecionar'); modoVincular = {ids: alvo.map(q => q.id)};
  window.desenhar(); window.aviso(`Agora clique na LINHA do percurso para ligar ${alvo.map(q => q.id).join(', ')}. Esc cancela.`); }
// ---- ajuste automático dos pontos tortos
function ajustarCirculo(pts){       // círculo que passa melhor pelos pontos (em pixels)
  const asp = aspImg(), P = pts.map(p => [p[0], p[1] * asp]); let sx = 0, sy = 0, sxx = 0, syy = 0, sxy = 0, sxz = 0, syz = 0, sz = 0; const n = P.length;
  P.forEach(([x, y]) => { const z = x * x + y * y; sx += x; sy += y; sxx += x * x; syy += y * y; sxy += x * y; sxz += x * z; syz += y * z; sz += z; });
  const M = [[sxx, sxy, sx], [sxy, syy, sy], [sx, sy, n]], v = [-sxz, -syz, -sz], r = resolver(M, v); if (!r) return null;
  const cx = -r[0] / 2, cy = -r[1] / 2, R = Math.sqrt(Math.max(1e-12, cx * cx + cy * cy - r[2]));
  return {cx, cy, a: R, b: R, th: 0}; }
function ajustarElipse(pts){        // cônica a·x²+b·xy+c·y²+d·x+e·y = 1 por mínimos quadrados → elipse
  const asp = aspImg(), P = pts.map(p => [p[0], p[1] * asp]); const mx = P.reduce((s, p) => s + p[0], 0) / P.length, my = P.reduce((s, p) => s + p[1], 0) / P.length;
  const Q = P.map(([x, y]) => [x - mx, y - my]), A = [[0, 0, 0, 0, 0], [0, 0, 0, 0, 0], [0, 0, 0, 0, 0], [0, 0, 0, 0, 0], [0, 0, 0, 0, 0]], B = [0, 0, 0, 0, 0];
  Q.forEach(([x, y]) => { const f = [x * x, x * y, y * y, x, y]; for (let i = 0; i < 5; i++) { B[i] += f[i]; for (let j = 0; j < 5; j++) A[i][j] += f[i] * f[j]; } });
  const k = resolver(A, B); if (!k) return null; const [a, b, c, d, e] = k;
  if (b * b - 4 * a * c >= 0) return null;               // não é elipse
  const den = 4 * a * c - b * b, x0 = (b * e - 2 * c * d) / den, y0 = (b * d - 2 * a * e) / den;
  const th = 0.5 * Math.atan2(b, a - c), ct = Math.cos(th), st = Math.sin(th);
  const A2 = a * ct * ct + b * ct * st + c * st * st, C2 = a * st * st - b * ct * st + c * ct * ct;
  const val = 1 - (a * x0 * x0 + b * x0 * y0 + c * y0 * y0 + d * x0 + e * y0);   // a·X²+b·XY+c·Y² = val, centrado
  if (A2 <= 0 || C2 <= 0 || val <= 0) return null;
  return {cx: x0 + mx, cy: y0 + my, a: Math.sqrt(val / A2), b: Math.sqrt(val / C2), th}; }
function resolver(M, v){ const n = v.length, A = M.map((r, i) => r.concat([v[i]]));
  for (let i = 0; i < n; i++) { let p = i; for (let k = i + 1; k < n; k++) if (Math.abs(A[k][i]) > Math.abs(A[p][i])) p = k;
    if (Math.abs(A[p][i]) < 1e-14) return null; [A[i], A[p]] = [A[p], A[i]];
    for (let k = 0; k < n; k++) if (k !== i) { const f = A[k][i] / A[i][i]; for (let j = i; j <= n; j++) A[k][j] -= f * A[i][j]; } }
  return A.map((r, i) => r[n] / r[i]); }
function arredondar(c, forma){
  // acha a circunferência/elipse que ele tentou desenhar e põe todos os pontos em cima dela, no mesmo sentido,
  // cobrindo o mesmo arco (aberto) ou a volta inteira (fechado / quase fechado)
  const pts = c.pontos; if (pts.length < 3) return window.aviso('Precisa de 3 pontos ou mais para arredondar.', true);
  const asp = aspImg(); let E = forma === 'circulo' ? ajustarCirculo(pts) : (ajustarElipse(pts) || ajustarCirculo(pts));
  if (!E) return window.aviso('Não consegui achar um círculo para esses pontos (estão quase em linha reta?). Use "endireitar".', true);
  const ct = Math.cos(E.th), st = Math.sin(E.th);
  const ang = pts.map(p => { const x = p[0] - E.cx, y = p[1] * asp - E.cy, xr = x * ct + y * st, yr = -x * st + y * ct; return Math.atan2(yr / E.b, xr / E.a); });
  const des = [0]; for (let i = 1; i < ang.length; i++) { let d = ang[i] - ang[i - 1]; while (d > Math.PI) d -= 2 * Math.PI; while (d < -Math.PI) d += 2 * Math.PI; des.push(des[i - 1] + d); }
  let span = des[des.length - 1]; const sentido = Math.sign(span) || 1;
  const fechar = c.fechado || Math.abs(span) > 1.75 * Math.PI;
  if (fechar) span = sentido * 2 * Math.PI;
  const N = Math.max(8, Math.min(48, Math.round(Math.abs(span) / (2 * Math.PI) * 24) || pts.length)), novo = [];
  const lim = fechar ? N : N + 1;
  for (let k = 0; k < lim; k++) { const t = ang[0] + span * k / N, xr = E.a * Math.cos(t), yr = E.b * Math.sin(t);
    novo.push([E.cx + xr * ct - yr * st, (E.cy + xr * st + yr * ct) / asp]); }
  guardar(); c.pontos = novo; c.fechado = fechar; delete c.alcas; caixaDosPontos(c); c.editado = true;
  mudou(`Percurso ${c.id} arredondado (${forma === 'circulo' ? 'círculo' : 'elipse'}${fechar ? ', volta inteira' : ', mesmo arco'}, ${novo.length} pontos). Os pontos continuam arrastáveis.`); painelCaminho(c); }
function suavizar(c){ const p = c.pontos; if (p.length < 3) return; guardar();
  for (let v = 0; v < 2; v++) { const q = p.map(a => a.slice()); for (let i = 0; i < p.length; i++) { const ini = !c.fechado && (i === 0 || i === p.length - 1); if (ini) continue;
    const a = q[(i - 1 + p.length) % p.length], b = q[(i + 1) % p.length]; p[i] = [0.5 * q[i][0] + 0.25 * (a[0] + b[0]), 0.5 * q[i][1] + 0.25 * (a[1] + b[1])]; } }
  delete c.alcas; caixaDosPontos(c); c.editado = true; mudou(`Percurso ${c.id} suavizado.`); painelCaminho(c); }
function endireitar(c){ const p = c.pontos, n = p.length; if (n < 2) return; guardar();
  const asp = aspImg(), mx = p.reduce((s, q) => s + q[0], 0) / n, my = p.reduce((s, q) => s + q[1] * asp, 0) / n;
  let sxx = 0, sxy = 0, syy = 0; p.forEach(q => { const x = q[0] - mx, y = q[1] * asp - my; sxx += x * x; sxy += x * y; syy += y * y; });
  const th = 0.5 * Math.atan2(2 * sxy, sxx - syy), ux = Math.cos(th), uy = Math.sin(th);
  const t = p.map(q => (q[0] - mx) * ux + (q[1] * asp - my) * uy), t0 = t[0], t1 = t[n - 1];
  c.pontos = p.map((q, i) => { const tt = t0 + (t1 - t0) * i / (n - 1); return [mx + ux * tt, (my + uy * tt) / asp]; });
  c.fechado = false; delete c.alcas; caixaDosPontos(c); c.editado = true; mudou(`Percurso ${c.id} endireitado (reta, pontos igualmente espaçados).`); painelCaminho(c); }
function redistribuir(c){ const A = amostrar(c), n = c.pontos.length; guardar();
  c.pontos = Array.from({length: n}, (_, i) => pontoEm(A, c.fechado ? i / n : i / (n - 1))); delete c.alcas; caixaDosPontos(c); c.editado = true; mudou('Pontos igualmente espaçados.'); painelCaminho(c); }
function painelCaminho(c){
  props.hidden = true; const esf = esferasDo(c), oc = c.ocultos = c.ocultos || [], lz = c.luz || {}, orb = c.orbita || null;
  const sel = [...multi].map(id => elsAt().find(q => q.id === id)).filter(q => q && q.tipo !== 'percurso' && q.percurso_id !== c.id);
  pperc.innerHTML = `<div class="cab"><b>${ICONES.percurso} Percurso ${c.id}</b><span style="flex:1"></span><button class="q" data-a="q" title="como funciona">?</button><button data-a="fechar">✕</button></div>
    <div class="corpo">
      <p class="dica">O percurso é um <b>caminho imaginário separado</b>. As esferas <b>vinculadas</b> andam nele (mexer na esfera não mexe no caminho). Todas no <b>mesmo relógio</b>; nos <b>trechos ocultos</b> ela some suavemente (passa por trás) e volta adiante <b>sem o tempo parar</b>.</p>
      <h5>1 · Forma do caminho</h5>
      <div class="acoes">
        <button data-a="elipse" title="acha a elipse/circunferência que você tentou desenhar e ajusta todos os pontos nela">⭕ arredondar</button>
        <button data-a="circulo" title="igual, mas um círculo perfeito">◯ círculo perfeito</button>
        <button data-a="suave" title="tira os tremidos e mantém a forma">〰 suavizar</button>
        <button data-a="reta" title="deixa reto (linha) com pontos iguais">⟋ endireitar</button>
        <button data-a="igual" title="mesma distância entre os pontos">⋯ espaçar igual</button>
        <button data-a="inverter" title="troca o sentido do movimento">⇄ inverter sentido</button>
      </div>
      <div class="acoes" title="Como no CorelDRAW: cada nó tem uma alça para frente e uma para trás. Arraste o losango: a direção inclina a linha no nó e o comprimento estica a curva. Ctrl = trava em 0°/45°/90° (deixa reto); Shift = as duas alças iguais; Alt = só uma (faz bico).">
        <button data-a="alcas">${mostrarAlcas ? '◆ esconder alças' : '◇ mostrar alças'}</button>
        <button data-a="retos" title="todas as alças zeradas: trechos retos entre os nós (sem curva sobrando)">⟋ trechos retos</button>
        <button data-a="autocurva" title="volta a curva automática em todos os nós">〰 curvas automáticas</button>
      </div>
      <p class="dica" style="margin-top:4px">◆ <b>Alças nos nós</b>: arraste o losango de cada nó. Direção = inclinação, comprimento = quanto estica. <b>Ctrl</b> trava reto (0°/45°/90°), <b>Shift</b> deixa as duas iguais, <b>Alt</b> mexe só uma (bico). Losango azul = alça sua; cinza = automática.</p>
      <label class="lin"><input type="checkbox" data-c="fechado" ${c.fechado ? 'checked' : ''}> caminho fechado (dá a volta sem pular do fim para o começo)</label>
      <label><span>Volta completa em</span><input type="number" data-c="tempo_volta" min="0.5" max="600" step="0.5" value="${c.tempo_volta || 8}" style="width:70px"><b>s</b></label>
      <h5>2 · Trechos ocultos (passa por trás)</h5>
      ${oc.length ? oc.map((o, i) => `<div class="oculto" data-i="${i}">
          <span>some em</span><input type="number" data-o="de" min="0" max="100" step="0.5" value="${o.de}" style="width:58px">%
          <span>volta em</span><input type="number" data-o="ate" min="0" max="100" step="0.5" value="${o.ate}" style="width:58px">%
          <span title="tempo que ela fica escondida; vazio = mesmo ritmo do resto (o caminho escondido tem o tamanho desenhado)">tempo</span><input type="number" data-o="tempo" min="0" max="600" step="0.1" value="${o.tempo ?? ''}" placeholder="auto" style="width:58px">s
          <select data-o="modo" title="o que acontece nesse trecho"><option value="sumir" ${o.modo !== 'baixo' ? 'selected' : ''}>some (fade)</option><option value="baixo" ${o.modo === 'baixo' ? 'selected' : ''}>passa POR BAIXO</option></select>
          ${o.modo === 'baixo' ? `<select data-o="nivel" title="ela passa por baixo dos objetos desta camada para cima (os de camada menor continuam atrás dela)">${[[3, 'por baixo de TUDO (painéis, textos, esferas, botões)'], [4, 'por baixo de cartões, textos, esferas e botões'], [5, 'por baixo de textos, esferas e botões'], [6, 'por baixo das outras esferas e dos botões'], [7, 'por baixo de setas e botões'], [8, 'por baixo de ícones e botões'], [9, 'por baixo só dos botões'], [12, 'quase não passa por baixo (só de camada 12+)']].map(([v, n]) => `<option value="${v}" ${(o.nivel || 9) == v ? 'selected' : ''}>${n}</option>`).join('')}</select>` : ''}
          <button data-a="tirar" title="apagar este trecho">✕</button></div>`).join('') : '<p class="vazio">Nenhum: a esfera fica sempre visível.</p>'}
      <div class="acoes">
        <button data-a="pintar" title="clique e ARRASTE em cima da linha: o trecho por onde o mouse passar fica marcado (muda de cor); ao soltar vira um trecho oculto">🖌 arrastar no caminho</button>
        <button data-a="marcar" title="clique no caminho onde ela SOME e depois onde ela VOLTA">🖱 marcar no caminho</button>
        <button data-a="maisoc" title="novo trecho oculto (ajuste os %)">＋ trecho oculto</button>
      </div>
      <label><span>Suavidade do sumiço (fade)</span><input type="number" data-c="suavidade" min="0" max="5" step="0.05" value="${c.suavidade ?? 0.5}" style="width:70px"><b>s</b></label>
      <h5>3 · Esferas neste percurso (${esf.length})</h5>
      ${esf.length ? esf.map(q => `<div class="esf-lig"><b>${q.id}</b> ${q.texto ? '· ' + q.texto.slice(0, 14) : ''}
          <span>fase</span><select data-f="${q.id}"><option value="auto" ${(q.percurso_fase ?? 'auto') === 'auto' ? 'selected' : ''}>onde está na imagem</option><option value="num" ${(q.percurso_fase ?? 'auto') !== 'auto' ? 'selected' : ''}>%</option></select>
          ${(q.percurso_fase ?? 'auto') !== 'auto' ? `<input type="number" data-fn="${q.id}" min="0" max="100" step="1" value="${Math.round((+q.percurso_fase || 0) * 100)}" style="width:52px">%` : ''}
          <button data-d="${q.id}" title="desvincular">⛓✕</button></div>`).join('') : '<p class="vazio">Nenhuma esfera ainda.</p>'}
      <div class="acoes">
        <button data-a="vinc" title="clique nas esferas, uma por uma, para ligar/desligar deste percurso">🔗 vincular esferas (clique nelas)</button>
        ${sel.length ? `<button data-a="vincsel" title="liga as esferas selecionadas com Shift">🔗 vincular as ${sel.length} selecionadas</button>` : ''}
        ${esf.length > 1 ? '<button data-a="distribuir" title="espalha as esferas igualmente pelo caminho">⚖ distribuir igual</button>' : ''}
        ${esf.length ? '<button data-a="dupesf" title="cópia da primeira esfera, ligada a este percurso">＋ duplicar esfera aqui</button>' : ''}
      </div>
      <h5>4 · Linha que já existe na imagem (embaixo do percurso)</h5>
      <label title="o que fazer com a linha desenhada na própria imagem, embaixo deste percurso"><span>Linha da imagem</span><select data-li="linha_img">${[['', 'mesclar: mantém a da imagem e soma a nova'], ['usar', 'usar a de baixo: só aparece por onde a bolinha passa'], ['substituir', 'substituir: apaga a da imagem e usa a desenhada']].map(([v, n]) => `<option value="${v}" ${(c.linha_img || '') === v ? 'selected' : ''}>${n}</option>`).join('')}</select></label>
      ${c.linha_img ? `<label title="grossura da linha da imagem que vai ser tirada (px). Se sobrar um fio da linha velha, aumente."><span>Largura da linha</span><input type="range" data-li="linha_larg" min="2" max="40" step="1" value="${c.linha_larg ?? 8}"><b>${c.linha_larg ?? 8} px</b></label>` : ''}
      ${c.linha_img === 'usar' ? `<label title="quanto tempo a linha fica aparecendo depois que a bolinha passa"><span>Some depois de</span><input type="range" data-li="linha_tempo" min="0.2" max="8" step="0.1" value="${c.linha_tempo ?? 1.6}"><b>${c.linha_tempo ?? 1.6} s</b></label>` : ''}
      ${c.linha_img ? '<p class="dica">Desenhe o percurso bem em cima da linha da imagem (use ◇ alças ou ⭕ arredondar para acertar). Ao Gerar, o pincel mágico tira a linha velha sozinho, sem estragar o resto.</p>' : ''}
      <h5>5 · ✨ Linha de luz</h5>
      <label><span>Estilo</span><select data-luz="estilo">${[['nenhuma', 'sem linha de luz'], ['fina', 'fina (brilho suave)'], ['multicor', 'multicolorida'], ['brilhos', 'partículas de luz brilhando'], ['grossa', 'mais grossa (cometa)']].map(([v, n]) => `<option value="${v}" ${(lz.estilo || 'nenhuma') === v ? 'selected' : ''}>${n}</option>`).join('')}</select></label>
      ${(lz.estilo || 'nenhuma') !== 'nenhuma' ? `
      <label><span>Cor</span><select data-luz="cor_modo"><option value="esfera" ${(lz.cor || 'esfera') === 'esfera' ? 'selected' : ''}>a mesma da esfera</option><option value="sua" ${(lz.cor || 'esfera') !== 'esfera' ? 'selected' : ''}>escolher</option></select>
        ${(lz.cor || 'esfera') !== 'esfera' ? `<input type="color" data-luz="cor" value="${lz.cor}">` : ''}</label>
      ${lz.estilo === 'multicor' ? `<label title="as cores que correm pela linha"><span>Cores</span>${[0, 1, 2, 3, 4].map(i => `<input type="color" data-luzc="${i}" value="${(lz.cores || PAL_LUZ)[i] || PAL_LUZ[i]}">`).join('')}</label>` : ''}
      <label title="1 = fio de luz, 10 = bem grossa"><span>Espessura</span><input type="range" data-luz="espessura" min="1" max="10" step="0.5" value="${lz.espessura ?? 3}"><b>${lz.espessura ?? 3}</b></label>
      <label title="quanto tempo o rastro atrás da esfera demora para sumir"><span>Rastro some em</span><input type="range" data-luz="rastro" min="0.2" max="6" step="0.1" value="${lz.rastro ?? 1.4}"><b>${lz.rastro ?? 1.4} s</b></label>
      <label title="o caminho inteiro aparece como um fio de luz (0 = só o rastro)"><span>Linha do caminho</span><input type="range" data-luz="caminho" min="0" max="10" step="0.5" value="${lz.caminho ?? 5}"><b>${lz.caminho ?? 5}</b></label>
      <label title="partículas de luz que saem da esfera, piscam e somem"><span>Partículas</span><input type="range" data-luz="brilhos" min="0" max="10" step="0.5" value="${lz.brilhos ?? (lz.estilo === 'brilhos' ? 6 : 0)}"><b>${lz.brilhos ?? (lz.estilo === 'brilhos' ? 6 : 0)}</b></label>` : ''}
      <h5>6 · 🪐 Órbita (gira em volta de uma esfera)</h5>
      ${orb ? `<p class="dica">Centro: <b>${orb.centro}</b>. A parte de trás do círculo passa <b>por trás</b> da esfera; a da frente passa na frente. Mexer nestes controles refaz o círculo (os nós que você arrastou à mão voltam para a elipse).</p>
      <label title="tamanho da órbita em relação à esfera do centro"><span>Tamanho</span><input type="range" data-orb="k" min="1.05" max="4" step="0.05" value="${orb.k ?? 1.6}"><b>${(orb.k ?? 1.6).toFixed(2)}×</b></label>
      <label title="1 = círculo visto de frente; perto de 0 = órbita bem deitada (vista de lado)"><span>Inclinação</span><input type="range" data-orb="achatado" min="0.05" max="1" step="0.01" value="${orb.achatado ?? 0.72}"><b>${Math.round((orb.achatado ?? 0.72) * 100)}</b></label>
      <label title="gira a órbita (graus)"><span>Ângulo</span><input type="range" data-orb="ang" min="-90" max="90" step="1" value="${orb.ang ?? -12}"><b>${orb.ang ?? -12}°</b></label>
      <label class="lin" title="desligado: a linha de luz passa por trás do rosto da esfera (só a bolinha passa na frente)"><input type="checkbox" data-orbc="cruza" ${orb.cruza ? 'checked' : ''}> a linha pode cruzar na frente da esfera</label>
      <label><span>Lado de trás</span><select data-orb="atras"><option value="cima" ${orb.atras !== 'baixo' ? 'selected' : ''}>em cima (vista de cima)</option><option value="baixo" ${orb.atras === 'baixo' ? 'selected' : ''}>embaixo (vista de baixo)</option></select></label>
      <div class="acoes"><button data-a="orb_centro" title="clique na esfera que vai ser o centro">🎯 trocar o centro</button><button data-a="orb_tirar" title="deixa de ser órbita (o caminho fica como está)">✕ não é mais órbita</button></div>`
      : `<div class="acoes"><button data-a="orb_centro" title="clique na esfera que vai ser o centro de gravidade: este caminho vira uma órbita em volta dela">🎯 escolher a esfera do centro</button></div>`}
      <h5>7 · Troca de órbita e de cor</h5>
      <label title="depois de dar as voltas, no ponto em que os dois caminhos mais se aproximam, a esfera passa para o outro (como se a gravidade da outra esfera a puxasse)"><span>Depois de</span><input type="number" data-dep="voltas" min="1" max="50" step="1" value="${(c.depois || {}).voltas || 1}" style="width:52px"><span>volta(s) passa para</span>
        <select data-dep="id"><option value="">ninguém (fica aqui)</option>${elsAt().filter(q => q.tipo === 'percurso' && q.id !== c.id && !q.ignorar).map(q => `<option value="${q.id}" ${(c.depois || {}).id === q.id ? 'selected' : ''}>${q.id}${q.orbita ? ' (órbita de ' + q.orbita.centro + ')' : ''}</option>`).join('')}</select></label>
      <label title="passando perto (ou na frente) de outra esfera, ela muda para a cor daquela esfera, rápido e suave"><span>Cor perto de outra esfera</span><select data-c2="cor_troca">${[['', 'não muda'], ['pega', 'pega a cor e fica com ela'], ['perto', 'só enquanto está perto']].map(([v, n]) => `<option value="${v}" ${(c.cor_troca || '') === v ? 'selected' : ''}>${n}</option>`).join('')}</select></label>
      <p class="dica">💡 Pontos tortos? <b>⭕ arredondar</b> acha a circunferência que você quis desenhar. Os pontos continuam arrastáveis; arraste um ponto para fora da imagem para o caminho sair da página. <b>Por padrão a esfera passa POR TRÁS dos botões, textos e das outras esferas</b> (até das marcadas depois); para ela passar na frente, marque isso no painel da esfera.</p>
    </div>`;
  pperc.hidden = false;
  const b = (k, fn) => { const x = pperc.querySelector(`[data-a="${k}"]`); if (x) x.onclick = fn; };
  b('fechar', () => { pperc.hidden = true; });
  b('q', ev => mostrarBalao('percurso', ev.currentTarget));
  b('alcas', () => { mostrarAlcas = !mostrarAlcas; window.desenhar(); painelCaminho(c); });
  b('retos', () => { guardar(); c.alcas = c.pontos.map(() => ({o: [0, 0], i: [0, 0]})); c.editado = true; mudou('Trechos retos entre os nós (alças zeradas). Puxe uma alça para curvar onde quiser.'); });
  b('autocurva', () => { guardar(); delete c.alcas; c.editado = true; mudou('Curvas automáticas em todos os nós.'); });
  b('elipse', () => arredondar(c, 'elipse')); b('circulo', () => arredondar(c, 'circulo')); b('suave', () => suavizar(c)); b('reta', () => endireitar(c)); b('igual', () => redistribuir(c));
  b('inverter', () => { guardar(); c.pontos.reverse(); if (c.alcas) { while (c.alcas.length < c.pontos.length) c.alcas.push(null); c.alcas = c.alcas.slice(0, c.pontos.length).reverse().map(a => a ? {o: a.i, i: a.o} : null); } oc.forEach(o => { const de = 100 - o.ate, ate = 100 - o.de; o.de = +de.toFixed(1); o.ate = +ate.toFixed(1); }); mudou('Sentido invertido.'); painelCaminho(c); });
  b('maisoc', () => { guardar(); oc.push({de: 40, ate: 60, tempo: null}); mudou(); painelCaminho(c); });
  b('pintar', () => { pintandoOculto = {c, u0: null}; usar('selecionar'); pintandoOculto = {c, u0: null}; window.desenhar(); window.aviso('Clique em cima da linha e ARRASTE até onde a esfera deve voltar. Solte para marcar.'); });
  b('marcar', () => { marcandoOculto = {c, de: null}; window.desenhar(); usar('selecionar'); marcandoOculto = {c, de: null}; window.desenhar(); window.aviso('Clique NO CAMINHO onde a esfera some (entra por trás)…'); });
  b('vinc', () => { modoVincular = {pid: c.id}; window.desenhar(); window.aviso(`Clique nas esferas para ligar/desligar do percurso ${c.id}. Esc (ou clique fora) termina.`); });
  b('vincsel', () => { guardar(); sel.forEach(q => vincular(q, c)); mudou(`${sel.map(q => q.id).join(', ')} ligadas ao percurso ${c.id}.`); painelCaminho(c); });
  b('distribuir', () => { guardar(); esf.forEach((q, i) => q.percurso_fase = +(i / esf.length).toFixed(4)); mudou('Esferas espalhadas igualmente no caminho.'); painelCaminho(c); });
  b('dupesf', () => { const q0 = esf[0]; duplicar(q0); const nq = window.selecionado; if (nq) { nq.percurso_id = c.id; nq.percurso_fase = (((+q0.percurso_fase) || 0) + 0.5) % 1; } window.selecionar(c); });
  pperc.querySelectorAll('[data-c]').forEach(i => i.onchange = () => { guardar(); const k = i.dataset.c;
    if (k === 'fechado') c.fechado = i.checked; else c[k] = parseFloat(i.value); c.editado = true; mudou(); });
  pperc.querySelectorAll('.oculto').forEach(d => { const o = oc[+d.dataset.i];
    // (10/11 20:23, Douglas) clicar/passar num trecho da lista: ESSE pedaço pisca no caminho (para saber qual é antes de mexer/apagar)
    const focar = () => { trechoFoco = {c, o}; pperc.querySelectorAll('.oculto').forEach(x => x.classList.toggle('foco', x === d)); pulsarTrecho(); };
    d.addEventListener('pointerdown', focar); d.addEventListener('focusin', focar); d.addEventListener('mouseenter', focar);
    if (trechoFoco && trechoFoco.c === c && trechoFoco.o === o) d.classList.add('foco');
    d.querySelectorAll('[data-o]').forEach(i => i.onchange = () => { guardar(); const k = i.dataset.o;
      if (k === 'modo') { o.modo = i.value; if (o.modo === 'baixo' && !o.nivel) o.nivel = 9; c.editado = true; mudou(); painelCaminho(c); return; }
      if (k === 'nivel') { o.nivel = +i.value; c.editado = true; mudou(); return; }
      o[k] = i.value === '' ? null : Math.max(0, parseFloat(i.value)); if (k !== 'tempo') o[k] = Math.min(100, o[k] || 0); c.editado = true; mudou(); });
    d.querySelector('[data-a="tirar"]').onclick = () => { guardar(); oc.splice(+d.dataset.i, 1); trechoFoco = null; mudou(); painelCaminho(c); }; });
  pperc.querySelectorAll('[data-f]').forEach(s_ => s_.onchange = () => { const q = elsAt().find(e => e.id === s_.dataset.f); guardar(); q.percurso_fase = s_.value === 'auto' ? 'auto' : 0; mudou(); painelCaminho(c); });
  pperc.querySelectorAll('[data-fn]').forEach(i => i.onchange = () => { const q = elsAt().find(e => e.id === i.dataset.fn); guardar(); q.percurso_fase = Math.max(0, Math.min(100, parseFloat(i.value) || 0)) / 100; mudou(); });
  pperc.querySelectorAll('[data-d]').forEach(x => x.onclick = () => { const q = elsAt().find(e => e.id === x.dataset.d); guardar(); delete q.percurso_id; if (q.movimento === 'percurso') q.movimento = 'auto'; mudou(); painelCaminho(c); });
  // (11/11, Douglas) linha de luz, órbita, troca de órbita e troca de cor
  const vivo = (i, fn) => { i.oninput = () => { const v = i.nextElementSibling; if (v && v.tagName === 'B') v.textContent = i.dataset.orb === 'ang' ? i.value + '°' : i.dataset.orb === 'k' ? (+i.value).toFixed(2) + '×' : i.dataset.orb === 'achatado' ? Math.round(i.value * 100) : i.dataset.luz === 'rastro' ? i.value + ' s' : i.value; fn(true); }; i.onchange = () => fn(false); };
  pperc.querySelectorAll('[data-luz]').forEach(i => { const k = i.dataset.luz, apl = (soVer) => { if (!soVer) guardar(); c.luz = c.luz || {};
      if (k === 'estilo') c.luz.estilo = i.value; else if (k === 'cor_modo') c.luz.cor = i.value === 'esfera' ? 'esfera' : (c.luz.cor && c.luz.cor !== 'esfera' ? c.luz.cor : '#9fd8ff');
      else if (k === 'cor') c.luz.cor = i.value; else c.luz[k] = parseFloat(i.value);
      c.editado = true; if (soVer) return; mudou(); if (k === 'estilo' || k === 'cor_modo') painelCaminho(c); };
    if (i.type === 'range') vivo(i, apl); else i.onchange = () => apl(false); });
  pperc.querySelectorAll('[data-luzc]').forEach(i => i.onchange = () => { guardar(); c.luz.cores = (c.luz.cores || PAL_LUZ).slice(); c.luz.cores[+i.dataset.luzc] = i.value; c.editado = true; mudou(); });
  pperc.querySelectorAll('[data-orb]').forEach(i => { const k = i.dataset.orb, apl = (soVer) => { if (!soVer) guardar();
      c.orbita[k] = k === 'atras' ? i.value : parseFloat(i.value); if (k !== 'atras') pontosOrbita(c); c.editado = true; window.desenhar(); if (!soVer) mudou(); };
    if (i.type === 'range') vivo(i, apl); else i.onchange = () => apl(false); });
  pperc.querySelectorAll('[data-li]').forEach(i => { const k = i.dataset.li;
    if (i.type === 'range') i.oninput = () => { const v = i.nextElementSibling; if (v) v.textContent = i.value + (k === 'linha_tempo' ? ' s' : ' px'); };
    i.onchange = () => { guardar(); if (k === 'linha_img') { if (i.value) c.linha_img = i.value; else delete c.linha_img; } else c[k] = parseFloat(i.value);
      c.editado = true; mudou(k === 'linha_img' && c.linha_img ? 'Ao Gerar, a linha da imagem embaixo do percurso é tirada sozinha' + (c.linha_img === 'usar' ? ' e volta só por onde a bolinha passa.' : '.') : ''); if (k === 'linha_img') painelCaminho(c); }; });
  pperc.querySelectorAll('[data-orbc]').forEach(i => i.onchange = () => { guardar(); c.orbita.cruza = i.checked; c.editado = true; mudou(); });
  b('orb_tirar', () => { guardar(); delete c.orbita; c.editado = true; mudou('O caminho continua igual, mas não é mais órbita.'); painelCaminho(c); });
  b('orb_centro', () => { escolhendoCentro = c; window.desenhar(); window.aviso('Clique na esfera que vai ser o CENTRO da órbita (Esc cancela).'); });
  pperc.querySelectorAll('[data-dep]').forEach(i => i.onchange = () => { guardar(); c.depois = c.depois || {};
    if (i.dataset.dep === 'id') { if (i.value) c.depois.id = i.value; else delete c.depois; } else c.depois.voltas = Math.max(1, parseInt(i.value) || 1);
    if (c.depois && !c.depois.id) delete c.depois; c.editado = true; mudou(c.depois ? `Depois de ${c.depois.voltas || 1} volta(s) a esfera passa para o percurso ${c.depois.id}. Para ela voltar, faça o mesmo no outro percurso.` : ''); });
  pperc.querySelectorAll('[data-c2]').forEach(i => i.onchange = () => { guardar(); if (i.value) c.cor_troca = i.value; else delete c.cor_troca; c.editado = true; mudou(); });
}
const PAL_LUZ = ['#ff5ad1', '#9a6bff', '#3fd0ff', '#5dffb0', '#ffd36b'];
let escolhendoCentro = null;
// ÓRBITA: elipse em volta da esfera do centro (tamanho × raio, inclinação = quanto ela está deitada, ângulo)
function pontosOrbita(c){ const o = c.orbita, ce = o && elsAt().find(q => q.id === o.centro); if (!ce || ce.cx === undefined) return;
  const asp = aspImg(), rx = ce.r * (o.k ?? 1.6), ry = rx * (o.achatado ?? 0.72), a = (o.ang ?? -12) * Math.PI / 180, n = 48;
  c.pontos = [...Array(n)].map((_, i) => { const t = 2 * Math.PI * i / n, x = rx * Math.cos(t) * Math.cos(a) - ry * Math.sin(t) * Math.sin(a),
    y = rx * Math.cos(t) * Math.sin(a) + ry * Math.sin(t) * Math.cos(a); return [ce.cx + x, ce.cy + y / asp]; });
  delete c.alcas; c.fechado = true; caixaDosPontos(c); }
function criarOrbita(ce, c){ guardar();
  if (!c) { c = {id: novoIdCaminho(), tipo: 'percurso', pontos: [], fechado: true, tempo_volta: 8, suavidade: 0.5, ocultos: [], manual: true, editado: true, texto: '',
    luz: {estilo: 'fina', cor: 'esfera', espessura: 3, rastro: 1.4, caminho: 5}}; elsAt().push(c); }
  c.orbita = Object.assign({k: 1.6, achatado: 0.72, ang: -12, atras: 'cima'}, c.orbita || {}, {centro: ce.id}); pontosOrbita(c); c.editado = true;
  const sel = [...multi].map(id => elsAt().find(q => q.id === id)).filter(q => q && q !== ce && q.tipo === 'esfera' && (q.r || 0) < (ce.r || 0));
  sel.forEach(q => vincular(q, c));
  window.selecionar(c);
  mudou(`Órbita ${c.id} em volta de ${ce.id}${sel.length ? ' com ' + sel.map(q => q.id).join(', ') : ''}. Vincule as esferas pequenas no painel (🔗) e ajuste tamanho, inclinação e ângulo.`);
  return c; }
window.criarOrbita = criarOrbita;
window.escolherCentro = (el) => { if (!escolhendoCentro) return false; const c = escolhendoCentro; escolhendoCentro = null;
  if (el && el.tipo === 'esfera') criarOrbita(el, c); else { window.aviso('Isso não é uma esfera. Cancelado.'); window.desenhar(); } return true; };
window.cancelarCentro = () => { if (escolhendoCentro) { escolhendoCentro = null; window.desenhar(); return true; } return false; };
window.painelCaminho = painelCaminho;
// marcações antigas (pontos guardados dentro da esfera) viram percurso separado e ligado
window.migrarPercursos = () => { const els = elsAt(), porChave = {}; let n = 0;
  els.filter(e => (e.percursos || []).some(p => p.length >= 2) && !e.percurso_id).forEach(e => {
    const pts = e.percursos.filter(p => p.length >= 2).reduce((a, p) => a.concat(p), []), chave = e.percurso_grupo ? 'g:' + e.percurso_grupo : JSON.stringify(pts);
    let c = porChave[chave];
    if (!c) { const ini = +e.percurso_sumir || 0, fim = +e.percurso_reaparecer || 0;
      c = {id: novoIdCaminho(), tipo: 'percurso', pontos: pts.map(p => p.slice()), fechado: false, tempo_volta: (+e.velocidade || 6) * e.percursos.length,
           suavidade: e.percurso_suavidade ?? 0.5, ocultos: fim > ini ? [{de: ini, ate: fim, tempo: null}] : [], manual: true, editado: true, texto: ''};
      caixaDosPontos(c); els.push(c); porChave[chave] = c; n++; }
    e.percurso_id = c.id; e.movimento = 'percurso'; e.percurso_fase = e.percurso_fase === undefined || e.percurso_fase === null || e.percurso_fase === 0 ? 'auto' : e.percurso_fase;
    delete e.percursos; });
  return n; };
// desenho dos percursos, trechos ocultos, fases e seleção múltipla (chamado no fim do desenhar)
// (10/11) faixa fixa que diz em que modo o editor está (vincular / marcar trecho oculto), com botão de concluir
const faixa = document.createElement('div'); faixa.id = 'faixa-modo'; faixa.hidden = true; $('#area-esq').appendChild(faixa);
{ const st = document.createElement('style'); st.textContent = `#faixa-modo{position:absolute;left:70px;right:12px;top:8px;z-index:12;display:flex;gap:10px;align-items:center;
  padding:8px 12px;border-radius:10px;background:#3a2f00f0;border:1px solid #ffd84d;color:#fff4c2;font-size:13px;box-shadow:0 6px 20px #0008}
  #faixa-modo[hidden]{display:none}#faixa-modo b{color:#ffd84d}#faixa-modo button{padding:4px 12px;margin-left:auto}`; document.head.appendChild(st); }
function atualizarFaixa(){
  let t = '';
  if (modoVincular && modoVincular.ids) t = `<b>🔗 VINCULANDO ${modoVincular.ids.join(', ')}</b> — clique na LINHA do percurso que elas devem seguir.`;
  else if (modoVincular && modoVincular.pid) { const c = caminhoPorId(modoVincular.pid), n = c ? esferasDo(c).length : 0;
    t = `<b>🔗 VINCULANDO ao percurso ${modoVincular.pid}</b> — clique em cada esfera para ligar (anel amarelo) ou desligar. Ligadas: ${n}.`; }
  else if (pintandoOculto) t = `<b>🖌 TRECHO OCULTO</b> — clique na linha e arraste até onde ela volta; solte para marcar${pintandoOculto.u0 !== null ? ' (' + Math.abs(pintandoOculto.acc * 100).toFixed(1) + '% do caminho)' : ''}.`;
  else if (escolhendoCentro) t = `<b>🎯 ÓRBITA do percurso ${escolhendoCentro.id}</b> — clique na esfera que vai ser o CENTRO (a gravidade). Esc cancela.`;
  else if (marcandoOculto) t = `<b>👻 TRECHO OCULTO</b> — clique na linha onde a esfera ${marcandoOculto.de === null ? 'SOME' : 'VOLTA (some em ' + marcandoOculto.de + '%)'}.`;
  if (!t) { faixa.hidden = true; return; }
  faixa.innerHTML = t + '<button type="button">✓ concluir</button>'; faixa.hidden = false;
  faixa.querySelector('button').onclick = () => { const pid = (modoVincular && modoVincular.pid) || (pintandoOculto && pintandoOculto.c.id) || (escolhendoCentro && escolhendoCentro.id); escolhendoCentro = null; modoVincular = null; marcandoOculto = null; pintandoOculto = null; faixa.hidden = true;
    const c = pid && caminhoPorId(pid); if (c) window.selecionar(c); else window.desenhar(); };
}
function tfDesenhar(c, w, h){
  // (12/11) tirar fundo: a camada da seleção inteligente (removido apagado, mantido verde) e os traços manter/remover
  const tfq = elsAt().find(q => q.tipo === 'tirar_fundo' && !q.ignorar), tfv = tfq && (ferramenta === 'tirarfundo' || window.selecionado === tfq);
  if (tfv && tfCamada && tfCamada.complete && tfCamada.naturalWidth) { c.save(); c.drawImage(tfVer === 'resultado' && tfResultado && tfResultado.complete ? tfResultado : tfCamada, 0, 0, w, h); c.restore(); }
  if (tfv) (tfq.tracos || []).forEach((t, i) => { const cor = (tfq.modos || [])[i] === '-' ? '#ff5a5a' : '#5ee08a'; c.save(); c.globalAlpha = .55; c.strokeStyle = cor; c.lineCap = 'round'; c.lineJoin = 'round';
    c.lineWidth = Math.max(1, ((tfq.raios || [])[i] || raioNit) * 2 * w); c.beginPath(); t.forEach((p, k) => k ? c.lineTo(p[0] * w, p[1] * h) : c.moveTo(p[0] * w, p[1] * h)); c.stroke(); c.restore(); });
  if (pintNit && pintNit.tipo === 'tirar_fundo') { const t = pintNit.pts; c.save(); c.globalAlpha = .6; c.strokeStyle = pintNit.modo === '-' ? '#ff5a5a' : '#5ee08a'; c.lineCap = 'round'; c.lineJoin = 'round'; c.lineWidth = Math.max(1, raioNit * 2 * w);
    c.beginPath(); t.forEach((p, k) => k ? c.lineTo(p[0] * w, p[1] * h) : c.moveTo(p[0] * w, p[1] * h)); if (t.length === 1) c.lineTo(t[0][0] * w + .5, t[0][1] * h); c.stroke(); c.restore(); }
}
window.desenharExtra = (c, w, h) => { atualizarFaixa(); if (ferramenta === 'tirarfundo') { tfDesenhar(c, w, h); return; }
  const tracoNit = (pts, r, sel, tp) => { c.save(); c.globalAlpha = sel ? .42 : .28; c.strokeStyle = tp === 'sumir' ? '#ff5ad1' : tp === 'treino' ? '#3bf0ff' : '#ffe14d'; c.lineCap = 'round'; c.lineJoin = 'round'; c.lineWidth = Math.max(1, r * 2 * w);
    c.beginPath(); pts.forEach((p, k) => k ? c.lineTo(p[0] * w, p[1] * h) : c.moveTo(p[0] * w, p[1] * h)); if (pts.length === 1) c.lineTo(pts[0][0] * w + .5, pts[0][1] * h); c.stroke(); c.restore(); };
  elsAt().forEach(q => { if ((q.tipo === 'nitido' || q.tipo === 'sumir' || q.tipo === 'treino') && !q.ignorar) (q.tracos || []).forEach(t => tracoNit(t, q.raio || raioNit, q === window.selecionado, q.tipo)); });
  const tfSo = tfDesenhar(c, w, h);
  elsAt().forEach(q => { if (q.tipo === 'paleta' && q._previa && q._previa.im.complete) { const [px, py, pw, ph] = q._previa.caixa; c.drawImage(q._previa.im, px * w, py * h, pw * w, ph * h); } });
  if (pintNit && pintNit.tipo !== 'tirar_fundo') tracoNit(pintNit.pts, pintNit.el ? (pintNit.el.raio || raioNit) : raioNit, true, pintNit.tipo);
  if (tracoVento && tracoVento.length > 1) { c.save(); c.strokeStyle = '#bfe6ff'; c.lineWidth = 3; c.setLineDash([8, 5]); c.lineCap = 'round'; c.beginPath();
    tracoVento.forEach((p, k) => k ? c.lineTo(p[0] * w, p[1] * h) : c.moveTo(p[0] * w, p[1] * h)); c.stroke(); c.setLineDash([]);
    const a = tracoVento[0]; c.fillStyle = '#bfe6ff'; c.beginPath(); c.arc(a[0] * w, a[1] * h, 4, 0, 7); c.fill(); c.font = 'bold 11px Segoe UI'; c.fillText('longe (nasce)', a[0] * w + 7, a[1] * h - 6); c.restore(); }
  // vento ligado num caminho: mostra onde nasce (longe) e a ponta (perto)
  elsAt().forEach(q => { if (q.tipo !== 'vento' || q.ignorar || !q.percurso_id) return; const p = elsAt().find(z => z.id === q.percurso_id); if (!p || !(p.pontos || []).length) return;
    const P = p.pontos, a = P[0], b = P[P.length - 1], b0 = P[Math.max(0, P.length - 2)], an = Math.atan2((b[1] - b0[1]) * h, (b[0] - b0[0]) * w); c.save(); c.fillStyle = '#bfe6ff'; c.strokeStyle = '#0008'; c.lineWidth = 3;
    c.beginPath(); c.arc(a[0] * w, a[1] * h, 4, 0, 7); c.fill(); c.translate(b[0] * w, b[1] * h); c.rotate(an); c.beginPath(); c.moveTo(10, 0); c.lineTo(-6, -7); c.lineTo(-6, 7); c.closePath(); c.stroke(); c.fill(); c.restore(); });
  elsAt().forEach(q => { if (q.ignorar) return;
    if (q.sugestao) { c.save(); const [x_, y_] = q.caixa; c.font = 'bold 10px Segoe UI'; const t_ = q === window.selecionado ? '✨ dele — apague se não quiser' : '✨';
      const tw = c.measureText(t_).width + 8; c.fillStyle = '#000a'; c.fillRect(x_ * w, y_ * h - 15, tw, 14); c.fillStyle = '#ffd84d'; c.fillText(t_, x_ * w + 4, y_ * h - 4); c.restore(); }
    if (q.tipo === 'esfera' && q.nao_achada && !q.criar_se_nao_achar) { c.save(); c.strokeStyle = '#ff3b3b'; c.lineWidth = 2; c.setLineDash([4, 3]);
      c.beginPath(); c.arc(q.cx * w, q.cy * h, q.r * w, 0, 7); c.stroke(); c.setLineDash([]); c.fillStyle = '#ff3b3b'; c.font = 'bold 11px Segoe UI';
      c.fillText('não achei esfera', q.cx * w - q.r * w, q.cy * h + q.r * w + 12); c.restore(); }
    if ((q.contorno || []).length >= 3) { const ed = editandoContorno === q; c.save(); c.strokeStyle = ed ? '#ff9f43' : (window.CORES[q.tipo] || '#ffd84d'); c.lineWidth = ed ? 2.5 : 1.6; c.setLineDash(ed ? [] : [5, 3]);
      c.beginPath(); q.contorno.forEach((p, k) => k ? c.lineTo(p[0] * w, p[1] * h) : c.moveTo(p[0] * w, p[1] * h)); c.closePath(); c.stroke();
      if (ed) { c.fillStyle = '#ff9f4322'; c.fill(); q.contorno.forEach(p => { c.fillStyle = '#fff'; c.strokeStyle = '#ff9f43'; c.lineWidth = 1.5; c.fillRect(p[0] * w - 4, p[1] * h - 4, 8, 8); c.strokeRect(p[0] * w - 4, p[1] * h - 4, 8, 8); }); }
      c.restore(); }
    if (multi.has(q.id) && q.tipo !== 'percurso') { c.save(); c.strokeStyle = '#fff'; c.lineWidth = 2; c.setLineDash([3, 3]); const [x, y, bw, bh] = q.caixa;
      c.strokeRect(x * w - 3, y * h - 3, bw * w + 6, bh * h + 6); c.restore(); } });
  elsAt().filter(q => q.tipo === 'percurso' && !q.ignorar && !oculto(q) && (q.pontos || []).length >= 2).forEach(q => {
    const A = amostrar(q), forte = window.selecionado === q || (window.selecionado && window.selecionado.percurso_id === q.id) || window.realce === q.id;
    const oc = (q.ocultos || []).filter(o => Math.abs((o.ate || 0) - (o.de || 0)) > 0.01);
    const dentroO = (o, u) => o.de <= o.ate ? (u * 100 >= o.de && u * 100 <= o.ate) : (u * 100 >= o.de || u * 100 <= o.ate);
    const escondido = u => { const o = oc.find(o => dentroO(o, u)); return o ? (o.modo === 'baixo' ? 'baixo' : 'sumir') : null; };
    const po = pintandoOculto && pintandoOculto.c === q && pintandoOculto.u0 !== null ? pintandoOculto : null;
    const pintado = u => { if (!po) return false; const a0 = po.acc >= 0 ? po.u0 : po.u0 + po.acc, a1 = po.acc >= 0 ? po.u0 + po.acc : po.u0;
      return [u, u + 1, u - 1].some(v => v >= a0 && v <= a1); };
    c.save(); c.lineWidth = forte ? 3 : 2;
    for (let i = 1; i < A.xs.length; i++) { const um = (A.s[i] + A.s[i - 1]) / 2, oc_ = escondido(um);
      const pt_ = pintado(um);
      c.strokeStyle = pt_ ? '#ff4fd8' : oc_ === 'baixo' ? '#4fd8ff' : oc_ ? '#ff6b8a' : '#ffe14d'; c.globalAlpha = pt_ ? 1 : oc_ ? 0.85 : (forte ? 1 : 0.7);
      c.setLineDash(pt_ ? [] : oc_ === 'baixo' ? [6, 3] : oc_ ? [2, 5] : [8, 5]); c.lineWidth = pt_ ? 6 : oc_ ? (forte ? 4 : 3) : (forte ? 3 : 2);
      c.beginPath(); c.moveTo(A.xs[i - 1] * w, A.ys[i - 1] * h); c.lineTo(A.xs[i] * w, A.ys[i] * h); c.stroke(); }
    c.setLineDash([]); c.globalAlpha = 1;
    // setas de sentido ao longo do caminho
    [0.25, 0.5, 0.75, 0.98].forEach(u => { const p = pontoEm(A, u), p2 = pontoEm(A, Math.max(0, u - 0.01)), ang = Math.atan2((p[1] - p2[1]) * h, (p[0] - p2[0]) * w);
      c.fillStyle = '#ffe14d'; c.beginPath(); c.moveTo(p[0] * w, p[1] * h); c.lineTo(p[0] * w - 10 * Math.cos(ang - .45), p[1] * h - 10 * Math.sin(ang - .45));
      c.lineTo(p[0] * w - 10 * Math.cos(ang + .45), p[1] * h - 10 * Math.sin(ang + .45)); c.closePath(); c.fill(); });
    oc.forEach(o => [[o.de, o.modo === 'baixo' ? 'desce p/ camada ' + (o.nivel || 9) : 'some', o.modo === 'baixo' ? '#4fd8ff' : '#ff8a9a'], [o.ate, 'volta', '#7dffb0']].forEach(([f, txt, cor]) => { const p = pontoEm(A, f / 100);
      c.fillStyle = cor; c.strokeStyle = '#000'; c.lineWidth = 1; c.beginPath(); c.arc(p[0] * w, p[1] * h, 5, 0, 7); c.fill(); c.stroke();
      c.font = 'bold 10px Segoe UI'; c.fillText(txt + ' ' + Math.round(f) + '%', p[0] * w + 7, p[1] * h - 5); }));
    const p0 = pontoEm(A, 0); c.fillStyle = '#ffe14d'; c.font = 'bold 11px Segoe UI'; c.fillText(`${q.id} · ${esferasDo(q).length} esfera(s)`, p0[0] * w + 8, p0[1] * h + 14);
    if (forte && mostrarAlcas && window.selecionado === q && !(trechoFoco && trechoFoco.c === q)) { const n = q.pontos.length, ab = !q.fechado || n < 3;
      q.pontos.forEach((pt, k) => { const A_ = alcaNo(q, k);
        [['o', A_.o], ['i', A_.i]].forEach(([lado, v]) => { if (ab && ((lado === 'o' && k === n - 1) || (lado === 'i' && k === 0))) return;
          const X = (pt[0] + v[0]) * w, Y = (pt[1] + v[1]) * h; c.strokeStyle = A_.auto ? '#ffffff66' : '#4fd8ff'; c.lineWidth = 1.2; c.setLineDash([]);
          c.beginPath(); c.moveTo(pt[0] * w, pt[1] * h); c.lineTo(X, Y); c.stroke();
          c.fillStyle = A_.auto ? '#c8c8d8' : '#4fd8ff'; c.save(); c.translate(X, Y); c.rotate(Math.PI / 4); c.fillRect(-3.5, -3.5, 7, 7); c.strokeStyle = '#000'; c.strokeRect(-3.5, -3.5, 7, 7); c.restore(); }); }); }
    if (forte) q.pontos.forEach((pt, k) => { c.fillStyle = k === 0 ? '#7dffb0' : '#fff'; c.strokeStyle = '#000'; c.lineWidth = 1; c.beginPath(); c.arc(pt[0] * w, pt[1] * h, 5, 0, 7); c.fill(); c.stroke(); });
    if (forte) esferasDo(q).forEach(e => { if (e.cx === undefined && !e.caixa) return; const ex = e.cx ?? (e.caixa[0] + e.caixa[2] / 2), ey = e.cy ?? (e.caixa[1] + e.caixa[3] / 2);
      const u = (e.percurso_fase ?? 'auto') === 'auto' ? uMaisPerto(A, ex, ey, w, h)[0] : +e.percurso_fase, p = pontoEm(A, u);
      c.strokeStyle = '#7fe0ff'; c.setLineDash([2, 3]); c.beginPath(); c.moveTo(ex * w, ey * h); c.lineTo(p[0] * w, p[1] * h); c.stroke(); c.setLineDash([]);
      c.fillStyle = '#7fe0ff'; c.beginPath(); c.arc(p[0] * w, p[1] * h, 4, 0, 7); c.fill(); });
    // trecho escolhido na lista: desenhado POR CIMA de tudo (pontos/alças), grosso e piscando em magenta
    if (trechoFoco && trechoFoco.c === q && (q.ocultos || []).includes(trechoFoco.o) && !pperc.hidden) { const o = trechoFoco.o, f = .5 + .5 * Math.sin(performance.now() / 160);
      c.save(); c.setLineDash([]); c.lineCap = 'round'; c.shadowColor = '#ff4fd8'; c.shadowBlur = 14 * f + 4;
      for (let i = 1; i < A.xs.length; i++) { const um = (A.s[i] + A.s[i - 1]) / 2; if (!dentroO(o, um)) continue;
        c.beginPath(); c.moveTo(A.xs[i - 1] * w, A.ys[i - 1] * h); c.lineTo(A.xs[i] * w, A.ys[i] * h);
        c.shadowBlur = 0; c.strokeStyle = '#000'; c.lineWidth = 12 + 5 * f; c.stroke();
        c.shadowBlur = 14 * f + 4; c.strokeStyle = `rgb(255,${Math.round(40 + 60 * f)},${Math.round(200 + 40 * f)})`; c.lineWidth = 7 + 4 * f; c.stroke(); }
      c.restore(); }
    c.restore(); });
};

// ---------- geometria
function posNorm(e){ const r = $('#sobre').getBoundingClientRect(); return [(e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height, r.width, r.height]; }
function curvaDe(el){   // seta detectada sem curva: monta início/controle/fim a partir da caixa e da direção
  if (el.curva) return el.curva;
  const [x, y, w, h] = el.caixa, d = (el.dados && el.dados.dx !== undefined) ? el.dados : {dx: 1, dy: 0};
  const im = $('#img-orig'), asp = im.naturalHeight / im.naturalWidth, cx = x + w / 2, cy = y + h / 2;
  const L = Math.hypot(w, h * asp) / 2, n = Math.hypot(d.dx, d.dy) || 1, ux = d.dx / n, uy = d.dy / n;
  el.curva = [[cx - ux * L, cy - uy * L / asp], [cx, cy], [cx + ux * L, cy + uy * L / asp]];
  return el.curva;
}
// ---------- marcação de esfera: primeiro PROCURA a esfera que já existe; só cria se o usuário mandar
function areaIntersec(d, r1, r2){     // área comum de dois círculos (em unidades de x)
  if (d >= r1 + r2) return 0;
  if (d <= Math.abs(r1 - r2)) return Math.PI * Math.min(r1, r2) ** 2;
  const a = (r1 * r1 - r2 * r2 + d * d) / (2 * d), b = d - a;
  return r1 * r1 * Math.acos(a / r1) - a * Math.sqrt(Math.max(0, r1 * r1 - a * a)) +
         r2 * r2 * Math.acos(b / r2) - b * Math.sqrt(Math.max(0, r2 * r2 - b * b)); }
function esferasNaArea(cx, cy, r, asp){
  // marcou "mais para o lado"? ainda acha: basta a marcação cobrir uma parte razoável da esfera achada
  const els = window.atual.analise.elementos.filter(e => !e.ignorar && e.tipo === 'esfera' && e.cx !== undefined && !e.planeta);
  let melhor = null, nota = 0;
  for (const el of els) {
    const R = el.r, d = Math.hypot(el.cx - cx, (el.cy - cy) * asp);
    const inter = areaIntersec(d, r, R), frac = inter / Math.max(1e-9, Math.PI * R * R);
    if (d <= R * 1.25 + r * 0.35 && frac > nota) { nota = frac; melhor = el; }
  }
  return nota >= 0.18 ? melhor : null;
}
let _cinza = null;
function cinza(){ const P = pixels(); if (_cinza && _cinza.src === P.src) return _cinza;
  const g = new Uint8Array(P.w * P.h), d = P.d;
  for (let i = 0; i < g.length; i++) g[i] = (d[i * 4] * 0.3 + d[i * 4 + 1] * 0.59 + d[i * 4 + 2] * 0.11) | 0;
  _cinza = {src: P.src, w: P.w, h: P.h, g}; return _cinza; }
function encaixarEsfera(cx, cy, r, asp){
  // procura centro/raio que melhor coincidem com a BORDA brilhante da esfera na imagem (sem cortar pela metade)
  const C = cinza(), W = C.w, H = C.h, g = C.g;
  const lum = (x, y) => { x = Math.max(0, Math.min(W - 1, Math.round(x))); y = Math.max(0, Math.min(H - 1, Math.round(y))); return g[y * W + x]; };
  const grad = (x, y) => Math.hypot(lum(x + 1, y) - lum(x - 1, y), lum(x, y + 1) - lum(x, y - 1));
  let melhor = -1, res = [cx, cy, r]; const K = 72;
  for (let ox = -0.45; ox <= 0.4501; ox += 0.15) for (let oy = -0.45; oy <= 0.4501; oy += 0.15)
    for (let rf = 0.65; rf <= 1.5501; rf += 0.1) {
      const nx = cx + ox * r, ny = cy + oy * r * asp, nr = r * rf;
      let s = 0, dentro = 0, fora = 0;
      for (let k = 0; k < K; k++) { const a = 2 * Math.PI * k / K;
        s += grad((nx + Math.cos(a) * nr) * W, (ny + Math.sin(a) * nr * asp) * H); }
      // a borda de uma esfera é mais clara que o lado de fora e que o miolo: ajuda a não pegar uma linha interna
      const im = (0.85 * nr);
      for (let k = 0; k < 12; k++) { const a = 2 * Math.PI * k / 12;
        dentro += lum((nx + Math.cos(a) * im) * W, (ny + Math.sin(a) * im * asp) * H);
        fora += lum((nx + Math.cos(a) * nr * 1.22) * W, (ny + Math.sin(a) * nr * 1.22 * asp) * H); }
      const contraste = (dentro - fora) / 12;
      const nota = (s / K) + Math.max(0, contraste) * 0.35 - Math.abs(rf - 1) * 6;
      if (nota > melhor) { melhor = nota; res = [nx, ny, nr]; }
    }
  return res;
}
function acharPega(x, y, w, h){
  const sel = window.selecionado;
  // alças do item selecionado têm prioridade: pontos da seta e dos percursos
  if (sel && !sel.ignorar) {
    if (sel.tipo === 'seta') { const c = curvaDe(sel);
      for (let k = 0; k < 3; k++) if (Math.hypot((x - c[k][0]) * w, (y - c[k][1]) * h) < 10) return {el: sel, modo: 'curva', k}; }
    (sel.percursos || []).forEach((p, pi) => p.forEach((pt, k) => { if (Math.hypot((x - pt[0]) * w, (y - pt[1]) * h) < 9) acharPega._hit = {el: sel, modo: 'ponto', pi, k}; }));
    if (sel.tipo === 'percurso') sel.pontos.forEach((pt, k) => { if (Math.hypot((x - pt[0]) * w, (y - pt[1]) * h) < 9) acharPega._hit = {el: sel, modo: 'pponto', k}; });
    if (sel.tipo === 'percurso' && !acharPega._hit && mostrarAlcas) { const n = sel.pontos.length, ab = !sel.fechado || n < 3;
      sel.pontos.forEach((pt, k) => { const A_ = alcaNo(sel, k);
        [['o', A_.o], ['i', A_.i]].forEach(([lado, v]) => { if (ab && ((lado === 'o' && k === n - 1) || (lado === 'i' && k === 0))) return;
          if (Math.hypot((x - pt[0] - v[0]) * w, (y - pt[1] - v[1]) * h) < 8) acharPega._hit = {el: sel, modo: 'alca', k, lado}; }); }); }
    if (sel.contorno && sel.contorno.length >= 3 && editandoContorno === sel) sel.contorno.forEach((pt, k) => { if (Math.hypot((x - pt[0]) * w, (y - pt[1]) * h) < 9) acharPega._hit = {el: sel, modo: 'cponto', k}; });
    if (acharPega._hit) { const r = acharPega._hit; acharPega._hit = null; return r; }
    // (10/11 19:55, Douglas) a borda INTEIRA do círculo selecionado muda o tamanho, e ganha de qualquer item por baixo
    const circ = sel.cx !== undefined && sel.r && ['esfera', 'particula', 'estrela', 'planeta'].includes(sel.tipo);
    if (circ && !oculto(sel)) { const d = Math.hypot((x - sel.cx) * w, (y - sel.cy) * h), R = sel.r * w;
      if (d > R * 0.6 && Math.abs(d - R) < bordaCirc(R)) return {el: sel, modo: 'raio'};
      if (window.travaSel) return d < R ? {el: sel, modo: 'mover'} : {el: sel, modo: 'raio'}; }
    else if (sel.caixa && sel.tipo !== 'percurso') { const [bx, by, bw, bh] = sel.caixa;
      const cantos = [[bx, by], [bx + bw, by], [bx, by + bh], [bx + bw, by + bh]];
      let k0 = 0, dm = 1e9; cantos.forEach((c, k) => { const d = Math.hypot((x - c[0]) * w, (y - c[1]) * h); if (d < dm) { dm = d; k0 = k; } });
      if (dm < 12) return {el: sel, modo: 'canto', k: k0};
      if (window.travaSel) return (x >= bx && x <= bx + bw && y >= by && y <= by + bh) ? {el: sel, modo: 'mover'} : {el: sel, modo: 'canto', k: k0}; }
  }
  if (window.travaSel && sel) return null;
  return acharTodos(x, y, w, h)[0] || null; }
function acharTodos(x, y, w, h){
  // (17/11, doug) TUDO que está debaixo do clique, do de cima para o de baixo (o menor fica por cima; a linha do
  // percurso entra no meio, depois dos círculos e antes das caixas). Clicar de novo no mesmo lugar desce nessa lista.
  const out = [], linha = acharLinha(x, y, w, h);
  const els = window.atual.analise.elementos.filter(el => !el.ignorar && el.tipo !== 'percurso' && !oculto(el));
  // menores primeiro (ficam por cima); a linha de um percurso vem depois das esferas e antes das caixas grandes
  const ordem = els.slice().sort((a, b) => (a.caixa[2] * a.caixa[3]) - (b.caixa[2] * b.caixa[3]));
  let linhaPosta = false;
  for (const el of ordem) {
    const circ = el.cx !== undefined && CIRC.includes(el.tipo);
    if (linha && !linhaPosta && !circ) { out.push(linha); linhaPosta = true; }
    if (circ) { const d = Math.hypot((x - el.cx) * w, (y - el.cy) * h), R = el.r * w;
      if (d > R * 0.6 && Math.abs(d - R) < Math.min(9, bordaCirc(R))) out.push({el, modo:'raio'}); else if (d < R) out.push({el, modo:'mover'});
    } else { const [bx, by, bw, bh] = el.caixa;
      const cantos = [[bx, by], [bx + bw, by], [bx, by + bh], [bx + bw, by + bh]];
      let k_ = -1; for (let k = 0; k < 4; k++) if (Math.hypot((x - cantos[k][0]) * w, (y - cantos[k][1]) * h) < 10) { k_ = k; break; }
      if (k_ >= 0) out.push({el, modo:'canto', k: k_}); else if (x >= bx && x <= bx + bw && y >= by && y <= by + bh) out.push({el, modo:'mover'}); } }
  if (linha && !linhaPosta) out.push(linha);
  return out; }
// (17/11) a barra nova não tem mais o botão antigo da lixeira: sem ele, soltar o item dava erro e travava o clique
// (o arrasto não salvava, o painel não abria e o clique repetido não descia de camada)
function botaoLixeira(){ return barra.querySelector('[data-f="lixeira"]') || document.querySelector('[data-f="lixeira"]'); }
function naLixeira(e){ const bt = botaoLixeira(); if (!bt || !bt.offsetParent) return false; const b = bt.getBoundingClientRect(); return e.clientX >= b.left - 6 && e.clientX <= b.right + 6 && e.clientY >= b.top - 6 && e.clientY <= b.bottom + 6; }

// ---------- seleção por forma (varinha mágica e laço) → área ✨ com a forma exata (PNG da máscara em data:)
// ---------- (15/11) SEPARAR OBJETOS: retângulo em volta de uma fileira/grade → um item por objeto, com contorno por nós.
// A correção (apagar, mover, nós, marcar com Área o que faltou) volta ao servidor em "🎓 ensinar" e vira aprendizado.
function separarArea(caixa){ if (!window.atual) return;
  window.aviso('Separando os objetos desta área…');
  fetch('/api/separar', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({id: window.atual.id, caixa})}).then(r => r.json()).then(j => {
    if (j.erro) return window.aviso(j.erro, true);
    const objs = j.objetos || []; if (!objs.length) return window.aviso('Não achei objetos nesta área. Tente um retângulo um pouco maior.', true);
    guardar(); const els = window.atual.analise.elementos; let n = 1; while (els.some(q => q.separado_de === 'S' + n)) n++; const g = 'S' + n;
    const proposta = objs.map(o => o.caixa.map(v => +v.toFixed(5))), novos = [];
    // marcações que já existiam aí dentro não contam como correção desta separação
    const [sx, sy, sw, sh] = caixa, antes = els.filter(q => q.caixa && q.manual && !q.separado_de && (() => { const cx = q.caixa[0] + q.caixa[2] / 2, cy = q.caixa[1] + q.caixa[3] / 2; return cx >= sx && cx <= sx + sw && cy >= sy && cy <= sy + sh; })()).map(q => q.id);
    objs.forEach(o => { const q = {id: novoIdM(), tipo: 'area', caixa: o.caixa.map(v => +v.toFixed(5)), texto: '', contorno: o.contorno.map(p => [+p[0].toFixed(5), +p[1].toFixed(5)]),
      separado_de: g, sep: {selecao: caixa.map(v => +v.toFixed(5)), proposta, antes}, manual: true, editado: true}; els.push(q); novos.push(q); });
    usar('selecionar');   // volta para Selecionar: arrastar agora mexe nos nós/objetos, não separa de novo
    multi = new Set(novos.map(q => q.id)); window.selecionar(novos[0]);
    mudou(`${novos.length} objeto(s) separados (grupo ${g}), cada um com contorno por nós. Ajuste se precisar e clique "🎓 ensinar esta separação".`); })
    .catch(() => window.aviso('Não consegui separar (o servidor está com a versão nova? feche e abra o CIS).', true)); }
function ensinarSeparacao(g){ const L = elsAt(), meus = L.filter(q => q.separado_de === g); if (!meus.length) return;
  const sel = meus[0].sep.selecao, [sx, sy, sw, sh] = sel, dentro = q => { const cx = q.caixa[0] + q.caixa[2] / 2, cy = q.caixa[1] + q.caixa[3] / 2; return cx >= sx && cx <= sx + sw && cy >= sy && cy <= sy + sh; };
  // o certo = os do grupo que sobraram + o que você marcou à mão (Área/Botão) dentro da mesma seleção
  const antes = new Set(meus[0].sep.antes || []);
  const certos = L.filter(q => q.caixa && !q.ignorar && (q.separado_de === g || (!q.separado_de && q.manual && !antes.has(q.id) && ['area', 'botao', 'botao_icone', 'cartao'].includes(q.tipo) && dentro(q))));
  fetch('/api/separar_aprender', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({id: window.atual.id, selecao: sel, certos: certos.map(q => q.caixa), proposta: meus[0].sep.proposta})})
    .then(r => r.json()).then(j => { if (j.erro) return window.aviso(j.erro, true);
      window.aviso(`🎓 Aprendi com a correção (${certos.length} objeto(s) certos). Nesta área: ${Math.round(j.nota_antes * 100)}% → ${Math.round(j.nota_depois * 100)}%. Média de todas as ${j.exemplos} correções guardadas: ${Math.round(j.nota_media_todas * 100)}%.`); })
    .catch(() => window.aviso('Não consegui guardar o aprendizado.', true)); }
window.separarArea = separarArea; window.ensinarSeparacao = ensinarSeparacao;

let _px = null;
function pixels(){ const im = $('#img-orig'); if (_px && _px.src === im.src) return _px;
  const s = Math.min(1, 900 / im.naturalWidth), w = Math.round(im.naturalWidth * s), h = Math.round(im.naturalHeight * s);
  const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'); g.drawImage(im, 0, 0, w, h);
  _px = {src: im.src, w, h, d: g.getImageData(0, 0, w, h).data}; return _px; }
function criarAreaForma(m, W, H, x0, y0, x1, y1, origem){
  // recorte da máscara na caixa (com folga de 2 px) → PNG branco com alpha
  x0 = Math.max(0, x0 - 2); y0 = Math.max(0, y0 - 2); x1 = Math.min(W - 1, x1 + 2); y1 = Math.min(H - 1, y1 + 2);
  const bw = x1 - x0 + 1, bh = y1 - y0 + 1; if (bw < 3 || bh < 3) return window.aviso('Seleção pequena demais.', true);
  const c = document.createElement('canvas'); c.width = bw; c.height = bh; const g = c.getContext('2d'), id = g.createImageData(bw, bh);
  for (let y = 0; y < bh; y++) for (let x = 0; x < bw; x++) if (m[(y + y0) * W + x + x0]) { const k = (y * bw + x) * 4; id.data[k] = id.data[k + 1] = id.data[k + 2] = id.data[k + 3] = 255; }
  g.putImageData(id, 0, 0);
  const els = window.atual.analise.elementos, nid = novoIdM();
  const ef = efeitoCopiado ? JSON.parse(JSON.stringify(efeitoCopiado)) : Object.assign(EFEITO_PADRAO(), {alvo:'objeto', nome:'brilho', tem_texto:false});
  const novo = {id:nid, tipo:'efeito', caixa:[x0 / W, y0 / H, bw / W, bh / H], forma:c.toDataURL('image/png'), forma_origem:origem, texto:'', efeito:ef, manual:true, editado:true};
  guardar(); els.push(novo); window.selecionar(novo);
  mudou(`Forma selecionada (${origem}): ${Math.round(bw * bh)} px de caixa. Escolha o efeito no painel.`); }
function selecaoVarinha(xn, yn){
  const P = pixels(), {w, h, d} = P, sx = Math.min(w - 1, Math.floor(xn * w)), sy = Math.min(h - 1, Math.floor(yn * h));
  const tol = parseFloat($('#tol-varinha').value) || 60, i0 = (sy * w + sx) * 4, r0 = d[i0], g0 = d[i0 + 1], b0 = d[i0 + 2];
  let m = new Uint8Array(w * h), pilha = [sy * w + sx], n = 0, x0 = sx, x1 = sx, y0 = sy, y1 = sy; m[sy * w + sx] = 1;
  while (pilha.length) { const p = pilha.pop(), x = p % w, y = (p / w) | 0; n++;
    if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y;
    if (n > w * h * 0.4) break;
    const viz = [x > 0 ? p - 1 : -1, x < w - 1 ? p + 1 : -1, y > 0 ? p - w : -1, y < h - 1 ? p + w : -1];
    for (const q of viz) { if (q < 0 || m[q]) continue; const j = q * 4;
      if (Math.abs(d[j] - r0) + Math.abs(d[j + 1] - g0) + Math.abs(d[j + 2] - b0) <= tol * 3) { m[q] = 1; pilha.push(q); } } }
  if (n > w * h * 0.4) return window.aviso('A varinha pegou quase a imagem toda: baixe a tolerância.', true);
  // fecha furos pequenos e, se pedido, pega a aura (borda de ~1% da largura)
  const raio = $('#varinha-aura').checked ? Math.max(1, Math.round(w * 0.006)) : 1, m2 = new Uint8Array(w * h);
  for (let y = Math.max(0, y0 - raio); y <= Math.min(h - 1, y1 + raio); y++) for (let x = Math.max(0, x0 - raio); x <= Math.min(w - 1, x1 + raio); x++) {
    let on = 0; for (let dy = -raio; dy <= raio && !on; dy++) for (let dx = -raio; dx <= raio; dx++) { const yy = y + dy, xx = x + dx;
      if (yy >= 0 && yy < h && xx >= 0 && xx < w && m[yy * w + xx]) { on = 1; break; } } m2[y * w + x] = on; }
  criarAreaForma(m2, w, h, x0 - raio, y0 - raio, x1 + raio, y1 + raio, 'varinha'); }
function selecaoLaco(pts){
  const P = pixels(), {w, h} = P, c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d');
  g.fillStyle = '#fff'; g.beginPath(); pts.forEach((p, i) => i ? g.lineTo(p[0] * w, p[1] * h) : g.moveTo(p[0] * w, p[1] * h)); g.closePath(); g.fill();
  const d = g.getImageData(0, 0, w, h).data, m = new Uint8Array(w * h); let x0 = w, y0 = h, x1 = 0, y1 = 0;
  for (let i = 0; i < w * h; i++) if (d[i * 4 + 3] > 127) { m[i] = 1; const x = i % w, y = (i / w) | 0; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
  if (x1 <= x0) return window.aviso('Contorno vazio.', true);
  criarAreaForma(m, w, h, x0, y0, x1, y1, 'laço'); }
function desenharLaco(mouse){ window.desenhar(); if (!laco || !laco.length) return; const c = cv.getContext('2d'), r = cv.getBoundingClientRect(), w = r.width, h = r.height;
  const pts = mouse ? laco.concat([mouse]) : laco; c.save(); c.strokeStyle = '#ffd84d'; c.lineWidth = 2; c.setLineDash([6, 4]);
  c.beginPath(); pts.forEach((p, i) => i ? c.lineTo(p[0] * w, p[1] * h) : c.moveTo(p[0] * w, p[1] * h)); c.stroke(); c.setLineDash([]);
  laco.forEach(p => { c.fillStyle = '#fff'; c.beginPath(); c.arc(p[0] * w, p[1] * h, 3.5, 0, 7); c.fill(); }); c.restore(); }

// ---------- eventos do canvas
const cv = $('#sobre');
cv.addEventListener('contextmenu', e => e.preventDefault());
cv.addEventListener('pointerdown', e => {
  if (!window.atual || e.button !== 0) return; e.preventDefault(); cv.setPointerCapture(e.pointerId);
  const [x, y, w, h] = posNorm(e);
  if (pintandoOculto) { const po = pintandoOculto, A = amostrar(po.c), [u, d] = uMaisPerto(A, x, y, w, h);
    if (d > 16) return window.aviso('Comece em cima da linha do percurso.', true);
    po.u0 = u; po.prev = u; po.acc = 0; po.A = A; window.desenhar(); return; }
  if (marcandoOculto) { const mo = marcandoOculto, A = amostrar(mo.c), [u, d] = uMaisPerto(A, x, y, w, h);
    if (d > 14) return window.aviso('Clique em cima da linha do percurso.', true);
    if (mo.de === null) { mo.de = +(u * 100).toFixed(1); window.desenhar(); window.aviso(`Some em ${mo.de}%. Agora clique onde ela VOLTA a aparecer…`); return; }
    guardar(); (mo.c.ocultos = mo.c.ocultos || []).push({de: mo.de, ate: +(u * 100).toFixed(1), tempo: null}); marcandoOculto = null;
    mudou(`Trecho oculto de ${mo.de}% até ${(u * 100).toFixed(1)}%: a esfera passa por trás aí sem o tempo parar.`); window.selecionar(mo.c); return; }
  if (escolhendoCentro) { const p = acharPega(x, y, w, h); window.escolherCentro(p && p.el); return; }
  if (modoVincular && modoVincular.ids) { const p = acharLinha(x, y, w, h);
    if (!p) return window.aviso('Clique em cima da LINHA do percurso (Esc cancela).', true);
    guardar(); const lig = modoVincular.ids.map(id => elsAt().find(q => q.id === id)).filter(Boolean); lig.forEach(q => vincular(q, p.el)); modoVincular = null;
    window.selecionar(p.el); mudou(`${lig.map(q => q.id).join(', ')} ligada(s) ao percurso ${p.el.id}: andam no mesmo caminho e no mesmo relógio.`); return; }
  if (modoVincular && modoVincular.pid) { const c = caminhoPorId(modoVincular.pid), p = acharPega(x, y, w, h);
    if (!c || !p || p.el.tipo === 'percurso') { modoVincular = null; if (c) window.selecionar(c); else window.desenhar(); return window.aviso(`Vinculação terminada: ${c ? esferasDo(c).map(q => q.id).join(', ') || 'nenhuma esfera' : ''} no percurso ${c ? c.id : ''}.`); }
    guardar(); if (p.el.percurso_id === c.id) { delete p.el.percurso_id; if (p.el.movimento === 'percurso') p.el.movimento = 'auto'; } else vincular(p.el, c);
    mudou(`${p.el.id} ${p.el.percurso_id === c.id ? 'ligada ao' : 'desligada do'} percurso ${c.id}. Clique em outra, ou fora para terminar.`); painelCaminho(c); return; }
  if (ferramenta === 'varinha') { selecaoVarinha(x, y); return; }
  if (ferramenta === 'laco') return;          // pontos entram no "click"
  if (ferramenta === 'pincel' && efeitoCopiado) { const p = acharPega(x, y, w, h);
    if (p) { guardar(); let alvo = p.el;
      if (alvo.tipo !== 'efeito') { const els = window.atual.analise.elementos, id = novoIdM();
        alvo = {id, tipo:'efeito', caixa:p.el.caixa.slice(), texto:'', manual:true, editado:true}; els.push(alvo); }
      alvo.efeito = JSON.parse(JSON.stringify(efeitoCopiado)); window.selecionar(alvo); mudou(`Efeito colado em ${p.el.id}.`); return; } }
  if (ferramenta === 'percurso') return;     // os pontos entram no "click"; duplo clique termina
  if (ferramenta === 'selecionar') { pega = acharPega(x, y, w, h);
    if (window.travaSel && window.selecionado) { if (!pega) return; } else
    if (e.shiftKey && pega && pega.el.tipo !== 'percurso') { const id = pega.el.id; if (multi.has(id)) multi.delete(id); else multi.add(id);
      if (window.selecionado && window.selecionado.tipo !== 'percurso') multi.add(window.selecionado.id);
      pega = null; window.desenhar(); if (window.selecionado && window.selecionado.tipo !== 'percurso') painelProps(); return window.aviso(`${multi.size} selecionado(s): ${[...multi].join(', ')}. "🔗 vincular a um percurso" liga todos.`); }
    // (17/11, doug) camadas uma em cima da outra: se o que já está selecionado está debaixo do clique, ESTE clique é dele
    // (arrastar move ele). Se soltar sem arrastar, desce para o próximo da pilha. Alças/cantos do selecionado continuam valendo.
    const sel_ = window.selecionado, pilha = acharTodos(x, y, w, h), meu = sel_ ? pilha.find(p => p.el === sel_) : null;
    if (meu && !(pega && pega.el === sel_ && pega.modo !== 'mover')) pega = meu;
    if (pega && pilha.length > 1 && pega.el === sel_) pega.ciclar = pilha;
    if (!pega || !multi.has(pega.el.id)) multi = new Set(pega && pega.el.tipo !== 'percurso' ? [pega.el.id] : []);
    window.selecionar(pega ? pega.el : null);
    if (pega) { pega.x = x; pega.y = y; pega.caixa = pega.el.caixa.slice(); pega.cx = pega.el.cx; pega.cy = pega.el.cy; pega.r = pega.el.r; pega.moveu = false;
      pega.curva0 = pega.el.curva ? pega.el.curva.map(p => p.slice()) : null; pega.perc0 = pega.el.percursos ? pega.el.percursos.map(pp => pp.map(p => p.slice())) : null;
      pega.pts0 = pega.el.pontos ? pega.el.pontos.map(p => p.slice()) : null; pega.cont0 = pega.el.contorno ? pega.el.contorno.map(p => p.slice()) : null; pega.trac0 = pega.el.tracos ? pega.el.tracos.map(t => t.map(p => p.slice())) : null;
      // (12/11) arrastar o vento leva o caminho dele; arrastar um dos selecionados (Shift) leva todos
      if (pega.el.tipo !== 'percurso') pega.grupo = grupoDe(pega.el).filter(q => q !== pega.el && (q.tipo !== 'percurso' || pega.el.tipo === 'vento' || multi.size > 1)).map(q => ({q, s: JSON.parse(JSON.stringify(q))})); }
    return; }
  if (ferramenta === 'tirarfundo') { pintNit = {pts: [[x, y]], tipo: 'tirar_fundo', el: tfEl(), modo: (e.altKey || e.button === 2) ? (tfModo === '+' ? '-' : '+') : tfModo}; cv.setPointerCapture(e.pointerId); window.desenhar(); return; }
  if (ferramenta === 'nitido' || ferramenta === 'sumir' || ferramenta === 'treino') { const s_ = window.selecionado, tp = ferramenta; pintNit = {pts: [[x, y]], tipo: tp, el: s_ && s_.tipo === tp ? s_ : null}; cv.setPointerCapture(e.pointerId); window.desenhar(); return; }
  if (ferramenta === 'vento') { tracoVento = [[x, y]]; cv.setPointerCapture(e.pointerId); window.desenhar(); return; }
  arrasto = {x0:x, y0:y, x1:null, y1:null};
});
// (12/11, Douglas) BIBLIOTECA DE COMPONENTES: cada um vira uma subferramenta do grupo "Componentes do site" (▾)
window.NOMES.paleta = 'paleta na área'; if (window.CORES) window.CORES.paleta = '#ff9de2';
let CAT_COMP = null; window.NOMES.componente = 'componente de site'; if (window.CORES) window.CORES.componente = '#ffb86b';
fetch('/web/componentes.json').then(r => r.json()).then(cat => { CAT_COMP = cat; window.CAT_COMP = cat;
  Object.entries(cat.tipos).forEach(([k, t]) => { const f = 'comp_' + k;
    ICONES[f] = `<svg viewBox="0 0 24 24"><path d="${t.icone}" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
    FERR.push([f, t.nome, `${t.desc} Arraste um retângulo onde ele fica no site.${(t.compat || []).length ? ' ⚠ ' + t.compat.join('; ') : ''}`]);
    const b = document.createElement('button'); b.dataset.f = f; b.title = FERR[FERR.length - 1][2]; b.innerHTML = `<span class="ic">${ICONES[f]}</span><span class="nm">${t.nome}</span>`;
    b.onclick = () => usar(f); if (window.CIS_addSub) window.CIS_addSub('site', b); else barra.appendChild(b); }); }).catch(() => {});
// (12/11, Douglas) TIRAR FUNDO como no Word: marca-texto manter (verde) / remover (vermelho) + seleção inteligente ao vivo
let tfModo = '+', tfCamada = null, tfResultado = null, tfVer = 'marcas', tfPedido = 0, tfTimer = null;
window.NOMES.tirar_fundo = 'tirar fundo (manter/remover)'; if (window.CORES) window.CORES.tirar_fundo = '#5ee08a';
function tfEl(criar){ let el = elsAt().find(q => q.tipo === 'tirar_fundo' && !q.ignorar);
  if (!el && criar && window.atual) { el = {id: novoIdM(), tipo: 'tirar_fundo', tracos: [], modos: [], raios: [], caixa: [0, 0, 0, 0], novo: 'borrado', inteligente: 0, brilho_volta: true, manual: true, editado: true}; elsAt().push(el); }
  return el || null; }
function tfPrevia(el){ if (!el || !window.atual) return; clearTimeout(tfTimer); tfTimer = setTimeout(() => { const n = ++tfPedido;
  const els = elsAt().filter(q => q.caixa && q.tipo !== 'tirar_fundo' && !q.ignorar).map(q => ({tipo: q.tipo, caixa: q.caixa, cx: q.cx, cy: q.cy, r: q.r, ignorar: q.ignorar}));
  window.aviso('Tirar fundo: separando objeto e fundo…');
  fetch('/api/tirar_fundo', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({id: window.atual.id, el, elementos: els})}).then(r => r.json()).then(j => {
    if (n !== tfPedido) return; if (j.erro) return window.aviso(j.erro, true);
    const a = new Image(), b = new Image(); a.onload = () => window.desenhar(); b.onload = () => window.desenhar(); a.src = j.camada; b.src = j.resultado; tfCamada = a; tfResultado = b;
    window.aviso(`Tirar fundo: ${Math.round((j.mantido || 0) * 100)}% da imagem fica (verde). Pinte com MANTER/REMOVER para acertar (X troca).`); })
    .catch(() => window.aviso('Não consegui fazer a seleção do fundo.', true)); }, 250); }
function plPrevia(el){ fetch('/api/paleta_previa', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({id: window.atual.id, el: Object.assign({}, el, {_previa: undefined})})})
  .then(r => r.json()).then(j => { if (j.erro) return window.aviso(j.erro, true); const im = new Image(); im.onload = () => window.desenhar(); im.src = j.img;
    Object.defineProperty(el, '_previa', {value: {im, caixa: j.caixa}, enumerable: false, configurable: true, writable: true}); painelProps(); window.desenhar(); }).catch(() => window.aviso('Não consegui fazer a prévia.', true)); }
function tfEnviarImagem(nome, f, depois){ const rd = new FileReader(); rd.onload = () => fetch('/api/fundo_usuario', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({id: window.atual.id, imagem: rd.result, nome})})
  .then(r => r.json()).then(j => { if (j.erro) return window.aviso(j.erro, true); depois(j.img); }).catch(() => window.aviso('Não consegui enviar a imagem.', true)); rd.readAsDataURL(f); }
// (10/11 21:25) ferramenta anti-borrão: pincel tipo marca-texto
let pintNit = null, raioNit = (() => { try { return +localStorage.getItem('cis_raio_nitido') || 0.012; } catch (e) { return 0.012; } })();
function caixaNitido(el){ if (!(el.tracos || []).length) return; const xs = [], ys = []; const asp = aspImg(); el.tracos.forEach(t => t.forEach(p => { xs.push(p[0]); ys.push(p[1]); }));
  const r = el.raio || raioNit; el.caixa = [Math.min(...xs) - r, Math.min(...ys) - r / asp, Math.max(...xs) - Math.min(...xs) + 2 * r, Math.max(...ys) - Math.min(...ys) + 2 * r / asp]; }
cv.addEventListener('pointermove', e => { if (!pintNit) return; const [x, y, w] = posNorm(e), u = pintNit.pts[pintNit.pts.length - 1];
  if (Math.hypot(x - u[0], y - u[1]) * w > 2) { pintNit.pts.push([+x.toFixed(5), +y.toFixed(5)]); window.desenhar(); } });
cv.addEventListener('pointerup', () => { if (!pintNit) return; const p = pintNit; pintNit = null; guardar();
  const tp = p.tipo || 'nitido';
  if (tp === 'tirar_fundo') { let el = p.el || tfEl(true); el.tracos.push(p.pts.length > 1 ? p.pts : [p.pts[0], [p.pts[0][0] + 1e-4, p.pts[0][1]]]);
    el.modos.push(p.modo); el.raios.push(+raioNit.toFixed(6)); el.editado = true; caixaNitido(el); window.selecionado = el; painelProps();
    tfPrevia(el); return mudou(`Tirar fundo: ${el.tracos.length} traço(s). Verde fica, apagado sai. Ao "Gerar de novo" os objetos vão por cima do fundo novo.`); }
  let el = p.el; if (!el) { el = {id: novoIdM(), tipo: tp, tracos: [], raio: raioNit, editado: true, manual: true}; if (tp === 'nitido') el.nitido = {forca: 5}; window.atual.analise.elementos.push(el); }
  el.tracos.push(p.pts.length > 1 ? p.pts : [p.pts[0], [p.pts[0][0] + 1e-4, p.pts[0][1]]]); caixaNitido(el); window.selecionar(el);
  if (tp === 'treino') { mudou(); return treinoFocado(el, p.pts); }
  mudou(tp === 'sumir' ? `Pincel mágico ${el.id}: ${el.tracos.length} traço(s). Ao "Gerar de novo" o que está pintado SOME e o lugar é refeito com a textura em volta.`
    : `Anti-borrão ${el.id}: ${el.tracos.length} traço(s). Ao "Gerar de novo" o desenho pintado volta nítido, numa camada por cima.`); });
// (11/11) ferramenta Vento: desenha o caminho direto (do começo, longe, até a ponta, perto); vira percurso + vento ligado nele
let tracoVento = null;
cv.addEventListener('pointermove', e => { if (!tracoVento) return; const [x, y, w] = posNorm(e), u = tracoVento[tracoVento.length - 1];
  if (Math.hypot(x - u[0], y - u[1]) * w > 3) { tracoVento.push([+x.toFixed(5), +y.toFixed(5)]); window.desenhar(); } });
cv.addEventListener('pointerup', e => { if (!tracoVento) return; const T = tracoVento; tracoVento = null; const [, , w, h] = posNorm(e);
  let L = 0; for (let i = 1; i < T.length; i++) L += Math.hypot((T[i][0] - T[i - 1][0]) * w, (T[i][1] - T[i - 1][1]) * h);
  if (T.length < 2 || L < 25) { window.desenhar(); return window.aviso('Arraste do lugar onde o vento NASCE até onde ele CHEGA (a ponta).', true); }
  // simplifica: um ponto a cada ~1/12 do caminho (o vento suaviza o resto)
  const pts = [T[0]]; let ac = 0; const passo = L / Math.min(12, Math.max(2, Math.round(L / 40)));
  for (let i = 1; i < T.length; i++) { ac += Math.hypot((T[i][0] - T[i - 1][0]) * w, (T[i][1] - T[i - 1][1]) * h); if (ac >= passo) { pts.push(T[i]); ac = 0; } }
  const fim = T[T.length - 1], ul = pts[pts.length - 1]; if (ul !== fim) { if (Math.hypot((ul[0] - fim[0]) * w, (ul[1] - fim[1]) * h) < passo * .4 && pts.length > 2) pts.pop(); pts.push(fim); }
  guardar();
  const c = {id: novoIdCaminho(), tipo: 'percurso', pontos: pts.map(p => p.slice()), fechado: false, tempo_volta: 8, suavidade: 0.5, ocultos: [], manual: true, editado: true, texto: '', do_vento: true};
  caixaDosPontos(c); elsAt().push(c);
  let ultimo = {}; try { ultimo = JSON.parse(localStorage.getItem('cis_vento_ultimo') || '{}'); } catch (e_) {}
  const [cx, cy, cw, ch] = c.caixa, pad = .03;
  const v = {id: novoIdM(), tipo: 'vento', caixa: [cx - pad, cy - pad, cw + 2 * pad, ch + 2 * pad], manual: true, editado: true, movimento: 'percurso', percurso_id: c.id, percurso_fase: 'auto',
    vento: Object.assign({tipo: 'pincel', estilo: 'astral', curva: 'auto', cores: 'auto', cor: '#dfefff', forca: 5, quantidade: 5, opacidade: 6, largura: 6, prof: true, longe: 6, tempo: 0}, ultimo, {tipo: 'pincel'})};
  elsAt().push(v); window.selecionar(v);
  mudou(`Vento ${v.id} no caminho ${c.id} (${pts.length} pontos): nasce longe no começo e chega perto na ponta. Escolha o estilo no painel e clique em Gerar de novo.`); });
addEventListener('keydown', e => { if ((ferramenta !== 'nitido' && ferramenta !== 'sumir' && ferramenta !== 'tirarfundo' && ferramenta !== 'treino') || /INPUT|SELECT|TEXTAREA/.test((e.target || {}).tagName || '')) return;
  if (ferramenta === 'tirarfundo' && (e.key === 'x' || e.key === 'X')) { tfModo = tfModo === '+' ? '-' : '+'; painelPropsSuave(); return window.aviso(tfModo === '+' ? 'Marca-texto MANTER (verde): o que você pintar fica.' : 'Marca-texto REMOVER (vermelho): o que você pintar sai.'); }
  if (e.key === '[' || e.key === ']') { raioNit = Math.max(0.5 / larguraImg(), Math.min(0.08, raioNit * (e.key === ']' ? 1.2 : 1 / 1.2))); try { localStorage.setItem('cis_raio_nitido', raioNit); } catch (e_) {}
    window.aviso(`Pincel ${ferramenta === 'sumir' ? 'mágico' : ferramenta === 'tirarfundo' ? 'do tirar fundo' : 'anti-borrão'}: ponta de ${Math.max(1, Math.round(raioNit * larguraImg()))} px (teclas [ e ]).`); } });
cv.addEventListener('pointermove', e => { const po = pintandoOculto; if (!po || po.u0 === null) return;
  const [x, y, w, h] = posNorm(e), [u] = uMaisPerto(po.A, x, y, w, h); let du = u - po.prev;
  if (po.c.fechado) { if (du > .5) du -= 1; if (du < -.5) du += 1; } po.acc = Math.max(-1, Math.min(1, po.acc + du)); po.prev = u; window.desenhar(); });
cv.addEventListener('pointerup', e => { const po = pintandoOculto; if (!po || po.u0 === null) return;
  const md = (v) => po.c.fechado ? ((v % 1) + 1) % 1 : Math.max(0, Math.min(1, v));
  let a = po.acc >= 0 ? po.u0 : po.u0 + po.acc, b = po.acc >= 0 ? po.u0 + po.acc : po.u0; pintandoOculto = null;
  if (Math.abs(po.acc) < 0.01) { window.desenhar(); return window.aviso('Trecho curto demais: arraste mais pela linha.', true); }
  guardar(); (po.c.ocultos = po.c.ocultos || []).push({de: +(md(a) * 100).toFixed(1), ate: +(md(b) * 100).toFixed(1), tempo: null, modo: 'sumir'});
  mudou(`Trecho oculto de ${(md(a) * 100).toFixed(1)}% a ${(md(b) * 100).toFixed(1)}%. No painel escolha “some” ou “passa POR BAIXO” e até qual camada.`); window.selecionar(po.c); });
let _rafPega = 0; const desenharQuadro = () => { if (_rafPega) return; _rafPega = requestAnimationFrame(() => { _rafPega = 0; window.desenhar(); }); };
cv.addEventListener('pointermove', e => {
  if (pega && pega.el.travado) { pega.tentou = true; if (!pega.avisou) { pega.avisou = true; window.aviso(`${pega.el.id} está fixado (🔒): não se move. Solte o cadeado no painel do item ou na aba Camadas.`); } return; }
  if (pega) { const [x, y, w, h] = posNorm(e), dx = x - pega.x, dy = y - pega.y, el = pega.el, c = pega.caixa;
    if (!pega.moveu && Math.hypot(dx * w, dy * h) < 2) return;
    if (!pega.moveu) { guardar(); pega.moveu = true; }
    if (pega.modo === 'curva') { el.curva[pega.k] = [x, y]; const xs = el.curva.map(p => p[0]), ys = el.curva.map(p => p[1]);
      el.caixa = [Math.min(...xs), Math.min(...ys), Math.max(...xs) - Math.min(...xs) || 0.01, Math.max(...ys) - Math.min(...ys) || 0.01]; window.desenhar(); return; }
    if (pega.modo === 'ponto') { el.percursos[pega.pi][pega.k] = [x, y]; window.desenhar(); return; }
    if (pega.modo === 'pponto') { el.pontos[pega.k] = [x, y]; caixaDosPontos(el); window.desenhar(); return; }
    if (pega.modo === 'alca') { const k = pega.k, p0 = el.pontos[k], atual_ = alcaNo(el, k);
      let v = [x - p0[0], y - p0[1]];
      if (e.ctrlKey) { const ang = Math.atan2(v[1] * h, v[0] * w), L = Math.hypot(v[0] * w, v[1] * h), a = Math.round(ang / (Math.PI / 4)) * (Math.PI / 4); v = [Math.cos(a) * L / w, Math.sin(a) * L / h]; }
      const outro = pega.lado === 'o' ? atual_.i : atual_.o, Lo = Math.hypot(outro[0] * w, outro[1] * h), Lv = Math.hypot(v[0] * w, v[1] * h) || 1;
      // sem Alt: a outra alça gira junto (linha lisa no nó) e mantém o próprio comprimento; Shift: as duas iguais; Alt: só esta (bico)
      const op = e.altKey ? outro : [-v[0] * (e.shiftKey ? 1 : Lo / Lv), -v[1] * (e.shiftKey ? 1 : Lo / Lv)];
      el.alcas = el.alcas || []; while (el.alcas.length < el.pontos.length) el.alcas.push(null);
      el.alcas[k] = pega.lado === 'o' ? {o: v, i: op} : {o: op, i: v}; el.editado = true; window.desenhar(); return; }
    if (pega.modo === 'cponto') { el.contorno[pega.k] = [x, y]; caixaDoContorno(el); window.desenhar(); return; }
    if (el.tipo === 'percurso' && pega.pts0) { el.pontos = pega.pts0.map(p => [p[0] + dx, p[1] + dy]); caixaDosPontos(el); window.desenhar(); return; }
    if (pega.modo === 'mover') { el.caixa = [c[0] + dx, c[1] + dy, c[2], c[3]]; if (pega.cx !== undefined) { el.cx = pega.cx + dx; el.cy = pega.cy + dy; }
      if (el.curva && pega.curva0) el.curva = pega.curva0.map(p => [p[0] + dx, p[1] + dy]);
      if (el.percursos && pega.perc0) el.percursos = pega.perc0.map(pp => pp.map(p => [p[0] + dx, p[1] + dy]));
      if (el.contorno && pega.cont0) el.contorno = pega.cont0.map(p => [p[0] + dx, p[1] + dy]);
      if (el.tracos && pega.trac0) el.tracos = pega.trac0.map(t => t.map(p => [p[0] + dx, p[1] + dy]));
      (pega.grupo || []).forEach(({q, s}) => { const z = JSON.parse(JSON.stringify(s)); deslocar(z, dx, dy); ['caixa', 'cx', 'cy', 'curva', 'contorno', 'pontos', 'marcado', 'tracos', 'percursos'].forEach(k => { if (z[k] !== undefined) q[k] = z[k]; });
        if (q.tipo === 'percurso' && (q.pontos || []).length) caixaDosPontos(q); q.editado = true; }); }
    else if (pega.modo === 'raio') { const asp = h / w, dist = (px, py) => Math.hypot(px - el.cx, (py - el.cy) * asp);
      // relativo ao ponto onde pegou: pegar fora ou na borda não dá pulo no tamanho
      el.r = Math.max(0.004, (pega.r || dist(pega.x, pega.y)) + dist(x, y) - dist(pega.x, pega.y)); el.caixa = [el.cx - el.r, el.cy - el.r / asp, 2 * el.r, 2 * el.r / asp]; }
    else { let [x0, y0, x1, y1] = [c[0], c[1], c[0] + c[2], c[1] + c[3]];
      if (pega.k % 2 === 0) x0 += dx; else x1 += dx; if (pega.k < 2) y0 += dy; else y1 += dy;
      el.caixa = [Math.min(x0, x1), Math.min(y0, y1), Math.abs(x1 - x0), Math.abs(y1 - y0)];
      if (el.contorno && pega.cont0) { const n_ = el.caixa; el.contorno = pega.cont0.map(p => [n_[0] + (p[0] - c[0]) / (c[2] || 1e-6) * n_[2], n_[1] + (p[1] - c[1]) / (c[3] || 1e-6) * n_[3]]); } }
    el.editado_area = true; sobreLixeira = pega.modo === 'mover' && naLixeira(e);
    { const bt = botaoLixeira(); if (bt) bt.classList.toggle('alvo', sobreLixeira); } desenharQuadro(); return; }
  if (!arrasto) return; const [x, y, w, h] = posNorm(e); arrasto.x1 = x; arrasto.y1 = y; window.desenhar();
  const c = cv.getContext('2d'); c.strokeStyle = '#fff'; c.setLineDash([5, 4]); c.lineWidth = 2;
  if (ferramenta === 'esfera' || ferramenta === 'estrela') { c.beginPath(); c.arc(arrasto.x0 * w, arrasto.y0 * h, Math.hypot((x - arrasto.x0) * w, (y - arrasto.y0) * h), 0, 7); c.stroke(); }
  else c.strokeRect(arrasto.x0 * w, arrasto.y0 * h, (x - arrasto.x0) * w, (y - arrasto.y0) * h); c.setLineDash([]);
});
cv.addEventListener('pointerup', e => {
  if (pega) { const p = pega; pega = null; { const bt = botaoLixeira(); if (bt) bt.classList.remove('alvo'); }
    if (sobreLixeira) { sobreLixeira = false; const el = p.el; el.caixa = p.caixa; if (p.cx !== undefined) { el.cx = p.cx; el.cy = p.cy; } apagar(el); return; }
    if (!p.moveu && !p.tentou && p.ciclar) { const L = p.ciclar, i = L.findIndex(q => q.el === p.el), prox = L[(i + 1) % L.length];
      if (prox && prox.el !== p.el) { multi = new Set(prox.el.tipo !== 'percurso' ? [prox.el.id] : []); window.selecionar(prox.el);
        return window.aviso(`Camada de baixo: ${prox.el.id} (${(window.NOMES || {})[prox.el.tipo] || prox.el.tipo}) · ${i + 2 > L.length ? 1 : i + 2} de ${L.length} aqui. Clique de novo para descer mais; arraste para mexer nele.`); } }
    if (p.moveu) mudou(); else painelProps(); return; }
  if (!arrasto || arrasto.x1 === null) { arrasto = null; return; }
  const im = $('#img-orig'), asp = im.naturalHeight / im.naturalWidth, a = arrasto; arrasto = null;
  const els = window.atual.analise.elementos, id = novoIdM();
  const x = Math.min(a.x0, a.x1), y = Math.min(a.y0, a.y1), w = Math.abs(a.x1 - a.x0), h = Math.abs(a.y1 - a.y0);
  let novo = null;
  if (ferramenta === 'esfera') { const r = Math.hypot(a.x1 - a.x0, (a.y1 - a.y0) * asp); if (r < 0.004) return;
    // 1) a esfera já existe na imagem? então a marcação só a SELECIONA (e nada é recriado pela metade)
    const achou = esferasNaArea(a.x0, a.y0, r, asp);
    if (achou) { window.selecionar(achou);
      return window.aviso(`Esfera ${achou.id} já existe aqui: marcação = selecionar (encaixada na borda real). Nada foi criado.`); }
    // 2) o detector não tinha achado: a marcação diz "AQUI tem uma esfera". Ao "Gerar de novo" o programa procura a
    //    esfera de verdade na imagem dentro dessa área (mesmo marcada torta/pela metade) e encaixa nela inteira.
    //    Se não houver esfera ali, NADA é criado — a não ser que "se não achar, crie" esteja marcado.
    const procurar = !$('#esfera-encaixar') || $('#esfera-encaixar').checked, criar = !!($('#esfera-criar') && $('#esfera-criar').checked);
    let cx = a.x0, cy = a.y0, rr = r;
    novo = {id, tipo:'esfera', cx, cy, r:rr, caixa:[cx - rr, cy - rr / asp, 2 * rr, 2 * rr / asp], movimento:'auto', criar_se_nao_achar:criar, marcado:[a.x0, a.y0, r]};
    if (!procurar) { novo.sem_conferir = true; novo.criar_se_nao_achar = true; }
    guardar(); Object.assign(novo, {editado:true, manual:true}); els.push(novo); window.selecionar(novo);
    return mudou(procurar ? `Marcado ${novo.id}: "aqui tem uma esfera". Ao "Gerar de novo" eu procuro a esfera nessa área e encaixo nela inteira. ${criar ? 'Se não achar, crio uma.' : 'Se não achar, não crio nada.'}`
                          : `Esfera ${novo.id} criada exatamente onde você marcou (sem procurar).`); }
  else if (ferramenta === 'estrela') { const r = Math.hypot(a.x1 - a.x0, (a.y1 - a.y0) * asp); if (r < 0.002) return;
    novo = {id, tipo:'estrela', cx:a.x0, cy:a.y0, r, caixa:[a.x0 - r, a.y0 - r / asp, 2 * r, 2 * r / asp], estrela:Object.assign({}, estrelaCopiada || {})};
    guardar(); Object.assign(novo, {editado:true, manual:true}); els.push(novo); window.selecionar(novo);
    return mudou(`Estrela ${novo.id} marcada: no site ela pulsa com o próprio raio de luz. Ajuste o pulso no painel; marque as outras do mesmo jeito.`); }
  else if (ferramenta === 'seta') { if (Math.hypot((a.x1 - a.x0) * w, (a.y1 - a.y0) * h) < 0.01) return;
    novo = {id, tipo:'seta', caixa:[x, y, Math.max(w, 0.01), Math.max(h, 0.01)], curva:[[a.x0, a.y0], [(a.x0 + a.x1) / 2, (a.y0 + a.y1) / 2], [a.x1, a.y1]],
            espessura:3, cor_seta:'#ffd84d', velocidade:5, cor:[255, 216, 77], dados:{dx:a.x1 - a.x0, dy:a.y1 - a.y0}}; }
  else if (ferramenta === 'pulso_raio') { if (Math.hypot(a.x1 - a.x0, (a.y1 - a.y0) * asp) < 0.01) return;
    novo = {id, tipo:'pulso_raio', caixa:[x, y, Math.max(w, 0.006), Math.max(h, 0.006)], de:[a.x0, a.y0], ate:[a.x1, a.y1], manual:true, editado:true,
            raio:Object.assign({fonte:'imagem', cor:'#ffffff', largura:5, periodo:2.5, pausa:0.6, forca:6, feixes:1, abertura:0, sentido:'sai'}, (() => { try { return JSON.parse(localStorage.getItem('cis_pulso_ultimo') || '{}'); } catch (e) { return {}; } })())}; }
  else if (w < 0.008 || h < 0.008) return;
  else if (ferramenta === 'vaga') novo = {id, tipo:'vaga', caixa:[x, y, w, h], texto:'', manual:true, editado:true};
  else if (ferramenta === 'aneis') novo = {id, tipo:'aneis', caixa:[x, y, w, h], texto:'', manual:true, editado:true, aneis:{modo:'pulsar', cor:'auto', forca:4, periodo:4, espessura:4, n:3}};
  else if (ferramenta === 'plasma') novo = {id, tipo:'plasma', caixa:[x, y, w, h], texto:'', manual:true, editado:true, plasma:{cor:'#b46bff', intervalo:2.5, tamanho:5, forca:6, pulsos:1}};
  else if (ferramenta === 'paleta') novo = {id, tipo:'paleta', caixa:[x, y, w, h], texto:'', paleta:{fonte:'preset', preset:'neon', forca:7, onde:'objetos', padrao:'nenhum', padrao_forca:4, padrao_tam:14, padrao_cor:'#ffffff', padrao_ang:0}};
  else if (ferramenta.startsWith('comp_')) novo = {id, tipo:'componente', caixa:[x, y, w, h], texto:'', comp:{tipo: ferramenta.slice(5)}};
  else if (ferramenta === 'deslizante' || ferramenta === 'chave') novo = {id, tipo: ferramenta, caixa:[x, y, w, h], texto:'', manual:true, editado:true};
  else if (ferramenta === 'nuvem') { novo = {id, tipo:'nuvem', caixa:[x, y, w, h]}; if (!$('#o-raios').checked) { $('#o-raios').checked = true; } }
  else if (ferramenta === 'separar') return separarArea([x, y, w, h]);
  else if (ferramenta === 'area') novo = {id, tipo:'area', caixa:[x, y, w, h], texto:''};
  else if (ferramenta === 'vento') novo = {id, tipo:'vento', caixa:[x, y, w, h], vento:{tipo:'normal', direcao:0, forca:5, quantidade:5, cor:'#dfefff', tons:true}};
  else if (ferramenta === 'fazernuvem') novo = {id, tipo:'nuvem_gerada', caixa:[x, y, w, h], nuvem:Object.assign({forma:'cumulo', tom:'claro', detalhe:6, luz:-60, mover:'deriva', velocidade:5}, nuvemCopiada || {}, {semente:1 + Math.floor(Math.random() * 9999)})};
  else if (ferramenta === 'manter') novo = {id, tipo:'manter', caixa:[x, y, w, h], texto:''};
  else if (ferramenta === 'intocado') novo = {id, tipo:'intocado', caixa:[x, y, w, h], texto:''};
  else if (ferramenta === 'pincel' && efeitoCopiado) novo = {id, tipo:'efeito', caixa:[x, y, w, h], texto:'', efeito:JSON.parse(JSON.stringify(efeitoCopiado))};
  else if (ferramenta === 'efeito') {
    // objeto dentro (centro dentro da área) → efeito de objeto; senão → texto (letras)
    const dentro = els.filter(o => o.tipo !== 'efeito' && !o.ignorar && ['esfera', 'botao', 'botao_icone', 'particula', 'area', 'seta'].includes(o.tipo) &&
      o.caixa[0] + o.caixa[2] / 2 >= x && o.caixa[0] + o.caixa[2] / 2 <= x + w && o.caixa[1] + o.caixa[3] / 2 >= y && o.caixa[1] + o.caixa[3] / 2 <= y + h);
    const ef = EFEITO_PADRAO(); if (dentro.length) { ef.tem_texto = false; ef.nome = 'girar'; }
    novo = {id, tipo:'efeito', caixa:[x, y, w, h], texto:'', efeito:ef};
    window.aviso(dentro.length ? `Área com ${dentro.length} objeto(s): ${dentro.map(o => o.id).join(', ')}. Escolha o efeito no painel.` : 'Área de texto: o programa acha as letras aqui dentro. Escolha o efeito no painel.'); }
  else if (ferramenta === 'botao') { const t = prompt('Texto do botão (vazio = só ícone):', '') ; if (t === null) return;
    novo = {id, tipo: t ? 'botao' : 'botao_icone', caixa:[x, y, w, h], texto:t, texto_conf:100, raio_borda:h * asp * 0.5}; }
  if (!novo) return; guardar(); Object.assign(novo, {editado:true, manual:true}); els.push(novo); window.selecionar(novo);
  mudou(`${window.NOMES[novo.tipo]} marcado. Pode ajustar com "Selecionar"; depois "Gerar de novo".`);
});
cv.addEventListener('click', e => { if (ferramenta === 'laco' && laco) { laco.push(posNorm(e).slice(0, 2)); desenharLaco(); return; }
  if (ferramenta !== 'percurso' || !novoPercurso) return; const [x, y] = posNorm(e); novoPercurso.push([x, y]); window.desenhar(); });
cv.addEventListener('pointermove', e => { if (ferramenta === 'laco' && laco && laco.length) desenharLaco(posNorm(e).slice(0, 2)); });
cv.addEventListener('dblclick', e => {
  if (ferramenta === 'laco' && laco) { const pts = laco.length >= 4 ? laco.slice(0, -1) : laco; laco = []; if (pts.length >= 3) selecaoLaco(pts); else window.desenhar(); return; }
  if (ferramenta === 'percurso' && novoPercurso) {
    // o duplo clique soma 2 cliques no mesmo lugar: tira o repetido
    const pts = novoPercurso.filter((p, i, a) => i === 0 || Math.hypot(p[0] - a[i - 1][0], p[1] - a[i - 1][1]) > 0.002);
    novoPercurso = [];
    if (pts.length >= 2) { const alvos = alvosNovoPercurso.map(id => elsAt().find(q => q.id === id)).filter(Boolean); alvosNovoPercurso = [];
      const c = criarCaminho(pts, alvos); usar('selecionar'); if (c) window.selecionar(c); }
    return; }
  // (10/11) nós do percurso no estilo CorelDRAW/AutoCAD: com o percurso selecionado, duplo clique num nó APAGA o nó;
  // duplo clique na linha CRIA um nó ali. Arrastar um nó só entorta o trecho perto dele.
  const sp = window.selecionado;
  if (ferramenta === 'selecionar' && sp && editandoContorno === sp && (sp.contorno || []).length >= 3) {
    const [x, y, w, h] = posNorm(e), C = sp.contorno, k = C.findIndex(pt => Math.hypot((x - pt[0]) * w, (y - pt[1]) * h) < 10);
    if (k >= 0) { if (C.length <= 3) return window.aviso('O contorno precisa de pelo menos 3 nós.', true); guardar(); C.splice(k, 1); caixaDoContorno(sp); mudou(`Nó do contorno apagado (${C.length}).`); return; }
    let melhor = -1, dm = 10, pm = null;
    for (let i = 0; i < C.length; i++) { const a = C[i], b = C[(i + 1) % C.length], ax = a[0] * w, ay = a[1] * h, bx = b[0] * w, by = b[1] * h, X = x * w, Y = y * h;
      const L2 = (bx - ax) ** 2 + (by - ay) ** 2 || 1, t = Math.max(0, Math.min(1, ((X - ax) * (bx - ax) + (Y - ay) * (by - ay)) / L2)), d = Math.hypot(X - ax - t * (bx - ax), Y - ay - t * (by - ay));
      if (d < dm) { dm = d; melhor = i; pm = [a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])]; } }
    if (melhor >= 0) { guardar(); C.splice(melhor + 1, 0, pm); caixaDoContorno(sp); mudou(`Nó novo no contorno (${C.length}). Arraste para dar a forma.`); }
    return; }
  if (ferramenta === 'selecionar' && sp && sp.tipo === 'percurso' && (sp.pontos || []).length) {
    const [x, y, w, h] = posNorm(e), k = sp.pontos.findIndex(pt => Math.hypot((x - pt[0]) * w, (y - pt[1]) * h) < 10);
    if (k >= 0) { const min = sp.fechado ? 3 : 2;
      if (sp.pontos.length <= min) return window.aviso(`O percurso precisa de pelo menos ${min} nós.`, true);
      guardar(); sp.pontos.splice(k, 1); if (sp.alcas) sp.alcas.splice(k, 1); caixaDosPontos(sp); mudou(`Nó ${k + 1} apagado (${sp.pontos.length} nós).`); painelCaminho(sp); return; }
    const A = amostrar(sp); let im = -1, dm = 12;
    for (let i = 0; i < A.xs.length; i++) { const d = Math.hypot((A.xs[i] - x) * w, (A.ys[i] - y) * h); if (d < dm) { dm = d; im = i; } }
    if (im >= 0) { const seg = Math.min(Math.floor(im / 20), (sp.fechado ? sp.pontos.length : sp.pontos.length - 1) - 1);
      guardar(); sp.pontos.splice(seg + 1, 0, [A.xs[im], A.ys[im]]); if (sp.alcas) sp.alcas.splice(seg + 1, 0, null); caixaDosPontos(sp);
      mudou(`Nó novo criado entre o ${seg + 1}º e o ${seg + 2}º (${sp.pontos.length} nós). Arraste para curvar; duplo clique nele apaga.`); painelCaminho(sp); return; }
    return; }
  if (ferramenta === 'selecionar' && window.selecionado) editarTexto(window.selecionado);
});
// ---------- ✨ EFEITOS DE OBJETO (10/11, Douglas): biblioteca em web/fx_objeto.js. Prévia ao vivo com o recorte do próprio objeto.
const pfx = document.createElement('div'); pfx.id = 'painel-fxo'; pfx.hidden = true; document.body.appendChild(pfx);
{ const st = document.createElement('style'); st.textContent = `
#painel-fxo{display:flex;flex-direction:column;background:rgb(14 16 30 / .97);border:1px solid #c58bff;border-radius:12px;box-shadow:0 8px 30px rgb(0 0 0 / .5);font-size:12px}
#painel-fxo[hidden]{display:none}#painel-fxo .cab{display:flex;gap:6px;align-items:center;padding:8px 10px;border-bottom:1px solid var(--linha)}
#painel-fxo .cab b{color:#e0c2ff}#painel-fxo .corpo{flex:1;overflow:auto;padding:8px 12px;display:grid;gap:8px;align-content:start}
#painel-fxo .previa{position:relative;height:150px;border-radius:10px;overflow:hidden;display:grid;place-items:center;
  background:radial-gradient(circle at 50% 40%,#2a2466,#0b0b1c 70%);border:1px solid var(--linha)}
#painel-fxo .previa .alvo{position:relative;--c:#8ab4ff}#painel-fxo .previa canvas{display:block}
#painel-fxo .previa small{position:absolute;left:8px;bottom:6px;color:#aab;pointer-events:none}
#painel-fxo h5{margin:4px 0 0;color:#e0c2ff;font-size:12px}#painel-fxo .chips{display:flex;flex-wrap:wrap;gap:4px}
#painel-fxo .chips button{padding:3px 8px;border-radius:999px;font-size:11.5px}#painel-fxo .chips button.on{background:#7a4dff;border-color:#c58bff;color:#fff}
#painel-fxo .lin{display:flex;gap:8px;align-items:center;flex-wrap:wrap;color:var(--fraco)}`; document.head.appendChild(st); }
let fxoCopiado = null;
// (10/11, Douglas) efeitos INTELIGENTES: combinações prontas conforme o que o objeto é (botão, desenho, esfera, texto…)
const grupoFx = el => ['botao', 'botao_icone', 'campo'].includes(el.tipo) ? 'botao' : ['esfera', 'planeta', 'particula'].includes(el.tipo) ? 'esfera'
  : el.tipo === 'texto' ? 'texto' : ['manter', 'efeito', 'area', 'intocado'].includes(el.tipo) ? 'desenho' : ['cartao', 'painel', 'info'].includes(el.tipo) ? 'cartao' : 'objeto';
const SUGEST = {
  botao: [['botão neon', {passar: 'neon', clicar: 'ondulacao', sempre: 'brilho_passa'}], ['botão que pula', {passar: 'levantar', clicar: 'pulo'}], ['botão gelatina', {passar: 'gelatina', clicar: 'apertar'}],
    ['botão festa', {passar: 'crescer', clicar: 'confete', sempre: 'respirar'}], ['botão 3D', {passar: 'inclinar3d', clicar: 'apertar', mouse: 'inclinar'}], ['chama atenção', {sempre: 'batimento', passar: 'crescer', clicar: 'faiscas'}]],
  desenho: [['desenho vivo', {sempre: 'respirar', passar: 'gelatina'}], ['desenho que brilha', {sempre: 'aura', passar: 'neon'}], ['desenho balança', {sempre: 'balanco_leve', clicar: 'giro'}],
    ['desenho flutua', {sempre: 'flutuar', mouse: 'paralaxe'}], ['desenho mágico', {sempre: 'cintilar', clicar: 'estrelas'}], ['reage ao site', {site: 'clique_pula', sempre: 'respirar'}]],
  esfera: [['esfera viva', {sempre: 'flutuar', passar: 'crescer', clicar: 'ondulacao'}], ['esfera de energia', {sempre: 'aura', clicar: 'choque'}], ['olha o mouse', {mouse: 'seguir_leve', passar: 'neon'}],
    ['pulsa', {sempre: 'batimento', clicar: 'flash'}], ['paralaxe', {mouse: 'paralaxe'}]],
  texto: [['texto neon', {sempre: 'piscar_neon', passar: 'neon'}], ['texto vivo', {sempre: 'respirar', passar: 'gelatina'}], ['texto brilho', {sempre: 'brilho_passa'}], ['aparece ao rolar', {site: 'rolagem_aparece'}]],
  cartao: [['cartão que sobe', {passar: 'levantar', mouse: 'inclinar'}], ['cartão holofote', {passar: 'holofote'}], ['cartão 3D', {passar: 'inclinar3d'}], ['cartão contorno', {passar: 'contorno', sempre: 'aura'}]],
  objeto: [['vivo', {sempre: 'respirar', passar: 'crescer'}], ['brilha', {sempre: 'aura', passar: 'neon'}], ['flutua', {sempre: 'flutuar', mouse: 'paralaxe'}], ['divertido', {passar: 'gelatina', clicar: 'confete'}]]};

// ---------- (17/11, doug) MINIATURAS: cada botão de efeito mostra uma bolinha que FAZ o efeito quando o mouse passa nele
const MINI = {levantar:'sobe', crescer:'cresce', encolher:'encolhe', neon:'brilho', inclinar3d:'inclina', magnetico:'inclina', varredura:'faixa',
  contorno:'anel', gelatina:'gelatina', balancar:'balanca', tremer:'treme', quicar:'quica', girar:'gira', virar:'vira', arcoiris:'cores',
  sombra_longa:'sombra', glitch:'treme', holofote:'brilho', afundar:'aperta', aneis:'anel', ondulacao:'onda', confete:'faisca', faiscas:'faisca',
  apertar:'aperta', pulo:'quica', giro:'gira', flash:'brilho', choque:'onda', estrelas:'sobe', coracoes:'sobe', tremor:'treme',
  respirar:'cresce', flutuar:'flutua', neon_pulsa:'brilho', brilho_passa:'faixa', aura:'anel', cintilar:'faisca', balanco_leve:'balanca',
  arcoiris_lento:'cores', sombra_danca:'sombra', batimento:'bate', piscar_neon:'pisca', seguir:'anda', seguir_leve:'anda', olhar:'gira',
  paralaxe:'anda', fugir:'anda', ima:'anda', inclinar:'inclina', clique_pula:'quica', clique_onda:'onda', clique_vai:'anda', clique_gira:'gira',
  abrir_cair:'quica', abrir_zoom:'cresce', parado_acena:'balanca', tecla_pula:'quica', rolagem_aparece:'aparece',
  m_nenhum:'parado', m_auto:'parado', m_flutuar:'flutua', m_girar3d:'balanca3d', m_girar:'gira', m_pulsar:'bate', m_percurso:'anda'};
const miniFx = k => `<i class="mini mini-${MINI[k] || 'parado'}" aria-hidden="true"></i>`;
if (!document.getElementById('mini-fx-css')) { const st_ = document.createElement('style'); st_.id = 'mini-fx-css'; st_.textContent = `
.chips button{display:inline-flex;align-items:center;gap:6px}
.chips .mini{width:12px;height:12px;border-radius:50%;flex:none;display:inline-block;background:radial-gradient(circle at 35% 35%,#e9e4ff,#a99cf0 60%,#7f74c9);
  box-shadow:0 0 0 1px #ffffff30;animation-duration:1.1s;animation-iteration-count:infinite;animation-timing-function:ease-in-out;animation-play-state:paused}
.chips button:hover .mini,.chips button.on .mini{animation-play-state:running}
.mini-sobe{animation-name:mf-sobe}.mini-flutua{animation-name:mf-flutua}.mini-cresce{animation-name:mf-cresce}.mini-encolhe{animation-name:mf-encolhe}
.mini-brilho{animation-name:mf-brilho}.mini-inclina{animation-name:mf-inclina}.mini-faixa{animation-name:mf-faixa}.mini-anel{animation-name:mf-anel}
.mini-gelatina{animation-name:mf-gelatina}.mini-balanca{animation-name:mf-balanca}.mini-balanca3d{animation-name:mf-balanca3d}.mini-treme{animation-name:mf-treme;animation-duration:.5s}
.mini-quica{animation-name:mf-quica}.mini-gira{animation-name:mf-gira;animation-timing-function:linear}.mini-vira{animation-name:mf-vira}
.mini-cores{animation-name:mf-cores;animation-duration:3s}.mini-sombra{animation-name:mf-sombra}.mini-aperta{animation-name:mf-aperta}.mini-onda{animation-name:mf-onda}
.mini-faisca{animation-name:mf-faisca}.mini-bate{animation-name:mf-bate}.mini-pisca{animation-name:mf-pisca;animation-duration:1.6s}.mini-anda{animation-name:mf-anda}
.mini-aparece{animation-name:mf-aparece}.mini-parado{opacity:.75}
.chips .mini-gira,.chips .mini-vira,.chips .mini-balanca3d{background:linear-gradient(90deg,#e9e4ff 50%,#7f74c9 50%)}
@keyframes mf-sobe{50%{translate:0 -4px;box-shadow:0 4px 4px #0006}}@keyframes mf-flutua{0%,100%{translate:0 2px}50%{translate:0 -2px}}
@keyframes mf-cresce{50%{scale:1.35}}@keyframes mf-encolhe{50%{scale:.65}}@keyframes mf-brilho{50%{box-shadow:0 0 7px 2px #c9bcff}}
@keyframes mf-inclina{50%{transform:perspective(40px) rotateY(35deg)}}@keyframes mf-faixa{0%{background-position:-12px 0}100%{background-position:12px 0}}
@keyframes mf-anel{50%{box-shadow:0 0 0 3px #c9bcff88}}@keyframes mf-gelatina{25%{scale:1.25 .8}50%{scale:.85 1.15}75%{scale:1.1 .95}}
@keyframes mf-balanca{25%{rotate:-18deg}75%{rotate:18deg}}@keyframes mf-balanca3d{0%,100%{transform:perspective(40px) rotateY(-30deg)}50%{transform:perspective(40px) rotateY(30deg)}}
@keyframes mf-treme{25%{translate:-1.5px 0}75%{translate:1.5px 0}}@keyframes mf-quica{30%{translate:0 -5px}60%{translate:0 0}75%{translate:0 -2px}}
@keyframes mf-gira{to{rotate:360deg}}@keyframes mf-vira{50%{transform:perspective(40px) rotateY(180deg)}}@keyframes mf-cores{to{filter:hue-rotate(360deg)}}
@keyframes mf-sombra{50%{box-shadow:4px 4px 0 #8a7fd055}}@keyframes mf-aperta{50%{scale:1.2 .7}}@keyframes mf-onda{0%{box-shadow:0 0 0 0 #c9bcffaa}100%{box-shadow:0 0 0 6px #c9bcff00}}
@keyframes mf-faisca{50%{box-shadow:4px -4px 0 -3px #fff,-4px -3px 0 -3px #fff,0 5px 0 -3px #fff}}@keyframes mf-bate{20%{scale:1.25}40%{scale:1}60%{scale:1.15}}
@keyframes mf-pisca{0%,100%{opacity:1}45%{opacity:1}50%{opacity:.4}55%{opacity:1}}@keyframes mf-anda{50%{translate:5px 0}}@keyframes mf-aparece{0%{opacity:0;scale:.5}100%{opacity:1;scale:1}}
@media (prefers-reduced-motion: reduce){.chips .mini{animation:none!important}}`; document.head.appendChild(st_); }
function painelFxo(el){
  if (!window.FXO) return window.aviso('Biblioteca de efeitos não carregou (web/fx_objeto.js).', true);
  const f = el.fxo = Object.assign({forca: 5, cor: 'auto'}, el.fxo || {}), C = window.FXO.CAT;
  const sel = [...new Set([...multi].map(id => elsAt().find(q => q.id === id)).filter(q => q && q !== el && q.tipo !== 'percurso'))];
  const mesmos = elsAt().filter(q => q !== el && q.tipo === el.tipo && !q.ignorar);
  pfx.innerHTML = `<div class="cab"><b>✨ Efeitos de ${el.id}</b><span style="flex:1"></span><button data-a="fechar">✕</button></div>
    <div class="corpo">
      <div class="previa"><div class="alvo" data-tipo="${el.tipo}"></div><small>prévia: passe o mouse, clique, mexa o mouse aqui</small></div>
      <h5>💡 Sugeridos para ${window.NOMES[el.tipo] || el.tipo}</h5><div class="chips sug">${(SUGEST[grupoFx(el)] || SUGEST.objeto).map((p, i) => `<button data-sug="${i}" title="${Object.entries(p[1]).map(([k, v]) => (C[k] ? C[k].titulo : k) + ': ' + (C[k] && C[k].itens[v] || v)).join(' · ')}">${p[0]}</button>`).join('')}</div>
      <h5>🔁 Balançar, girar, flutuar ou pulsar o objeto (movimento contínuo, o tempo todo)</h5><div class="chips" data-mov="1">${Object.entries(window.MOVS || {}).filter(([k]) => k !== 'percurso' || el.percurso_id).map(([k, n]) => `<button data-m="${k}" class="${(el.movimento || 'auto') === k ? 'on' : ''}" title="${k === 'auto' ? 'automático: o item fica parado (nada se mexe sem estar marcado)' : n}">${miniFx('m_' + k)}${n}</button>`).join('')}</div>
      ${Object.entries(C).map(([cat, c]) => `<h5>${c.icone} ${c.titulo}</h5><div class="chips" data-cat="${cat}">
        <button data-v="" class="${f[cat] ? '' : 'on'}">${miniFx('m_nenhum')}nenhum</button>${Object.entries(c.itens).map(([k, n]) => `<button data-v="${k}" class="${f[cat] === k ? 'on' : ''}" title="${n}">${miniFx(k)}${n}</button>`).join('')}</div>`).join('')}
      <div class="lin">força <input type="range" min="1" max="10" step="1" data-k="forca" value="${f.forca || 5}" style="width:110px">
        <label><input type="checkbox" data-k="corauto" ${!f.cor || f.cor === 'auto' ? 'checked' : ''}> cor do objeto</label>
        <input type="color" data-k="cor" value="${/^#/.test(f.cor || '') ? f.cor : '#8ab4ff'}" ${!f.cor || f.cor === 'auto' ? 'disabled' : ''}></div>
      <div class="lin">${sel.length ? `<button data-a="sel">aplicar também nas ${sel.length} selecionadas</button>` : ''}
        ${mesmos.length ? `<button data-a="tipo">aplicar em todos (${mesmos.length + 1}) do tipo ${window.NOMES[el.tipo] || el.tipo}</button>` : ''}
        <button data-a="copiar">copiar</button><button data-a="colar" ${fxoCopiado ? '' : 'disabled'}>colar</button><button data-a="limpar">limpar tudo</button></div>
      <p class="dica" style="margin:0;color:#cfd3ec">Um efeito por linha (pode combinar linhas). Aparece no site depois de “✓ Gerar de novo”. Efeitos que <b>tiram o objeto do lugar</b> (seguir, fugir, ímã, ir até o clique): o fundo atrás dele é preenchido pelo entorno; em objetos grandes prefira “seguir de leve” ou “profundidade”. O efeito do <b>cursor</b> (rastro, faíscas, anel neon) fica nas opções do topo: “Cursor”.</p>
    </div>`;
  pfx.hidden = false;
  // prévia: recorte do próprio objeto na imagem
  const alvo = pfx.querySelector('.alvo'), im = $('#img-orig'), [x, y, w, h] = el.caixa, W = im.naturalWidth, H = im.naturalHeight;
  const cw = Math.max(4, w * W), ch = Math.max(4, h * H), esc = Math.min(260 / cw, 120 / ch, 4), cvp = document.createElement('canvas');
  cvp.width = Math.round(cw * esc); cvp.height = Math.round(ch * esc);
  try { cvp.getContext('2d').drawImage(im, x * W, y * H, cw, ch, 0, 0, cvp.width, cvp.height); } catch (e) {}
  alvo.appendChild(cvp); alvo.style.width = cvp.width + 'px'; alvo.style.height = cvp.height + 'px';
  const viva = () => { const c = Object.assign({}, el.fxo); if (c.cor === 'auto') c.cor = el.tipo === 'esfera' ? '#7fd0ff' : '#c58bff'; try { window.FXO.ligar(alvo, c); } catch (e) { console.warn(e); } };
  viva();
  const salvar = (msg) => { mudou(msg); viva(); painelPropsSuave(); };
  pfx.querySelectorAll('[data-sug]').forEach(b => b.onclick = () => { guardar(); const p = (SUGEST[grupoFx(el)] || SUGEST.objeto)[+b.dataset.sug];
    ['passar', 'clicar', 'sempre', 'mouse', 'site'].forEach(k => delete el.fxo[k]); Object.assign(el.fxo, p[1]); el.editado = true; mudou(`${el.id}: ${p[0]}.`); painelFxo(el); });
  pfx.querySelectorAll('.chips[data-cat]').forEach(g => g.querySelectorAll('button').forEach(b => b.onclick = () => { guardar(); const cat = g.dataset.cat;
    if (b.dataset.v) el.fxo[cat] = b.dataset.v; else delete el.fxo[cat]; el.editado = true;
    g.querySelectorAll('button').forEach(x => x.classList.toggle('on', x === b)); salvar(b.dataset.v ? `${el.id}: ${C[cat].titulo.toLowerCase()} → ${C[cat].itens[b.dataset.v]}.` : ''); }));
  pfx.querySelectorAll('.chips[data-mov] button').forEach(bm => bm.onclick = () => { guardar(); el.movimento = bm.dataset.m; el.editado = true;
    pfx.querySelectorAll('.chips[data-mov] button').forEach(x => x.classList.toggle('on', x === bm)); salvar(`${el.id}: movimento → ${(window.MOVS || {})[bm.dataset.m] || bm.dataset.m}.`); });
  pfx.querySelector('[data-k="forca"]').oninput = e => { el.fxo.forca = +e.target.value; viva(); };
  pfx.querySelector('[data-k="forca"]').onchange = () => { guardar(); mudou(); };
  pfx.querySelector('[data-k="corauto"]').onchange = e => { guardar(); el.fxo.cor = e.target.checked ? 'auto' : pfx.querySelector('[data-k="cor"]').value; pfx.querySelector('[data-k="cor"]').disabled = e.target.checked; salvar(); };
  pfx.querySelector('[data-k="cor"]').onchange = e => { guardar(); el.fxo.cor = e.target.value; salvar(); };
  const b = (k, fn) => { const q = pfx.querySelector(`[data-a="${k}"]`); if (q) q.onclick = fn; };
  const copia = () => JSON.parse(JSON.stringify(el.fxo));
  b('fechar', () => { pfx.hidden = true; try { window.FXO.desligar(alvo); } catch (e) {} });
  b('sel', () => { guardar(); sel.forEach(q => { q.fxo = copia(); q.editado = true; }); mudou(`Efeitos de ${el.id} aplicados em ${sel.map(q => q.id).join(', ')}.`); });
  b('tipo', () => { guardar(); mesmos.forEach(q => { q.fxo = copia(); q.editado = true; }); mudou(`Efeitos aplicados em todos os ${mesmos.length + 1} itens do tipo ${window.NOMES[el.tipo] || el.tipo}.`); });
  b('copiar', () => { fxoCopiado = copia(); window.aviso('Efeitos copiados. Selecione outro objeto → ✨ efeitos → colar.'); painelFxo(el); });
  b('colar', () => { if (!fxoCopiado) return; guardar(); el.fxo = JSON.parse(JSON.stringify(fxoCopiado)); el.editado = true; mudou('Efeitos colados.'); painelFxo(el); });
  b('limpar', () => { guardar(); el.fxo = {forca: 5, cor: 'auto'}; mudou('Efeitos tirados.'); painelFxo(el); });
}
window.painelPropsSuave = () => painelPropsSuave();
function painelPropsSuave(){ if (!props.hidden && window.selecionado) { try { painelProps(); } catch (e) {} } }
window.painelFxo = painelFxo;
// ---------- ⚡ RAIOS DETALHADOS (10/11, Douglas): o automático é a base. Geral (todas as nuvens) + cada nuvem marcada.
const RZ_PADRAO = {modo: 'auto', ritmo: 'aleatorio', intervalo_min: 1.8, intervalo_max: 6, duracao: 150, piscadas: 2, comprimento: 5, espessura: 5,
  galhos: '', tamanho_brilho: 5, direcao: 'baixo', cor_brilho: '#a08cff', cor_raio: '#ffffff', so_marcadas: false,
  paleta: 'auto', cores_mistura: 'branco,violeta', cor_clara: 'branco', cor_escura: 'violeta'};
let RZ = Object.assign({}, RZ_PADRAO); try { Object.assign(RZ, JSON.parse(localStorage.getItem('cis_raios_v1') || '{}')); } catch (e) {}
const salvarRZ = () => { try { localStorage.setItem('cis_raios_v1', JSON.stringify(RZ)); } catch (e) {} };
window.raiosGeral = () => { const o = {}; Object.keys(RZ).forEach(k => { if (RZ[k] !== '' && RZ[k] !== null && RZ[k] !== undefined) o[k] = RZ[k]; }); return o; };
const prz = document.createElement('div'); prz.id = 'painel-raios'; prz.hidden = true; document.body.appendChild(prz);
{ const st = document.createElement('style'); st.textContent = `
#painel-raios{display:flex;flex-direction:column;background:rgb(14 16 30 / .97);border:1px solid #8fb0ff;border-radius:12px;box-shadow:0 8px 30px rgb(0 0 0 / .5);font-size:12px}
#painel-raios[hidden]{display:none}#painel-raios .cab{display:flex;gap:6px;align-items:center;padding:8px 10px;border-bottom:1px solid var(--linha)}
#painel-raios .cab b{color:#bcd0ff}#painel-raios .corpo{flex:1;overflow:auto;padding:8px 12px;display:grid;gap:6px;align-content:start}
#painel-raios label{display:grid;grid-template-columns:1fr 160px 34px;gap:8px;align-items:center;color:var(--fraco)}
#painel-raios h5{margin:6px 0 0;color:#bcd0ff;font-size:12px}#painel-raios .nv{display:grid;grid-template-columns:44px 1fr 56px 60px;gap:6px;align-items:center}
#painel-raios .dica{margin:0;color:#cfd3ec;background:#8fb0ff14;border:1px solid #8fb0ff33;border-radius:8px;padding:6px 8px;line-height:1.45}`; document.head.appendChild(st); }
const MODOS_RZ = {auto: 'automático (às vezes raio, às vezes só brilho)', os_dois: 'brilho + raio', brilho: 'só o efeito luminoso', raio: 'só o raio', desligado: 'desligado'};
const RITMOS = {aleatorio: 'aleatório (sorteia uma nuvem por vez)', independente: 'cada nuvem no seu tempo', sequencia: 'em sequência (pela ordem)', juntas: 'todas juntas'};
function camposRZ(c, geral){
  const sel = (k, op) => `<select data-r="${k}">${Object.entries(op).map(([v, n]) => `<option value="${v}" ${String(c[k] ?? '') === v ? 'selected' : ''}>${n}</option>`).join('')}</select>`;
  const rg = (k, n, a, b, st, un, tit) => `<label title="${tit || ''}">${n} <input type="range" data-r="${k}" min="${a}" max="${b}" step="${st}" value="${c[k] === '' || c[k] === undefined ? (geral ? RZ_PADRAO[k] : (RZ[k] === '' ? RZ_PADRAO[k] : RZ[k])) : c[k]}"><span>${c[k] === '' || c[k] === undefined ? (geral ? '' : 'geral') : c[k]}${un || ''}</span></label>`;
  return `<label>jeito ${sel('modo', geral ? MODOS_RZ : Object.assign({geral: 'como o geral'}, MODOS_RZ))}<span></span></label>
    ${geral ? `<label title="como as nuvens se revezam">ritmo ${sel('ritmo', RITMOS)}<span></span></label>` : `<label title="posição desta nuvem na sequência (ritmo “em sequência”)">ordem <input type="number" data-r="ordem" min="1" max="99" value="${c.ordem || ''}" placeholder="auto"><span></span></label>
      <label title="no ritmo aleatório: quanto maior, mais vezes esta nuvem é sorteada">frequência <input type="range" data-r="peso" min="0.2" max="5" step="0.1" value="${c.peso || 1}"><span>${c.peso || 1}×</span></label>
      <label title="espera antes do primeiro raio desta nuvem">atraso <input type="range" data-r="atraso" min="0" max="10" step="0.5" value="${c.atraso || 0}"><span>${c.atraso || 0}s</span></label>`}
    ${rg('intervalo_min', 'intervalo mínimo', 0.3, 20, 0.1, 's', 'menor espera entre um raio e outro')}
    ${rg('intervalo_max', 'intervalo máximo', 0.5, 30, 0.1, 's', 'maior espera entre um raio e outro')}
    ${rg('duracao', 'duração do clarão', 40, 800, 10, 'ms')}
    ${rg('piscadas', 'piscadas (estrobo)', 1, 6, 1, '')}
    ${rg('comprimento', 'comprimento do raio (percurso)', 1, 10, 1, '')}
    ${rg('espessura', 'espessura', 1, 10, 1, '')}
    ${rg('galhos', 'galhos', 0, 8, 1, '', 'vazio = automático (2 a 5)')}
    ${rg('tamanho_brilho', 'tamanho do brilho', 1, 10, 1, '')}
    <label>direção ${sel('direcao', geral ? {baixo: 'para baixo', cima: 'para cima', lados: 'para os lados', qualquer: 'qualquer'} : {'': 'como o geral', baixo: 'para baixo', cima: 'para cima', lados: 'para os lados', qualquer: 'qualquer'})}<span></span></label>
    <label title="cor dos raios: uma cor fixa, uma mistura (cada raio sorteia uma) ou automático pela nuvem (clara = branco, escura = violeta)">cor dos raios ${sel('paleta', Object.assign(geral ? {} : {'': 'como o geral'}, PALETAS_RZ))}<span></span></label>
    ${(c.paleta || (geral ? '' : RZ.paleta)) === 'mistura' ? `<label title="nomes (branco, violeta, preto, rosa, azul, dourado, vermelho, verde) ou cores #rrggbb, separados por vírgula">cores da mistura <input type="text" data-r="cores_mistura" value="${c.cores_mistura || RZ.cores_mistura || 'branco,violeta'}"><span></span></label>` : ''}
    ${(c.paleta || (geral ? '' : RZ.paleta)) === 'auto' ? `<label>nuvem clara ${sel('cor_clara', CORES_FIXAS)}<span></span></label><label>nuvem escura ${sel('cor_escura', CORES_FIXAS)}<span></span></label>` : ''}
    ${(c.paleta || (geral ? '' : RZ.paleta)) === 'personalizada' ? `<label>cor do brilho <input type="color" data-r="cor_brilho" value="${c.cor_brilho || RZ.cor_brilho}"><span></span></label>
    <label>cor do raio <input type="color" data-r="cor_raio" value="${c.cor_raio || RZ.cor_raio}"><span></span></label>` : ''}`; }
const CORES_FIXAS = {branco: '⚪ branco', violeta: '🟣 violeta', preto: '⚫ preto (núcleo escuro, brilho violeta)', rosa: 'rosa', azul: 'azul', dourado: 'dourado', vermelho: 'vermelho', verde: 'verde'};
const PALETAS_RZ = Object.assign({auto: 'automático: nuvem clara = branco, escura = violeta', mistura: 'mistura (cada raio sorteia uma cor)'}, CORES_FIXAS, {personalizada: 'escolher as duas cores'});
function painelRaios(nuvem){
  const geral = !nuvem, c = geral ? RZ : (nuvem.raio = nuvem.raio || {});
  const nuvens = elsAt().filter(q => q.tipo === 'nuvem' && !q.ignorar);
  prz.innerHTML = `<div class="cab"><b>⚡ ${geral ? 'Raios — geral (todas as nuvens)' : 'Raio da nuvem ' + nuvem.id}</b><span style="flex:1"></span><button data-a="fechar">✕</button></div>
    <div class="corpo">
      <p class="dica">${geral ? 'O automático é a base. Mude o que quiser; cada nuvem marcada (ferramenta Nuvem) pode ter o seu jeito próprio — clique numa nuvem da lista.' : 'Campos que você não mexer seguem o geral. “só o efeito luminoso” = a nuvem acende sem raio; “só o raio” = raio sem a nuvem acender.'}</p>
      ${camposRZ(c, geral)}
      ${geral ? `<label><span>só nas nuvens marcadas</span><input type="checkbox" data-r="so_marcadas" ${RZ.so_marcadas ? 'checked' : ''} style="justify-self:start"><span></span></label>
        <h5>Nuvens marcadas (${nuvens.length})</h5>
        ${nuvens.length ? nuvens.map(n => `<div class="nv"><b>${n.id}</b><span>${MODOS_RZ[(n.raio || {}).modo] || 'como o geral'}${(n.raio || {}).ordem ? ' · ordem ' + n.raio.ordem : ''}</span><button data-n="${n.id}">ajustar</button><button data-v="${n.id}">ver</button></div>`).join('') : '<span style="color:var(--fraco)">Nenhuma. Use a ferramenta ☁ Nuvem e arraste em volta de cada nuvem que deve ter raio próprio.</span>'}
        <div style="display:flex;gap:6px;flex-wrap:wrap"><button data-a="padrao">voltar ao automático</button></div>`
        : `<div style="display:flex;gap:6px;flex-wrap:wrap"><button data-a="geral">⚙ geral</button><button data-a="limpar">tudo como o geral</button></div>`}
      <p class="dica">Depois clique em “✓ Gerar de novo” para ver no site.</p>
    </div>`;
  prz.hidden = false;
  prz.querySelectorAll('[data-r]').forEach(i => { const atualiza = fim => { const k = i.dataset.r;
      let v = i.type === 'checkbox' ? i.checked : i.type === 'range' || i.type === 'number' ? (i.value === '' ? '' : +i.value) : i.value;
      if (!geral && (v === 'geral' || v === '')) delete c[k]; else c[k] = v;
      if (c.intervalo_min !== undefined && c.intervalo_max !== undefined && +c.intervalo_max < +c.intervalo_min) c.intervalo_max = c.intervalo_min;
      const sp = i.parentElement.querySelector('span:last-child'); if (sp && i.type === 'range') sp.textContent = v + ({intervalo_min: 's', intervalo_max: 's', duracao: 'ms', atraso: 's', peso: '×'}[k] || '');
      if (fim) { if (geral) salvarRZ(); else { guardar(); nuvem.editado = true; } $('#o-raios').checked = true; $('#btn-regerar').classList.add('prim'); } };
    i.oninput = () => atualiza(false); i.onchange = () => { atualiza(true); if (i.tagName === 'SELECT' || i.type === 'checkbox') painelRaios(nuvem); }; });
  const b = (k, fn) => { const q = prz.querySelector(`[data-a="${k}"]`); if (q) q.onclick = fn; };
  b('fechar', () => { prz.hidden = true; });
  b('padrao', () => { RZ = Object.assign({}, RZ_PADRAO); salvarRZ(); $('#btn-regerar').classList.add('prim'); painelRaios(null); });
  b('geral', () => painelRaios(null));
  b('limpar', () => { guardar(); nuvem.raio = {}; $('#btn-regerar').classList.add('prim'); painelRaios(nuvem); });
  prz.querySelectorAll('[data-n]').forEach(x => x.onclick = () => painelRaios(elsAt().find(q => q.id === x.dataset.n)));
  prz.querySelectorAll('[data-v]').forEach(x => x.onclick = () => { const q = elsAt().find(e => e.id === x.dataset.v); if (q) window.selecionar(q); });
}
window.painelRaios = painelRaios;
// (10/11) prévia da nuvem feita pelo programa, desenhada dentro da caixa no editor (o servidor gera o PNG)
const urlNuvem = (cfg, w, h) => '/api/nuvem?cfg=' + encodeURIComponent(JSON.stringify(cfg || {})) + '&w=' + Math.max(32, Math.round(w)) + '&h=' + Math.max(32, Math.round(h));
const _prevN = new Map();
window.previaNuvem = (el, pw, ph) => { const im = $('#img-orig'), k = Math.min(1, 640 / Math.max(1, el.caixa[2] * im.naturalWidth, el.caixa[3] * im.naturalHeight));
  const w = el.caixa[2] * im.naturalWidth * k, h = el.caixa[3] * im.naturalHeight * k, u = urlNuvem(el.nuvem, w, h);
  let p = _prevN.get(el.id); if (p && p.u === u) return p.img;
  const img = new Image(); img.onload = () => window.desenhar(); img.src = u; _prevN.set(el.id, {u, img: img});
  return p && p.img.complete ? p.img : img; };
$('#btn-raios').onclick = () => painelRaios(null);
window.percursoEmCurso = () => novoPercurso;
window.ferramentaAtual = () => ferramenta;
marcarBarra();
// (10/11 22:12) tela nova: o que a faixa de ferramentas usa
// (19:55) "Só este": trava a seleção. Clicar/arrastar mexe só no item selecionado (dentro = mover, borda ou fora = tamanho)
window.travaSel = false;
window.setTrava = on => { window.travaSel = !!on && !!window.selecionado; const b = document.getElementById('fx-trava'); if (b) b.classList.toggle('on', window.travaSel);
  document.body.classList.toggle('trava-sel', window.travaSel); window.desenhar();
  window.aviso(window.travaSel ? `🎯 Só ${window.selecionado.id}: arraste dentro para mover, na borda ou fora para mudar o tamanho. Nada mais é selecionado (T ou Esc solta).` : 'Seleção livre de novo.'); };
addEventListener('keydown', e => { if (/INPUT|SELECT|TEXTAREA/.test((e.target || {}).tagName || '') || e.ctrlKey || e.metaKey || e.altKey) return;
  if (e.key === 't' || e.key === 'T') { if (!window.selecionado && !window.travaSel) return window.aviso('Selecione um item primeiro.', true); window.setTrava(!window.travaSel); }
  if (e.key === 'Escape' && window.travaSel) window.setTrava(false); }, true);
window.multiSel = () => { const ids = new Set(multi); if (window.selecionado && window.selecionado.tipo !== 'percurso') ids.add(window.selecionado.id);
  return [...ids].map(id => elsAt().find(q => q.id === id)).filter(Boolean); };
window.setZoomImg = (z) => setZoom(z); window.zoomImg = () => zoom;
window.guardarEMudar = (msg) => { mudou(msg); };
window.moverEl = (q, dx, dy) => deslocar(q, dx, dy);
})();

// ---------- JANELAS FLUTUANTES (10/11, Douglas): os painéis de ajuste (percurso, esfera 3D) não podem ficar na frente
// do que está sendo mexido. Arraste pelo título; solte perto de uma borda/canto para encaixar (aparece a sombra azul);
// ▁ recolhe numa abinha (clique nela para abrir de novo). Padrão: encaixado à direita, em cima do site gerado,
// deixando a imagem livre. A posição fica lembrada.
(function(){
  const CH = 'cis_janelas_v1', M = 10;
  let memo = {}; try { memo = JSON.parse(localStorage.getItem(CH) || '{}') || {}; } catch (e) {}
  const salvar = () => { try { localStorage.setItem(CH, JSON.stringify(memo)); } catch (e) {} };
  const sombra = document.createElement('div'); sombra.id = 'jf-sombra'; sombra.hidden = true; document.body.appendChild(sombra);
  const st = document.createElement('style'); st.textContent = `
    .jf{position:fixed!important;right:auto!important;bottom:auto!important;z-index:40!important;min-width:240px;min-height:44px}
    .jf.jf-livre{resize:both;overflow:hidden}
    .jf .cab{cursor:grab;user-select:none;touch-action:none}.jf.jf-arrastando .cab{cursor:grabbing}.jf.jf-arrastando{opacity:.85}
    .jf .cab .jf-b{padding:2px 7px!important;font-size:12px;line-height:1}
    .jf .cab{flex-wrap:wrap!important;row-gap:4px;min-width:0}.jf .cab b{display:inline-flex;align-items:center;gap:6px;white-space:normal;flex:1 1 0;min-width:110px;order:0}
    /* (12/11) botões da janela (👁 ⇆ ▁ ✕) sempre DENTRO do painel, no canto de cima; o resto da cabeça quebra linha */
    .jf .cab>.jf-ctl{order:1;margin-left:auto;flex:none;display:flex;gap:4px;align-items:center}
    .jf .cab>*:not(b):not(.jf-ctl){order:2;max-width:100%;min-width:0}.jf .cab label{white-space:normal}
    .jf .cab b svg{width:18px!important;height:18px!important;flex:none}
    .jf.jf-aba .cab{padding:6px 10px!important;gap:6px}
    .jf.jf-aba{width:auto!important;height:auto!important;min-height:0;resize:none}
    .jf.jf-aba>*:not(.cab){display:none!important}.jf.jf-aba .cab{border-bottom:0!important;cursor:pointer}
    .jf.jf-aba .cab>*:not(b):not(.jf-b):not(.jf-ctl){display:none!important}.jf.jf-aba .jf-ctl>:not(.jf-b){display:none!important}
    .jf.jf-transp{opacity:.4}.jf.jf-transp:hover{opacity:1}
    #jf-sombra{position:fixed;z-index:39;background:#5aa0ff2a;border:2px dashed #5aa0ff;border-radius:12px;pointer-events:none;transition:all .08s}
    #jf-sombra[hidden]{display:none}`;
  document.head.appendChild(st);
  const vw = () => innerWidth, vh = () => innerHeight;
  function geo(modo, el){ const W = vw(), H = vh(), w = Math.min(460, Math.max(300, W * 0.3)), top = 60;
    switch (modo) {
      case 'esq': return {left: M, top, width: w, height: H - top - M};
      case 'cse': return {left: M, top, width: w, height: (H - top) / 2 - M};
      case 'cie': return {left: M, top: top + (H - top) / 2, width: w, height: (H - top) / 2 - M};
      case 'csd': return {left: W - w - M, top, width: w, height: (H - top) / 2 - M};
      case 'cid': return {left: W - w - M, top: top + (H - top) / 2, width: w, height: (H - top) / 2 - M};
      case 'dir': default: return {left: W - w - M, top, width: w, height: H - top - M};
    } }
  function zonaDe(x, y){ const W = vw(), H = vh(), b = 56; const L = x < b, R = x > W - b, T = y < 110, B = y > H - b;
    if (L && T) return 'cse'; if (L && B) return 'cie'; if (R && T) return 'csd'; if (R && B) return 'cid';
    if (L) return 'esq'; if (R) return 'dir'; return null; }
  function aplicar(el){ const m = memo[el.id] || {modo: 'dir'}; el.classList.toggle('jf-livre', m.modo === 'livre');
    el.classList.toggle('jf-aba', !!m.aba); el.classList.toggle('jf-transp', !!m.transp);
    let g = m.modo === 'livre' ? m.g : geo(m.modo, el);
    if (!g) g = geo('dir', el);
    const w = Math.min(g.width, vw() - 2 * M), h = Math.max(160, Math.min(g.height, vh() - 2 * M));
    // (10/11) o painel inteiro fica DENTRO da tela (zoom do navegador, janela menor, painel solto lá embaixo)
    const ww = m.aba ? Math.min(el.offsetWidth || 260, vw() - 2 * M) : w, hh = m.aba ? 36 : h;
    el.style.left = Math.max(M, Math.min(vw() - ww - M, g.left)) + 'px'; el.style.top = Math.max(M, Math.min(vh() - hh - M, g.top)) + 'px';
    if (m.aba) { el.style.width = ''; el.style.height = ''; } else { el.style.width = w + 'px'; el.style.height = Math.min(h, vh() - 2 * M) + 'px'; }
    botoes(el); }
  function botoes(el){ const cab = el.querySelector('.cab'); if (!cab || cab.querySelector('.jf-b')) return; const m = memo[el.id] || {};
    const mk = (t, tit, fn) => { const b = document.createElement('button'); b.className = 'jf-b'; b.type = 'button'; b.textContent = t; b.title = tit;
      b.addEventListener('pointerdown', e => e.stopPropagation()); b.onclick = e => { e.stopPropagation(); fn(); }; return b; };
    const fechar = [...cab.querySelectorAll('button')].pop();
    const bt = mk('👁', 'deixar o painel transparente (fica opaco quando o mouse passa por cima)', () => { const q = memo[el.id] = memo[el.id] || {modo: 'dir'}; q.transp = !q.transp; salvar(); aplicar(el); });
    const bl = mk(m.aba ? '▢' : '▁', 'recolher numa abinha / abrir de novo', () => { const q = memo[el.id] = memo[el.id] || {modo: 'dir'}; q.aba = !q.aba; salvar(); const c0 = cab.querySelector('.jf-ctl'); if (c0) { const f = c0.querySelector(':scope > :not(.jf-b)'); if (f) cab.appendChild(f); c0.remove(); } aplicar(el); });
    const bd = mk('⇆', 'mudar de lado (direita ↔ esquerda)', () => { const q = memo[el.id] = memo[el.id] || {modo: 'dir'}; q.modo = /e$|^esq/.test(q.modo) && q.modo !== 'livre' ? 'dir' : 'esq'; salvar(); aplicar(el); });
    const ctl = document.createElement('span'); ctl.className = 'jf-ctl'; [bt, bd, bl].forEach(b => ctl.appendChild(b)); if (fechar) ctl.appendChild(fechar); cab.appendChild(ctl); }
  function janela(el){ if (!el || el.dataset.jf) return; el.dataset.jf = '1'; el.classList.add('jf'); document.body.appendChild(el);
    new MutationObserver(() => botoes(el)).observe(el, {childList: true});
    const frente = () => el.style.setProperty('z-index', String(++janela.z), 'important');   // o último aberto/clicado fica por cima
    el.addEventListener('pointerdown', frente, true);
    new MutationObserver(() => { if (!el.hidden) { aplicar(el); frente(); } }).observe(el, {attributes: true, attributeFilter: ['hidden']});
    let arr = null;
    el.addEventListener('pointerdown', e => { const cab = e.target.closest('.cab'); if (!cab || e.target.closest('button,input,select,label')) return;
      const r = el.getBoundingClientRect(); arr = {dx: e.clientX - r.left, dy: e.clientY - r.top, w: r.width, h: r.height, x0: e.clientX, y0: e.clientY, mexeu: false};
      el.setPointerCapture(e.pointerId); e.preventDefault(); });
    el.addEventListener('pointermove', e => { if (!arr) return; if (Math.hypot(e.clientX - arr.x0, e.clientY - arr.y0) > 4) arr.mexeu = true; if (!arr.mexeu) return;
      el.classList.add('jf-arrastando'); el.style.left = (e.clientX - arr.dx) + 'px'; el.style.top = Math.max(0, e.clientY - arr.dy) + 'px';
      const z = zonaDe(e.clientX, e.clientY); if (z) { const g = geo(z, el); Object.assign(sombra.style, {left: g.left + 'px', top: g.top + 'px', width: g.width + 'px', height: g.height + 'px'}); sombra.hidden = false; } else sombra.hidden = true; });
    const soltar = e => { if (!arr) return; const a = arr; arr = null; el.classList.remove('jf-arrastando'); sombra.hidden = true;
      const q = memo[el.id] = memo[el.id] || {modo: 'dir'};
      if (!a.mexeu) { if (q.aba) { q.aba = false; salvar(); const c0 = el.querySelector('.cab .jf-ctl'); if (c0) { const f = c0.querySelector(':scope > :not(.jf-b)'); if (f) c0.parentNode.appendChild(f); c0.remove(); } aplicar(el); } return; }
      const z = zonaDe(e.clientX, e.clientY);
      if (z) q.modo = z; else { const r = el.getBoundingClientRect(); q.modo = 'livre'; q.g = {left: r.left, top: r.top, width: q.aba ? 380 : r.width, height: q.aba ? 480 : r.height}; }
      salvar(); aplicar(el); };
    el.addEventListener('pointerup', soltar); el.addEventListener('pointercancel', soltar);
    // guarda o tamanho quando o usuário redimensiona no canto (modo livre)
    new ResizeObserver(() => { const q = memo[el.id]; if (el.hidden || !q || q.modo !== 'livre' || q.aba || arr) return; const r = el.getBoundingClientRect(); q.g = {left: r.left, top: r.top, width: r.width, height: r.height}; salvar(); }).observe(el);
    addEventListener('resize', () => { if (!el.hidden) aplicar(el); });
    if (window.visualViewport) visualViewport.addEventListener('resize', () => { if (!el.hidden) aplicar(el); });
    if (!el.hidden) aplicar(el); }
  janela.z = 40;
  janela(document.getElementById('painel-perc')); janela(document.getElementById('painel-v3')); janela(document.getElementById('painel-fxo')); janela(document.getElementById('painel-raios'));
  window.janelaFlutuante = janela;
})();

// (10/11 21:25, Douglas: "tem painéis ainda fixos") TODOS os painéis podem ser soltos e arrastados: ⠿ arrasta,
// 📌 volta ao lugar. A posição fica guardada (cada painel a sua).
(function(){
  const PAINEIS = [['painel-v3', 'Esfera 3D'], ['painel-perc', 'Percurso'], ['painel-fxo', 'Efeitos'], ['painel-raios', 'Raios'], ['opc-ferr', 'Opções da ferramenta'], ['visor', 'Visor']];   // (13/11) o minimapa tem o arrasto próprio (segurar fora do amarelo)
  const ler = k => { try { return JSON.parse(localStorage.getItem('cis_solto_' + k) || 'null'); } catch (e) { return null; } };
  const gravar = (k, v) => { try { if (v) localStorage.setItem('cis_solto_' + k, JSON.stringify(v)); else localStorage.removeItem('cis_solto_' + k); } catch (e) {} };
  PAINEIS.forEach(([id, nome]) => { const el = document.getElementById(id); if (!el) return;
    const casa = el.parentElement, prox = el.nextSibling; let pos = ler(id);
    const aplicar = () => { if (pos) { if (el.parentElement !== document.body) document.body.appendChild(el);
        Object.assign(el.style, {position: 'fixed', right: 'auto', bottom: 'auto', zIndex: 60, transform: 'none'});
        const w = el.offsetWidth || 200, h = el.offsetHeight || 60;
        el.style.left = Math.max(4, Math.min(innerWidth - w - 4, pos.left)) + 'px'; el.style.top = Math.max(4, Math.min(innerHeight - Math.min(h, 120), pos.top)) + 'px'; }
      else { if (el.parentElement !== casa) casa.insertBefore(el, prox && prox.parentElement === casa ? prox : null);
        ['position', 'left', 'top', 'right', 'bottom', 'zIndex', 'transform'].forEach(k => el.style[k] = ''); } };
    const alca = () => { if (el.tagName === 'CANVAS') return; if (el.querySelector(':scope > .solto-alca')) return;
      const a = document.createElement('div'); a.className = 'solto-alca'; a.title = 'arraste para mover o painel "' + nome + '"';
      a.innerHTML = '<span>⠿ ' + nome + '</span>' + (pos ? '<button type="button" title="voltar ao lugar">📌</button>' : '');
      a.style.cssText = 'cursor:move;user-select:none;font:11px Segoe UI,sans-serif;opacity:.75;display:flex;justify-content:space-between;align-items:center;gap:6px;padding:1px 4px;margin:-2px 0 3px;border-bottom:1px dashed #fff3';
      const b = a.querySelector('button'); if (b) { b.style.cssText = 'padding:0 4px;font-size:11px'; b.onclick = e => { e.stopPropagation(); pos = null; gravar(id, null); aplicar(); a.remove(); alca(); }; }
      el.insertBefore(a, el.firstChild); };
    let arr = null;
    el.addEventListener('pointerdown', e => { const a = e.target.closest('.solto-alca'); const canv = el.tagName === 'CANVAS' && e.altKey;
      if ((!a || e.target.tagName === 'BUTTON') && !canv) return; e.preventDefault(); e.stopPropagation();
      const r = el.getBoundingClientRect(); arr = {dx: e.clientX - r.left, dy: e.clientY - r.top}; el.setPointerCapture(e.pointerId); }, true);
    el.addEventListener('pointermove', e => { if (!arr) return; const novo = !pos; pos = {left: e.clientX - arr.dx, top: e.clientY - arr.dy}; aplicar(); if (novo) { const a = el.querySelector('.solto-alca'); if (a) a.remove(); alca(); } });
    el.addEventListener('pointerup', () => { if (arr) { arr = null; gravar(id, pos); } });
    new MutationObserver(() => { alca(); if (pos) aplicar(); }).observe(el, {childList: true});
    alca(); aplicar(); addEventListener('resize', () => { if (pos) aplicar(); });
    if (el.tagName === 'CANVAS') el.title = (el.title || '') + ' (Alt + arrastar para mover)';
  });
})();



// ======================= (12/11, Douglas) ESFERA PISCA: passar o mouse mostra qual é =======================
// No quadro: o mouse em cima de uma esfera (ou estrela/planeta) faz ela piscar e acende a linha dela na lista do percurso.
// Na lista do percurso (e na tabela de elementos): passar o mouse numa linha faz a esfera piscar na imagem.
(() => {
  const st = document.createElement('style'); st.textContent = `
  .pisca-esf{position:absolute;pointer-events:none;border-radius:50%;z-index:6;border:3px solid #fff;box-shadow:0 0 0 3px #ff3bd4,0 0 18px 6px #ff3bd4aa;animation:piscaEsf .55s ease-in-out infinite alternate}
  .pisca-esf.caixa{border-radius:6px}
  .pisca-esf b{position:absolute;left:50%;top:-22px;transform:translateX(-50%);font:700 11px 'Segoe UI';color:#fff;background:#ff3bd4;padding:1px 6px;border-radius:6px;white-space:nowrap}
  @keyframes piscaEsf{from{opacity:1;transform:scale(1)}to{opacity:.25;transform:scale(1.12)}}
  .esf-lig.acesa,tr.acesa{background:#ff3bd433!important;outline:1px solid #ff3bd4;border-radius:6px}`;
  document.head.appendChild(st);
  let anel = null, idAtual = null;
  function els(){ return (window.atual && window.atual.analise && window.atual.analise.elementos) || []; }
  function piscar(id){
    if (id === idAtual) return; idAtual = id;
    document.querySelectorAll('.esf-lig.acesa,tr.acesa').forEach(x => x.classList.remove('acesa'));
    if (!id) { if (anel) anel.hidden = true; return; }
    const el = els().find(q => q.id === id), sob = document.getElementById('sobre'), quadro = document.getElementById('quadro');
    if (!el || !sob || !quadro) return;
    if (!anel) { anel = document.createElement('div'); anel.className = 'pisca-esf'; quadro.appendChild(anel); }
    if (anel.parentNode !== quadro) quadro.appendChild(anel);
    const w = sob.clientWidth, h = sob.clientHeight, ox = sob.offsetLeft, oy = sob.offsetTop, redondo = el.cx !== undefined && el.r;
    const [x, y, bw, bh] = redondo ? [el.cx * w - el.r * w, el.cy * h - el.r * w, 2 * el.r * w, 2 * el.r * w] : [el.caixa[0] * w, el.caixa[1] * h, el.caixa[2] * w, el.caixa[3] * h];
    Object.assign(anel.style, {left: (ox + x - 4) + 'px', top: (oy + y - 4) + 'px', width: (bw + 8) + 'px', height: (bh + 8) + 'px'});
    anel.classList.toggle('caixa', !redondo); anel.innerHTML = `<b>${id}</b>`; anel.hidden = false;
    document.querySelectorAll('.esf-lig').forEach(d => { const b = d.querySelector('b'); if (b && b.textContent.trim() === id) { d.classList.add('acesa'); } });
  }
  window.piscarElemento = piscar;
  // mouse no quadro: acha a esfera debaixo do cursor (a menor que contém o ponto)
  let _t = 0;
  document.addEventListener('pointermove', e => {
    const sob = document.getElementById('sobre'); if (!sob || e.buttons) return;
    if (e.target !== sob) { if (idAtual && !e.target.closest('.esf-lig,tr,.pisca-esf')) piscar(null); return; }
    const agora = performance.now(); clearTimeout(_tt); if (agora - _t < 40) { const cx = e.clientX, cy = e.clientY; _tt = setTimeout(() => acharSob(sob, cx, cy), 45); return; } _t = agora;
    acharSob(sob, e.clientX, e.clientY); }, {passive: true, capture: true});
  let _tt = 0;
  function acharSob(sob, X, Y){
    const r = sob.getBoundingClientRect(), x = (X - r.left) / r.width, y = (Y - r.top) / r.height, asp = r.height / r.width;
    let melhor = null, area = Infinity;
    els().forEach(el => { if (el.ignorar || el.tipo === 'percurso') return;
      if (el.cx !== undefined && el.r && ['esfera', 'estrela', 'planeta'].includes(el.tipo)) {
        const d = Math.hypot(x - el.cx, (y - el.cy) * asp); if (d <= el.r * 1.15 && el.r < area) { melhor = el; area = el.r; } } });
    piscar(melhor ? melhor.id : null); }
  // mouse na lista do percurso / na tabela de elementos: pisca a esfera
  document.addEventListener('mouseover', e => {
    const lin = e.target.closest && e.target.closest('.esf-lig'); if (lin) { const b = lin.querySelector('b'); if (b) piscar(b.textContent.trim()); return; }
    const tr = e.target.closest && e.target.closest('tr[data-id]'); if (tr) piscar(tr.dataset.id); });
  document.addEventListener('mouseout', e => { const de = e.target.closest && e.target.closest('.esf-lig,tr[data-id]');
    if (de && !(e.relatedTarget && de.contains(e.relatedTarget))) piscar(null); });
  addEventListener('scroll', () => { if (idAtual) { const k = idAtual; idAtual = null; piscar(k); } }, true);
})();

// (17/11, doug: "mini pré-visualização das ferramentas") prévia animada do efeito de tela no painel
function previaFxTela(cv, el){
  const g = cv.getContext('2d'), W = cv.width, H = cv.height, id = (cv._id = (window._fxtId = (window._fxtId || 0) + 1));
  const num = (v, d) => { const x = parseFloat(v); return isFinite(x) ? x : d; };
  const rgb = h => { const m = /^#?([0-9a-f]{6})$/i.exec(h || ''); if (!m) return [255, 255, 255]; const n = parseInt(m[1], 16); return [n >> 16 & 255, n >> 8 & 255, n & 255]; };
  const rgba = (c, a) => `rgba(${c[0]},${c[1]},${c[2]},${Math.max(0, Math.min(1, a))})`;
  (function quadro(t){ if (!cv.isConnected || cv._id !== id) return;
    g.clearRect(0, 0, W, H); g.save(); g.globalCompositeOperation = 'lighter';
    if (el.tipo === 'pulso_raio') { const c = el.raio || {}, per = num(c.periodo, 2.5) * 1000, pa = num(c.pausa, .6) * 1000, f = (t % (per + pa)) / per;
      const cor = rgb(c.cor || '#ffffff'), n = Math.max(1, num(c.feixes, 1)), ab = num(c.abertura, 0) * Math.PI / 180, X0 = 20, Y0 = H / 2, comp = W - 34;
      g.fillStyle = 'rgba(255,255,255,.5)'; g.beginPath(); g.arc(X0, Y0, 2.5, 0, 7); g.fill();
      if (f <= 1) for (let k = 0; k < n; k++) { const a = n === 1 ? 0 : -ab / 2 + ab * k / (n - 1), p = c.sentido === 'volta' ? 1 - f : f, e = Math.sin(Math.PI * f) * num(c.forca, 6) / 6;
        const cab = p * comp, cau = Math.max(0, cab - comp * .45), lw = 1 + num(c.largura, 5) * .5;
        const lg = g.createLinearGradient(X0 + Math.cos(a) * cau, Y0 + Math.sin(a) * cau, X0 + Math.cos(a) * cab, Y0 + Math.sin(a) * cab);
        lg.addColorStop(0, rgba(cor, 0)); lg.addColorStop(1, rgba(cor, .95 * e)); g.strokeStyle = lg; g.lineWidth = lw; g.shadowColor = rgba(cor, e); g.shadowBlur = 8;
        g.beginPath(); g.moveTo(X0 + Math.cos(a) * cau, Y0 + Math.sin(a) * cau); g.lineTo(X0 + Math.cos(a) * cab, Y0 + Math.sin(a) * cab); g.stroke(); } }
    else if (el.tipo === 'aneis') { const c = el.aneis || {}, cor = rgb(c.cor && c.cor !== 'auto' ? c.cor : (el.cor_auto || '#bfe6ff')), per = num(c.periodo, 4) * 1000, fo = num(c.forca, 4) / 6;
      g.lineWidth = 1 + num(c.espessura, 4) * .3;
      if ((c.modo || 'pulsar') === 'pulsar') { const a = (.5 - .5 * Math.cos(2 * Math.PI * (t % per) / per)) * fo;
        g.strokeStyle = 'rgba(255,255,255,.12)'; g.beginPath(); g.ellipse(W / 2, H / 2, W * .4, H * .3, 0, 0, 7); g.stroke();
        g.strokeStyle = rgba(cor, .7 * a); g.shadowColor = rgba(cor, a); g.shadowBlur = 10; g.beginPath(); g.ellipse(W / 2, H / 2, W * .4, H * .3, 0, 0, 7); g.stroke(); }
      else { const n = Math.max(1, num(c.n, 3)); for (let k = 0; k < n; k++) { const f = ((t / per) + k / n) % 1, a = Math.sin(Math.PI * f) * fo;
        g.strokeStyle = rgba(cor, .6 * a); g.shadowColor = rgba(cor, a); g.shadowBlur = 8; g.beginPath(); g.ellipse(W / 2, H / 2, Math.max(1, W * .4 * f), Math.max(1, H * .3 * f), 0, 0, 7); g.stroke(); } } }
    else { const c = el.plasma || {}, cor = rgb(c.cor || '#b46bff'), per = num(c.intervalo, 2.5) * 1000, f = (t % per) / Math.min(per, 1000);
      if (f <= 1) { const a = Math.sin(Math.PI * f) * num(c.forca, 6) / 6, R = (10 + num(c.tamanho, 5) * 2.5) * (.4 + .9 * f);
        const rg = g.createRadialGradient(W / 2, H / 2, 0, W / 2, H / 2, R); rg.addColorStop(0, rgba([255, 240, 255], .6 * a)); rg.addColorStop(.3, rgba(cor, .5 * a)); rg.addColorStop(1, rgba(cor, 0));
        g.fillStyle = rg; g.beginPath(); g.arc(W / 2, H / 2, R, 0, 7); g.fill(); g.strokeStyle = rgba(cor, .8 * a); g.lineWidth = 1; g.shadowColor = rgba(cor, a); g.shadowBlur = 6;
        for (let k = 0; k < 7; k++) { const a0 = k * .9 + f * .6; g.beginPath(); g.moveTo(W / 2 + Math.cos(a0) * R * .2, H / 2 + Math.sin(a0) * R * .16);
          g.quadraticCurveTo(W / 2 + Math.cos(a0 + .3) * R * .7, H / 2 + Math.sin(a0 + .3) * R * .5, W / 2 + Math.cos(a0 + .1) * R * 1.05, H / 2 + Math.sin(a0 + .1) * R * .8); g.stroke(); } } }
    g.restore(); requestAnimationFrame(quadro); })(0);
}


// ======================= (13/11, Douglas) TREINO FOCADO =======================
// A caneta marca um ponto de atenção ("não gostei", "está errado"). O CIS fotografa o site, compara com a imagem SÓ ali,
// diz o que está diferente (borrão, borda sobrando, recorte errado), corrige o que der na hora e guarda o caso.
async function treinoFocado(el, pts){
  if (!window.atual || !window.atual.id) return;
  if (!document.querySelector('#site') || !document.querySelector('#site').src || /about:blank/.test(document.querySelector('#site').src)) {
    window.aviso('Treino focado: gere o site primeiro (Analisar / Atualizar); depois marque o que ficou diferente.', true); return; }
  window.aviso('Treino focado: comparando o site com a imagem nesse ponto…');
  try {
    const r = await fetch('/api/treino_focado', {method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({id: window.atual.id, caixa: el.caixa, tracos: el.tracos, raio: el.raio, elementos: window.atual.analise.elementos})});
    const j = await r.json(); if (j.erro) throw new Error(j.erro);
    el.treino = j; guardar();
    (j.correcoes || []).forEach(c => { if (c.novo) window.atual.analise.elementos.push(Object.assign({id: novoIdM(), editado: true, manual: true}, c.novo));
      if (c.mudar) { const q = window.atual.analise.elementos.find(o => o.id === c.mudar.id); if (q) Object.assign(q, c.mudar.campos, {editado: true}); } });
    mudou(`Treino focado: ${j.resumo}${(j.correcoes || []).length ? ' Clique em Atualizar para ver corrigido.' : ''}`);
  } catch (e) { window.aviso('Treino focado: ' + e.message, true); }
}
window.treinoFocado = treinoFocado;
