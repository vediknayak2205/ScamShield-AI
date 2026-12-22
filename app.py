
import os
import threading

from flask import (
    Flask,
    render_template,
    request,
    jsonify
)

from detector import (
    analyze_message,
    get_metrics,
    load_model
)


app = Flask(__name__)

app.config["MAX_CONTENT_LENGTH"] = 128 * 1024

work = threading.BoundedSemaphore(2)


@app.get("/")
def home():

    return render_template("index.html")


@app.post("/api/analyze")
def analyze():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):

        return jsonify({
            "success": False,
            "error": "Invalid request."
        }), 400

    message = data.get("message", "")

    if not isinstance(message, str):

        return jsonify({
            "success": False,
            "error": "Please enter a valid message."
        }), 400

    if len(message.strip()) < 5:

        return jsonify({
            "success": False,
            "error": "Please enter at least 5 characters."
        }), 400

    if len(message) > 10000:

        return jsonify({
            "success": False,
            "error": "Message cannot exceed 10,000 characters."
        }), 400

    if not work.acquire(blocking=False):

        return jsonify({
            "success": False,
            "error": "Server is busy. Please try again."
        }), 429

    try:

        result = analyze_message(message)

        return jsonify({
            "success": True,
            "analysis": result
        })

    except ValueError as error:

        return jsonify({
            "success": False,
            "error": str(error)
        }), 400

    except FileNotFoundError:

        return jsonify({
            "success": False,
            "error": "The ML model is not available yet."
        }), 503

    except Exception as error:

        app.logger.error(
            "Analysis failed: %s",
            type(error).__name__
        )

        return jsonify({
            "success": False,
            "error": "Could not analyze the message."
        }), 500

    finally:

        work.release()


@app.get("/api/metrics")
def metrics():

    try:

        performance = get_metrics()

        return jsonify({
            "success": True,
            "metrics": performance
        })

    except Exception:

        return jsonify({
            "success": False,
            "error": "Model performance data unavailable."
        }), 503


@app.get("/health")
def health():

    try:

        load_model()

        get_metrics()

        return jsonify({
            "status": "online",
            "application": "ScamShield AI",
            "model_ready": True
        })

    except Exception:

        return jsonify({
            "status": "unavailable",
            "model_ready": False
        }), 503


@app.after_request
def security_headers(response):

    response.headers["X-Content-Type-Options"] = "nosniff"

    response.headers["X-Frame-Options"] = "DENY"

    response.headers["Referrer-Policy"] = "no-referrer"

    if request.path.startswith("/api/"):

        response.headers["Cache-Control"] = "no-store"

    return response


@app.errorhandler(413)
def request_too_large(error):

    return jsonify({
        "success": False,
        "error": "Request is too large."
    }), 413


if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", 5000)),
        debug=False
    )
