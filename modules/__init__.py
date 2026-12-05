"""
Módulos educacionais disponíveis no menu principal.

REGISTRY lista todos os módulos, na ordem do menu, com o estado padrão
(ativo ou não). Para ativar ou desativar um módulo:

- no código, troque o booleano em REGISTRY (vale para todas as instalações);
- numa instalação, use [modules] no config/settings.toml, que tem prioridade:

      [modules]
      exemplo = true

Para adicionar um módulo: crie modules/<nome>/ com uma subclasse de
modules.base.Module e inclua uma entrada em REGISTRY. Passo a passo em
docs/development.md.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Iterable
from typing import TYPE_CHECKING

from modules.base import Module

if TYPE_CHECKING:
    from core.services import Services

logger = logging.getLogger(__name__)


# Imports dentro das fábricas: um módulo desativado não carrega suas dependências.
def _chat(services: Services) -> Module:
    from modules.chat import ChatModule

    return ChatModule(services)


def _treinar_imagem(services: Services) -> Module:
    from modules.treinar_imagem import TrainerModule

    return TrainerModule(services)


def _segmentar_imagem(services: Services) -> Module:
    from modules.segmentar_imagem import SegmenterModule

    return SegmenterModule(services)


def _detectar_objetos(services: Services) -> Module:
    from modules.detectar_objetos import ObjectDetectorModule

    return ObjectDetectorModule(services)


def _gerar_imagem(services: Services) -> Module:
    from modules.gerar_imagem import ImageGenModule

    return ImageGenModule(services)


def _difusao(services: Services) -> Module:
    from modules.difusao import DiffusionModule

    return DiffusionModule(services)


def _proxima_palavra(services: Services) -> Module:
    from modules.proxima_palavra import NextWordModule

    return NextWordModule(services)


def _peixe_lixo(services: Services) -> Module:
    from modules.peixe_lixo import FishTrashModule

    return FishTrashModule(services)


def _escrita_manual(services: Services) -> Module:
    from modules.escrita_manual import HandwritingModule

    return HandwritingModule(services)


def _arvore_decisao(services: Services) -> Module:
    from modules.arvore_decisao import DecisionTreeModule

    return DecisionTreeModule(services)


def _reinforcement_learning(services: Services) -> Module:
    from modules.reinforcement_learning import RLModule

    return RLModule(services)


def _ferramentas_llm(services: Services) -> Module:
    from modules.ferramentas_llm import ToolsLabModule

    return ToolsLabModule(services)


def _contra_agente(services: Services) -> Module:
    from modules.contra_agente import VsAgentModule

    return VsAgentModule(services)


def _exemplo(services: Services) -> Module:
    from modules.exemplo import ExampleModule

    return ExampleModule(services)


#: id → (fábrica, ativo por padrão). A ordem é a ordem do menu.
REGISTRY: dict[str, tuple[Callable[[Services], Module], bool]] = {
    "chat": (_chat, True),
    "treinar_imagem": (_treinar_imagem, True),
    "segmentar_imagem": (_segmentar_imagem, True),
    "detectar_objetos": (_detectar_objetos, True),
    "gerar_imagem": (_gerar_imagem, True),
    "difusao": (_difusao, True),
    "proxima_palavra": (_proxima_palavra, True),
    "peixe_lixo": (_peixe_lixo, True),
    "escrita_manual": (_escrita_manual, True),
    "arvore_decisao": (_arvore_decisao, True),
    "reinforcement_learning": (_reinforcement_learning, True),
    "ferramentas_llm": (_ferramentas_llm, True),
    "contra_agente": (_contra_agente, True),
    "exemplo": (_exemplo, False),
}


def enabled_ids(settings: dict | None = None) -> list[str]:
    """Ids ativos: o padrão de REGISTRY, sobrescrito por [modules] do settings."""
    overrides = (settings or {}).get("modules", {})
    for unknown in set(overrides) - set(REGISTRY):
        logger.warning("[modules] %s: módulo desconhecido, ignorado.", unknown)
    return [
        module_id
        for module_id, (_factory, default) in REGISTRY.items()
        if bool(overrides.get(module_id, default))
    ]


def build_modules(services: Services, enabled: Iterable[str] | None = None) -> list[Module]:
    """Instancia os módulos ativos, na ordem de REGISTRY.

    `enabled` substitui a seleção (testes usam list(REGISTRY) para montar todos);
    sem ele, vale enabled_ids() com o settings dos serviços.
    """
    if enabled is None:
        enabled = enabled_ids(getattr(services, "settings", None))
    wanted = set(enabled)
    return [
        factory(services) for module_id, (factory, _) in REGISTRY.items() if module_id in wanted
    ]


__all__ = ["REGISTRY", "Module", "build_modules", "enabled_ids"]
