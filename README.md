# Mind Tokens Economy — 55%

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
| Requisições com uso registrado | 6.635 | banco do proxy (`egress_usage`) |
| Tokens de entrada | 700,5 M | idem |
| Tokens lidos do cache | 678,1 M (96,8%) | idem |
| Tokens de saída | 4,4 M | idem |
| Blocos de contexto ativos | 582 | banco do proxy (`blocks`) |
| Skills instaladas | 205 (172 + 33) | `~/.claude/skills`, `~/.hermes/skills` |
| Plugins ligados | 11 | `installed_plugins.json` |
| Servidores MCP | 5 | configuração do Claude Code |

## Metodologia e limites

O número **55%** do nome é o valor medido, não a meta inicial. A execução do
medidor (`tools/measure_savings.py`) em 07/12/2026 encontrou:

- **Por requisição**: **54,5%** do contexto bruto não foi enviado, usando como
  teto a menor janela possível (262.812 tokens, o maior input observado).
  **73,4%** das requisições passariam da janela sem compressão.
- **Compressão por bloco**: 573 blocos substituíram 74,7 M de tokens
  equivalentes por 11,6 M — **84,5% no agregado**, 33,5% na mediana. Spans
  podem se sobrepor; a mediana é a leitura estável.
- **Cache**: 96,8% do input veio do cache do provedor. Isso é preço, não
  quantidade de tokens.
- **Plugins (A/B)**: com tudo ligado, 42.972 tokens de input por pedido; só o
  ECC custa **5,8 mil**; os 11 plugins juntos, **11,3 mil**. O número de
  32,6 mil que circulava era estimativa de catálogo, não medição.
- **rtk**: 20.929 comandos, **185,8 mil tokens salvos** registrados — 0,03% do
  total. O “51%” anterior era leitura errada do medidor.

Sensibilidade ao teto: 200 K → 42,7%; 256 K → 53,7%; 300 K → 59,3%;
400 K → 67,7%; 1 M → 84%.

Conclusão: **55%** é o valor conservador do sistema. A mediana por bloco
(33,5%) mostra que blocos pequenos comprimem menos; o agregado por bloco chega
a 84,5%.

O medidor **não cobre**: filtro de saída rtk (a saída já chega filtrada ao
banco), plugins do harness (não aparecem nas mensagens) e delegação (sem log
agregado). Para esses canais, o roteiro está em
[docs/metodologia.md](docs/metodologia.md).

```bash
python3 tools/measure_savings.py --min-requests 10 --context-window 256000
```

## Estrutura

```
.
├── index.html                  # página única, offline
├── assets/preview.png          # captura usada no README
├── docs/metodologia.md         # como medir a economia de verdade
├── tools/measure_savings.py    # medidor de economia de contexto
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
