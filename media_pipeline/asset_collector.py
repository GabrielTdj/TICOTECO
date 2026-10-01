"""
🎨 COLETOR DE ASSETS & PROCESSADOR DE VÍDEO VERTICAL 9:16 (B-ROLL & KEN BURNS)
Baixa fotos/vídeos de fornecedores e transforma imagens estáticas em clipes verticais dinâmicos
com animação suave de zoom (efeito Ken Burns) e enquadramento 9:16 para TikTok, Reels e Shorts.
"""

import os
import tempfile
import urllib.request
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFilter, ImageFont
from moviepy import (
    AudioFileClip,
    ColorClip,
    CompositeVideoClip,
    ImageClip,
    VideoClip,
)
from pydantic import BaseModel, Field


# ==============================================================================
# 1. MODELOS DE DADOS DO COLETOR DE MÍDIA
# ==============================================================================

class ProductAssetMetadata(BaseModel):
    product_name: str
    category: str
    image_paths: List[str] = Field(default_factory=list)
    video_clips: List[str] = Field(default_factory=list)
    dominant_color: Tuple[int, int, int] = (25, 30, 45)


# ==============================================================================
# 2. MOTOR DE EFEITO KEN BURNS & PROCESSAMENTO DE IMAGENS (PILLOW + MOVIEPY)
# ==============================================================================

class AssetCollector:
    """
    Coleta e processa imagens e clipes de demonstração de produto,
    aplicando enquadramento vertical 9:16 e animações de retenção.
    """

    @staticmethod
    def create_synthetic_product_card(
        product_name: str,
        category: str,
        suggested_price: float,
        width: int = 720,
        height: int = 1280,
        output_path: Optional[str] = None,
    ) -> str:
        """
        Gera uma imagem de alta resolução 9:16 para o produto com gradiente de fundo,
        moldura estética e informações de preço para servir de base visual do vídeo.
        """
        img = Image.new("RGBA", (width, height), (18, 20, 32, 255))
        draw = ImageDraw.Draw(img)

        # 1. Gradiente radial / iluminação central simulada
        center_y = int(height * 0.42)
        draw.ellipse(
            [int(width * 0.1), center_y - 250, int(width * 0.9), center_y + 250],
            fill=(35, 42, 68, 255),
        )

        # 2. Card Central do Produto (Moldura de Destaque)
        card_margin = 50
        card_top = int(height * 0.22)
        card_bottom = int(height * 0.58)
        draw.rounded_rectangle(
            [card_margin, card_top, width - card_margin, card_bottom],
            radius=24,
            fill=(26, 31, 48, 240),
            outline=(255, 215, 0, 200),
            width=2,
        )

        # 3. Ícone / Ilustração central
        draw.text(
            (width // 2, card_top + 100),
            "📦",
            fill=(255, 255, 255, 255),
            anchor="mm",
        )

        # 4. Nome do Produto no Card
        wrapped_name = product_name
        if len(product_name) > 30:
            words = product_name.split()
            mid = len(words) // 2
            wrapped_name = " ".join(words[:mid]) + "\n" + " ".join(words[mid:])

        draw.text(
            (width // 2, card_top + 200),
            wrapped_name.upper(),
            fill=(255, 255, 255, 255),
            anchor="mm",
            align="center",
        )

        # 5. Badge de Categoria e Preço
        draw.rounded_rectangle(
            [width // 2 - 140, card_bottom - 70, width // 2 + 140, card_bottom - 20],
            radius=14,
            fill=(255, 45, 85, 255),
        )
        draw.text(
            (width // 2, card_bottom - 45),
            f"R$ {suggested_price:.2f}",
            fill=(255, 255, 255, 255),
            anchor="mm",
        )

        if not output_path:
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
                output_path = f.name

        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        img.save(output_path, format="PNG")
        return output_path

    @classmethod
    def generate_ken_burns_clip(
        cls,
        image_path: str,
        duration_seconds: float = 4.0,
        target_width: int = 720,
        target_height: int = 1280,
        fps: int = 15,
        zoom_start: float = 1.0,
        zoom_end: float = 1.12,
    ) -> VideoClip:
        """
        Cria um VideoClip animado com o efeito Ken Burns (Zoom In suave)
        a partir de uma imagem estática, mantendo a proporção vertical 9:16.
        """
        pil_img = Image.open(image_path).convert("RGBA")
        
        # Redimensiona para cobrir o frame vertical
        base_resized = pil_img.resize((target_width, target_height), Image.Resampling.LANCZOS)
        
        def make_frame(t: float):
            # Interpolação suave do zoom no tempo
            progress = min(1.0, t / max(0.1, duration_seconds))
            current_zoom = zoom_start + (zoom_end - zoom_start) * progress
            
            w_zoom = int(target_width * current_zoom)
            h_zoom = int(target_height * current_zoom)
            
            zoomed = base_resized.resize((w_zoom, h_zoom), Image.Resampling.BILINEAR)
            
            # Recorta centralizado no tamanho 9:16 original
            left = (w_zoom - target_width) // 2
            top = (h_zoom - target_height) // 2
            cropped = zoomed.crop((left, top, left + target_width, top + target_height))
            
            import numpy as np
            return np.array(cropped.convert("RGB"))

        clip = VideoClip(make_frame, duration=duration_seconds).with_fps(fps)
        return clip

    @classmethod
    def download_supplier_video(
        cls,
        url_or_path: str,
        output_dir: Optional[str] = None,
    ) -> str:
        """
        Baixa vídeo de fornecedor de URL pública ou valida existência de arquivo local.
        Em caso de erro de rede ou URL inacessível, retorna clipe sintético de demonstração.
        """
        target_dir = output_dir or tempfile.gettempdir()
        os.makedirs(target_dir, exist_ok=True)
        if url_or_path.startswith(("http://", "https://")):
            try:
                dest_path = os.path.join(target_dir, f"supplier_{uuid.uuid4().hex[:8]}.mp4")
                req = urllib.request.Request(
                    url_or_path,
                    headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
                )
                with urllib.request.urlopen(req, timeout=5) as resp, open(dest_path, "wb") as f:
                    f.write(resp.read())
                if os.path.exists(dest_path) and os.path.getsize(dest_path) > 0:
                    return dest_path
            except Exception:
                pass
            synth_path = os.path.join(target_dir, f"supplier_fallback_{uuid.uuid4().hex[:8]}.mp4")
            return cls.create_synthetic_supplier_demo_clip(synth_path, duration=6.0)

        if os.path.exists(url_or_path):
            return url_or_path

        synth_path = os.path.join(target_dir, f"supplier_fallback_{uuid.uuid4().hex[:8]}.mp4")
        return cls.create_synthetic_supplier_demo_clip(synth_path, duration=6.0)

    @staticmethod
    def create_synthetic_supplier_demo_clip(
        output_path: str,
        duration: float = 6.0,
        width: int = 720,
        height: int = 1280,
        fps: int = 15,
    ) -> str:
        """
        Cria um clipe de demonstração MP4 padrão 9:16 (720x1280) para testes e fallbacks.
        """
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        clip = ColorClip(
            size=(width, height),
            color=(24, 28, 48),
            duration=duration,
        ).with_fps(fps)
        clip.write_videofile(
            output_path,
            fps=fps,
            codec="libx264",
            logger=None,
        )
        clip.close()
        return output_path

    @classmethod
    def remix_supplier_video_clips(
        cls,
        supplier_video_paths_or_urls: List[str],
        product_name: str,
        hook_type: str = "PATTERN_INTERRUPT",
        hook_title: Optional[str] = None,
        caption_text: Optional[str] = None,
        cta_text: str = "Clique na sacolinha oficial e garanta já com desconto!",
        full_script: Optional[str] = None,
        upload_to_r2: bool = True,
        fps: int = 15,
    ):
        """Delega a montagem e remix de clipes reais de fornecedor para o VideoAssembler."""
        from media_pipeline.video_assembler import remix_supplier_video_clips as _remix
        return _remix(
            supplier_video_paths_or_urls=supplier_video_paths_or_urls,
            product_name=product_name,
            hook_type=hook_type,
            hook_title=hook_title,
            caption_text=caption_text,
            cta_text=cta_text,
            full_script=full_script,
            upload_to_r2=upload_to_r2,
            fps=fps,
        )

    @classmethod
    def remix_all_5_hooks(
        cls,
        product_name: str,
        supplier_video_paths_or_urls: List[str],
        scripts: Optional[List[Dict[str, Any]]] = None,
        cta_text: str = "Clique na sacolinha oficial e garanta já com desconto!",
        fps: int = 15,
        upload_to_r2: bool = True,
    ):
        """Gera as 5 variações da Matriz dos 5 Ganchos a partir dos clipes do fornecedor."""
        from media_pipeline.video_assembler import remix_all_5_hooks as _remix_5
        return _remix_5(
            product_name=product_name,
            supplier_video_paths_or_urls=supplier_video_paths_or_urls,
            scripts=scripts,
            cta_text=cta_text,
            fps=fps,
            upload_to_r2=upload_to_r2,
        )


# Instância global singleton
asset_collector = AssetCollector()


def remix_supplier_video_clips(*args, **kwargs):
    """Função helper de nível de módulo para remixar clipes de fornecedor."""
    return AssetCollector.remix_supplier_video_clips(*args, **kwargs)


def remix_all_5_hooks(*args, **kwargs):
    """Função helper de nível de módulo para remixar os 5 ganchos da matriz."""
    return AssetCollector.remix_all_5_hooks(*args, **kwargs)
