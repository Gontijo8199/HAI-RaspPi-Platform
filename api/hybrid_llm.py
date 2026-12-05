"""Roteia as chamadas de IA entre a nuvem e o modelo local conforme a conexão."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator, Callable, Sequence
from typing import Any

from api.connectivity import ConnectivityMonitor
from api.llm_client import LLMError, MessagePart

logger = logging.getLogger(__name__)

_MODES = ("auto", "local", "cloud")
_OFFLINE_IMAGE = "Gerar imagem precisa de Wi-Fi. No modo offline, use Como funciona a Difusão."
_NETWORK_MARKERS = ("conexão", "conexao", "internet", "rede", "demorou", "timeout", "timed out")


def _is_network_error(exc: BaseException) -> bool:
    if isinstance(exc, (TimeoutError, OSError)):
        return True
    if isinstance(exc, LLMError):
        texto = str(exc).lower()
        return any(marker in texto for marker in _NETWORK_MARKERS)
    return False


class HybridLLMClient:
    def __init__(
        self,
        cloud: Any | None,
        local: Any | None,
        mode: str = "auto",
        connectivity: ConnectivityMonitor | None = None,
        on_backend_changed: Callable[[], None] | None = None,
    ):
        self._cloud = cloud
        self._local = local
        self._mode = mode if mode in _MODES else "auto"
        self._connectivity = connectivity or ConnectivityMonitor()
        self.on_backend_changed = on_backend_changed

    @property
    def mode(self) -> str:
        return self._mode

    @property
    def active_backend(self) -> str:
        if self._mode == "local" or self._cloud is None:
            return "local"
        if self._mode == "cloud" or self._local is None:
            return "cloud"
        return "cloud" if self._connectivity.cached_online() else "local"

    @property
    def is_local(self) -> bool:
        return self.active_backend == "local"

    @property
    def status_label(self) -> str:
        if self._mode == "local":
            return "Local (Offline)"
        if self._mode == "cloud":
            return "Nuvem (Wi-Fi)"
        return "Auto · Nuvem" if self.active_backend == "cloud" else "Auto · Local"

    def set_mode(self, mode: str) -> None:
        if mode not in _MODES:
            raise ValueError(f"Modo de IA inválido: {mode}")
        if mode != self._mode:
            self._mode = mode
            self._notify()

    def cycle_mode(self) -> str:
        start = _MODES.index(self._mode)
        for step in range(1, len(_MODES) + 1):
            candidate = _MODES[(start + step) % len(_MODES)]
            if candidate == "cloud" and self._cloud is None:
                continue
            if candidate == "local" and self._local is None:
                continue
            self.set_mode(candidate)
            return candidate
        return self._mode

    async def send_parts_stream(self, partes: Sequence[MessagePart]) -> AsyncIterator[str]:
        backend = await self._pick_backend()
        if backend is self._local:
            async for token in backend.send_parts_stream(partes):
                yield token
            return
        recebido = False
        try:
            async for token in backend.send_parts_stream(partes):
                recebido = True
                yield token
        except Exception as exc:
            if backend is self._cloud and _is_network_error(exc):
                self._mark_offline()
                if self._mode == "auto" and not recebido and self._local is not None:
                    async for token in self._local.send_parts_stream(partes):
                        yield token
                    return
            raise
        self._connectivity.mark_online()

    async def next_token_probs(
        self, text: str, temperature: float = 1.0, top_k: int = 5
    ) -> list[tuple[str, float]]:
        backend = await self._pick_backend()
        try:
            probs = await backend.next_token_probs(text, temperature=temperature, top_k=top_k)
        except Exception as exc:
            if (
                backend is self._cloud
                and self._mode == "auto"
                and self._local is not None
                and _is_network_error(exc)
            ):
                self._mark_offline()
                return await self._local.next_token_probs(
                    text, temperature=temperature, top_k=top_k
                )
            raise
        if backend is self._cloud:
            self._connectivity.mark_online()
        return probs

    async def generate_with_tools(
        self,
        prompt: str,
        tool_declarations: list[dict[str, Any]],
        tool_executor: Callable[[str, dict[str, Any]], str],
        system_instruction: str = "",
        max_steps: int = 6,
    ) -> tuple[str, list[dict[str, Any]]]:
        backend = await self._pick_backend()
        try:
            result = await backend.generate_with_tools(
                prompt,
                tool_declarations,
                tool_executor,
                system_instruction=system_instruction,
                max_steps=max_steps,
            )
        except Exception as exc:
            if (
                backend is self._cloud
                and self._mode == "auto"
                and self._local is not None
                and _is_network_error(exc)
            ):
                self._mark_offline()
                return await self._local.generate_with_tools(
                    prompt,
                    tool_declarations,
                    tool_executor,
                    system_instruction=system_instruction,
                    max_steps=max_steps,
                )
            raise
        if backend is self._cloud:
            self._connectivity.mark_online()
        return result

    async def generate_image(self, prompt: str) -> bytes:
        await self._refresh_online()
        if self.active_backend == "local" or self._cloud is None:
            raise LLMError(_OFFLINE_IMAGE)
        try:
            image = await self._cloud.generate_image(prompt)
        except Exception as exc:
            if _is_network_error(exc):
                self._mark_offline()
            raise
        self._connectivity.mark_online()
        return image

    def cancel_stream(self) -> None:
        for client in (self._cloud, self._local):
            if client is not None:
                client.cancel_stream()

    def resetar_sessao(self) -> None:
        for client in (self._cloud, self._local):
            if client is not None:
                client.resetar_sessao()

    def close(self) -> None:
        for client in (self._cloud, self._local):
            close = getattr(client, "close", None)
            if callable(close):
                close()

    async def _refresh_online(self) -> None:
        if self._mode != "auto" or self._cloud is None or self._local is None:
            return
        before = self._connectivity.cached_online()
        online = await self._connectivity.check_online()
        if online != before:
            self._notify()

    async def _pick_backend(self) -> Any:
        await self._refresh_online()
        return self._backend()

    def _backend(self) -> Any:
        if self.active_backend == "local":
            if self._local is None:
                raise LLMError("O modo offline não está disponível.")
            return self._local
        if self._cloud is None:
            raise LLMError("A nuvem não está disponível.")
        return self._cloud

    def _mark_offline(self) -> None:
        self._connectivity.mark_offline()
        self._notify()

    def _notify(self) -> None:
        if self.on_backend_changed is not None:
            self.on_backend_changed()
