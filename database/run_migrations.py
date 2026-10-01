"""
🗄️ SOCIAL COMMERCE AI - EXECUTOR DE MIGRAÇÕES DE BANCO DE DADOS
Aplica automaticamente o script migrations.sql no PostgreSQL/Supabase ou SQLite local.
Pode ser executado diretamente com: python database/run_migrations.py
"""

import os
import sys
import logging
from pathlib import Path

# Garante suporte UTF-8 no console Windows
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# Garante que a raiz do projeto esteja no path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv()

from database.db import db_manager, DatabaseManager

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger("DatabaseMigrations")


def run_migrations(target_db_url: str = None) -> bool:
    """Aplica o script database/migrations.sql no banco configurado."""
    sql_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "migrations.sql")
    
    if not os.path.exists(sql_path):
        logger.error(f"Arquivo de migrações não encontrado: {sql_path}")
        return False

    with open(sql_path, "r", encoding="utf-8") as f:
        sql_content = f.read()

    db = DatabaseManager(database_url=target_db_url) if target_db_url else db_manager

    if db.use_sqlite:
        logger.info(f"Aplicando migrações no banco SQLite local: {db.sqlite_db_path}")
        try:
            # SQLite compatível
            db._create_sqlite_tables()
            logger.info("✅ Migrações SQLite aplicadas com sucesso!")
            _verify_tables(db)
            return True
        except Exception as e:
            logger.error(f"❌ Erro ao aplicar migrações no SQLite: {e}")
            return False
    else:
        logger.info(f"Aplicando migrações no PostgreSQL / Supabase...")
        try:
            import psycopg2
            with psycopg2.connect(db.database_url) as conn:
                with conn.cursor() as cur:
                    cur.execute(sql_content)
                conn.commit()
            logger.info("✅ Migrações PostgreSQL / Supabase aplicadas com sucesso!")
            _verify_tables(db)
            return True
        except Exception as e:
            logger.error(f"❌ Erro ao conectar ou aplicar migrações no PostgreSQL: {e}")
            logger.info("💡 Verifique se a sua DATABASE_URL no arquivo .env está correta.")
            return False


def _verify_tables(db: DatabaseManager) -> None:
    """Verifica se todas as tabelas esperadas existem."""
    expected_tables = ["products", "video_scripts", "affiliate_creators", "pending_approvals"]
    logger.info("🔍 Verificando integridade das tabelas...")
    
    for table in expected_tables:
        try:
            if db.use_sqlite:
                cur = db._sqlite_conn.cursor()
                cur.execute(f"SELECT COUNT(*) FROM {table}")
                count = cur.fetchone()[0]
            else:
                import psycopg2
                with psycopg2.connect(db.database_url) as conn:
                    with conn.cursor() as cur:
                        cur.execute(f"SELECT COUNT(*) FROM {table}")
                        count = cur.fetchone()[0]
            logger.info(f"  • Tabela '{table}': OK ({count} registros)")
        except Exception as e:
            logger.warning(f"  • Tabela '{table}': AVISO ({e})")


if __name__ == "__main__":
    print("\n╔═══════════════════════════════════════════════════════════════════════╗")
    print("║   🗄️ SOCIAL COMMERCE AI - EXECUTOR AUTOMÁTICO DE MIGRAÇÕES SQL        ║")
    print("╚═══════════════════════════════════════════════════════════════════════╝\n")
    success = run_migrations()
    if success:
        print("\n✅ Banco de dados sincronizado e pronto para produção!\n")
    else:
        print("\n❌ Falha ao sincronizar banco de dados. Veja os logs acima.\n")
        sys.exit(1)
