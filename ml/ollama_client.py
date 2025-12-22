"""
Ollama client for generating plant care instructions.
"""
import os
import time
import requests

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
MODEL = "llama3.2:3b"

# Longer timeouts for containerized Ollama (CPU inference is slower)
CONNECT_TIMEOUT = 10
READ_TIMEOUT = 180  # 3 minutes for slow CPU inference


def wait_for_ollama(max_retries=30, delay=2):
    """Wait for Ollama to be ready (useful on startup)."""
    for i in range(max_retries):
        try:
            response = requests.get(f"{OLLAMA_URL}/api/tags", timeout=5)
            if response.status_code == 200:
                return True
        except requests.exceptions.RequestException:
            pass
        print(f"Waiting for Ollama... ({i+1}/{max_retries})")
        time.sleep(delay)
    return False


def ensure_model_available():
    """Check if model exists, pull if not. Returns True if ready."""
    try:
        # First wait for Ollama to be ready
        if not wait_for_ollama(max_retries=10, delay=2):
            print("Ollama not available after waiting")
            return False
            
        response = requests.get(f"{OLLAMA_URL}/api/tags", timeout=CONNECT_TIMEOUT)
        if response.status_code == 200:
            models = [m["name"] for m in response.json().get("models", [])]
            if MODEL in models or f"{MODEL}:latest" in models:
                print(f"Model {MODEL} is available")
                return True
            
            # Model not found, try to pull it
            print(f"Model {MODEL} not found, pulling... (this may take several minutes)")
            pull_response = requests.post(
                f"{OLLAMA_URL}/api/pull",
                json={"name": MODEL, "stream": False},
                timeout=1800  # 30 min timeout for download
            )
            if pull_response.status_code == 200:
                print(f"Model {MODEL} pulled successfully")
                return True
            else:
                print(f"Failed to pull model: {pull_response.text}")
                return False
    except Exception as e:
        print(f"Ollama not available: {e}")
        return False


def get_care_instructions(species_name: str) -> dict | None:
    """
    Get care instructions for a plant species from Ollama.
    Returns dict with care_instructions string, or None if unavailable.
    """
    prompt = f"""Given the plant species "{species_name}", respond in exactly this format with no extra text or introductions:

Common name: [English name]
Watering: [How often to water, e.g. "Once a week" or "Every 2-3 days". Mention signs of over/underwatering]
Light: [Specific placement advice, e.g. "Near a north-facing window" or "Avoid direct afternoon sun"]
Temperature: [Ideal room temperature range and if it tolerates cold/drafts]
Difficulty: [Easy/Moderate/Difficult - and one sentence why]
Pet safety: [Toxic or safe for cats/dogs]
Pro tip: [One practical insider tip a plant shop owner would give]"""

    try:
        response = requests.post(
            f"{OLLAMA_URL}/api/generate",
            json={
                "model": MODEL,
                "prompt": prompt,
                "stream": False
            },
            timeout=(CONNECT_TIMEOUT, READ_TIMEOUT)
        )
        
        if response.status_code == 200:
            result = response.json()
            return {
                "care_instructions": result.get("response", "").strip()
            }
        else:
            print(f"Ollama returned status {response.status_code}: {response.text}")
    except requests.exceptions.Timeout:
        print("Ollama request timed out - inference may be slow on CPU")
    except requests.exceptions.RequestException as e:
        print(f"Ollama request failed: {e}")
    
    return None
