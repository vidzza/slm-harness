"""Local model client with the interface AgentBoard's agents expect.

AgentBoard agents call ``llm.generate(system_message, prompt)`` and read
``llm.context_length``, ``llm.max_tokens`` and ``llm.num_tokens_from_messages``.
This class provides exactly that on top of Ollama's chat endpoint, so the
benchmark's own agent (VanillaAgent) runs unchanged against a local model.

Fidelity note: AgentBoard's vLLM wrapper, which produced the published numbers
for open models, appends one sentence to the system message. We append the same
sentence (VLLM_SYSTEM_SUFFIX). What differs is the chat template: vLLM used
AgentBoard's own templates, Ollama uses the model's native one.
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
                 timeout=300, max_retries=3):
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
        # usage counters, read by the evaluation interface
        self.calls = 0
        self.prompt_tokens = 0
        self.completion_tokens = 0

    def _chat(self, messages):
        body = json.dumps({
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": self.temperature,
                "num_predict": self.max_tokens,
                "num_ctx": self.context_length,
                "stop": self.stop,
                "seed": 0,
            },
        }).encode()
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
        messages = [
            {"role": "system", "content": system_message + VLLM_SYSTEM_SUFFIX},
            {"role": "user", "content": prompt},
        ]
        for attempt in range(self.max_retries):
            try:
                return True, self._chat(messages)
            except Exception as e:  # network / server errors: retry, then give up
                if attempt == self.max_retries - 1:
                    print(f"[OllamaLLM] giving up after {self.max_retries} attempts: {e}")
                    return False, None
                time.sleep(5)

    def num_tokens_from_messages(self, messages):
        # Approximation with a fixed tokenizer; only used by the agent to trim
        # history before it would overflow the context window.
        return sum(len(self._enc.encode(m["content"])) + 4 for m in messages) + 3
