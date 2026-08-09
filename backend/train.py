"""Train the clause classifier and print held-out evaluation metrics.

Usage:  python train.py
"""

from classifier import MODEL_PATH, evaluate, train


def main() -> None:
    metrics = evaluate()
    print("Cross-validated evaluation (5-fold, stratified)")
    print("=" * 55)
    print(metrics["report"])
    print(f"Macro F1: {metrics['macro_f1']}")
    print()
    train()
    print(f"Trained on full seed dataset -> {MODEL_PATH}")


if __name__ == "__main__":
    main()
