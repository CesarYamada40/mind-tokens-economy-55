# Mind Tokens Economy — 45%

Mapa mental 3D do ambiente de agentes que roda sobre o Claude Code: as oito
camadas que envolvem o modelo, as ferramentas de cada camada e os pontos onde
tokens de contexto são poupados.

![Prévia do mapa](assets/preview.png)

## Sobre

A página é um único arquivo HTML, sem servidor, sem bibliotecas e sem chamadas
externas: o mapa é desenhado em canvas 2D com projeção 3D própria, e as fontes
vão embutidas em base64. Abre com duplo clique, online ou offline.

O projeto nasceu de uma apresentação sobre economia de contexto em sessões
longas de agentes. O mapa mostra o caminho real de um pedido:

```
ENTRADA → MODELO → FERRAMENTAS → SKILLS → MEMÓRIA
   ↑                                        ↓
SAÍDA ← INFRA ← DELEGAÇÃO ←─────────────────┘
```

## Como usar

1. Baixe `index.html` (ou clone o repositório).
2. Abra com duplo clique em Chrome, Edge, Firefox ou Safari.
3. Arraste para girar, role para aproximar, clique num nó para ler o papel dele.
4. Use **Tela cheia** para projetar; `Esc` sai.

Não há build, dependências ou instalação.

## O que o mapa mostra

| Camada | Conteúdo |
|---|---|
| Entrada | proxy de contexto local, referências `mNNNNN`, compressão, cache |
| Modelo | `deepseek-v4.1-flash` via gateway, franquia do provedor |
| Ferramentas | Bash, Read/Write/Edit, Grep/Glob, filtro de saída rtk, MCPs |
| Skills | 172 skills do Claude + 33 do Hermes, carregadas sob demanda |
| Memória | CLAUDE.md, cache quente, wiki em markdown, vault, claude-mem |
| Delegação | OpenCode para tarefas mecânicas, subagentes isolados |
| Infra | nginx, túneis, tmux, git, sqlite, runtimes |
| Saída | resposta em pt-BR, arquivos, commits, publicação |

O rodapé da página traz o inventário completo: 11 plugins com versão, 5
servidores MCP, 3 hooks e os runtimes.

## Números medidos

Coletados na máquina em 07/12/2026, não estimados por terceiros:

| Métrica | Valor | Fonte |
|---|---|---|
| Requisições com uso registrado | 6.594 | banco do proxy (`egress_usage`) |
| Tokens de entrada | 691,4 M | idem |
| Tokens lidos do cache | 669,2 M (96,8%) | idem |
| Tokens de saída | 4,33 M | idem |
| Blocos de contexto ativos | 582 | banco do proxy (`blocks`) |
| Skills instaladas | 205 (172 + 33) | `~/.claude/skills`, `~/.hermes/skills` |
| Plugins ligados | 11 | `installed_plugins.json` |
| Servidores MCP | 5 | configuração do Claude Code |

## Metodologia e limites

O número **45%** do nome é a meta de economia de contexto do projeto, não uma
medição fechada. O que está comprovado hoje:

- **Cache**: 96,8% dos tokens de entrada vieram do cache do provedor. Isso
  reduz o preço por token, mas não reduz a quantidade de tokens — sob franquia,
  vira alcance extra, não desconto na fatura.
- **Compressão de histórico**: 582 blocos ativos. A taxa de redução não é
  derivada de forma independente porque o banco guarda o contexto reconstruído,
  não apenas o resumo; medir exige comparar o histórico bruto com o enviado.
- **Filtro de saída (rtk)**: 20.779 comandos registrados, mas o medidor grava
  zero na maioria das linhas; o total de 185.789 tokens salvos é um piso, não
  uma medição.
- **Plugin de harness evitado**: a economia de ~32,6 mil tokens por pedido é
  uma estimativa de configuração, não um A/B.

Para fechar um número defensável são necessários: tokenizador alinhado ao
modelo, definição explícita de linha de base (histórico bruto que seria
enviado), registro por requisição de antes/depois e uma tabela de preço ou de
unidades da franquia. O roteiro completo está em [docs/metodologia.md](docs/metodologia.md).

## Estrutura

```
.
├── index.html              # página única, offline
├── assets/preview.png      # captura usada no README
├── docs/metodologia.md     # como medir a economia de verdade
├── README.md
├── LICENSE                 # MIT
├── PRIVACY.md              # LGPD
├── SECURITY.md
├── CONTRIBUTING.md
└── CHANGELOG.md
```

## Privacidade e LGPD

A página não coleta dados, não usa cookies, analytics ou armazenamento local e
não faz requisições de rede. Endereços internos aparecem mascarados
(`127.0.0.1:18•••`). Detalhes em [PRIVACY.md](PRIVACY.md).

## Licença

MIT — veja [LICENSE](LICENSE).
