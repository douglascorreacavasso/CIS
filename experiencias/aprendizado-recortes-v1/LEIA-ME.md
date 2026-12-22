# Calibrador especialista de recortes alinhados no CIS
Piloto independente de regressão logística para encaminhar perda/sobra de área concentrada em máscaras binárias à revisão humana. Estende a análise por diferenças de captura sem trocar `comparar_capturas.py`, sem depender de pesos externos e sem promover modelo para produção.

**Experiência preservada:** 360 casos sintéticos para ajustar pesos (elipse, raposa, capacete), 120 para fixar limiar (borboleta), 240 de teste intacto (coroa e besouro). Perturbações leves: deslocamentos ≤1 px, ruído isolado e iguais. Defeitos simulados: fechamento parcial de vazado, furo indevido e deslocamento forte. Sem imagens de pessoas, fotografias ou observação de usuários.

| Método | Defeitos encontrados (120) | Alarmes falsos (120 negativos) | Acurácia balanceada |
|---|---:|---:|---:|
| Divergência binária global, limiar calibrado | 120 | 39 | 83,75% |
| Melhor regra local isolada, limiar calibrado | 116 | 0 | 98,33% |
| Combinação logística aprendida | 120 | 0 | 100% |

A divergência global reproduz a saída do comparador oficial CIS em 8/8 pares controlados. Taxas do piloto **não** valem para fotos, fabricação, configuração de câmera, defeitos fora do gerador ou imagens não alinhadas. As duas famílias do teste não viram ajuste, mas as corrupções são simuladas pelos mesmos operadores. Peso aprendido não é prova de generalização.

## Reproduzir
Com Python, NumPy e Pillow, `python prova_calibrador_recortes.py nova-experiencia`; rode novamente em outra pasta e compare os JSON. Para revisar um par de imagens já binárias e alinhadas, `python calibrador_recortes.py modelo.json original.png novo.png`. Os scores não alteram nada no grafo ou nas regras atuais.

## Porta para produção
Antes de propor promoção, repetir em projetos de papel independentes com defeitos anotados e revisão cega; mesma resolução e alinhamento, sem reaproveitar o mesmo desenho entre as divisões. Comparar recall, falsos alarmes e tempo por par com o CIS e regra local. Exigir abstenção quando não houver máscara binária confiável. Vincular no grafo somente exemplos autorizados com rótulo, revisão de motor, origem e resultado. Manter challenger opcional e rollback; não substituir a comparação oficial em silêncio.
