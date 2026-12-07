# Como medir a economia de contexto

Este documento define o que precisa ser medido para transformar a meta de 45%
em um número verificável. Vale para qualquer sessão de agente com proxy,
compressão e filtros de saída.

## 1. Definir a linha de base

Economia não existe sem contrafactual. A linha de base é o contexto que teria
sido enviado ao modelo sem compressão, sem filtro e sem cache:

```
baseline_tokens(t) = tokens de todas as mensagens da sessão até t
actual_tokens(t)   = input tokens realmente enviados na requisição t
saved_tokens(t)    = baseline_tokens(t) - actual_tokens(t)
```

A taxa é `saved / baseline`. Comparar com o total já comprimido
(`saved / actual`) infla o resultado.

## 2. Tokenizador

Use o tokenizador do modelo em uso (DeepSeek) ou, na falta dele, o contador do
próprio provedor. Estimativas por bytes (`bytes / 4`) servem para ordem de
grandeza e devem ser rotuladas como tal, especialmente com código e pt-BR
misturados.

## 3. Instrumentação por canal

| Canal | O que registrar | Onde |
|---|---|---|
| Compressão | tokens do span bruto e tokens do resumo por bloco | banco do proxy |
| Cache | `input`, `cached`, `output` por requisição | `egress_usage` |
| Filtro de saída | bytes/tokens antes e depois de cada comando | histórico do rtk |
| Harness/plugins | input da primeira requisição com plugin ligado e desligado | A/B controlado |
| Delegação | tokens enviados ao modelo barato e equivalente no caro | log do delegador |

## 4. A/B do harness

1. Abra uma sessão nova com o plugin desligado e envie um prompt fixo.
2. Repita com o plugin ligado, mesmo prompt e mesmo modelo.
3. Compare o `input` da primeira requisição em `egress_usage`.
4. Repita três vezes; use a mediana.

O delta é o custo real de carregar o plugin, não uma estimativa de catálogo.

## 5. Custo versus tokens

Sob assinatura com franquia, token economizado não é dinheiro economizado:
aumenta o alcance do pacote. Para falar em reais, use a tabela de preços do
provedor e trate cache como preço reduzido (ex.: leitura a 10% do input).
Separe sempre:

- **economia de tokens** (contexto),
- **economia de preço** (cache, modelo barato),
- **alcance da franquia** (sessões por pacote).

## 6. O que este repositório ainda não tem

- tokenizador do DeepSeek no pipeline de medição;
- spans brutos por bloco no banco do proxy;
- contadores confiáveis no filtro de saída (linhas zeradas);
- A/B do plugin de harness.

Enquanto esses quatro itens não estiverem fechados, o 45% deve ser lido como
meta, não como resultado.
