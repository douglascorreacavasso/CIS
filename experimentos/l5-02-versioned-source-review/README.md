# L5-02 CIS – revisão versionada opcional do editor de fonte
A API real `site_fonte.tratar` é usada pelo dispatcher `/api/site_fonte`. A fonte base Git blob da4e84b0c8f23e6c6b89dbb4ee12524f83b8b4e6 preserva site_original, mas salvar não exige a geração lida e permite que edição desatualizada sobrescreva a anterior.
Novas ações opt-in, com a trava existente:
- `ler_revisao`: texto e SHA256.
- `salvar_revisao`: exige sha256_esperado; recusa conflito, grava via temporário explícito removido, retorna SHA anterior/novo; idempotente.
- `restaurar_revisao`: exige SHA atual e SHA original aprovado; copia conteúdo preservado, sem backup oculto.
O padrão abrir/ler/salvar/exportar é preservado. Não promete proteção absoluta contra escritores externos simultâneos; a trava cobre o dispatcher do mesmo processo, e o SHA é reconferido antes da substituição.

## A/B real
Fixture HTML/CSS autoral e PNG 16x16 válido gerado por stdlib. Duas sessões lêem o CSS; no legado, uma atualização perdida. Candidato recusa a segunda revisão obsoleta, permite merge explícito cor/tamanho; 1→0 perdas. Reabrir, exportar ZIP em memória, conferir três arquivos, rollback SHA exato, fonte e PNG preservados; 14/14 checks + limpeza. Teste original test_site_fonte.py 1/1. Nenhum site externo, captura, scripts, browser, servidor completo ou GEP carregado; não é prova visual de renderização ou homologação integral. 
## Reproduzir
Com Python stdlib, fonte base em arquivo separado de hash Git obrigatório e raiz de teste nova chamada CIS-DEMO-WORK-V1:
```sh
python testes/test_versioned_source_review.py /pasta/isolada/CIS-DEMO-WORK-V1 /fonte/base/site_fonte_baseline.py
```
Execute com import da raiz CIS; a fixture é criada e removida na pasta explícita. 
