"""
Squads package (Squad Supply, Squad Media, Squad Affiliates).
"""

from squads.squad_supply import (
    ProductTrendData,
    SupplierQuoteData,
    UnitEconomicsEvaluation,
    UnitEconomicsAgent,
    TrendHunterAgent,
    calculate_pvs_score,
    calculate_bass_acceleration,
)

from squads.squad_media import (
    ScriptItem,
    ScriptMatrix,
    OmnichannelSEOPackage,
    HookAndScriptwriterAgent,
    MultiPlatformSEOAgent,
    calculate_flesch_score_pt,
)

from squads.squad_affiliates import (
    CreatorProfileData,
    BayesianROIAnalysis,
    OutreachPitch,
    CreatorQualificationResult,
    SquadAffiliatesOutput,
    calculate_bayesian_expected_profit,
    PersonalizedPitchGenerator,
    CreatorScoutAgent,
    BayesianOutreachAgent,
)

__all__ = [
    "ProductTrendData",
    "SupplierQuoteData",
    "UnitEconomicsEvaluation",
    "UnitEconomicsAgent",
    "TrendHunterAgent",
    "calculate_pvs_score",
    "calculate_bass_acceleration",
    "ScriptItem",
    "ScriptMatrix",
    "OmnichannelSEOPackage",
    "HookAndScriptwriterAgent",
    "MultiPlatformSEOAgent",
    "calculate_flesch_score_pt",
    "CreatorProfileData",
    "BayesianROIAnalysis",
    "OutreachPitch",
    "CreatorQualificationResult",
    "SquadAffiliatesOutput",
    "calculate_bayesian_expected_profit",
    "PersonalizedPitchGenerator",
    "CreatorScoutAgent",
    "BayesianOutreachAgent",
]
