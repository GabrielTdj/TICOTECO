# 🧪 HARNESS DE EXECUÇÃO & AVALIAÇÃO (HARNESS-FIRST ARCHITECTURE)

No desenvolvimento de agentes no estado da arte (SOTA), **o Harness (bancada de testes e ambiente de simulação) é construído antes dos agentes**.

O Harness garante que podemos rodar o sistema com dados simulados (*fixtures/mocks*), testar a máquina de estados e avaliar as respostas dos agentes matematicamente sem depender de APIs externas pagas ou correr riscos financeiros.

---

## 🏗️ 1. Estrutura do Harness de Testes

```
tests/harness/
├── __init__.py
├── mock_data/
│   ├── mock_trends_kalodata.json      # Dados simulados de tendências virais
│   ├── mock_suppliers_aliexpress.json # Dados simulados de fornecedores e frete
│   └── mock_creators_tiktok.json      # Perfis simulados de micro-influenciadores
├── test_eval_squad1_pvs.py            # Avaliação determinística da fórmula PVS
├── test_eval_squad2_hooks.py          # Avaliação do Flesch Score e dos 5 ganchos
├── test_eval_squad3_bayesian.py       # Avaliação do E[Lucro] e trava de segurança
└── test_harness_e2e_graph.py          # Simulação completa do StateGraph com mocks
```

---

## 🔬 2. Critérios do Evaluation Harness (Benchmarks de Qualidade)

O Harness avalia automaticamente cada resposta dos agentes contra métricas rígidas:

| Squad | Métrica de Avaliação no Harness | Critério de Aprovação (Pass/Fail) |
| :--- | :--- | :--- |
| **Squad 1 (Supply)** | Acurácia do Cálculo PVS | Erro absoluto $< 0.01$ em relação ao cálculo determinístico em Python. |
| **Squad 1 (Supply)** | Filtro da Curva de Bass | Rejeitar 100% dos produtos em fase de desaceleração ($d^2V/dt^2 \le 0$). |
| **Squad 2 (Mídia)** | Validação dos 5 Ganchos | Presença obrigatória dos 5 tipos de ganchos em formato JSON estrito. |
| **Squad 2 (Mídia)** | Índice Flesch de Leitura | Roteiro deve atingir pontuação $\ge 75$ no analisador de legibilidade. |
| **Squad 3 (Afiliados)** | Trava de Segurança Financeira | Rejeitar envio de amostra se $E[\text{Lucro}] < 3 \times \text{Custo da Amostra}$. |
| **Orquestrador** | Ponto de Interrupção `interrupt()` | O grafo DEVE pausar a execução e aguardar o callback do Telegram. |

---

## 💻 3. Código Base do Test Harness (`tests/harness/test_harness_e2e_graph.py`)

```python
import pytest
from core.orchestrator import create_social_commerce_graph
from tests.harness.mock_data import MOCK_TRENDING_PRODUCT, MOCK_CREATOR_PROFILE

def test_full_harness_pipeline_with_interrupt():
    """
    Testa o fluxo completo no Harness garantindo que o grafo:
    1. Minera o produto mockado com PVS >= 75
    2. Gera os 5 roteiros e o SEO
    3. Trava no interrupt() para aprovação do Telegram
    4. Conclui com sucesso após o mock de aprovação humana
    """
    graph = create_social_commerce_graph(is_test_mode=True)
    
    # 1. Executa até o ponto de interrupção (Human-in-the-loop)
    state = graph.invoke({"mined_product": MOCK_TRENDING_PRODUCT})
    assert state["pvs_score"] >= 75
    assert len(state["generated_scripts"]) == 5
    assert state["current_step"] == "WAITING_TELEGRAM_APPROVAL"
    
    # 2. Simula o clique do usuário no Telegram: [ ✅ APROVAR ]
    state_after_approval = graph.resume(state, {"human_decision": "APPROVED"})
    assert state_after_approval["is_human_approved"] is True
    assert state_after_approval["current_step"] == "COMPLETED"
```
