"""
🧠 GEMINI LIVE CLIENT - CLIENTE SOTA MULTI-MODELO PARA O GO-LIVE EM PRODUÇÃO
Permite mineração ao vivo, prospecção dinâmica de influenciadores e roteirização
usando a API oficial do Google Gemini com fallback automático entre modelos.
"""

import json
import logging
import os
import re
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional

logger = logging.getLogger("GeminiLiveClient")

AVAILABLE_MODELS = [
    "gemini-3-flash-preview",
    "gemini-flash-latest",
    "gemini-3.8-flash",
]


class GeminiLiveClient:
    """Cliente robusto de alta disponibilidade para IA em produção no Social Commerce."""

    @classmethod
    def get_api_key(cls) -> Optional[str]:
        key = os.getenv("GEMINI_API_KEY", "").strip()
        return key if key else None

    @classmethod
    def is_available(cls) -> bool:
        return bool(cls.get_api_key())

    @classmethod
    def generate_json(cls, prompt: str, timeout: float = 14.0) -> Optional[Any]:
        """
        Executa uma chamada ao Gemini solicitando saída estruturada em JSON,
        testando modelos em cascata (gemini-3-flash-preview -> gemini-flash-latest).
        """
        key = cls.get_api_key()
        if not key:
            logger.warning("[GeminiClient] GEMINI_API_KEY não configurada no ambiente.")
            return None

        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "responseMimeType": "application/json"
            }
        }
        data_bytes = json.dumps(payload).encode("utf-8")

        for model_name in AVAILABLE_MODELS:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={key}"
            req = urllib.request.Request(
                url,
                data=data_bytes,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    resp_json = json.loads(resp.read().decode("utf-8"))
                    candidates = resp_json.get("candidates", [])
                    if not candidates:
                        continue
                    parts = candidates[0].get("content", {}).get("parts", [])
                    if not parts:
                        continue
                    text_content = parts[0].get("text", "").strip()

                    # Limpa blocos de markdown caso venham envolvidos em ```json
                    cleaned_text = re.sub(r"^```(?:json)?\s*", "", text_content)
                    cleaned_text = re.sub(r"\s*```$", "", cleaned_text)

                    parsed = json.loads(cleaned_text)
                    logger.info(f"✨ [GeminiClient] Sucesso usando modelo '{model_name}'!")
                    return parsed
            except urllib.error.HTTPError as e:
                err_msg = ""
                try:
                    err_msg = e.read().decode("utf-8")
                except Exception:
                    pass
                logger.debug(f"[GeminiClient] Modelo '{model_name}' retornou HTTP {e.code}: {err_msg[:200]}")
                continue
            except Exception as e:
                logger.debug(f"[GeminiClient] Erro ao consultar '{model_name}': {e}")
                continue

        logger.error("[GeminiClient] Todos os modelos do Gemini falharam nesta tentativa.")
        return None
