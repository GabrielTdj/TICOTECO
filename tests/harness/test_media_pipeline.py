"""
🧪 EVALUATION HARNESS - PIPELINE DE VÍDEO & CLOUDFLARE R2
Validação da síntese neural de voz, renderização de vídeo vertical 9:16 e upload para o Cloudflare R2.
"""

import os
import tempfile
import pytest
from media_pipeline.video_assembler import (
    CloudflareR2Storage,
    NeuralTTSEngine,
    render_and_upload_video,
    VideoAssembler,
    VideoAssemblyRequest,
    VideoOverlayDrawer,
)


def test_neural_tts_synthesis():
    """
    Testa a síntese de voz neural em português via Edge-TTS.
    Garante que o arquivo de áudio MP3 é gerado com tamanho válido.
    """
    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
        temp_audio_path = f.name

    try:
        NeuralTTSEngine.synthesize_sync(
            text="Olha esse mini selador térmico incrível para sua cozinha.",
            output_path=temp_audio_path,
            voice="pt-BR-FranciscaNeural",
        )
        assert os.path.exists(temp_audio_path)
        assert os.path.getsize(temp_audio_path) > 1000  # Pelo menos 1KB de áudio
    finally:
        if os.path.exists(temp_audio_path):
            os.remove(temp_audio_path)


def test_video_overlay_drawer():
    """
    Testa a geração de overlays gráficos (legendas, badges e CTAs) em formato 9:16.
    """
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
        temp_img_path = f.name

    try:
        VideoOverlayDrawer.create_caption_overlay(
            width=720,
            height=1280,
            hook_title="🔥 ACHADINHO VIRAL",
            caption_text="Veda qualquer pacote de comida em dois segundos com calor.",
            cta_text="Clica na sacolinha amarela!",
            output_image_path=temp_img_path,
        )
        assert os.path.exists(temp_img_path)
        assert os.path.getsize(temp_img_path) > 500
    finally:
        if os.path.exists(temp_img_path):
            os.remove(temp_img_path)


def test_cloudflare_r2_storage_mock_and_public_urls():
    """
    Valida a integração com o Cloudflare R2 Storage e a política de Zero Egress Fees.
    """
    storage = CloudflareR2Storage(is_mock=True, bucket_name="social-commerce-videos")
    
    with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as f:
        f.write(b"MOCK_VIDEO_BINARY_DATA_TEST_123")
        temp_file = f.name

    try:
        result = storage.upload_file(temp_file, destination_key="videos/test_promo.mp4")
        assert result["bucket"] == "social-commerce-videos"
        assert result["key"] == "videos/test_promo.mp4"
        assert "socialcommerce.ai" in result["public_url"]
        assert result["size_bytes"] > 0
    finally:
        if os.path.exists(temp_file):
            os.remove(temp_file)


def test_video_assembly_vertical_9_16_rendering():
    """
    Testa a renderização completa de vídeo 9:16 com MoviePy e narração de voz.
    """
    temp_dir = tempfile.mkdtemp()
    assembler = VideoAssembler(output_dir=temp_dir)

    req = VideoAssemblyRequest(
        product_name="Mini Selador Térmico",
        hook_type="PATTERN_INTERRUPT",
        hook_text="Para tudo e olha essa dica!",
        body_text="Esse mini selador veda qualquer pacote na hora.",
        cta_text="Compre na sacolinha!",
        resolution_width=720,
        resolution_height=1280,
        fps=15,
        output_filename="test_render_mini_selador",
    )

    result = assembler.assemble_vertical_video(req, upload_to_r2=True)

    assert result.product_name == "Mini Selador Térmico"
    assert result.resolution == "720x1280"
    assert result.duration_seconds > 0
    assert os.path.exists(result.local_video_path)
    assert result.file_size_bytes > 5000  # Arquivo de vídeo gerado
    assert result.r2_uploaded is True
    assert result.r2_public_url is not None

    # Limpeza
    if os.path.exists(result.local_video_path):
        os.remove(result.local_video_path)
    if os.path.exists(result.local_audio_path):
        os.remove(result.local_audio_path)
