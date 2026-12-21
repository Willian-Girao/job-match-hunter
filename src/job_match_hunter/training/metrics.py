import numpy as np
from sklearn.metrics import f1_score
from transformers import EvalPrediction

def compute_metrics(eval_pred: EvalPrediction) -> dict:
    logits, labels = eval_pred
    predictions = np.argmax(logits, axis=-1)

    # Ignore tokens with label -100.
    mask = labels != -100
    labels = labels[mask]
    predictions = predictions[mask]

    return {
        "f1": f1_score(labels, predictions, average="macro")
    }