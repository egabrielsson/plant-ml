#!/usr/bin/env python3
"""
Quick test script to verify Ollama generates care instructions.
Run with: python test_ollama_care.py [optional_image_path]
"""
import requests
import sys
from pathlib import Path

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "llama3.2:3b"

def get_care_instructions(species_name: str) -> dict:
    """Ask Ollama for care instructions given a Latin plant name."""
    
    prompt = f"""Given the plant species "{species_name}", respond in exactly this format with no extra text or introductions:

Common name: [English name]
Watering: [How often to water, e.g. "Once a week" or "Every 2-3 days". Mention signs of over/underwatering]
Light: [Specific placement advice, e.g. "Near a north-facing window" or "Avoid direct afternoon sun"]
Temperature: [Ideal room temperature range and if it tolerates cold/drafts]
Difficulty: [Easy/Moderate/Difficult - and one sentence why]
Pet safety: [Toxic or safe for cats/dogs]
Pro tip: [One practical insider tip a plant shop owner would give]"""

    response = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL,
            "prompt": prompt,
            "stream": False  # Get complete response at once
        },
        timeout=60
    )
    
    if response.status_code == 200:
        result = response.json()
        return {
            "species_name": species_name,
            "care_instructions": result.get("response", ""),
            "model": MODEL
        }
    else:
        return {"error": f"Ollama error: {response.text}"}


def predict_from_image(image_path: str) -> str:
    """Get species prediction from ML service (if running) or use mock."""
    
    # Try to hit local ML service
    try:
        with open(image_path, "rb") as f:
            response = requests.post(
                "http://localhost:9000/predict",
                files={"file": f},
                timeout=30
            )
        if response.status_code == 200:
            predictions = response.json().get("predictions", [])
            if predictions:
                return predictions[0]["species_name"]
    except Exception as e:
        print(f"ML service not running ({e}), using mock species...")
    
    # Mock response for testing without ML service
    return "Monstera deliciosa Liebm."


def main():
    print("Ollama Plant Care Test")
    print("-" * 40)
    
    # Check if Ollama is running
    try:
        health = requests.get("http://localhost:11434/api/tags", timeout=5)
        models = [m["name"] for m in health.json().get("models", [])]
        print(f"Ollama running with models: {models}")
    except Exception as e:
        print(f"Ollama not reachable: {e}")
        print("Make sure 'ollama serve' is running!")
        sys.exit(1)
    
    # Get species name (from image or mock)
    if len(sys.argv) > 1:
        image_path = sys.argv[1]
        if Path(image_path).exists():
            print(f"Using image: {image_path}")
            species_name = predict_from_image(image_path)
        else:
            # Treat argument as species name directly
            species_name = sys.argv[1]
    else:
        # Default test species
        species_name = "Monstera deliciosa Liebm."
    
    print(f"Species: {species_name}")
    print("-" * 40)
    
    result = get_care_instructions(species_name)
    
    if "error" in result:
        print(f"Error: {result['error']}")
    else:
        print(result["care_instructions"])


if __name__ == "__main__":
    main()
