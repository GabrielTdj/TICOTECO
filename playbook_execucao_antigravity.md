# 🧭 PLAYBOOK DEFINITIVO DE EXECUÇÃO NO ANTIGRAVITY

Este documento é o seu **manual de operações**. Ele responde exatamente qual arquivo enviar, em qual ordem, se deve usar chats juntos ou separados, e traz os **prompts exatos prontos para copiar e colar**.

---

## 📌 1. Estratégia de Chats: Juntos ou Separados?

* **Recomendação Padrão Ouro:** **Um Único Chat Principal (Sessão Contínua)** para o projeto.
* **Por quê?** No Antigravity, manter a mesma sessão permite que o agente consulte automaticamente os arquivos criados nos passos anteriores sem você precisar reexplicar o projeto do zero.
* **Quando abrir um novo chat?** Apenas se você atingir o limite máximo de contexto ou quiser testar um módulo isolado (como testar apenas a renderização de vídeo).

---

## 📦 2. Ordem de Arquivos para Carregar / Referenciar

Antes de começar os comandos, certifique-se de que os seguintes 5 arquivos estão na pasta do seu projeto ou acessíveis:

1. `prd_system_architecture.md` *(A Visão Geral e Arquitetura)*
2. `cloudflare_architecture.md` *(A Configuração do Cloudflare e 24/7)*
3. `data_contracts_schemas.md` *(As Tabelas SQL e Tipagens de Estado)*
4. `master_prompts_squads.md` *(Os Prompts de cada Agente)*
5. `implementation_roadmap.md` *(O Roteiro Geral)*

---

## 📋 3. Roteiro de Prompts Prontos para Copiar e Colar (Fase por Fase)

Siga exatamente esta sequência. Envie o prompt seguinte **somente após o agente confirmar que a fase anterior foi criada e testada com sucesso**.

---

### 🔹 ETAPA 1: Setup do Workspace e Borda Cloudflare

```text
[PROMPT ETAPA 1]
Olá! Vamos iniciar o desenvolvimento do ecossistema multi-agente de Social Commerce baseado no arquivo prd_system_architecture.md e cloudflare_architecture.md.

Por favor, execute:
1. Crie a estrutura de diretórios completa do projeto:
   - cloudflare_edge/ (para o worker e configuração do R2)
   - database/ (para conexões e migrações SQL)
   - interfaces/telegram/ (para o bot e webhook)
   - squads/ (para squad_supply.py, squad_media.py e squad_affiliates.py)
   - media_pipeline/ (para renderização de vídeo e áudio)
   - core/ (para o orquestrador LangGraph)
2. Crie o arquivo cloudflare_edge/wrangler.toml e o código base do Worker em cloudflare_edge/src/index.ts configurando o endpoint de Webhook do Telegram e o binding do bucket R2 conforme especificado no cloudflare_architecture.md.
3. Crie um arquivo requirements.txt com as dependências necessárias (langgraph, psycopg2-binary / supabase, moviepy, ffmpeg-python, edge-tts, python-telegram-bot, pydantic).
```

---

### 🔹 ETAPA 2: Banco de Dados & Schemas Relacionais

```text
[PROMPT ETAPA 2]
Excelente. Agora vamos configurar a camada de banco de dados e persistência.

Consulte o arquivo data_contracts_schemas.md e execute:
1. Crie o arquivo database/db.py para gerenciar a conexão com PostgreSQL / Supabase.
2. Crie um script de migração database/migrations.sql com a criação das tabelas:
   - products
   - video_scripts
   - affiliate_creators
   - pending_approvals
3. Implemente funções utilitárias no db.py para inserir produtos minerados, salvar roteiros, enfileirar aprovações humanas e atualizar o status de amostras.
```

---

### 🔹 ETAPA 3: Interface do Telegram & Fila de Aprovação (Human-in-the-Loop)

```text
[PROMPT ETAPA 3]
Agora vamos construir a interface de controle do usuário no Telegram.

Com base nos requisitos de Human-in-the-loop:
1. Implemente o serviço interfaces/telegram/bot.py integrado com a tabela pending_approvals.
2. Crie a função para disparar cartões interativos com botões inline:
   - [ ✅ Aprovar Amostra ]
   - [ ❌ Rejeitar ]
3. Quando o usuário clica no botão, o bot deve atualizar o status no banco de dados e notificar o grafo de execução para prosseguir.
```

---

### 🔹 ETAPA 4: Squad 1 - Inteligência, Mineração & Score PVS

```text
[PROMPT ETAPA 4]
Vamos construir o Squad 1 (Inteligência & Supply).

Consulte o master_prompts_squads.md e implemente o arquivo squads/squad_supply.py contendo:
1. O Trend Hunter Agent para estruturar os dados brutos de tendências em formato JSON estrito.
2. O Unit Economics Agent com a implementação da fórmula matemática do Score PVS:
   PVS = (0.25 * V) + (0.30 * M) + (0.20 * A) - (0.15 * C) - (0.10 * R)
3. A regra de corte: Apenas produtos com PVS >= 75 e margem líquida >= 50% são aprovados para a próxima fase.
4. Crie testes unitários para validar o cálculo do PVS com exemplos de produtos reais.
```

---

### 🔹 ETAPA 5: Squad 2 - Roteirização, Pipeline de Mídia & SEO Omnichannel

```text
[PROMPT ETAPA 5]
Vamos construir o Squad 2 (Mídia & Publicação Omnichannel).

Consulte master_prompts_squads.md e execute:
1. Implemente squads/squad_media.py com o gerador de roteiros baseado na Matriz dos 5 Ganchos e com validação de leitura Flesch Score > 75.
2. Implemente media_pipeline/video_assembler.py utilizando MoviePy/FFmpeg e Edge-TTS para:
   - Gerar a narração em áudio neural realista.
   - Montar o vídeo vertical 9:16 com legendas dinâmicas.
   - Fazer upload do arquivo renderizado diretamente para o Cloudflare R2.
3. Implemente o gerador de Catálogo & SEO para formatar os anúncios simultaneamente para:
   - Mercado Livre (SEO de busca ativa)
   - TikTok Shop & Shopee (Gatilhos emocionais e bullet points)
   - YouTube Shopping (Títulos Evergreen)
```

---

### 🔹 ETAPA 6: Squad 3 - Máquina de Afiliados & ROI Bayesiano

```text
[PROMPT ETAPA 6]
Vamos implementar o Squad 3 (Relações com Criadores & Afiliados).

Consulte master_prompts_squads.md e crie squads/squad_affiliates.py com:
1. O Creator Scout Agent para qualificar micro e macro criadores.
2. A fórmula do Valor Esperado de Retorno (ROI Bayesiano):
   E[Lucro] = (P_Post * P_Viral * GMV_Estimado * Margem) - Custo_Amostra
3. A trava de segurança: O agente só pode solicitar envio de amostra no Telegram se E[Lucro] >= 3 * Custo_Amostra.
4. Geração automática da mensagem personalizada de convite (Pitch).
```

---

### 🔹 ETAPA 7: Orquestrador Master (LangGraph StateGraph) & Teste E2E

```text
[PROMPT ETAPA 7]
Para finalizar o núcleo, vamos integrar todos os módulos no Orquestrador Master.

Consulte data_contracts_schemas.md e crie core/orchestrator.py utilizando LangGraph:
1. Defina o StateGraph conectando Squad 1 -> Squad 2 -> Squad 3.
2. Configure o ponto de interrupção nativo interrupt() antes do envio de qualquer amostra física para aguardar a confirmação do Telegram.
3. Configure o checkpointing persistente no PostgreSQL para recuperação automática de estado.
4. Crie um script de teste de ponta a ponta (e2e_test.py) simulando a entrada de um produto viral até a geração dos vídeos e envio do alerta de aprovação no Telegram.
```

---

## 🎯 4. Checklist de Validação Final

Após executar os 7 prompts, seu sistema estará operando com:
* ✅ Monitoramento 24h na borda com **Cloudflare Workers**.
* ✅ Armazenamento de mídia com custo zero de tráfego no **Cloudflare R2**.
* ✅ Triagem matemática de produtos pelo **Score PVS**.
* ✅ Geração de 5 roteiros com a **Matriz dos 5 Ganchos**.
* ✅ Cadastro omnichannel automático (**TikTok Shop, Shopee, Mercado Livre, YouTube**).
* ✅ Filtro bayesiano de influenciadores e controle financeiro total no **Telegram**.
