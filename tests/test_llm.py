"""The Ollama client sends 'think: false' only to models that declare thinking."""
from slm_harness.llm import OllamaLLM


def _client(capabilities):
    llm = OllamaLLM(model="m", host="http://127.0.0.1:1")
    llm._post_raw = lambda path, payload: {"capabilities": capabilities}
    return llm


def test_non_thinking_model_request_is_unchanged():
    body = _client(["completion", "tools"]).chat_body([{"role": "user", "content": "x"}])
    assert "think" not in body
    assert set(body) == {"model", "messages", "stream", "options"}


def test_thinking_model_gets_think_false():
    body = _client(["completion", "thinking"]).chat_body([{"role": "user", "content": "x"}])
    assert body["think"] is False


def test_unreachable_server_means_no_think_field():
    llm = OllamaLLM(model="m", host="http://127.0.0.1:1")
    assert "think" not in llm.chat_body([{"role": "user", "content": "x"}])
