"""
Hyprai: Hyprland AI control agent.

Package layout:
- hyprai.config: env/config helpers
- hyprai.utils: shared utilities (hyprctl wrappers, etc.)
- hyprai.tools: tool modules auto-registered via TOOLS lists
- hyprai.agent: builds the LLM agent and provides a CLI runner
"""

# Explicit re-exports are omitted to avoid import side effects; modules can be imported directly.
__all__: list[str] = []
