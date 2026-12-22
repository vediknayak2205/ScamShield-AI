
import re
import json

from pathlib import Path
from functools import lru_cache

import joblib


BASE_DIR = Path(__file__).resolve().parent

MODEL_PATH = BASE_DIR / "artifacts" / "model.joblib"

METRICS_PATH = BASE_DIR / "artifacts" / "metrics.json"

MAX_MESSAGE_LENGTH = 10000


@lru_cache(maxsize=1)
def load_model():

    if not MODEL_PATH.exists():

        raise FileNotFoundError(
            "Trained model not found."
        )

    return joblib.load(MODEL_PATH)


@lru_cache(maxsize=1)
def get_metrics():

    if not METRICS_PATH.exists():

        raise FileNotFoundError(
            "Model performance data not found."
        )

    with open(
        METRICS_PATH,
        "r",
        encoding="utf-8"
    ) as file:

        return json.load(file)


# Additional rule-based safety indicators.

INDICATOR_RULES = [

    (
        "Sensitive information mentioned",
        r"\b(otp|password|pin|cvv|verification code)\b",
        "Never disclose OTPs, passwords or banking credentials."
    ),

    (
        "Urgency or account warning",
        r"\b(urgent|immediately|account blocked|"
        r"account suspended|limited time)\b",
        "Verify urgent requests independently."
    ),

    (
        "Unexpected reward or prize",
        r"\b(lottery|jackpot|cash prize|"
        r"you have won|claim your prize|winner)\b",
        "Be cautious of unexpected prizes and rewards."
    ),

    (
        "Possible payment request",
        r"\b(registration fee|processing fee|"
        r"advance payment|security deposit|send money)\b",
        "Verify the recipient before making any payment."
    ),

    (
        "Recruitment-related warning",
        r"\b(guaranteed job|job confirmation fee|"
        r"offer letter fee|interview fee)\b",
        "Confirm recruitment offers through official company channels."
    ),

    (
        "Account verification mentioned",
        r"\b(verify your account|update your kyc|"
        r"kyc expired|account verification)\b",
        "Use the official application or website to verify your account."
    ),

    (
        "External link detected",
        r"(https?://|www\.)",
        "Avoid opening unknown links. Verify the destination independently."
    )

]


def identify_indicators(message):

    indicators = []

    for title, pattern, advice in INDICATOR_RULES:

        if re.search(
            pattern,
            message,
            re.IGNORECASE
        ):

            indicators.append({

                "title": title,

                "advice": advice

            })

    return indicators


def analyze_message(message):

    if not isinstance(message, str):

        raise ValueError(
            "Please enter a valid message."
        )

    message = message.strip()

    if len(message) < 5:

        raise ValueError(
            "Please enter at least 5 characters."
        )

    if len(message) > MAX_MESSAGE_LENGTH:

        raise ValueError(
            "Message cannot exceed 10,000 characters."
        )

    model = load_model()

    prediction = int(
        model.predict([message])[0]
    )

    probabilities = model.predict_proba(
        [message]
    )[0]

    spam_index = list(
        model.classes_
    ).index(1)

    spam_score = round(
        float(probabilities[spam_index]) * 100,
        2
    )

    indicators = identify_indicators(
        message
    )

    if prediction == 1:

        classification = "Potential Spam"

        risk_level = "High Risk"

        explanation = (
            "The machine learning model classified "
            "this message as potential spam. "
            "Verify the sender before responding."
        )

    elif indicators:

        classification = "Needs Verification"

        risk_level = "Caution"

        explanation = (
            "The model did not classify this message "
            "as spam, but some content warrants "
            "independent verification."
        )

    else:

        classification = "Likely Legitimate"

        risk_level = "Low Detected Risk"

        explanation = (
            "The model did not detect strong spam patterns. "
            "This does not guarantee the message is safe."
        )

    recommendations = [

        item["advice"]
        for item in indicators

    ]

    if prediction == 1:

        recommendations.append(
            "Avoid replying to unexpected or suspicious messages."
        )

        recommendations.append(
            "Verify the sender through an official channel."
        )

    if not recommendations:

        recommendations.append(
            "Remain cautious when sharing personal information."
        )

        recommendations.append(
            "Verify unexpected requests independently."
        )

    recommendations = list(
        dict.fromkeys(recommendations)
    )

    metrics = get_metrics()

    return {

        "classification": classification,

        "risk_level": risk_level,

        "spam_score": spam_score,

        "model_prediction": (
            "Spam" if prediction == 1 else "Non-spam"
        ),

        "explanation": explanation,

        "indicators": indicators,

        "recommendations": recommendations,

        "model_name": metrics["best_model"],

        "message_length": len(message),

        "word_count": len(message.split()),

        "disclaimer": (
            "This is a machine learning spam assessment, "
            "not guaranteed fraud verification. "
            "The model score is not a calibrated scam probability."
        )

    }
