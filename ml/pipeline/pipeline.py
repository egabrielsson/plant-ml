import torch
from pathlib import Path
import datetime

from model_loader import load_model
from pipeline.train import train_model
from pipeline.evaluate import evaluate_model


def run_pipeline():
    print("\n=== PlantCare ML Pipeline Started ===\n")

    # Step #1 Load existing trained model
    print("Step 1: Loading model")
    model = load_model()

    # Step #2 Train / fine-tune model (lightweight)
    print("\nStep 2: Training model (lightweight)")
    model, train_metrics = train_model(model)
    print("Training metrics:", train_metrics)

    # Step #3 Evaluate model
    print("\nStep 3: Evaluating model")
    eval_metrics = evaluate_model(model)
    print("Evaluation metrics:", eval_metrics)

    # Step #4 Save new model version
    print("\nStep 4: Saving model")
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    model_dir = Path(__file__).parent / "models"
    model_dir.mkdir(exist_ok=True)

    model_path = model_dir / f"resnet50_pipeline_{timestamp}.pt"
    torch.save(model.state_dict(), model_path)

    print(f"Model saved to: {model_path}")

    print("\n=== ML Pipeline Finished Successfully ===\n")


if __name__ == "__main__":
    run_pipeline()