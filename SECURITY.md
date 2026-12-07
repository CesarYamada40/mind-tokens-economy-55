# Segurança

## Escopo

Este repositório contém uma página estática, sem backend, sem dependências de
execução e sem credenciais.

## Reportar uma vulnerabilidade

Não abra issue pública para falhas de segurança. Use o canal privado do GitHub:

1. Vá em **Security → Advisories → Report a vulnerability**.
2. Descreva o problema, o impacto e os passos para reproduzir.

Você receberá uma resposta em até 7 dias.

## Boas práticas no repositório

- Nenhum segredo, chave ou token é versionado.
- Endereços internos são mascarados na página.
- O workflow de CI falha se a página passar a referenciar recursos externos.
