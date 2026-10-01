"""
🧪 EVALUATION HARNESS - ASSET COLLECTOR & KEN BURNS EFFECT
Validação da geração de cards de produto 9:16 e animação de zoom Ken Burns.
"""

import os
import tempfile
from media_pipeline.asset_collector import AssetCollector


def test_create_synthetic_product_card():
    """Testa a geração de card de produto em proporção 9:16."""
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
        temp_img_path = f.name

    try:
        result_path = AssetCollector.create_synthetic_product_card(
            product_name="Mini Selador Térmico",
            category="Casa e Cozinha",
            suggested_price=79.90,
            width=720,
            height=1280,
            output_path=temp_img_path,
        )
        assert os.path.exists(result_path)
        assert os.path.getsize(result_path) > 1000
    finally:
        if os.path.exists(temp_img_path):
            os.remove(temp_img_path)


def test_generate_ken_burns_clip():
    """Testa a criação de um clipe animado com efeito Ken Burns."""
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
        temp_img_path = f.name

    try:
        AssetCollector.create_synthetic_product_card(
            product_name="Produto Teste",
            category="Utilidades",
            suggested_price=49.90,
            width=720,
            height=1280,
            output_path=temp_img_path,
        )

        clip = AssetCollector.generate_ken_burns_clip(
            image_path=temp_img_path,
            duration_seconds=1.5,
            target_width=720,
            target_height=1280,
            fps=10,
        )

        assert clip.duration == 1.5
        assert clip.fps == 10
        
        # Testa a renderização do primeiro frame
        frame = clip.get_frame(0.0)
        assert frame.shape == (1280, 720, 3)
    finally:
        if os.path.exists(temp_img_path):
            os.remove(temp_img_path)
