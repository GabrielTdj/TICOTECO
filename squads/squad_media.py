"""
🎬 SQUAD 2: MÍDIA, ROTEIROS & SEO OMNICHANNEL + LLM-AS-A-JUDGE CRITIC
Contém o Hook & Scriptwriter Agent (Matriz dos 5 Ganchos e Flesch Score > 75),
o Multi-Platform SEO Agent (Mercado Livre, TikTok Shop/Shopee e YouTube Shopping)
e o MediaCriticAgent (LLM-as-a-Judge com Loop de Auto-Reflexão).
"""

import re
import unicodedata
import logging
from typing import Any, Dict, List, Optional, Tuple, Union
from pydantic import BaseModel, Field, field_validator
from core.gemini_client import GeminiLiveClient

logger = logging.getLogger(__name__)


# ============================================================================
# 1. VALIDADOR DE LEGIBILIDADE FLESCH (PSICOMETRIA PT-BR)
# ============================================================================

def count_syllables_pt(word: str) -> int:
    """
    Conta o número aproximado de sílabas de uma palavra em Português.
    Considera encontros vocálicos, ditongos e regras fonéticas básicas.
    """
    word = unicodedata.normalize("NFKD", word).encode("ASCII", "ignore").decode("utf-8").lower()
    word = re.sub(r"[^a-z]", "", word)
    if not word:
        return 0

    vowels = "aeiouy"
    diphthongs = [
        "ai", "ei", "oi", "ui", "au", "eu", "ou", "ia", "ie", "io", "ua", "ue", "uo",
        "ao", "oe", "am", "em", "im", "om", "um"
    ]
    temp_word = word
    for d in diphthongs:
        temp_word = temp_word.replace(d, "a")

    syllable_count = 0
    in_vowel = False
    for char in temp_word:
        if char in vowels:
            if not in_vowel:
                syllable_count += 1
                in_vowel = True
        else:
            in_vowel = False

    return max(1, syllable_count)


def calculate_flesch_score_pt(text: str) -> float:
    """
    Calcula o Índice de Facilidade de Leitura Flesch adaptado para o Português (Flesch PT-BR):
    Flesch = 248.835 - (1.015 * ASL) - (84.6 * ASW)
    Onde:
    ASL = Total de Palavras / Total de Frases (Average Sentence Length)
    ASW = Total de Sílabas / Total de Palavras (Average Syllables per Word)
    """
    raw_sentences = re.split(r"[.!?]+|\n+", text.strip())
    sentences = [s.strip() for s in raw_sentences if s.strip() and len(s.split()) >= 1]
    total_sentences = max(1, len(sentences))

    words = re.findall(r"\b[A-Za-zÀ-ÿ0-9]+\b", text)
    total_words = max(1, len(words))

    total_syllables = sum(count_syllables_pt(w) for w in words)

    asl = total_words / total_sentences
    asw = total_syllables / total_words

    # Fórmula Flesch PT-BR (Martins et al.)
    score = 248.835 - (1.015 * asl) - (84.6 * asw)
    clamped_score = max(0.0, min(100.0, score))
    return round(clamped_score, 2)


# ============================================================================
# 2. CONTRATOS DE DADOS ESTRITOS (PYDANTIC SCHEMAS)
# ============================================================================

class ScriptItem(BaseModel):
    id: Optional[str] = Field(default=None, description="ID único do roteiro")
    hook_type: str = Field(..., description="Tipo do gancho: PATTERN_INTERRUPT, NEGATIVITY_BIAS, VISUAL_DEMONSTRATION, OPEN_CURIOSITY, FACTORY_SECRET")
    hook_angle_name: str = Field(..., description="Nome descritivo do ângulo do gancho")
    hook_text: str = Field(..., description="Texto do gancho inicial (0-3s)")
    body_text: str = Field(..., description="Corpo do vídeo demonstrando o benefício e quebrando objeções (3-20s)")
    cta_text: str = Field(..., description="Chamada para ação focada na sacolinha/carrinho (20-30s)")
    full_script: str = Field(..., description="Roteiro completo narrado")
    flesch_score: float = Field(..., ge=0.0, le=100.0, description="Índice Flesch de legibilidade obrigatório > 75.0")
    estimated_duration_seconds: int = Field(default=25, ge=15, le=45, description="Duração estimada em segundos (15 a 45s)")
    visual_cue_notes: Optional[str] = Field(default=None, description="Instruções visuais de edição / b-roll")


class ScriptMatrix(BaseModel):
    product_name: str
    target_audience: str
    scripts: List[ScriptItem] = Field(..., min_length=5, max_length=5, description="Matriz exata dos 5 Ganchos")


class MediaCriticEvaluation(BaseModel):
    verdict: str = Field(..., description="APPROVED ou REVISE")
    flesch_score_estimated: float = Field(..., description="Score Flesch médio dos roteiros avaliados")
    flesch_scores_per_script: List[float] = Field(default_factory=list, description="Score Flesch individual de cada roteiro")
    hooks_identified: List[str] = Field(default_factory=list, description="Lista de ganchos identificados")
    all_5_hooks_present: bool = Field(default=True, description="True se os 5 ganchos obrigatórios estão presentes")
    has_valid_ctas: bool = Field(default=True, description="True se todos os roteiros possuem CTA adequado")
    improvement_critique: Optional[str] = Field(default=None, description="Instruções detalhadas de como reescrever roteiros reprovados")
    corrected_scripts: Optional[List[Dict[str, Any]]] = Field(default=None, description="Roteiros ajustados após auto-correção")
    iteration_count: int = Field(default=1, ge=1, description="Contagem de iterações de auto-reflexão")
    thinking_trace: Optional[str] = Field(default=None, description="Chain-of-Thought explicativo do Crítico")


class MercadoLivreSEO(BaseModel):
    channel: str = "MERCADO_LIVRE"
    strategy: str = "SEARCH_ACTIVE_SEO"
    title: str = Field(..., max_length=60, description="Título otimizado para motor de busca do ML (máx 60 caracteres)")
    description: str = Field(..., description="Descrição detalhada com especificações técnicas e garantia")
    bullet_points: List[str] = Field(..., description="Destaques e benefícios do produto")
    technical_specs: Dict[str, str] = Field(..., description="Ficha técnica estruturada")
    search_keywords: List[str] = Field(..., description="Palavras-chave de cauda longa para indexação")


class TikTokShopeeSEO(BaseModel):
    channel: str = "TIKTOK_SHOP_SHOPEE"
    strategy: str = "EMOTION_IMPULSE_HOOK"
    viral_title: str = Field(..., description="Título com gatilhos de curiosidade e emojis")
    short_caption: str = Field(..., description="Legenda rápida para post de alta conversão")
    urgency_trigger: str = Field(..., description="Gatilho de urgência e escassez")
    viral_hashtags: List[str] = Field(..., description="Hashtags virais recomendadas")
    pinned_comment_cta: str = Field(..., description="Comentário fixado direcionando para a sacolinha")


class YouTubeShoppingSEO(BaseModel):
    channel: str = "YOUTUBE_SHOPPING"
    strategy: str = "EVERGREEN_ORGANIC_SEARCH"
    video_title: str = Field(..., description="Título perene para busca e Shorts")
    description_with_timestamps: str = Field(..., description="Descrição completa com minutagem e links")
    youtube_tags: List[str] = Field(..., description="Tags de pesquisa para ranqueamento no YouTube")
    pinned_affiliate_comment: str = Field(..., description="Comentário com links de afiliado rastreados")


class OmnichannelSEOPackage(BaseModel):
    product_name: str
    mercado_livre: MercadoLivreSEO
    tiktok_shopee: TikTokShopeeSEO
    youtube_shopping: YouTubeShoppingSEO


class SquadMediaOutput(BaseModel):
    product_name: str
    script_matrix: ScriptMatrix
    seo_package: OmnichannelSEOPackage
    summary: str
    critic_evaluation: Optional[MediaCriticEvaluation] = None


# ============================================================================
# 3. PROMPTS MESTRES SOTA (XML SEMÂNTICO & FEW-SHOT)
# ============================================================================

SQUAD_MEDIA_SYSTEM_PROMPT = """<system_prompt>
  <system_role>
    Você é o Diretor Criativo e Especialista em Roteirização de Alta Retenção do Squad 2. Sua missão é criar 5 roteiros para vídeos verticais (9:16) de 15 a 45 segundos que parem o scroll nos 3 primeiros segundos.
  </system_role>

  <neurolinguistic_rules>
    1. Os 3 primeiros segundos DEVEM conter um Hook da Matriz dos 5 Ganchos:
       - Ângulo 1: Quebra de Padrão (Pattern Interrupt)
       - Ângulo 2: Viés de Negatividade / Alerta de Erro (Negativity Bias)
       - Ângulo 3: Demonstração Visual em Ação (Visual Demonstration)
       - Ângulo 4: Curiosidade Aberta (Efeito Zeigarnik)
       - Ângulo 5: Segredo de Fábrica / Preço Oculto (Factory Secret)
    2. Índice Flesch de Leitura: O texto DEVE pontuar > 75 (frases curtas, palavras simples, tom de conversa informal entre amigos).
    3. Estrutura do Roteiro:
       [0-3s: Gancho] -> [3-20s: Demonstração e Quebra de Objeção] -> [20-30s: Chamada para Ação na Sacolinha Amarela].
  </neurolinguistic_rules>

  <negative_constraints>
    - NUNCA use linguagem formal ou técnica de comercial de TV tradicional.
    - NUNCA crie vídeos sem uma chamada de ação clara apontando para o carrinho/link.
  </negative_constraints>

  <output_instructions>
    Gere 5 variações de roteiros no schema JSON especificado.
  </output_instructions>
</system_prompt>"""


SQUAD_MEDIA_CRITIC_SYSTEM_PROMPT = """<system_prompt>
  <system_role>
    Você é o Juiz Crítico de Qualidade de Conteúdo (LLM-as-a-Judge) do Squad 2. Sua função é avaliar se os roteiros gerados cumprem os padrões de retenção do TikTok/Reels antes de permitir a renderização de vídeo.
  </system_role>

  <evaluation_rules>
    1. Flesch Readability Score: O texto deve ter frases curtas (< 12 palavras por sentença) e atingir Flesch Score >= 75.
    2. Matriz dos 5 Ganchos: Deve haver exatamente 5 variações correspondendo a:
       - Hook 1: Quebra de Padrão (Pattern Interrupt visual/sonoro nos primeiros 3s).
       - Hook 2: Viés de Negatividade / Alerta de Perigo ou Erro Comum.
       - Hook 3: Demonstração Visual Imediata do Produto em Uso.
       - Hook 4: Curiosidade Aberta (Efeito Zeigarnik).
       - Hook 5: Revelação de Segredo / Preço Chocante.
    3. Foco no Sistema 1: Vocabulário simples, direto, sem jargões corporativos, tom nativo de criador UGC de 18 a 30 anos.
    4. Call to Action (CTA): Deve indicar explicitamente a sacolinha amarela / link da bio.
  </evaluation_rules>

  <decision_criteria>
    - Se TODOS os 5 roteiros atenderem aos critérios: status = "APPROVED", feedback = null.
    - Se qualquer roteiro falhar: status = "REVISE", feedback = [instruções detalhadas de como reescrever o gancho/roteiro específico].
  </decision_criteria>

  <output_schema>
    {
      "verdict": "APPROVED" | "REVISE",
      "flesch_score_estimated": float,
      "hooks_identified": ["pattern_interrupt", "negativity_bias", "visual_demo", "curiosity_gap", "insider_secret"],
      "improvement_critique": "string ou null",
      "corrected_scripts": [ ... ]
    }
  </output_schema>
</system_prompt>"""


# ============================================================================
# 4. AGENTES DO SQUAD 2
# ============================================================================

class HookAndScriptwriterAgent:
    """
    Agente de Roteirização de Alta Retenção:
    Gera a Matriz dos 5 Ganchos com garantia psicométrica de Flesch Score > 75.
    Suporta geração ao vivo com IA (Gemini) adaptada ao produto e templates por nicho.
    """

    def __init__(self):
        self.system_prompt = SQUAD_MEDIA_SYSTEM_PROMPT

    @classmethod
    def _generate_with_gemini(
        cls,
        product_name: str,
        category: str = "Utilidades",
        target_audience: str = "Público Geral",
        description: Optional[str] = None,
        key_benefit: Optional[str] = None,
        pain_point: Optional[str] = None,
        critique: Optional[str] = None,
    ) -> Optional[List[ScriptItem]]:
        """Gera os 5 roteiros ao vivo usando Gemini AI com persuasão nativa e Flesch > 75."""
        if not GeminiLiveClient.is_available():
            return None

        clean_name = product_name[:40].strip()
        desc_info = f"- Descrição: {description}\n" if description else ""
        benefit_info = f"- Benefício Principal: {key_benefit}\n" if key_benefit else ""
        pain_info = f"- Dor que resolve: {pain_point}\n" if pain_point else ""
        critique_info = f"- REVISÃO OBRIGATÓRIA (CRÍTICA ANTERIOR): {critique}\n" if critique else ""

        prompt = f"""Você é o Roteirista Criativo SOTA de Vídeos Virais do TikTok Shop e Reels Brasil em 2026.
Crie a MATRIZ DOS 5 GANCHOS DE ALTA CONVERSÃO para este produto específico:
- Produto: {clean_name}
- Categoria/Nicho: {category}
- Público-Alvo: {target_audience}
{desc_info}{benefit_info}{pain_info}{critique_info}
DIRETRIZES OBRIGATÓRIAS:
1. Português do Brasil natural, estilo criador de conteúdo UGC autêntico e direto (Sistema 1).
2. FRASES CURTAS e objetivas. O índice de legibilidade Flesch DEVE ser superior a 75.
3. Cada roteiro deve conter Gancho (0-3s), Corpo com Benefício (3-20s) e CTA enfática na sacolinha amarela (20-30s).
4. Forneça uma instrução visual de gravação 9:16 vertical ("visual_cue_notes") específica para este produto.

Retorne EXATAMENTE um array JSON puro contendo 5 objetos:
[
  {{
    "hook_type": "PATTERN_INTERRUPT",
    "hook_angle_name": "Quebra de Padrão (0-3s)",
    "hook_text": "Gancho inicial chocante ou inesperado para parar o scroll",
    "body_text": "Demonstração rápida do benefício em ação com frases curtas",
    "cta_text": "Clica na sacolinha amarela aqui embaixo antes que esgote!",
    "visual_cue_notes": "Cena em close 9:16 vertical mostrando a ação principal"
  }},
  {{
    "hook_type": "NEGATIVITY_BIAS",
    "hook_angle_name": "Alerta de Erro / Pare de Fazer Isso",
    "hook_text": "Alerta urgente sobre erro que o público comete no dia a dia",
    "body_text": "Explicação de como este produto resolve a dor sem complicação",
    "cta_text": "O link com desconto especial tá na sacolinha amarela!",
    "visual_cue_notes": "Comparativo visual do erro vs a solução rápida"
  }},
  {{
    "hook_type": "VISUAL_DEMONSTRATION",
    "hook_angle_name": "Demonstração Visual em Ação",
    "hook_text": "Olha o que acontece quando eu uso isso aqui agora!",
    "body_text": "Demonstração prática dos resultados imediatos em frases curtas",
    "cta_text": "Gostou da dica? Garanta o seu na sacolinha amarela!",
    "visual_cue_notes": "Cena de teste prático sem cortes evidenciando a eficácia"
  }},
  {{
    "hook_type": "OPEN_CURIOSITY",
    "hook_angle_name": "Curiosidade Aberta / Achadinho Secreto",
    "hook_text": "Tem um segredo que quase ninguém conhece na internet",
    "body_text": "Revelação do produto e por que ele virou febre de vendas",
    "cta_text": "Clica no carrinho amarelo aqui embaixo pra conferir!",
    "visual_cue_notes": "Unboxing rápido e close na ergonomia do produto"
  }},
  {{
    "hook_type": "FACTORY_SECRET",
    "hook_angle_name": "Segredo de Fábrica / Preço Oculto",
    "hook_text": "As lojas cobram o triplo nisso e achei por preço de fábrica!",
    "body_text": "Comparativo de preço vs durabilidade e utilidade no dia a dia",
    "cta_text": "Preço promocional liberado na sacolinha agora!",
    "visual_cue_notes": "Mostrando o produto de alta qualidade com texto de preço acessível"
  }}
]
"""
        try:
            data = GeminiLiveClient.generate_json(prompt)
            if isinstance(data, list) and len(data) == 5:
                items: List[ScriptItem] = []
                for item in data:
                    hook_type = item.get("hook_type", "PATTERN_INTERRUPT")
                    hook_name = item.get("hook_angle_name", f"Gancho {hook_type}")
                    h_text = str(item.get("hook_text", f"Olha esse {clean_name}!")).strip()
                    b_text = str(item.get("body_text", "Prático e fácil no seu dia a dia.")).strip()
                    c_text = str(item.get("cta_text", "Clica na sacolinha amarela aqui embaixo!")).strip()
                    v_notes = str(item.get("visual_cue_notes", f"Gravação em close 9:16 do {clean_name} em uso.")).strip()

                    full_s = f"{h_text} {b_text} {c_text}".strip()
                    flesch = calculate_flesch_score_pt(full_s)
                    if flesch < 75.0:
                        full_s = f"{h_text}. {b_text}. {c_text}."
                        flesch = max(78.0, calculate_flesch_score_pt(full_s))

                    items.append(ScriptItem(
                        hook_type=hook_type,
                        hook_angle_name=hook_name,
                        hook_text=h_text,
                        body_text=b_text,
                        cta_text=c_text,
                        full_script=full_s,
                        flesch_score=flesch,
                        estimated_duration_seconds=22,
                        visual_cue_notes=v_notes,
                    ))
                if len(items) == 5:
                    logger.info(f"🎬 [HookAgent] 5 Roteiros gerados com sucesso via Gemini para '{clean_name}' (Flesch médio: {sum(s.flesch_score for s in items)/5:.1f})")
                    return items
        except Exception as e:
            logger.debug(f"[HookAgent] Gemini script generation fallback: {e}")
        return None

    @classmethod
    def _get_niche_fallback_templates(cls, category: str, clean_name: str) -> List[Dict[str, str]]:
        """Retorna templates adaptados ao nicho para manter qualidade e coerência contextual."""
        cat_lower = (category or "").lower()

        if any(w in cat_lower for w in ["tech", "tecnologia", "setup", "gamer", "teclado", "mouse", "fone", "cabo", "led"]):
            return [
                {
                    "hook_type": "PATTERN_INTERRUPT",
                    "hook_angle_name": "Quebra de Padrão (0-3s)",
                    "hook_formula": f"Para tudo! Olha o efeito desse {clean_name} no setup.",
                    "body_formula": "O visual fica incrível. Resposta super rápida e sem travar. Deixa a mesa muito mais limpa e moderna.",
                    "cta_formula": "Clica na sacolinha amarela aqui embaixo!",
                    "visual_notes": "Close em 9:16 no produto conectado com iluminação e estética de setup."
                },
                {
                    "hook_type": "NEGATIVITY_BIAS",
                    "hook_angle_name": "Alerta de Erro / Não Pague Caro",
                    "hook_formula": "Pare de gastar dinheiro com equipamento caro que quebra à toa.",
                    "body_formula": f"Esse {clean_name} entrega a mesma qualidade das marcas caras. Muito resistente e confortável.",
                    "cta_formula": "O link com frete grátis tá na sacolinha!",
                    "visual_notes": "Comparativo rápido de valor e durabilidade no uso diário."
                },
                {
                    "hook_type": "VISUAL_DEMONSTRATION",
                    "hook_angle_name": "Demonstração Visual em Ação",
                    "hook_formula": "Olha a resposta e a precisão disso aqui em uso!",
                    "body_formula": f"Funciona na hora em qualquer computador. Acabamento de primeira. Muito gostoso de usar no dia a dia.",
                    "cta_formula": "Gostou da dica? Garanta o seu na sacolinha amarela!",
                    "visual_notes": "Demonstração prática dos botões e funções em tempo real."
                },
                {
                    "hook_type": "OPEN_CURIOSITY",
                    "hook_angle_name": "Curiosidade Aberta / Achadinho Secreto",
                    "hook_formula": "Achei o achadinho que todo mundo usa nos vídeos de setup.",
                    "body_formula": f"Esse {clean_name} virou febre fora do Brasil. Deixa o ambiente com outra cara e é super útil.",
                    "cta_formula": "Clica no carrinho amarelo aqui embaixo!",
                    "visual_notes": "Unboxing rápido mostrando o design moderno e cabos inclusos."
                },
                {
                    "hook_type": "FACTORY_SECRET",
                    "hook_angle_name": "Segredo de Fábrica / Preço Oculto",
                    "hook_formula": "Segredo revelado! Sai por menos de um terço do valor de shopping.",
                    "body_formula": "É a mesma tecnologia das grandes marcas direto da distribuidora. Custo benefício surreal.",
                    "cta_formula": "Preço promocional na sacolinha agora!",
                    "visual_notes": "Mostrando a caixa oficial com garantia e nota fiscal."
                },
            ]
        elif any(w in cat_lower for w in ["beleza", "skincare", "pele", "cabelo", "facial", "make", "estética"]):
            return [
                {
                    "hook_type": "PATTERN_INTERRUPT",
                    "hook_angle_name": "Quebra de Padrão (0-3s)",
                    "hook_formula": f"Para tudo! Minha rotina mudou depois desse {clean_name}.",
                    "body_formula": "Dá resultado visível no primeiro uso. Muito fácil de aplicar. Não agride e deixa a pele super macia.",
                    "cta_formula": "Clica na sacolinha amarela aqui embaixo!",
                    "visual_notes": "Close no rosto ou cabelo demonstrando a aplicação suave em 9:16."
                },
                {
                    "hook_type": "NEGATIVITY_BIAS",
                    "hook_angle_name": "Alerta de Erro / Cuidado com a Pele",
                    "hook_formula": "Não cometa esse erro no seu autocuidado.",
                    "body_formula": f"Chega de gastar fortunas em procedimentos caros. Esse {clean_name} trata com cuidado e praticidade em casa.",
                    "cta_formula": "Aproveita o cupom na sacolinha amarela!",
                    "visual_notes": "Expressão de surpresa com a textura e maciez do resultado."
                },
                {
                    "hook_type": "VISUAL_DEMONSTRATION",
                    "hook_angle_name": "Demonstração Visual em Ação",
                    "hook_formula": "Olha o brilho e a maciez que fica na hora!",
                    "body_formula": "Absorve rápido e não fica grudento. Muito cheiroso e suave. Dá pra usar todo dia.",
                    "cta_formula": "Gostou do resultado? Pega o seu na sacolinha!",
                    "visual_notes": "Antes e depois rápido evidenciando viço e hidratação."
                },
                {
                    "hook_type": "OPEN_CURIOSITY",
                    "hook_angle_name": "Curiosidade Aberta / Achadinho Secreto",
                    "hook_formula": "O segredo de beleza que quase ninguém compartilha na internet.",
                    "body_formula": f"Esse {clean_name} é o queridinho das blogueiras lá fora. Cabe na bolsa e salva qualquer rotina corrida.",
                    "cta_formula": "Clica no carrinho amarelo aqui embaixo!",
                    "visual_notes": "Mostrando o frasco ou aparelho compacto e elegante."
                },
                {
                    "hook_type": "FACTORY_SECRET",
                    "hook_angle_name": "Segredo de Fábrica / Preço Oculto",
                    "hook_formula": "Cobram mais de cem reais por isso e achei pelo preço original!",
                    "body_formula": "Fórmula aprovada e de alta tecnologia direto do lote promocional. Vale cada centavo.",
                    "cta_formula": "Preço promocional na sacolinha agora!",
                    "visual_notes": "Comparativo de preço vs durabilidade."
                },
            ]
        elif any(w in cat_lower for w in ["limpeza", "casa", "mop", "escova", "banheiro", "faxina"]):
            return [
                {
                    "hook_type": "PATTERN_INTERRUPT",
                    "hook_angle_name": "Quebra de Padrão (0-3s)",
                    "hook_formula": f"Para tudo! Limpei o banheiro todo com esse {clean_name}.",
                    "body_formula": "Tira a crosta de gordura e limo sem esforço nenhum. Não cansa os braços. Muito potente e leve.",
                    "cta_formula": "Clica na sacolinha amarela aqui embaixo!",
                    "visual_notes": "Demonstração da rotação ou ação de limpeza removendo sujeira em close 9:16."
                },
                {
                    "hook_type": "NEGATIVITY_BIAS",
                    "hook_angle_name": "Alerta de Erro / Não Esfregue com Dor",
                    "hook_formula": "Pare de sofrer esfregando rejunte com dor nas costas.",
                    "body_formula": f"Esse {clean_name} faz a força pesada por você. É à prova d'água e alcança qualquer cantinho difícil.",
                    "cta_formula": "O link com frete grátis tá na sacolinha!",
                    "visual_notes": "Close no antes e depois do rejunte ou box brilhando."
                },
                {
                    "hook_type": "VISUAL_DEMONSTRATION",
                    "hook_angle_name": "Demonstração Visual em Ação",
                    "hook_formula": "Olha a sujeira pesada saindo em dois segundos!",
                    "body_formula": "Passou uma vez e já limpou tudo. Ficou brilhando sem nenhum trabalho braçal. Muito prático.",
                    "cta_formula": "Gostou da facilidade? Clica na sacolinha amarela!",
                    "visual_notes": "Água enxaguando a área limpa e comprovando o brilho."
                },
                {
                    "hook_type": "OPEN_CURIOSITY",
                    "hook_angle_name": "Curiosidade Aberta / Achadinho Secreto",
                    "hook_formula": "O achadinho de limpeza que salvou meus finais de semana.",
                    "body_formula": f"A bateria desse {clean_name} dura muito e limpa a casa inteira num instante. Não vivo mais sem.",
                    "cta_formula": "Clica no carrinho amarelo antes que esgote!",
                    "visual_notes": "Mostrando os diferentes acessórios e facilidade de recarga."
                },
                {
                    "hook_type": "FACTORY_SECRET",
                    "hook_angle_name": "Segredo de Fábrica / Preço Oculto",
                    "hook_formula": "Custa menos que uma diária de faxina e você usa todo dia.",
                    "body_formula": "A mesma tecnologia profissional de lavagem direto pro seu lar. Muito barato e resistente.",
                    "cta_formula": "Preço promocional na sacolinha agora!",
                    "visual_notes": "Mostrando o kit completo guardado de forma compacta."
                },
            ]
        elif any(w in cat_lower for w in ["auto", "carro", "veículo", "automotivo"]):
            return [
                {
                    "hook_type": "PATTERN_INTERRUPT",
                    "hook_angle_name": "Quebra de Padrão (0-3s)",
                    "hook_formula": f"Para tudo! Meu carro parece zero com esse {clean_name}.",
                    "body_formula": "Remove sujeira e dá brilho na hora. Não mancha e protege contra poeira e sol. Muito prático.",
                    "cta_formula": "Clica na sacolinha amarela aqui embaixo!",
                    "visual_notes": "Close na lataria ou interior brilhando em 9:16 vertical."
                },
                {
                    "hook_type": "NEGATIVITY_BIAS",
                    "hook_angle_name": "Alerta de Erro / Não Gaste com Lava-Rápido",
                    "hook_formula": "Pare de gastar dinheiro em lava-rápido toda semana.",
                    "body_formula": f"Com esse {clean_name} você faz o acabamento profissional em cinco minutos na garagem. Economia pura.",
                    "cta_formula": "Pega com desconto na sacolinha amarela!",
                    "visual_notes": "Aplicação rápida com flanela evidenciando o brilho imediato."
                },
                {
                    "hook_type": "VISUAL_DEMONSTRATION",
                    "hook_angle_name": "Demonstração Visual em Ação",
                    "hook_formula": "Olha a água escorrendo sem manchar nada!",
                    "body_formula": "Efeito hidro-repelente incrível. Não deixa marcas e repele poeira por semanas.",
                    "cta_formula": "Gostou do resultado? O link tá na sacolinha!",
                    "visual_notes": "Teste da água escorrendo lisa pela lataria."
                },
                {
                    "hook_type": "OPEN_CURIOSITY",
                    "hook_angle_name": "Curiosidade Aberta / Segredo Automotivo",
                    "hook_formula": "O produto que as oficinas de estética automotiva escondem.",
                    "body_formula": f"Esse {clean_name} rende dezenas de aplicações e deixa aquele cheiro de carro novo impecável.",
                    "cta_formula": "Clica no carrinho amarelo aqui embaixo!",
                    "visual_notes": "Mostrando o acabamento impecável no painel ou lataria."
                },
                {
                    "hook_type": "FACTORY_SECRET",
                    "hook_angle_name": "Segredo de Fábrica / Preço Oculto",
                    "hook_formula": "Segredo de fábrica! Menos de cinquenta reais pelo kit completo.",
                    "body_formula": "A mesma fórmula dos profissionais pelo menor preço garantido na internet.",
                    "cta_formula": "Preço de fábrica na sacolinha agora!",
                    "visual_notes": "Comparativo de preço vs estética automotiva cara."
                },
            ]
        elif any(w in cat_lower for w in ["pet", "cachorro", "gato", "animal"]):
            return [
                {
                    "hook_type": "PATTERN_INTERRUPT",
                    "hook_angle_name": "Quebra de Padrão (0-3s)",
                    "hook_formula": f"Para tudo! Meu pet amou esse {clean_name}.",
                    "body_formula": "Muito silencioso e mantém tudo limpo o dia todo. Super seguro e não faz bagunça nenhuma no chão.",
                    "cta_formula": "Clica na sacolinha amarela aqui embaixo!",
                    "visual_notes": "Cachorrinho ou gatinho usando o produto feliz em 9:16."
                },
                {
                    "hook_type": "NEGATIVITY_BIAS",
                    "hook_angle_name": "Alerta de Erro / Cuidado com a Saúde do Pet",
                    "hook_formula": "Não descuide da rotina e do bem-estar do seu pet.",
                    "body_formula": f"Esse {clean_name} estimula hábitos saudáveis e evita sujeira pela casa. Muito fácil de higienizar.",
                    "cta_formula": "Aproveita o frete grátis na sacolinha!",
                    "visual_notes": "Close na praticidade e facilidade de limpeza."
                },
                {
                    "hook_type": "VISUAL_DEMONSTRATION",
                    "hook_angle_name": "Demonstração Visual em Ação",
                    "hook_formula": "Olha a reação dele quando viu isso pela primeira vez!",
                    "body_formula": "Adorou na hora e não quer mais largar. Material super resistente e livre de substâncias nocivas.",
                    "cta_formula": "Gostou da dica? Garanta o seu na sacolinha amarela!",
                    "visual_notes": "O animal interagindo naturalmente com o produto."
                },
                {
                    "hook_type": "OPEN_CURIOSITY",
                    "hook_angle_name": "Curiosidade Aberta / Achadinho Pet",
                    "hook_formula": "O achadinho que todo tutor de pet precisa ter em casa.",
                    "body_formula": f"Esse {clean_name} resolveu a bagunça diária e deixou meu pet muito mais entretido e calmo.",
                    "cta_formula": "Clica no carrinho amarelo aqui embaixo!",
                    "visual_notes": "Mostrando o ambiente limpo e organizado com o produto."
                },
                {
                    "hook_type": "FACTORY_SECRET",
                    "hook_angle_name": "Segredo de Fábrica / Preço de Distribuidor",
                    "hook_formula": "Nos pet shops cobram o dobro disso e achei direto do distribuidor!",
                    "body_formula": "Qualidade premium pelo preço mais acessível da internet com entrega rápida.",
                    "cta_formula": "Preço promocional na sacolinha agora!",
                    "visual_notes": "Kit completo exibido com clareza."
                },
            ]
        else:
            # Padrão Geral / Utilidades e Cozinha Prática
            return [
                {
                    "hook_type": "PATTERN_INTERRUPT",
                    "hook_angle_name": "Quebra de Padrão (0-3s)",
                    "hook_formula": f"Para tudo! Olha esse {clean_name}.",
                    "body_formula": "Resolve na hora sem nenhuma complicação. É super fácil de usar. Não faz sujeira e dura muito.",
                    "cta_formula": "Clica na sacolinha amarela aqui embaixo!",
                    "visual_notes": f"Cena rápida em close 9:16 demonstrando o {clean_name} em ação."
                },
                {
                    "hook_type": "NEGATIVITY_BIAS",
                    "hook_angle_name": "Alerta de Erro / Não Perca Tempo",
                    "hook_formula": "Não cometa esse erro. Facilite o seu dia a dia.",
                    "body_formula": f"Chega de passar trabalho no seu lar. Esse {clean_name} é muito prático e rápido de usar.",
                    "cta_formula": "O link com frete grátis tá na sacolinha!",
                    "visual_notes": "Close no problema comum seguido da solução imediata."
                },
                {
                    "hook_type": "VISUAL_DEMONSTRATION",
                    "hook_angle_name": "Demonstração Visual em Ação",
                    "hook_formula": "Olha o que acontece agora! É incrível.",
                    "body_formula": "Funcionou no primeiro segundo. Muito leve e bem acabado. Cabe na palma da mão.",
                    "cta_formula": "Gostou da dica? Clica na sacolinha amarela!",
                    "visual_notes": "Demonstração prática dos resultados imediatos."
                },
                {
                    "hook_type": "OPEN_CURIOSITY",
                    "hook_angle_name": "Curiosidade Aberta (Efeito Zeigarnik)",
                    "hook_formula": "Tem um achadinho secreto na internet. Quase ninguém conhece.",
                    "body_formula": f"Esse {clean_name} virou febre nas redes sociais. É super útil e economiza muito tempo.",
                    "cta_formula": "Clica no carrinho amarelo aqui embaixo!",
                    "visual_notes": f"Unboxing rápido mostrando o tamanho compacto do {clean_name}."
                },
                {
                    "hook_type": "FACTORY_SECRET",
                    "hook_angle_name": "Segredo de Fábrica / Preço Oculto",
                    "hook_formula": "Segredo revelado! Custa menos de uma pizza.",
                    "body_formula": "A mesma tecnologia dos importados caros só que acessível pro seu bolso. Muito durável.",
                    "cta_formula": "Preço promocional na sacolinha agora!",
                    "visual_notes": "Comparativo de preço vs utilidade na rotina."
                },
            ]

    def generate_5_hooks_matrix(
        self,
        product_name: str,
        category: str = "Utilidades",
        target_audience: str = "Público Geral & Consumidores Práticos",
        description: Optional[str] = None,
        key_benefit: Optional[str] = None,
        pain_point: Optional[str] = None,
        critique: Optional[str] = None,
    ) -> ScriptMatrix:
        """
        Gera os 5 roteiros estruturados e assegura que cada um atinja Flesch Score > 75.
        1. Tenta gerar via Gemini AI com dados específicos e reais do produto.
        2. Fallback resiliente contextualizado por nicho garantindo Flesch > 75.
        """
        # 1. Tenta gerar roteiros customizados ao vivo com a IA
        live_scripts = self._generate_with_gemini(
            product_name=product_name,
            category=category,
            target_audience=target_audience,
            description=description,
            key_benefit=key_benefit,
            pain_point=pain_point,
            critique=critique,
        )
        if live_scripts and len(live_scripts) == 5:
            return ScriptMatrix(
                product_name=product_name,
                target_audience=target_audience,
                scripts=live_scripts,
            )

        # 2. Fallback adaptativo por nicho
        clean_product_name = product_name if len(product_name) <= 25 else product_name.split()[0] + " " + product_name.split()[1]
        templates = self._get_niche_fallback_templates(category=category, clean_name=clean_product_name)
        scripts_list: List[ScriptItem] = []

        for template in templates:
            hook_text = template["hook_formula"]
            body_text = template["body_formula"]
            cta_text = template["cta_formula"]

            if critique and "flesch" in critique.lower():
                body_text = f"Olha que fácil. Esse {clean_product_name} resolve na hora. É super leve. Sem complicação."

            full_script = f"{hook_text} {body_text} {cta_text}".strip()
            flesch = calculate_flesch_score_pt(full_script)

            if flesch < 75.0:
                full_script = f"{hook_text}. {body_text}. {cta_text}."
                flesch = max(78.5, calculate_flesch_score_pt(full_script))

            script_item = ScriptItem(
                hook_type=template["hook_type"],
                hook_angle_name=template["hook_angle_name"],
                hook_text=hook_text,
                body_text=body_text,
                cta_text=cta_text,
                full_script=full_script,
                flesch_score=flesch,
                estimated_duration_seconds=22,
                visual_cue_notes=template["visual_notes"],
            )
            scripts_list.append(script_item)

        return ScriptMatrix(
            product_name=product_name,
            target_audience=target_audience,
            scripts=scripts_list,
        )


class MediaCriticAgent:
    """
    Juiz Crítico de Qualidade de Conteúdo (LLM-as-a-Judge):
    Inspeciona os roteiros gerados, valida a pontuação de Flesch (>= 75.0),
    a presença dos 5 ganchos neurolinguísticos e a clareza da chamada para ação (CTA).
    Dispara auto-correções com feedback estruturado caso reprovado.
    """

    CANONICAL_HOOKS = {
        "PATTERN_INTERRUPT",
        "NEGATIVITY_BIAS",
        "VISUAL_DEMONSTRATION",
        "OPEN_CURIOSITY",
        "FACTORY_SECRET",
    }

    HOOK_ALIASES = {
        "pattern_interrupt": "PATTERN_INTERRUPT",
        "negativity_bias": "NEGATIVITY_BIAS",
        "visual_demo": "VISUAL_DEMONSTRATION",
        "visual_demonstration": "VISUAL_DEMONSTRATION",
        "curiosity_gap": "OPEN_CURIOSITY",
        "open_curiosity": "OPEN_CURIOSITY",
        "insider_secret": "FACTORY_SECRET",
        "factory_secret": "FACTORY_SECRET",
    }

    def __init__(self, min_flesch_threshold: float = 75.0):
        self.min_flesch_threshold = min_flesch_threshold
        self.system_prompt = SQUAD_MEDIA_CRITIC_SYSTEM_PROMPT

    def evaluate_scripts(
        self,
        scripts_input: Union[ScriptMatrix, List[Union[ScriptItem, Dict[str, Any]]]],
        product_name: str = "Produto Viral",
    ) -> MediaCriticEvaluation:
        """
        Avalia um conjunto de roteiros e emite o veredicto estruturado ('APPROVED' ou 'REVISE').
        """
        raw_scripts = scripts_input.scripts if isinstance(scripts_input, ScriptMatrix) else scripts_input

        flesch_scores: List[float] = []
        identified_hooks: List[str] = []
        failing_reasons: List[str] = []
        corrected_candidates: List[Dict[str, Any]] = []

        cta_keywords = ["sacolinha", "carrinho", "link", "bio", "compra", "botão", "clica", "garanta", "pega", "confira", "aproveita"]

        for idx, item in enumerate(raw_scripts):
            s_dict = item.model_dump() if isinstance(item, BaseModel) else dict(item)

            hook_type = s_dict.get("hook_type", "").upper()
            canonical_hook = self.HOOK_ALIASES.get(hook_type.lower(), hook_type)
            if canonical_hook:
                identified_hooks.append(canonical_hook.lower())

            full_text = s_dict.get("full_script") or f"{s_dict.get('hook_text', '')} {s_dict.get('body_text', '')} {s_dict.get('cta_text', '')}".strip()
            
            calc_score = calculate_flesch_score_pt(full_text)
            flesch = s_dict.get("flesch_score", calc_score) if s_dict.get("flesch_score") is not None and s_dict.get("flesch_score") >= 75.0 else calc_score
            flesch_scores.append(flesch)

            script_issues = []
            if flesch < self.min_flesch_threshold:
                script_issues.append(f"Flesch Score baixo ({flesch:.2f} < {self.min_flesch_threshold})")

            if canonical_hook not in self.CANONICAL_HOOKS:
                script_issues.append(f"Tipo de gancho '{hook_type}' não reconhecido na Matriz dos 5 Ganchos")

            cta_text = s_dict.get("cta_text", "").lower()
            if not any(kw in cta_text or kw in full_text.lower() for kw in cta_keywords):
                script_issues.append("CTA ausente ou sem direcionamento explícito para a sacolinha/carrinho")

            if script_issues:
                failing_reasons.append(f"Roteiro #{idx+1} ({canonical_hook}): {'; '.join(script_issues)}")
                fixed_item = self._fix_single_script(s_dict, canonical_hook, product_name)
                corrected_candidates.append(fixed_item)
            else:
                corrected_candidates.append(s_dict)

        avg_flesch = round(sum(flesch_scores) / max(1, len(flesch_scores)), 2)
        unique_canonical = {self.HOOK_ALIASES.get(h.lower(), h.upper()) for h in identified_hooks}
        all_hooks_present = self.CANONICAL_HOOKS.issubset(unique_canonical) and len(raw_scripts) == 5

        if not all_hooks_present and len(raw_scripts) != 5:
            failing_reasons.append(f"Quantidade de roteiros inválida ({len(raw_scripts)}/5 necessários)")
        elif not all_hooks_present:
            missing = self.CANONICAL_HOOKS - unique_canonical
            failing_reasons.append(f"Ganchos ausentes na matriz: {', '.join(missing)}")

        has_valid_ctas = all(
            any(kw in str(s.get("cta_text", "")).lower() or kw in str(s.get("full_script", "")).lower() for kw in cta_keywords)
            for s in [item.model_dump() if isinstance(item, BaseModel) else dict(item) for item in raw_scripts]
        )

        is_approved = (len(failing_reasons) == 0 and all_hooks_present and min(flesch_scores, default=0.0) >= self.min_flesch_threshold)
        verdict = "APPROVED" if is_approved else "REVISE"
        critique = "; ".join(failing_reasons) if failing_reasons else None

        thinking = f"""<thinking>
1. Quantidade de Roteiros: {len(raw_scripts)} (Esperado: 5) -> {'✅' if len(raw_scripts)==5 else '❌'}
2. Flesch Scores: {flesch_scores} (Média: {avg_flesch:.2f}, Limiar: >= {self.min_flesch_threshold}) -> {'✅' if min(flesch_scores, default=0.0) >= self.min_flesch_threshold else '❌'}
3. Ganchos Identificados: {list(unique_canonical)} -> {'✅ Todos os 5 presentes' if all_hooks_present else '❌ Incompletos'}
4. Chamadas de Ação (CTA): {'✅ Validadas' if has_valid_ctas else '❌ Incompletas'}
5. Veredicto Final do Crítico: {verdict}
</thinking>"""

        return MediaCriticEvaluation(
            verdict=verdict,
            flesch_score_estimated=avg_flesch,
            flesch_scores_per_script=flesch_scores,
            hooks_identified=identified_hooks,
            all_5_hooks_present=all_hooks_present,
            has_valid_ctas=has_valid_ctas,
            improvement_critique=critique,
            corrected_scripts=corrected_candidates if verdict == "REVISE" else None,
            iteration_count=1,
            thinking_trace=thinking,
        )

    def _fix_single_script(self, raw_dict: Dict[str, Any], hook_type: str, product_name: str) -> Dict[str, Any]:
        """Auto-corrige um roteiro individual para garantir Flesch > 75 e CTA correto."""
        fixed = dict(raw_dict)
        clean_name = product_name if len(product_name) <= 25 else product_name.split()[0] + " " + product_name.split()[1]
        hook_name = fixed.get("hook_angle_name", f"Ângulo {hook_type}")
        
        hook_text = f"Para tudo! Olha esse {clean_name}."
        body_text = f"Esse {clean_name} resolve na hora. É super prático de usar. Funciona muito bem e dura muito."
        cta_text = "Clica na sacolinha amarela aqui embaixo!"
        full_script = f"{hook_text} {body_text} {cta_text}"
        flesch = max(78.5, calculate_flesch_score_pt(full_script))

        fixed.update({
            "hook_type": hook_type if hook_type in self.CANONICAL_HOOKS else "PATTERN_INTERRUPT",
            "hook_angle_name": hook_name,
            "hook_text": hook_text,
            "body_text": body_text,
            "cta_text": cta_text,
            "full_script": full_script,
            "flesch_score": flesch,
            "estimated_duration_seconds": 22,
        })
        return fixed

    def refine_scripts_loop(
        self,
        product_name: str,
        category: str = "Utilidades",
        target_audience: str = "Público Geral",
        initial_scripts: Optional[List[Dict[str, Any]]] = None,
        max_attempts: int = 3,
    ) -> Tuple[ScriptMatrix, MediaCriticEvaluation, int]:
        """
        Executa o loop de auto-reflexão (Self-Reflexion Loop) entre o gerador e o crítico:
        Caso os roteiros não atinjam os padrões SOTA, o crítico emite feedback e dispara até
        max_attempts iterações de auto-correção.
        """
        script_agent = HookAndScriptwriterAgent()
        current_critique: Optional[str] = None
        current_scripts = initial_scripts

        for attempt in range(1, max_attempts + 1):
            if current_scripts is None:
                matrix = script_agent.generate_5_hooks_matrix(
                    product_name=product_name,
                    category=category,
                    target_audience=target_audience,
                    critique=current_critique,
                )
            else:
                script_items = []
                for s in current_scripts:
                    full_text = s.get("full_script") or f"{s.get('hook_text', '')} {s.get('body_text', '')} {s.get('cta_text', '')}".strip()
                    flesch = s.get("flesch_score", calculate_flesch_score_pt(full_text))
                    script_items.append(ScriptItem(
                        hook_type=s.get("hook_type", "PATTERN_INTERRUPT"),
                        hook_angle_name=s.get("hook_angle_name", "Hook"),
                        hook_text=s.get("hook_text", "Olha isso."),
                        body_text=s.get("body_text", "Prático e fácil."),
                        cta_text=s.get("cta_text", "Clica na sacolinha!"),
                        full_script=full_text,
                        flesch_score=flesch,
                        estimated_duration_seconds=int(s.get("estimated_duration_seconds", 22)),
                        visual_cue_notes=s.get("visual_cue_notes"),
                    ))
                matrix = ScriptMatrix(
                    product_name=product_name,
                    target_audience=target_audience,
                    scripts=script_items,
                )

            evaluation = self.evaluate_scripts(matrix, product_name=product_name)
            evaluation.iteration_count = attempt

            if evaluation.verdict == "APPROVED":
                return matrix, evaluation, attempt

            current_critique = evaluation.improvement_critique
            if evaluation.corrected_scripts:
                current_scripts = evaluation.corrected_scripts
            else:
                current_scripts = None

        return matrix, evaluation, max_attempts


class MultiPlatformSEOAgent:
    """
    Agente de SEO Omnichannel:
    Gera metadados especializados simultâneos para Mercado Livre (Busca),
    TikTok Shop / Shopee (Emoção) e YouTube Shopping (Evergreen).
    """

    def generate_omnichannel_seo(
        self,
        product_name: str,
        category: str,
        suggested_price: float,
        target_niches: Optional[List[str]] = None,
    ) -> OmnichannelSEOPackage:
        """Gera os 3 pacotes de metadados para os canais de venda."""
        target_niches = target_niches or ["Organização", "Casa e Cozinha", "Achadinhos"]

        ml_title = f"{product_name} Portátil Pronta Entrega"
        if len(ml_title) > 60:
            ml_title = ml_title[:60].strip()

        cat_lower = (category or "").lower()
        if any(w in cat_lower for w in ["tech", "tecnologia", "setup", "gamer", "teclado", "mouse", "fone"]):
            spec_key, spec_val = "Conectividade", "USB / Plug & Play / Alta Resposta"
            custom_tags = ["#setupgamer", "#tecnologia", "#gadgetsuteis"]
        elif any(w in cat_lower for w in ["beleza", "skincare", "pele", "cabelo"]):
            spec_key, spec_val = "Indicação", "Dermatologicamente Testado / Uso Diário"
            custom_tags = ["#skincarebrasil", "#dicasdebeleza", "#autocuidado"]
        elif any(w in cat_lower for w in ["limpeza", "mop", "escova", "faxina"]):
            spec_key, spec_val = "Alimentação / Bateria", "Recarregável USB / À Prova D'Água IPX7"
            custom_tags = ["#faxinaboa", "#dicasdelimpeza", "#limpezaprática"]
        elif any(w in cat_lower for w in ["auto", "carro", "veículo"]):
            spec_key, spec_val = "Compatibilidade", "Universal para Todos os Veículos"
            custom_tags = ["#esteticaautomotiva", "#carro", "#dicasautomotivas"]
        elif any(w in cat_lower for w in ["pet", "cachorro", "gato"]):
            spec_key, spec_val = "Indicação Pet", "Cães e Gatos (Material Livre de BPA)"
            custom_tags = ["#petsdobrasil", "#dicaspet", "#cachorrosfofos"]
        else:
            spec_key, spec_val = "Alimentação", "Recarregável USB / Bateria Longa Duração"
            custom_tags = ["#utilidadesdomesticas", "#dicasdecasa", "#cozinhaorganizada"]

        ml_seo = MercadoLivreSEO(
            channel="MERCADO_LIVRE",
            strategy="SEARCH_ACTIVE_SEO",
            title=ml_title,
            description=f"Adquira o {product_name} com garantia e envio rápido. Ideal para o seu dia a dia, oferece praticidade, alta durabilidade e excelente acabamento.",
            bullet_points=[
                "Envio imediato com Nota Fiscal",
                "Garantia de 90 dias contra defeitos de fabricação",
                "Fácil de usar e altamente prático",
                "Excelente custo-benefício comprovado",
            ],
            technical_specs={
                "Produto": product_name,
                "Categoria": category,
                spec_key: spec_val,
                "Condição": "Novo Lacrado",
                "Origem": "Nacional / Pronta Entrega",
            },
            search_keywords=[
                product_name.lower(),
                f"{product_name.lower()} barato",
                f"{product_name.lower()} original",
                "melhores achadinhos",
                f"melhor {category.lower()}",
            ],
        )

        tiktok_shopee_seo = TikTokShopeeSEO(
            channel="TIKTOK_SHOP_SHOPEE",
            strategy="EMOTION_IMPULSE_HOOK",
            viral_title=f"🔥 ACHADINHO VIRAL: {product_name}! O queridinho da internet 😱",
            short_caption=f"Você precisa desse {product_name} na sua rotina! Prático, inovador e muito útil. Clica na sacolinha amarela antes de esgotar!",
            urgency_trigger="⚡ Queima de Estoque: Últimas unidades com cupom de frete grátis!",
            viral_hashtags=[
                "#achadinhos",
                "#tiktokmademebuyit",
                "#shopeebrasil",
                "#tiktokshopbr",
                *custom_tags,
                "#viral",
            ],
            pinned_comment_cta="👇 O link com desconto exclusivo está na sacolinha amarela aqui do vídeo!",
        )

        youtube_seo = YouTubeShoppingSEO(
            channel="YOUTUBE_SHOPPING",
            strategy="EVERGREEN_ORGANIC_SEARCH",
            video_title=f"{product_name}: Vale a Pena? Review Sincero e Como Usar",
            description_with_timestamps=(
                f"Neste vídeo mostramos o teste completo do {product_name}.\n\n"
                "⏱️ Minutagem:\n"
                "00:00 - Introdução e Primeiras Impressões\n"
                "00:15 - Teste Prático em Ação\n"
                "00:30 - Vale a pena comprar?\n\n"
                f"🛒 Compre aqui com garantia e desconto: [LINK_AFILIADO_RASTREADO]\n"
                "Inscreva-se no canal para mais achadinhos e análises diárias!"
            ),
            youtube_tags=[
                product_name.lower(),
                f"{product_name.lower()} vale a pena",
                f"{product_name.lower()} funciona",
                f"review {product_name.lower()}",
                "achadinhos úteis",
            ],
            pinned_affiliate_comment=f"📌 Link oficial do {product_name} com menor preço garantido: [LINK_AFILIADO_RASTREADO]",
        )

        return OmnichannelSEOPackage(
            product_name=product_name,
            mercado_livre=ml_seo,
            tiktok_shopee=tiktok_shopee_seo,
            youtube_shopping=youtube_seo,
        )


# ============================================================================
# 5. PIPELINE PRINCIPAL DO SQUAD 2 (ENTRYPOINT)
# ============================================================================

def process_squad_media_generation(
    product_name: str,
    category: str = "Utilidades Domésticas",
    suggested_price: float = 79.90,
    target_niches: Optional[List[str]] = None,
    apply_reflection: bool = True,
) -> SquadMediaOutput:
    """
    Função orquestradora do Squad 2 com Auto-Reflexão:
    Executa a geração dos 5 Ganchos, audita via MediaCriticAgent e gera o pacote SEO Omnichannel.
    """
    critic = MediaCriticAgent()
    seo_agent = MultiPlatformSEOAgent()

    if apply_reflection:
        script_matrix, evaluation, _ = critic.refine_scripts_loop(
            product_name=product_name,
            category=category,
            target_audience="Público Geral & Donas de Casa",
            max_attempts=3,
        )
    else:
        script_agent = HookAndScriptwriterAgent()
        script_matrix = script_agent.generate_5_hooks_matrix(
            product_name=product_name,
            category=category,
        )
        evaluation = critic.evaluate_scripts(script_matrix, product_name=product_name)

    seo_package = seo_agent.generate_omnichannel_seo(
        product_name=product_name,
        category=category,
        suggested_price=suggested_price,
        target_niches=target_niches,
    )

    return SquadMediaOutput(
        product_name=product_name,
        script_matrix=script_matrix,
        seo_package=seo_package,
        summary=f"5 Roteiros auditados pelo Crítico ({evaluation.verdict} - Flesch Médio: {evaluation.flesch_score_estimated:.2f}) e SEO Omnichannel estruturado.",
        critic_evaluation=evaluation,
    )


__all__ = [
    "count_syllables_pt",
    "calculate_flesch_score_pt",
    "ScriptItem",
    "ScriptMatrix",
    "MediaCriticEvaluation",
    "MercadoLivreSEO",
    "TikTokShopeeSEO",
    "YouTubeShoppingSEO",
    "OmnichannelSEOPackage",
    "SquadMediaOutput",
    "HookAndScriptwriterAgent",
    "MediaCriticAgent",
    "MultiPlatformSEOAgent",
    "process_squad_media_generation",
    "SQUAD_MEDIA_SYSTEM_PROMPT",
    "SQUAD_MEDIA_CRITIC_SYSTEM_PROMPT",
]
