import os
import pytest
import httpx

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_INTEGRATION_TESTS") != "true",
    reason="Skipping. Environment variable RUN_INTEGRATION_TESTS must be true."
)

LLM_BASE_URL = os.getenv("LLM_BASE_URL", "http://ollama:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.1:8b")


@pytest.mark.anyio
async def test_ollama_model_available():
    """
    Verify:
    - Ollama is reachable
    - Expected model is installed
    """
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            response = await client.get(f"{LLM_BASE_URL}/api/tags")
        except httpx.RequestError as exc:
            pytest.fail(
                f"Could not connect to Ollama at {LLM_BASE_URL}: {exc}"
            )

    if response.status_code != 200:
        pytest.fail(
            f"Ollama returned {response.status_code}: {response.text}"
        )

    data = response.json()

    assert "models" in data, (
        f"Unexpected Ollama response: {data}"
    )

    model_names = [
        model.get("name", "")
        for model in data["models"]
    ]

    assert OLLAMA_MODEL in model_names, (
        f"Model '{OLLAMA_MODEL}' not found. "
        f"Available models: {model_names}"
    )


@pytest.mark.anyio
async def test_ollama_generation():
    """
    Verify:
    - Ollama can load the model
    - Inference succeeds
    - Response contains expected content
    """
    payload = {
        "model": OLLAMA_MODEL,
        "prompt": "Reply with exactly the word PONG.",
        "stream": False,
    }

    async with httpx.AsyncClient(timeout=300.0) as client:
        try:
            response = await client.post(
                f"{LLM_BASE_URL}/api/generate",
                json=payload,
            )
        except httpx.RequestError as exc:
            pytest.fail(
                f"Could not connect to Ollama at {LLM_BASE_URL}: {exc}"
            )

    if response.status_code != 200:
        pytest.fail(
            f"Ollama returned {response.status_code}: {response.text}"
        )

    data = response.json()

    assert "response" in data, (
        f"Unexpected Ollama response: {data}"
    )

    generated_text = data["response"].strip().upper()

    assert "PONG" in generated_text, (
        f"Expected PONG in response, got: {data['response']}"
    )