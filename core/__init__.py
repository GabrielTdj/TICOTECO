"""
Core Orchestration Package (LangGraph StateGraph, Checkpointing, Interrupt & Resume).
"""

def __getattr__(name: str):
    if name in (
        "AgentState",
        "SocialCommerceOrchestrator",
        "create_social_commerce_graph",
        "build_social_commerce_graph",
    ):
        from core import orchestrator
        return getattr(orchestrator, name)
    raise AttributeError(f"module '{__name__}' has no attribute '{name}'")

__all__ = [
    "AgentState",
    "SocialCommerceOrchestrator",
    "create_social_commerce_graph",
    "build_social_commerce_graph",
]
