# Ligação com o MOTOR 3D aberto (offline) — CIS (existe; outra conversa está ajustando)

*Escrito pelo Claude em 20/11/2026 (pedido do doug).*

## Onde entra
Pendência anotada: 'painel do objeto separado (3D ...)'. Ligação proposta: depois de 'Separar objetos', botão 'Ver em 3D' manda o recorte (PNG com transparência) para o motor e mostra a malha no painel. NÃO alterei o código do CIS (outra conversa mexe nele); fica pronto para quem estiver no CIS ligar.

## Como chamar (igual para todos os programas)
Serviço local, offline: `http://127.0.0.1:8851` (abre com `E:\MOTOR_3D_ABERTO\INICIAR_MOTOR3D.bat`, ou sozinho pelo cliente).

Python (qualquer Python, só biblioteca padrão):
```python
import sys; sys.path.insert(0, r"E:\MOTOR_3D_ABERTO\servico"); import cliente_motor3d as M3
r = M3.gerar({"caminho": r"C:\\foto.png", "altura_mm": 100})      # ou {"imagem": dataURL} ou {"texto": "..."}
r["visor"]        # posicoes/indices/cores em base64 (mm, Y para cima, Z para a frente) = mesmo formato .visor.json do SCAN3D
r["arquivos"]     # links GLB, OBJ, PLY e STL (o STL já sai fechado para imprimir)
r["impressao"]    # estanque, buracos, não-manifold, fração de parede fina (< 1 mm), imprimivel True/False
```
Navegador (tela HTML do programa): `POST /api/gerar` com JSON e depois `GET /api/tarefa?id=...` a cada 2 s (o serviço aceita
chamadas de páginas em 127.0.0.1/localhost). Exemplo pronto: `ROBOFICINA\PROGRAMA\web\criador.js`, função `_formaIA`.

Regras: uma geração por vez; usa a placa de vídeo só com 6 GB livres (senão o processador, mais lento); o modelo sai da
memória após 10 min parado. A parte que a foto não mostra (costas) é INVENTADA pelo modelo: marcar isso na tela.
Fidelidade medida: ver `C:\Users\Douglas\Downloads\RELATORIOS_SAIDA_CLAUDE_douglas.cavasso\20NOV_meshy_3d\RELATORIO.md`.
