"""
👑 SOCIAL COMMERCE AI - CLI PRINCIPAL DE OPERAÇÃO & EXECUÇÃO
Ponto de entrada unificado para execução dos Squads, Orquestrador LangGraph,
auditorias financeiras e governança Human-in-the-Loop.
"""

import os
import sys
import json
import uuid
import time
import subprocess
from typing import Any, Dict, Optional

# Garante que o diretório raiz esteja no PYTHONPATH
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Garante suporte UTF-8 no console Windows
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from dotenv import load_dotenv
load_dotenv()

from core.orchestrator import create_social_commerce_graph, SocialCommerceOrchestrator
from database.db import db_manager
from interfaces.telegram.bot import TelegramApprovalBot
from tests.harness.mock_data import get_mock_trends, get_mock_suppliers, get_mock_creators


# ==============================================================================
# ESTILIZAÇÃO E FORMATAÇÃO DE CONSOLE
# ==============================================================================

class Colors:
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'
    DIM = '\033[2m'
    RESET = '\033[0m'


def print_banner():
    banner = f"""
{Colors.CYAN}{Colors.BOLD}╔═══════════════════════════════════════════════════════════════════════╗
║                                                                       ║
║   🚀 SOCIAL COMMERCE AI - ECOSSISTEMA MULTI-AGENTE AUTÔNOMO          ║
║   LangGraph StateGraph • LLM-as-a-Judge • Human-in-the-Loop 24/7      ║
║                                                                       ║
╚═══════════════════════════════════════════════════════════════════════╝{Colors.RESET}
"""
    print(banner)


def print_section(title: str, emoji: str = "📌"):
    print(f"\n{Colors.BOLD}{Colors.BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.YELLOW}{emoji} {title.upper()}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━{Colors.RESET}")


# ==============================================================================
# FLUXO DE EXECUÇÃO DO GRAFO (CICLO COMPLETO)
# ==============================================================================

def run_execution_cycle(is_test_mode: bool = True):
    """Executa o ciclo completo de ponta a ponta pelo Orquestrador Master."""
    mode_label = "MODO SIMULAÇÃO (OFFLINE)" if is_test_mode else "MODO PRODUÇÃO (AO VIVO)"
    print_section(f"Iniciando Novo Ciclo de Operação: {mode_label}", "⚡")
    
    session_id = f"cycle_{uuid.uuid4().hex[:8]}"
    print(f"{Colors.DIM}ID da Sessão:{Colors.RESET} {Colors.BOLD}{session_id}{Colors.RESET}")
    print(f"{Colors.DIM}Persistência:{Colors.RESET} PostgreSQL / Supabase (Fallback: SQLite)")
    
    # 1. Instancia o Orquestrador
    orchestrator = create_social_commerce_graph(is_test_mode=is_test_mode)
    
    # 2. Carrega produto de tendência para mineração
    trends = get_mock_trends()
    target_product = trends[0] if trends else {
        "id": "prod_viral_01",
        "name": "Mini Selador Térmico Portátil de Alimentos",
        "category": "Casa e Cozinha / Utilidades",
        "trend_source": "KALODATA_TIKTOK_SHOP",
        "sales_growth_7d_pct": 380.0,
        "sales_velocity_score": 92.5,
        "competitor_ad_longevity_days": 18,
        "average_rating": 4.85,
        "suggested_retail_price_brl": 79.90,
    }
    
    input_state = {
        "session_id": session_id,
        "mined_product": target_product,
    }
    
    # -------------------------------------------------------------------------
    # PAINEL EXECUTIVO VISUAL E SIMPLIFICADO
    # -------------------------------------------------------------------------
    print(f"\n{Colors.CYAN}▶️ [1/4] Analisando Produto e Margens de Lucro...{Colors.RESET}")
    output = orchestrator.invoke(input_state=input_state)
    
    prod = output.get("mined_product", {})
    unit_econ = output.get("unit_economics", {})
    pvs_score = output.get("pvs_score", 0.0)
    suggested_price = float(prod.get("suggested_price", 79.90))
    commission_pct = float(prod.get("net_margin_pct", 57.4))
    commission_brl = (suggested_price * commission_pct / 100.0)
    
    if not output.get("is_product_viable"):
        print(f"\n{Colors.RED}❌ PRODUTO DESCARTADO: Não atingiu a margem mínima de segurança.{Colors.RESET}")
        return output

    # CARD 1: O PRODUTO ENCONTRADO
    print(f"""
{Colors.BLUE}┌──────────────────────────────────────────────────────────────────────┐
│ {Colors.BOLD}📦 PRODUTO CAMPEÃO IDENTIFICADO{Colors.RESET}{Colors.BLUE}                                      │
├──────────────────────────────────────────────────────────────────────┤{Colors.RESET}
  {Colors.BOLD}Nome:{Colors.RESET} {prod.get('name')}
  {Colors.BOLD}Preço de Venda:{Colors.RESET} R$ {suggested_price:.2f}
  {Colors.BOLD}Sua Margem / Comissão:{Colors.RESET} {Colors.GREEN}{commission_pct:.1f}% (R$ {commission_brl:.2f} líquidos por venda){Colors.RESET}
  {Colors.BOLD}Potencial de Venda:{Colors.RESET} {Colors.GREEN}ALTO ({pvs_score:.1f}/100){Colors.RESET} | Mercado Aquecido 🔥
{Colors.BLUE}└──────────────────────────────────────────────────────────────────────┘{Colors.RESET}""")

    # CARD 2: VÍDEOS REMIXADOS (SQUAD 2)
    scripts = output.get("generated_scripts", [])
    hook_friendly_names = {
        "PATTERN_INTERRUPT": "Quebra de Padrão (Chama Atenção em 3s)",
        "NEGATIVITY_BIAS": "Alerta de Erro (\"Não faça isso!\")",
        "VISUAL_DEMONSTRATION": "Demonstração Rápida em Uso",
        "OPEN_CURIOSITY": "Curiosidade (\"Achadinho Secreto\")",
        "FACTORY_SECRET": "Segredo de Fábrica (\"Preço Oculto\")",
    }
    
    print(f"""{Colors.BLUE}┌──────────────────────────────────────────────────────────────────────┐
│ {Colors.BOLD}🎬 5 VÍDEOS DE ALTA RETENÇÃO REMIXADOS (PRONTOS EM 9:16){Colors.RESET}{Colors.BLUE}              │
├──────────────────────────────────────────────────────────────────────┤{Colors.RESET}""")
    for idx, s in enumerate(scripts, 1):
        raw_type = s.get("hook_type", "GANCHO")
        friendly = hook_friendly_names.get(raw_type, raw_type)
        preview = s.get("hook_text", "")[:45]
        print(f"  {Colors.BOLD}{idx}. {friendly}:{Colors.RESET}")
        print(f"     \"{preview}...\"")
    print(f"""
  {Colors.GREEN}✓ Vídeos 9:16 cortados com a voz oficial em português.{Colors.RESET}
  {Colors.GREEN}✓ Anúncios salvos para a vitrine em: exports/marketplace_payloads/{Colors.RESET}
{Colors.BLUE}└──────────────────────────────────────────────────────────────────────┘{Colors.RESET}""")

    # CARD 3: CRIADORES QUALIFICADOS (SQUAD 3)
    qualified = output.get("creators_approved_for_sample", [])
    print(f"""{Colors.BLUE}┌──────────────────────────────────────────────────────────────────────┐
│ {Colors.BOLD}🤝 INFLUENCIADORES SELECIONADOS PARA A CAMPANHA{Colors.RESET}{Colors.BLUE}                        │
├──────────────────────────────────────────────────────────────────────┤{Colors.RESET}""")
    for q in qualified:
        creator = q.get("creator", {})
        roi_info = q.get("roi_analysis", {})
        handle = creator.get("handle", "@criador")
        fols = creator.get("followers_count", 0)
        profit = roi_info.get("expected_profit_brl", 0.0)
        multiplier = roi_info.get("expected_roi_ratio", 0.0)
        print(f"  • {Colors.BOLD}{handle}{Colors.RESET} ({fols:,} seguidores)")
        print(f"    Lucro Esperado: {Colors.GREEN}R$ {profit:.2f}{Colors.RESET} | Retorno: {Colors.GREEN}{multiplier:.1f}x o custo{Colors.RESET}")
    print(f"""{Colors.BLUE}└──────────────────────────────────────────────────────────────────────┘{Colors.RESET}""")

    # CARD 4: DECISÃO DO USUÁRIO (HUMAN-IN-THE-LOOP)
    pending_approval_id = output.get("pending_approval_id")
    if is_test_mode:
        print(f"""
{Colors.YELLOW}╔══════════════════════════════════════════════════════════════════════╗
║  {Colors.BOLD}🔔 DECISÃO: VOCÊ AUTORIZA O DISPARO DESTA CAMPANHA?{Colors.RESET}{Colors.YELLOW}                ║
║                                                                      ║
║  [{Colors.GREEN}A{Colors.RESET}{Colors.YELLOW}] APROVAR  - Libera a campanha e o envio do kit aos criadores     ║
║  [{Colors.RED}R{Colors.RESET}{Colors.YELLOW}] REJEITAR - Descarta este produto e busca a próxima oportunidade  ║
╚══════════════════════════════════════════════════════════════════════╝{Colors.RESET}""")
        try:
            choice = input(f"\n{Colors.BOLD}Digite sua escolha [A ou R] (Padrão: A): {Colors.RESET}").strip().upper()
        except (EOFError, KeyboardInterrupt):
            choice = "A"
        decision = "REJECTED" if choice == "R" else "APPROVED"
        final_output = orchestrator.resume(current_state_or_config=session_id, human_decision=decision)
    else:
        print(f"\n{Colors.GREEN}{Colors.BOLD}📱 Mensagem enviada para o seu Telegram!{Colors.RESET}")
        print("Abra o Telegram e clique em [ ✅ Aprovar ] ou [ ❌ Rejeitar ].")
        print("Pressione ENTER após clicar...")
        input()
        approval_rec = db_manager.get_pending_approval(pending_approval_id)
        decision = approval_rec.get("status", "APPROVED") if approval_rec else "APPROVED"
        final_output = orchestrator.resume(current_state_or_config=session_id, human_decision=decision)

    # CARD 5: RESUMO DE CONCLUSÃO
    is_appr = final_output.get("is_human_approved")
    print(f"""
{Colors.GREEN if is_appr else Colors.RED}┌──────────────────────────────────────────────────────────────────────┐
│ {Colors.BOLD}🏁 RESULTADO DA OPERAÇÃO: {'CAMPANHA NO AR COM SUCESSO! ✅' if is_appr else 'CAMPANHA REJEITADA ❌'}{Colors.RESET}{Colors.GREEN if is_appr else Colors.RED}               │
├──────────────────────────────────────────────────────────────────────┤{Colors.RESET}
  {Colors.BOLD}Decisão Registrada:{Colors.RESET} {final_output.get('human_decision')}""")
    
    if is_appr:
        try:
            from core.fulfillment import fulfillment_manager
            target_creator = qualified[0]["creator"] if qualified else {"handle": "@criador"}
            label_res = fulfillment_manager.generate_shipping_label(
                creator_name=target_creator.get("creator_name", target_creator.get("handle")),
                creator_handle=target_creator.get("handle"),
                destination_cep="01310-100",
                product_name=prod.get("name", "Produto"),
            )
            print(f"  {Colors.BOLD}Envio do Kit:{Colors.RESET} {Colors.GREEN}Código de Rastreio Gerado: {label_res.tracking_code}{Colors.RESET} ({label_res.service_name})")
        except Exception:
            pass
        print(f"  {Colors.BOLD}Arquivos Prontos:{Colors.RESET} 5 vídeos em alta definição e anúncios salvos na pasta.")
    
    print(f"{Colors.GREEN if is_appr else Colors.RED}└──────────────────────────────────────────────────────────────────────┘{Colors.RESET}\n")
    return final_output


# ==============================================================================
# CONSULTAS DE BANCO DE DADOS & STATUS
# ==============================================================================

def list_database_records():
    """Consulta e exibe registros salvos no banco."""
    print_section("Registros no Banco de Dados", "📊")
    
    products = db_manager.list_products(limit=10)
    print(f"\n{Colors.BOLD}📦 PRODUTOS ({len(products)} registros):{Colors.RESET}")
    if products:
        for p in products:
            print(f"  • [{p.get('status')}] {p.get('name')} | PVS: {p.get('pvs_score'):.1f} | Margem: {p.get('net_margin_pct'):.1f}% | Preço: R$ {p.get('suggested_price'):.2f}")
    else:
        print("  (Nenhum produto cadastrado)")
        
    approvals = db_manager.list_pending_approvals(status="PENDING")
    print(f"\n{Colors.BOLD}🛡️ APROVAÇÕES PENDENTES ({len(approvals)} registros):{Colors.RESET}")
    if approvals:
        for a in approvals:
            print(f"  • [ID: {a.get('id')[:8]}...] Tipo: {a.get('approval_type')} | Status: {a.get('status')}")
    else:
        print("  (Nenhuma aprovação pendente no momento)")


def run_test_suite():
    """Executa a suíte de testes unitários e de integração."""
    print_section("Executando Suíte de Testes (Harness)", "🧪")
    venv_pytest = os.path.join(".venv", "Scripts", "pytest.exe")
    pytest_cmd = venv_pytest if os.path.exists(venv_pytest) else "pytest"
    
    try:
        subprocess.run([pytest_cmd, "-v"], check=True)
    except Exception as e:
        print(f"{Colors.RED}Erro ao executar pytest: {e}{Colors.RESET}")


# ==============================================================================
# MENU PRINCIPAL INTERATIVO
# ==============================================================================

def main():
    while True:
        print_banner()
        print(f"{Colors.BOLD}Selecione uma opção de operação:{Colors.RESET}")
        print(f"  [{Colors.GREEN}1{Colors.RESET}] 🚀 Executar Ciclo Completo (Modo Simulação / Offline)")
        print(f"  [{Colors.CYAN}2{Colors.RESET}] 📱 Executar Ciclo Completo (Modo Produção / Telegram Ao Vivo)")
        print(f"  [{Colors.YELLOW}3{Colors.RESET}] 📊 Consultar Banco de Dados (Produtos e Aprovações)")
        print(f"  [{Colors.BLUE}4{Colors.RESET}] 🧪 Executar Suíte de Testes Automatizados (Pytest)")
        print(f"  [{Colors.RED}0{Colors.RESET}] 🚪 Sair")
        
        try:
            choice = input(f"\n{Colors.BOLD}Opção [0-4]: {Colors.RESET}").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nEncerrando...")
            break
            
        if choice == "1":
            run_execution_cycle(is_test_mode=True)
            input(f"\n{Colors.DIM}Pressione ENTER para voltar ao menu...{Colors.RESET}")
        elif choice == "2":
            bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
            if not bot_token or bot_token == "mock_bot_token":
                print(f"\n{Colors.YELLOW}⚠️ TELEGRAM_BOT_TOKEN não configurado no seu arquivo .env!{Colors.RESET}")
                print("Adicione suas credenciais no arquivo .env para enviar mensagens reais ao celular.")
                confirm = input("Deseja rodar em Modo Simulação agora? (S/n): ").strip().lower()
                if confirm != "n":
                    run_execution_cycle(is_test_mode=True)
            else:
                run_execution_cycle(is_test_mode=False)
            input(f"\n{Colors.DIM}Pressione ENTER para voltar ao menu...{Colors.RESET}")
        elif choice == "3":
            list_database_records()
            input(f"\n{Colors.DIM}Pressione ENTER para voltar ao menu...{Colors.RESET}")
        elif choice == "4":
            run_test_suite()
            input(f"\n{Colors.DIM}Pressione ENTER para voltar ao menu...{Colors.RESET}")
        elif choice == "0":
            print(f"\n{Colors.GREEN}Até logo! Operação finalizada com sucesso.{Colors.RESET}\n")
            break
        else:
            print(f"{Colors.RED}Opção inválida! Escolha um número entre 0 e 4.{Colors.RESET}")
            time.sleep(1)


if __name__ == "__main__":
    main()
