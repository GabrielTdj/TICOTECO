# 🛠️ MATRIZ DE FERRAMENTAS, MCP SERVERS, PLUGINS & SKILLS

Para colocar o ecossistema no estado da arte (SOTA), o ambiente do **Antigravity** e os **Agentes** devem ser equipados com os seguintes Servidores MCP, Skills e Ferramentas antes da execução dos fluxos.

---

## 🔌 1. Servidores MCP (Model Context Protocol) Necessários

| Servidor MCP | Função no Projeto | Como Configurar |
| :--- | :--- | :--- |
| **`postgres` / `supabase`** | Permite ao agente inspecionar tabelas, rodar migrações SQL e validar dados de produtos diretamente. | Já disponível no seu ambiente Antigravity (apontar para a `DATABASE_URL` do Supabase). |
| **`puppeteer` / `fetch`** | Permite aos agentes mineradores raspar e extrair dados visuais de páginas do TikTok, Shopee e Mercado Livre. | Instalar via `npx -y @modelcontextprotocol/server-puppeteer` ou `fetch`. |
| **`filesystem`** | Permite aos agentes ler e gravar vídeos, áudios e arquivos locais de mídia no disco. | Nativo do Antigravity. |

---

## 🧠 2. Skills Customizadas do Antigravity

Crie na pasta `.agent/skills/` (ou importe no Antigravity) as seguintes Skills especializadas:

1. **`skill-pvs-calculator`:**
   * **Objetivo:** Fornece aos agentes uma função determinística em Python para calcular o Score PVS sem alucinação matemática.
2. **`skill-flesch-validator`:**
   * **Objetivo:** Analisa o texto do roteiro e retorna o índice de legibilidade Flesch-Kincaid em tempo real antes de aprovar o roteiro.
3. **`skill-telegram-guard`:**
   * **Objetivo:** Impede qualquer chamada de API de envio de amostra sem validação do callback de aprovação humana.

---

## 📜 3. Regras de Governança Global (`AGENTS.md`)

Crie o arquivo `AGENTS.md` na raiz do seu projeto para orientar o comportamento de todos os chats:

```markdown
# Regras Globais do Projeto (Social Commerce AI)

1. ARQUITETURA STATE-FIRST:
   - Todo estado deve ser persistido no PostgreSQL via LangGraph StateGraph antes de transitar entre Squads.

2. SEGURANÇA FINANCEIRA HUMAN-IN-THE-LOOP:
   - NUNCA execute envios de produtos, compras ou cobranças sem um `interrupt()` resolvido no Telegram.

3. CONTRATOS DE DADOS ESTRITOS:
   - Toda resposta de agente DEVE seguir schemas JSON estritos validados via Pydantic.
   - Proibido texto solto ou markdown envolvendo objetos JSON onde a saída requer apenas dados estruturados.

4. QUALIDADE DE MÍDIA:
   - Roteiros devem obrigatoriamente possuir Índice Flesch > 75 e seguir a Matriz dos 5 Ganchos.
```
