"""
Test Harness: Validação da Borda Cloudflare & Configurações do R2 Storage.
Garante que o arquivo wrangler.toml e o Worker contenham bindings e agendamento 24/7 corretos.
"""

from pathlib import Path


def test_wrangler_config_integrity():
    """Valida a presença de Cron Triggers e R2 Bucket Binding no wrangler.toml."""
    wrangler_path = Path("cloudflare_edge/wrangler.toml")
    assert wrangler_path.exists(), "wrangler.toml deve existir em cloudflare_edge/"

    content = wrangler_path.read_text(encoding="utf-8")
    
    # 1. Validação do Cron Trigger (a cada 2 horas)
    assert 'crons = ["0 */2 * * *"]' in content or "0 */2 * * *" in content
    
    # 2. Validação do Bucket R2
    assert 'binding = "MEDIA_BUCKET"' in content
    assert 'bucket_name = "social-commerce-videos"' in content
    
    # 3. Validação do entrypoint
    assert 'main = "src/index.ts"' in content


def test_edge_worker_source_exists():
    """Valida que o código TypeScript do Cloudflare Worker existe."""
    worker_src = Path("cloudflare_edge/src/index.ts")
    assert worker_src.exists(), "index.ts deve existir em cloudflare_edge/src/"

    content = worker_src.read_text(encoding="utf-8")
    assert "MEDIA_BUCKET" in content
    assert "/webhook/telegram" in content
    assert "handleTelegramUpdate" in content
