"""Local model client with the interface AgentBoard's agents expect.

AgentBoard agents call ``llm.generate(system_message, prompt)`` and read
``llm.context_length``, ``llm.max_tokens`` and ``llm.num_tokens_from_messages``.
This class provides exactly that on top of Ollama's chat endpoint, so the
benchmark's own agent (VanillaAgent) runs unchanged against a local model.

Fidelity note: AgentBoard's vLLM wrapper, which produced the published numbers
for open models, appends one sentence to the system message and formats the
prompt with AgentBoard's own templates (prompts/prompt_template.py). Two prompt
formats are offered:

  "agentboard"  the exact string vLLM received, sent to Ollama in raw mode.
                Use it to reproduce published results (models AgentBoard
                evaluated: mistral, llama, vicuna, ...).
  "chat"        Ollama's chat endpoint with the model's native template. Used
                for models AgentBoard did not evaluate (e.g. Qwen2.5).

Both append the same system sentence (VLLM_SYSTEM_SUFFIX).
"""
import json
import time
import urllib.request

import tiktoken

VLLM_SYSTEM_SUFFIX = (
    "Generate your next step of action after Action. Action must not be empty. "
    "e.g. Action: put down cup. \n"
)


class OllamaLLM:
    def __init__(self, model="qwen2.5:7b", temperature=0.0, max_tokens=100,
                 context_length=8192, stop=None, host="http://localhost:11434",
                 timeout=300, max_retries=3, prompt_format="chat", templates=None,
                 seed=0):
        self.model = model
        self.engine = model          # VanillaAgent reads .engine
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.context_length = context_length
        self.stop = stop or []
        self.host = host.rstrip("/")
        self.timeout = timeout
        self.max_retries = max_retries
        self._enc = tiktoken.get_encoding("cl100k_base")
        self.prompt_format = prompt_format
        self.seed = seed
        self.templates = templates or {}
        # usage counters, read by the evaluation interface
        self.calls = 0
        self.prompt_tokens = 0
        self.completion_tokens = 0

    def agentboard_prompt(self, system_message, prompt):
        """Same logic as AgentBoard's VLLM.make_prompt (llm/vllm.py)."""
        system_message = system_message + VLLM_SYSTEM_SUFFIX
        name = self.model.lower()
        for key in ("codellama-13b", "codellama-34b", "llama", "lemur", "vicuna",
                    "deepseek", "mistral"):
            if key in name:
                return self.templates[key].format(system_prompt=system_message,
                                                  prompt=prompt).strip()
        raise ValueError(f"AgentBoard has no prompt template for {self.model}")

    def _options(self):
        return {"temperature": self.temperature, "num_predict": self.max_tokens,
                "num_ctx": self.context_length, "stop": self.stop, "seed": self.seed}

    def _post(self, path, payload):
        req = urllib.request.Request(f"{self.host}{path}", data=json.dumps(payload).encode(),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            out = json.loads(r.read())
        self.calls += 1
        self.prompt_tokens += out.get("prompt_eval_count", 0) or 0
        self.completion_tokens += out.get("eval_count", 0) or 0
        return out

    def _raw(self, full_prompt):
        out = self._post("/api/generate", {"model": self.model, "prompt": full_prompt,
                                           "raw": True, "stream": False,
                                           "options": self._options()})
        return out["response"]

    def thinking(self):
        """Whether the model declares a 'thinking' capability (Qwen3, Gemma4, ...).

        AgentBoard allows 100 new tokens per step, which a reasoning trace would use
        up before the action, so for these models thinking is switched off. Models
        without the capability get exactly the request they got before.
        """
        if not hasattr(self, "_thinking"):
            try:
                show = self._post_raw("/api/show", {"model": self.model})
                self._thinking = "thinking" in (show.get("capabilities") or [])
            except Exception:
                self._thinking = False
        return self._thinking

    def _post_raw(self, path, payload):
        req = urllib.request.Request(f"{self.host}{path}", data=json.dumps(payload).encode(),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read())

    def chat_body(self, messages):
        body = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": self.temperature,
                "num_predict": self.max_tokens,
                "num_ctx": self.context_length,
                "stop": self.stop,
                "seed": self.seed,
            },
        }
        if self.thinking():
            body["think"] = False
        return body

    def _chat(self, messages):
        body = json.dumps(self.chat_body(messages)).encode()
        req = urllib.request.Request(f"{self.host}/api/chat", data=body,
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            out = json.loads(r.read())
        self.calls += 1
        self.prompt_tokens += out.get("prompt_eval_count", 0) or 0
        self.completion_tokens += out.get("eval_count", 0) or 0
        return out["message"]["content"]

    def generate(self, system_message, prompt):
        """Return (success, text), as AgentBoard's LLM classes do."""
        if self.prompt_format == "agentboard":
            full = self.agentboard_prompt(system_message, prompt)
            call = lambda: self._raw(full)
        else:
            call = None
        messages = [
            {"role": "system", "content": system_message + VLLM_SYSTEM_SUFFIX},
            {"role": "user", "content": prompt},
        ]
        for attempt in range(self.max_retries):
            try:
                return True, (call() if call else self._chat(messages))
            except Exception as e:  # network / server errors: retry, then give up
                if attempt == self.max_retries - 1:
                    print(f"[OllamaLLM] giving up after {self.max_retries} attempts: {e}")
                    return False, None
                time.sleep(5)

    def num_tokens_from_messages(self, messages):
        # Approximation with a fixed tokenizer; only used by the agent to trim
        # history before it would overflow the context window.
        return sum(len(self._enc.encode(m["content"])) + 4 for m in messages) + 3
