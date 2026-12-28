# CAIN R24 — bancada experimental de restauração (resultado negativo)

O CIS 0.1.1 R23 permanece intacto. A integração anterior R23 utiliza CAIN Studio R19 (briefs de criação de composição); R22 fornece três métodos de restauração por máscara. Esta bancada separada avalia composições propostas pelo CAIN R24 **somente em imagens sintéticas geradas internamente**. Não aceita arquivo, URL ou imagem arbitrária e não é acionada pela ferramenta de produção.

Comando: python -m cain_restauro_lab --mode edge --seed 17

Critério: executar todos os métodos R22 aplicáveis primeiro. Se algum obtiver MAE <=3 contra a referência sintética, não iniciar CAIN. Se nenhum alcançar o limiar, R24 propõe até quatro composições de pares de resultados com pesos explicitamente delimitados. Aceitar somente se melhorar o melhor original em pelo menos 0,05 MAE, atingir o limiar 3 e preservar integralmente pixels não marcados/protegidos. Nenhum resultado de saída é escrito; o relatório só contém métricas.

12 fixtures fixas de 3 sementes (17,403,719), 4 famílias, com parâmetro aleatório independente por semente: 6 controles de superfície resolvidos normalmente, 6 casos difíceis (borda/textura) acionaram CAIN e todos abstiveram. Em cada caso difícil, até a melhor composição piorou o melhor método normal. Resultado negativo; nenhuma promoção ou alteração da ferramenta existente.

Perfil opcional separado em SQLite, exclusivamente sintético, com grafo CAIN R17 e MLP original em cold start; 8 descritores, rótulo objetivo pelas métricas, 6 recibos negativos em dois ciclos, deduplicação e reabertura exata. Sem exemplos positivos, sem treinamento/promoção. Os pesos originais não mudam. R22/R23, instalação e perfil do usuário intocados.

A próxima avaliação deve comparar um mecanismo de composição diferente contra baselines fortes em cenas de dano sintético com variedade real. Não instalar este experimento e não aplicar os mecanismos de restauração a materiais de terceiros.