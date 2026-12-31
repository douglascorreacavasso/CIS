# CIS — correspondência de controles com evidência cromática

Base candidata cabebf1 (MOTRIZ visual R1); main e demais branches preservados.

A busca anterior por escala de cinza podia rejeitar dois controles visualmente distintos, mas de igual luminância, como ambíguos. O auditor de correspondência em PNG agora considera a cromaticidade Lab a/b na mesma escala, **depois** de um limiar espacial conservador. Se dois picos espacialmente plausíveis tiverem cores igualmente válidas, ainda abstém; se não houver cor compatível, não atribui identidade. Regiões transparentes ficam indeterminadas (não se inferem pixels ocultos). A comparação não inventa CSS, função do controle, fontes ou comportamento. Imagens acima de 20 MP são recusadas explicitamente, sem redimensionamento silencioso; a resolução 4K permanece dentro do limite.

Provas sintéticas: deslocamento, repetição, cor de igual luminância, correspondência de botão PNG completo (controle vermelho correto, verde recusado), transparência, parâmetros não finitos e regressões de DOM/calibração: nove testes concluídos em nuvem. Não são homologação de sites reais do usuário ou interface Windows. A pipeline de QA dos fluxos já invoca `parear_imagem`, que recebeu a melhoria sem alterar seu contrato principal.
