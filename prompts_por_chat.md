# 🎯 PROMPTS MESTRES POR CHAT (SOTA: HARNESS-FIRST & BLINDAGEM DE CONTEXTO)

Estes 3 prompts foram aprimorados para seguir a abordagem **Harness-First (Bancada de Testes Primeiro)**, incorporando a matriz de MCPs, Skills e tags XML.

---

## 💬 PROMPT PARA O CHAT 1: HARNESS, BORDA CLOUDFLARE & BANCO DE DADOS

> **Instruções:** Abra o **Chat 1** no Antigravity e cole exatamente o texto abaixo:

```text
Olá! Vamos iniciar o projeto do ecossistema de Social Commerce seguindo o padrão SOTA (Harness-First).

Os arquivos de especificação já estão na raiz do projeto:
- prd_system_architecture.md
- cloudflare_architecture.md
- data_contracts_schemas.md
- harness_and_eval_architecture.md
- mcp_skills_plugins_matrix.md

Neste Chat 1, vamos construir o HARNESS DE TESTES, A BORDA CLOUDFLARE E A CAMADA DE DADOS:

1. ESTRUTURA DO PROJETO & HARNESS:
   - Crie a árvore de diretórios: cloudflare_edge/, database/, interfaces/telegram/, squads/, media_pipeline/, core/ e tests/harness/.
   - Crie o arquivo requirements.txt com todas as dependências (langgraph, psycopg2-binary, supabase, moviepy, ffmpeg-python, edge-tts, python-telegram-bot, pydantic, pytest, python-dotenv).
   - Implemente tests/harness/mock_data/ com dados simulados de produtos, fornecedores e criadores para testes determinísticos.
   - Crie o arquivo AGENTS.md na raiz com as regras de governança global especificadas em mcp_skills_plugins_matrix.md.

2. BORDA CLOUDFLARE 24/7 & R2 STORAGE:
   - Crie cloudflare_edge/wrangler.toml com o agendador Cron (a cada 2 horas) e o binding do bucket R2 "social-commerce-videos".
   - Implemente cloudflare_edge/src/index.ts configurando o endpoint de Webhook do Telegram para respostas instantâneas de aprovação.

3. BANCO DE DADOS & SCHEMAS (PostgreSQL / Supabase):
   - Crie database/migrations.sql com as 4 tabelas: products, video_scripts, affiliate_creators e pending_approvals.
   - Crie database/db.py gerenciando a conexão e métodos utilitários de persistência de estado.

4. INTERFACE DO TELEGRAM COM HUMAN-IN-THE-LOOP:
   - Implemente interfaces/telegram/bot.py para disparar notificações com botões inline: [ ✅ Aprovar Amostra ] e [ ❌ Rejeitar ].

5. EXECUÇÃO DO HARNESS:
   - Execute pytest no diretório tests/harness/ para validar a integridade dos mocks, schemas de banco e estrutura de arquivos.
```

---

## 💬 PROMPT PARA O CHAT 2: SQUAD 1 (SUPPLY & PVS) & SQUAD 2 (MÍDIA & R2)

> **Instruções:** Após o Chat 1 concluir e os testes do harness passarem, abra o **Chat 2** no mesmo workspace e cole:

```text
Olá! O Harness, a Borda Cloudflare e o Banco de Dados foram validados no Chat 1.
Agora, neste Chat 2, vamos construir o SQUAD 1 (SUPPLY & PVS) e o SQUAD 2 (MÍDIA & R2).

Consulte os arquivos:
- master_prompts_squads.md
- harness_and_eval_architecture.md
- cloudflare_architecture.md

Tarefas a executar:

1. SQUAD 1: INTELIGÊNCIA & SUPPLY (squads/squad_supply.py):
   - Implemente o Trend Hunter Agent e o Unit Economics Agent usando o prompt XML SOTA com tags <thinking> e few-shot.
   - Implemente o cálculo determinístico do Score PVS e o filtro da Curva de Bass (d²V/dt² > 0).
   - Valide executando pytest tests/harness/test_eval_squad1_pvs.py garantindo 100% de acurácia matemática.

2. SQUAD 2: MÍDIA, ROTEIROS & SEO OMNICHANNEL (squads/squad_media.py):
   - Implemente o Hook & Scriptwriter Agent gerando a Matriz dos 5 Ganchos com validação Flesch Score > 75.
   - Implemente o Multi-Platform SEO Agent gerando metadados simultâneos para Mercado Livre (Busca), TikTok Shop/Shopee (Emoção) e YouTube Shopping (Evergreen).

3. PIPELINE DE MONTAGEM DE VÍDEO (media_pipeline/video_assembler.py):
   - Crie o pipeline com MoviePy/FFmpeg e Edge-TTS para gerar narração neural, legendas dinâmicas e renderizar em 9:16.
   - Adicione o upload direto do vídeo renderizado para o Cloudflare R2 Storage.

Execute os testes de avaliação do Squad 1 e Squad 2 no Harness para comprovar a geração de mídias e cálculo de margens.
```

---

## 💬 PROMPT PARA O CHAT 3: SQUAD 3 (AFILIADOS), ORQUESTRADOR MASTER & E2E

> **Instruções:** Após concluir o Chat 2, abra o **Chat 3** no mesmo workspace e cole:

```text
Olá! Os Squads 1 e 2, o Harness e a Infraestrutura Cloudflare estão 100% operacionais.
Neste Chat 3, vamos finalizar o sistema com o SQUAD 3 (AFILIADOS), O ORQUESTRADOR MASTER (LANGGRAPH) E O TESTE E2E.

Consulte os arquivos:
- prd_system_architecture.md
- master_prompts_squads.md
- data_contracts_schemas.md
- harness_and_eval_architecture.md

Tarefas a executar:

1. SQUAD 3: AFILIADOS & ROI BAYESIANO (squads/squad_affiliates.py):
   - Implemente o Creator Scout Agent e o cálculo de E[Lucro] = (P_Post * P_Viral * GMV * Margem) - Custo_Amostra.
   - Trava de segurança financeira: Apenas criadores com E[Lucro] >= 3 * Custo_Amostra disparam pedidos de amostra.
   - Gerador de mensagem de Pitch personalizada.

2. ORQUESTRADOR MASTER LANGGRAPH (core/orchestrator.py):
   - Defina o StateGraph unificado conectando: Squad 1 -> Squad 2 -> Squad 3.
   - Configure o ponto de interrupção nativo interrupt() antes de despachar amostras físicas, aguardando o clique no Telegram.
   - Configure o Checkpointer persistente no PostgreSQL/Supabase.

3. TESTE DE INTEGRAÇÃO DE PONTA A PONTA (tests/harness/test_harness_e2e_graph.py):
   - Execute o teste ponta a ponta simulando a mineração de produto, geração de mídia, cálculo de ROI do criador, pausa para aprovação no Telegram e retomada do grafo com sucesso.

Apresente o relatório final de execução com todas as suítes de testes aprovadas!
```
