# Regras Globais do Projeto (Social Commerce AI)

Este documento estabelece as diretrizes arquiteturais, de segurança financeira e de qualidade para todos os agentes e desenvolvedores do projeto.

---

## 1. 🏗️ Arquitetura State-First
- Todo estado deve ser persistido de forma determinística no **PostgreSQL / Supabase** via **LangGraph StateGraph** antes de qualquer transição entre Squads.
- Nenhuma informação crítica de sessão deve residir exclusivamente na memória volátil de um agente.

## 2. 🛡️ Segurança Financeira & Human-in-the-Loop
- **Trava de Segurança Obrigatória:** NUNCA execute envios de produtos físicos, compras de amostras, cobranças ou disparos de campanhas pagas sem um `interrupt()` resolvido com aprovação explícita no Telegram.
- Critério de viabilidade de amostra: Só submeter ao Telegram se o Valor Esperado de Retorno atender a \(E[\text{Lucro}] \ge 3 \times \text{Custo da Amostra}\).

## 3. 📜 Contratos de Dados Estritos
- Toda resposta de agente DEVE seguir schemas JSON estritos validados via **Pydantic**.
- É terminantemente proibido retornar texto solto ou blocos conversacionais de markdown envolvendo objetos JSON onde a especificação exige dados estruturados.

## 4. 🎬 Padrões de Qualidade de Mídia
- Roteiros gerados devem obrigatoriamente possuir **Índice Flesch de Legibilidade > 75**.
- Os roteiros devem implementar a **Matriz dos 5 Ganchos** (Quebra de Padrão, Viés de Negatividade, Demonstração Visual, Curiosidade Aberta, Segredo de Fábrica).
- Otimização neurolinguística com foco no Sistema 1 (linguagem simples, direta, frases curtas).

## 5. 🌐 Governança de Borda & Armazenamento (Cloudflare)
- A borda deve responder a requisições de Webhook em milissegundos.
- Todo ativo de vídeo renderizado (MP4) deve ser armazenado no **Cloudflare R2** (`social-commerce-videos`) para usufruir de taxa zero de transferência (*Zero Egress Fees*).

## 6. 🔤 Diretrizes de Compatibilidade & UI
- **Renderização de Bandeiras no Windows:** Evitar emojis nativos de bandeiras de países em interfaces visuais no Windows (Segoe UI Emoji exibe como texto `US`, `BR`); utilizar nomes ou assets SVG quando aplicável.
- **Fallbacks de Build Next.js:** Em componentes e integrações com serviços de terceiros, sempre fornecer fallbacks seguros para variáveis de ambiente para prevenir falhas de inicialização em tempo de build.
