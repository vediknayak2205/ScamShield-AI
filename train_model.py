
import json
from pathlib import Path

import joblib
import pandas as pd

from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import Pipeline

from sklearn.naive_bayes import MultinomialNB
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    average_precision_score,
    confusion_matrix
)


BASE_DIR = Path(__file__).resolve().parent

DATASET_PATH = BASE_DIR / "SMSSpamCollection"

ARTIFACT_DIR = BASE_DIR / "artifacts"

RANDOM_STATE = 42


def load_dataset():

    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            "SMSSpamCollection dataset not found."
        )

    records = []

    with open(
        DATASET_PATH,
        "r",
        encoding="utf-8",
        errors="replace"
    ) as file:

        for line in file:

            line = line.strip()

            if "\t" not in line:
                continue

            label, message = line.split("\t", 1)

            if label in ["ham", "spam"] and message.strip():

                records.append({
                    "label": label,
                    "message": message.strip()
                })

    df = pd.DataFrame(records)

    if df.empty:
        raise ValueError("Dataset is empty.")

    df = df.dropna()

    df["normalized"] = (
        df["message"]
        .str.lower()
        .str.replace(r"\s+", " ", regex=True)
        .str.strip()
    )

    # Remove contradictory labels for identical messages.

    conflicts = (
        df.groupby("normalized")["label"]
        .transform("nunique") > 1
    )

    df = df.loc[~conflicts].copy()

    # Remove duplicates before splitting the dataset.

    df = df.drop_duplicates(
        subset=["normalized"]
    ).reset_index(drop=True)

    df["target"] = df["label"].map({
        "ham": 0,
        "spam": 1
    })

    if df["target"].nunique() != 2:
        raise ValueError(
            "Dataset must contain both classes."
        )

    return df


def create_models():

    return {

        "Naive Bayes": MultinomialNB(
            alpha=0.5
        ),

        "Logistic Regression": LogisticRegression(
            max_iter=1000,
            class_weight="balanced",
            random_state=RANDOM_STATE
        ),

        "Random Forest": RandomForestClassifier(
            n_estimators=120,
            max_depth=25,
            class_weight="balanced_subsample",
            random_state=RANDOM_STATE,
            n_jobs=1
        )

    }


def create_pipeline(model):

    return Pipeline([

        (
            "tfidf",
            TfidfVectorizer(
                lowercase=True,
                ngram_range=(1, 2),
                max_features=15000,
                min_df=2,
                sublinear_tf=True
            )
        ),

        (
            "classifier",
            model
        )

    ])


def evaluate_model(pipeline, X, y):

    predictions = pipeline.predict(X)

    probabilities = pipeline.predict_proba(X)[:, 1]

    return {

        "accuracy": round(
            float(accuracy_score(y, predictions)), 4
        ),

        "precision": round(
            float(
                precision_score(
                    y,
                    predictions,
                    zero_division=0
                )
            ),
            4
        ),

        "recall": round(
            float(
                recall_score(
                    y,
                    predictions,
                    zero_division=0
                )
            ),
            4
        ),

        "f1_score": round(
            float(
                f1_score(
                    y,
                    predictions,
                    zero_division=0
                )
            ),
            4
        ),

        "roc_auc": round(
            float(
                roc_auc_score(y, probabilities)
            ),
            4
        ),

        "average_precision": round(
            float(
                average_precision_score(
                    y,
                    probabilities
                )
            ),
            4
        ),

        "confusion_matrix": confusion_matrix(
            y,
            predictions,
            labels=[0, 1]
        ).tolist()

    }


def train():

    print("Loading dataset...")

    df = load_dataset()

    print(f"Total cleaned messages: {len(df)}")

    X = df["message"]
    y = df["target"]

    # 60% training, 20% validation, 20% testing.

    X_train_val, X_test, y_train_val, y_test = (
        train_test_split(
            X,
            y,
            test_size=0.20,
            stratify=y,
            random_state=RANDOM_STATE
        )
    )

    X_train, X_val, y_train, y_val = (
        train_test_split(
            X_train_val,
            y_train_val,
            test_size=0.25,
            stratify=y_train_val,
            random_state=RANDOM_STATE
        )
    )

    models = create_models()

    results = {}

    best_name = None
    best_pipeline = None
    best_f1 = -1

    for name, model in models.items():

        print(f"\nTraining {name}...")

        pipeline = create_pipeline(model)

        pipeline.fit(X_train, y_train)

        metrics = evaluate_model(
            pipeline,
            X_val,
            y_val
        )

        results[name] = metrics

        print(
            f"Validation accuracy: "
            f"{metrics['accuracy']:.2%}"
        )

        print(
            f"Validation F1: "
            f"{metrics['f1_score']:.2%}"
        )

        if metrics["f1_score"] > best_f1:

            best_name = name
            best_pipeline = pipeline

            best_f1 = metrics["f1_score"]

    # Refit the selected model on training + validation data.

    best_pipeline.fit(
        X_train_val,
        y_train_val
    )

    # Evaluate once on the previously unused test set.

    test_metrics = evaluate_model(
        best_pipeline,
        X_test,
        y_test
    )

    ARTIFACT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    joblib.dump(
        best_pipeline,
        ARTIFACT_DIR / "model.joblib",
        compress=3
    )

    metadata = {

        "best_model": best_name,

        "selection_metric": "Validation F1-score",

        "dataset": "UCI SMS Spam Collection",

        "total_messages": int(len(df)),

        "legitimate_messages": int(
            (df["target"] == 0).sum()
        ),

        "spam_messages": int(
            (df["target"] == 1).sum()
        ),

        "training_samples": int(len(X_train)),

        "validation_samples": int(len(X_val)),

        "testing_samples": int(len(X_test)),

        "validation_results": results,

        "test_metrics": test_metrics

    }

    with open(
        ARTIFACT_DIR / "metrics.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            metadata,
            file,
            indent=4
        )

    print("\nTraining completed successfully!")

    print(f"Best model: {best_name}")

    print(
        f"Final test accuracy: "
        f"{test_metrics['accuracy']:.2%}"
    )

    print(
        f"Final test F1-score: "
        f"{test_metrics['f1_score']:.2%}"
    )

    print("Model and metrics saved.")


if __name__ == "__main__":
    train()
