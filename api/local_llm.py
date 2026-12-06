"""Cliente LLM local (Gemma 4 E2B via llama-cpp-python)."""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import math
import re
import threading
from collections.abc import AsyncIterator, Callable, Sequence
from pathlib import Path
from typing import Any

from api.llm_client import (
    LLMError,
    MessagePart,
    _log_executor_error,
    _StreamFailure,
    describe_error,
)
from vision.image import CapturedImage
from vision.model_downloader import (
    DEFAULT_LOCAL_LLM_URL,
    DEFAULT_LOCAL_TOOL_LLM_URL,
    LOCAL_LLM_SPEC,
    LOCAL_TOOL_LLM_SPEC,
    ensure_model,
    should_download,
)

logger = logging.getLogger(__name__)

_STREAM_TIMEOUT_S = 120.0
_MAX_HISTORY = 12
_PHOTO_NOTICE = "(Modo offline: sem Wi-Fi, respondo só ao texto da pergunta.)\n\n"
_PHOTO_ONLY = "Preciso de Wi-Fi para analisar fotos. Escreva sua pergunta em texto."
_NO_TEXT = "Escreva uma pergunta para eu responder no modo offline."
_THINK_BLOCK = re.compile(r"<think>.*?</think>", re.DOTALL)
_THINK_OPEN = re.compile(r"<think>.*", re.DOTALL)
_GEMMA_THOUGHT_BLOCK = re.compile(r"<\|channel>thought.*?<channel\|>", re.DOTALL)
_GEMMA_THOUGHT_OPEN = re.compile(r"<\|channel>thought.*", re.DOTALL)
_TOOL_CALL = re.compile(r"<tool_call>\s*(\{.*?\})\s*</tool_call>", re.DOTALL)
_TOOL_RESIDUE = re.compile(r"<tool_call>[^<\n]*</[^>]+>|<tool_call>.*|</tool_call>")
CONTINUATION_MARK = "\u200b"


def _strip_think(text: str) -> str:
    cleaned = _THINK_BLOCK.sub("", text)
    cleaned = _THINK_OPEN.sub("", cleaned)
    cleaned = _GEMMA_THOUGHT_BLOCK.sub("", cleaned)
    return _GEMMA_THOUGHT_OPEN.sub("", cleaned).strip()


def _continues_word(text: str, token: str) -> bool:
    """Token sem espaço inicial que continua a última palavra do texto."""
    if not token or token[0].isspace() or token[0] == "▁":
        return False
    if not token[0].isalpha() or not token[0].islower():
        return False
    before = text.rstrip()
    if not before or before[-1].isspace():
        return False
    last = before.rsplit(maxsplit=1)[-1]
    return len(last) >= 2


def _clean_tool_text(text: str) -> str:
    return _TOOL_RESIDUE.sub("", _strip_think(text)).strip()


def _tool_calls(text: str) -> list[tuple[str, dict[str, Any]]]:
    calls: list[tuple[str, dict[str, Any]]] = []
    for match in _TOOL_CALL.finditer(_strip_think(text)):
        try:
            data = json.loads(match.group(1))
        except (TypeError, ValueError):
            continue
        name = data.get("name")
        args = data.get("arguments")
        if args is None:
            args = data.get("args")
        if args is None:
            args = {}
        if isinstance(name, str) and isinstance(args, dict):
            calls.append((name, args))
    return calls


class LocalLLMClient:
    SYSTEM_PROMPT = (
        "Você é um tutor escolar para alunos do Ensino Fundamental II. "
        "Responda em português brasileiro, de forma direta e acolhedora, "
        "com exemplos do cotidiano e no máximo 120 palavras."
    )
    TOOL_PROMPT = (
        "Você é um assistente com acesso a ferramentas. "
        "Sempre consulte as ferramentas disponíveis antes de responder.\n"
        "Ferramentas disponíveis e seus parâmetros:\n{tools}\n\n"
        "FORMATO OBRIGATÓRIO para chamar uma ferramenta (use exatamente esta tag JSON):\n"
        '<tool_call>{{"name": "nome_da_ferramenta", "arguments": {{"parametro": "valor"}}}}</tool_call>\n'
        "Regras:\n"
        '1. Preencha todos os parâmetros obrigatórios dentro de "arguments".\n'
        "2. Pense de forma breve e objetiva antes de chamar a ferramenta ou responder.\n"
        "3. Você pode chamar uma ou mais ferramentas até ter todos os dados necessários.\n"
        "4. Quando já tiver todos os resultados, responda ao aluno em português simples, "
        "sem nenhuma tag <tool_call>."
    )

    def __init__(
        self,
        model_path: Path,
        model_url: str = DEFAULT_LOCAL_LLM_URL,
        n_ctx: int = 2048,
        n_threads: int = 4,
        auto_download: bool | None = None,
        llama_factory: Callable[..., Any] | None = None,
        tool_model_path: Path | None = None,
        tool_model_url: str = DEFAULT_LOCAL_TOOL_LLM_URL,
    ):
        if llama_factory is None:
            try:
                from llama_cpp import Llama
            except ImportError as exc:
                raise LLMError("Motor de IA local (llama-cpp-python) não está instalado.") from exc
            llama_factory = Llama
        self.model_path = Path(model_path)
        self.model_url = model_url
        self.tool_model_path = Path(tool_model_path) if tool_model_path is not None else None
        self.tool_model_url = tool_model_url
        self.n_ctx = n_ctx
        self.n_threads = n_threads
        self._auto_download = auto_download
        self._llama_factory = llama_factory
        self._llm: Any | None = None
        self._tool_llm: Any | None = None
        self._infer_lock = threading.Lock()
        self._closed = False
        self._cancel_event: threading.Event | None = None
        self._history: list[dict[str, str]] = []

    @staticmethod
    def _close_llama(llm: Any) -> None:
        close = getattr(llm, "close", None)
        if callable(close):
            close()

    def _release_locked(self) -> None:
        llm, self._llm = self._llm, None
        tool_llm, self._tool_llm = self._tool_llm, None
        if llm is not None:
            self._close_llama(llm)
        if tool_llm is not None and tool_llm is not llm:
            self._close_llama(tool_llm)

    def _close_if_idle(self) -> None:
        if not self._closed:
            return
        if not self._infer_lock.acquire(blocking=False):
            return
        try:
            self._release_locked()
        finally:
            self._infer_lock.release()

    def _load(self) -> Any:
        if self._closed:
            raise LLMError("O modo offline foi encerrado.")
        if not self.model_path.exists() and should_download(
            self.model_path, LOCAL_LLM_SPEC.path, self._auto_download
        ):
            try:
                ensure_model(self.model_path, self.model_url, timeout_s=600.0)
            except Exception as exc:
                raise LLMError(
                    "Não consegui baixar o modelo local. "
                    "Conecte o tablet ao Wi-Fi uma vez para baixá-lo."
                ) from exc
        if not self.model_path.exists():
            raise LLMError(
                "O modelo local não foi encontrado. Conecte o tablet ao Wi-Fi para baixá-lo."
            )
        with self._infer_lock:
            if self._llm is not None:
                return self._llm
            if self._closed:
                raise LLMError("O modo offline foi encerrado.")
            llm = self._llama_factory(
                model_path=str(self.model_path),
                n_ctx=self.n_ctx,
                n_threads=self.n_threads,
                logits_all=True,
                verbose=False,
            )
            self._llm = llm
        if self._closed:
            self._close_if_idle()
            raise LLMError("O modo offline foi encerrado.")
        logger.info("Modelo local carregado: %s", self.model_path.name)
        return llm

    def _load_tool(self) -> Any:
        if self.tool_model_path is None or self.tool_model_path == self.model_path:
            return self._load()
        if self._closed:
            raise LLMError("O modo offline foi encerrado.")
        if not self.tool_model_path.exists() and should_download(
            self.tool_model_path, LOCAL_TOOL_LLM_SPEC.path, self._auto_download
        ):
            try:
                ensure_model(self.tool_model_path, self.tool_model_url, timeout_s=900.0)
            except Exception as exc:
                raise LLMError(
                    "Não consegui baixar o modelo local de ferramentas. "
                    "Conecte o tablet ao Wi-Fi uma vez para baixá-lo."
                ) from exc
        if not self.tool_model_path.exists():
            return self._load()
        with self._infer_lock:
            if self._tool_llm is not None:
                return self._tool_llm
            if self._closed:
                raise LLMError("O modo offline foi encerrado.")
            llm = self._llama_factory(
                model_path=str(self.tool_model_path),
                n_ctx=max(self.n_ctx, 4096),
                n_threads=self.n_threads,
                logits_all=False,
                verbose=False,
            )
            self._tool_llm = llm
        if self._closed:
            self._close_if_idle()
            raise LLMError("O modo offline foi encerrado.")
        logger.info("Modelo local de ferramentas carregado: %s", self.tool_model_path.name)
        return llm

    async def _ensure_loaded(self) -> Any:
        return await asyncio.to_thread(self._load)

    async def _ensure_tool_loaded(self) -> Any:
        return await asyncio.to_thread(self._load_tool)

    def _infer_chat(self, llm: Any, messages: list[dict[str, str]], max_tokens: int = 256) -> Any:
        try:
            with self._infer_lock:
                if self._closed:
                    self._release_locked()
                    raise LLMError("O modo offline foi encerrado.")
                return llm.create_chat_completion(
                    messages=messages, max_tokens=max_tokens, temperature=0.4
                )
        finally:
            self._close_if_idle()

    def _infer_completion(self, llm: Any, prompt: str, temperature: float, top_k: int) -> Any:
        try:
            with self._infer_lock:
                if self._closed:
                    self._release_locked()
                    raise LLMError("O modo offline foi encerrado.")
                return llm.create_completion(
                    prompt=prompt,
                    max_tokens=1,
                    logprobs=max(top_k * 2, 10),
                    temperature=temperature,
                )
        finally:
            self._close_if_idle()

    def _trim_history(self) -> None:
        budget = self.n_ctx * 2
        while self._history and (
            len(self._history) > _MAX_HISTORY
            or sum(len(item["content"]) for item in self._history) > budget
        ):
            del self._history[:2]

    async def send_parts_stream(self, partes: Sequence[MessagePart]) -> AsyncIterator[str]:
        textos = [parte.strip() for parte in partes if isinstance(parte, str) and parte.strip()]
        imagens = [parte for parte in partes if isinstance(parte, CapturedImage)]
        prompt = "\n".join(textos)
        if imagens and not prompt:
            yield _PHOTO_ONLY
            return
        if imagens:
            yield _PHOTO_NOTICE
        if not prompt:
            yield _NO_TEXT
            return
        async with contextlib.aclosing(self._stream(prompt)) as stream:
            async for token in stream:
                yield token

    def _chat_system_prompt(self) -> str:
        if "qwen" in self.model_path.name.lower():
            return "/no_think\n" + self.SYSTEM_PROMPT
        return self.SYSTEM_PROMPT

    def _tool_system_prompt(self, system: str) -> str:
        active_path = self.tool_model_path or self.model_path
        name = active_path.name.lower()
        if "gemma-4" in name or "gemma4" in name:
            return "<|think|>\n" + system
        return system

    async def _stream(self, prompt: str) -> AsyncIterator[str]:
        llm = await self._ensure_loaded()
        messages = [
            {"role": "system", "content": self._chat_system_prompt()},
            *self._history,
            {"role": "user", "content": prompt},
        ]
        queue: asyncio.Queue[str | _StreamFailure | None] = asyncio.Queue()
        loop = asyncio.get_running_loop()
        cancelled = threading.Event()
        self._cancel_event = cancelled
        collected: list[str] = []

        def _run() -> None:
            try:
                try:
                    with self._infer_lock:
                        if self._closed:
                            self._release_locked()
                            raise LLMError("O modo offline foi encerrado.")
                        stream = llm.create_chat_completion(
                            messages=messages, stream=True, max_tokens=256, temperature=0.7
                        )
                        for chunk in stream:
                            if cancelled.is_set():
                                break
                            choices = chunk.get("choices") or [{}]
                            delta = choices[0].get("delta", {}).get("content") or ""
                            if delta:
                                loop.call_soon_threadsafe(queue.put_nowait, delta)
                finally:
                    self._close_if_idle()
            except Exception as exc:
                logger.error("Erro no stream da IA local: %s", type(exc).__name__)
                if not cancelled.is_set():
                    loop.call_soon_threadsafe(queue.put_nowait, _StreamFailure(exc))
            finally:
                loop.call_soon_threadsafe(queue.put_nowait, None)

        executor_task = loop.run_in_executor(None, _run)
        done = False
        try:
            while True:
                try:
                    token = await asyncio.wait_for(queue.get(), timeout=_STREAM_TIMEOUT_S)
                except TimeoutError as exc:
                    raise LLMError(
                        "A IA local demorou demais para responder. Tente de novo."
                    ) from exc
                if token is None:
                    done = True
                    break
                if isinstance(token, _StreamFailure):
                    raise LLMError(describe_error(token.exc)) from token.exc
                collected.append(token)
                yield token
        finally:
            cancelled.set()
            if self._cancel_event is cancelled:
                self._cancel_event = None
            executor_task.add_done_callback(_log_executor_error)
            if done and collected:
                answer = "".join(collected).strip()
                self._history.extend(
                    [
                        {"role": "user", "content": prompt},
                        {"role": "assistant", "content": answer},
                    ]
                )
                self._trim_history()

    async def _complete(
        self, messages: list[dict[str, str]], *, use_tool_model: bool = False, max_tokens: int = 256
    ) -> str:
        llm = await (self._ensure_tool_loaded() if use_tool_model else self._ensure_loaded())
        try:
            result = await asyncio.to_thread(self._infer_chat, llm, messages, max_tokens)
        except Exception as exc:
            logger.error("Erro na IA local: %s", type(exc).__name__)
            raise LLMError(describe_error(exc)) from exc
        try:
            return (result["choices"][0]["message"]["content"] or "").strip()
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMError("A IA local não devolveu uma resposta.") from exc

    def _messages(self, prompt: str, system_instruction: str = "") -> list[dict[str, str]]:
        return [
            {"role": "system", "content": system_instruction or self.SYSTEM_PROMPT},
            *self._history,
            {"role": "user", "content": prompt},
        ]

    async def next_token_probs(
        self, text: str, temperature: float = 1.0, top_k: int = 5
    ) -> list[tuple[str, float]]:
        llm = await self._ensure_loaded()
        try:
            result = await asyncio.to_thread(self._infer_completion, llm, text, temperature, top_k)
        except Exception as exc:
            logger.error("Erro ao obter probabilidades locais: %s", type(exc).__name__)
            raise LLMError("Não consegui calcular as probabilidades no modo offline.") from exc
        try:
            top = result["choices"][0]["logprobs"]["top_logprobs"][0]
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMError(
                "A IA local não devolveu probabilidades para a próxima palavra."
            ) from exc
        probabilities: dict[str, float] = {}
        continues: dict[str, bool] = {}
        for token, logprob in top.items():
            raw = token or ""
            chave = raw.lstrip("▁").strip()
            if not chave or logprob is None:
                continue
            probabilities[chave] = probabilities.get(chave, 0.0) + math.exp(float(logprob))
            continues[chave] = continues.get(chave, True) and _continues_word(text, raw)
        items = sorted(probabilities.items(), key=lambda item: item[1], reverse=True)[:top_k]
        total = sum(probability for _token, probability in items)
        if not items or total <= 0:
            raise LLMError("A IA local não devolveu probabilidades para a próxima palavra.")
        return [
            (CONTINUATION_MARK + token if continues.get(token) else token, probability / total)
            for token, probability in items
        ]

    async def generate_with_tools(
        self,
        prompt: str,
        tool_declarations: list[dict[str, Any]],
        tool_executor: Callable[[str, dict[str, Any]], str],
        system_instruction: str = "",
        max_steps: int = 6,
    ) -> tuple[str, list[dict[str, Any]]]:
        if not tool_declarations:
            text = await self._complete(self._messages(prompt, system_instruction))
            return text, []
        tools = "\n".join(
            f"- {item.get('name')}: {item.get('description', '')} "
            f"argumentos {json.dumps(item.get('parameters', {}), ensure_ascii=False)}"
            for item in tool_declarations
        )
        system = self.TOOL_PROMPT.format(tools=tools)
        if system_instruction:
            system = f"{system_instruction}\n\n{system}"
        messages = [
            {"role": "system", "content": self._tool_system_prompt(system)},
            {"role": "user", "content": prompt},
        ]
        steps: list[dict[str, Any]] = []
        seen_calls: set[tuple[str, str]] = set()
        collected_results: list[str] = []
        for _ in range(max_steps):
            text = await self._complete(messages, use_tool_model=True, max_tokens=2048)
            calls = _tool_calls(text)
            if not calls:
                cleaned = _clean_tool_text(text)
                if cleaned or not collected_results:
                    return cleaned, steps
                break
            fresh_calls: list[tuple[str, dict[str, Any]]] = []
            for name, args in calls:
                sig = (name, json.dumps(args, sort_keys=True, ensure_ascii=False))
                if sig not in seen_calls:
                    seen_calls.add(sig)
                    fresh_calls.append((name, args))
            if not fresh_calls:
                break
            messages.append({"role": "assistant", "content": _strip_think(text) or text})
            results: list[str] = []
            for name, args in fresh_calls:
                steps.append({"type": "tool_call", "name": name, "args": args})
                result = tool_executor(name, args)
                steps.append({"type": "tool_result", "name": name, "result": result})
                entry = f"Resultado de {name}: {result}"
                results.append(entry)
                collected_results.append(entry)
            messages.append(
                {
                    "role": "user",
                    "content": "\n".join(results)
                    + "\nUse esses dados para responder diretamente ao aluno em português, "
                    "sem <tool_call>. Só chame outra ferramenta diferente se ainda faltar algo.",
                }
            )
        if not collected_results:
            return _clean_tool_text(text) if "text" in locals() else "", steps
        synth_messages = [
            {
                "role": "system",
                "content": (
                    "Você é um tutor escolar. Responda em português brasileiro de forma clara "
                    "e direta usando apenas os dados coletados. Nunca use <tool_call> ou JSON."
                ),
            },
            {
                "role": "user",
                "content": f"Pergunta: {prompt}\n\nDados coletados:\n"
                + "\n".join(collected_results),
            },
        ]
        answer = _clean_tool_text(
            await self._complete(synth_messages, use_tool_model=True, max_tokens=512)
        )
        return answer or "\n".join(collected_results), steps

    async def generate_image(self, prompt: str) -> bytes:
        raise LLMError(
            "Gerar imagem precisa de Wi-Fi. No modo offline, use Como funciona a Difusão."
        )

    def cancel_stream(self) -> None:
        if self._cancel_event is not None:
            self._cancel_event.set()
            logger.info("Stream da IA local cancelado.")

    def resetar_sessao(self) -> None:
        self._history.clear()
        logger.info("Sessão da IA local reiniciada.")

    def close(self) -> None:
        self._closed = True
        self.cancel_stream()
        self._close_if_idle()
