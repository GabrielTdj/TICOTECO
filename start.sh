#!/usr/bin/env bash
# ==============================================================================
# SOCIAL COMMERCE AI - SCRIPT DE INICIALIZAÇÃO PARA LINUX / MACOS
# ==============================================================================

clear
echo "==============================================================================="
echo "                🚀 SOCIAL COMMERCE AI - PAINEL DE INICIALIZAÇÃO"
echo "==============================================================================="
echo ""
echo "Selecione a operação desejada:"
echo ""
echo "  [1] ⚡ Iniciar CLI Principal (Menu Interativo LangGraph)"
echo "  [2] 🤖 Iniciar Servidor Telegram 24/7 (Long Polling)"
echo "  [3] 🔍 Executar Diagnóstico de Prontidão (check_readiness.py)"
echo "  [4] 🗄️ Executar Migrações do Banco de Dados (run_migrations.py)"
echo "  [5] 🧪 Executar Todos os Testes Automatizados (Pytest)"
echo "  [0] 🚪 Sair"
echo ""
read -p "Digite o número da opção [0-5]: " opt

case $opt in
  1)
    clear
    python3 main.py
    ;;
  2)
    clear
    python3 server.py
    ;;
  3)
    clear
    python3 check_readiness.py
    ;;
  4)
    clear
    python3 database/run_migrations.py
    ;;
  5)
    clear
    pytest -v
    ;;
  0)
    exit 0
    ;;
  *)
    echo "Opção inválida."
    ;;
esac
