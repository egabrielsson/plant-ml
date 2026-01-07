from typing import Tuple, Dict
import torch
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import db


def evaluate_model(model, test_features, test_labels) -> Tuple[float, float, float, float]:
    model.eval()
    with torch.no_grad():
        predictions = model(torch.from_numpy(test_features).float())
        pred_labels = torch.argmax(predictions, dim=1).numpy()

    acc = accuracy_score(test_labels, pred_labels)
    prec = precision_score(test_labels, pred_labels, average='weighted', zero_division=0)
    rec = recall_score(test_labels, pred_labels, average='weighted', zero_division=0)
    f1 = f1_score(test_labels, pred_labels, average='weighted', zero_division=0)
    
    return acc, prec, rec, f1


def save_evaluation_metrics(version_type: str, accuracy: float, precision: float, 
                           recall: float, f1_score_val: float, test_size: int) -> bool:
    return db.save_model_performance(
        version_type=version_type,
        accuracy=accuracy,
        precision=precision,
        recall=recall,
        f1_score=f1_score_val,
        test_size=test_size
    )


def get_all_metrics() -> Dict:
    return db.get_all_performance_metrics()
