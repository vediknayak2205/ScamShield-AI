
const $ = id => document.getElementById(id);

const form = $("analysisForm");
const input = $("messageInput");

let analyzing = false;
let metricsLoaded = false;
let metricsLoading = false;
let scoreAnimation = null;


/* DARK MODE */

function applyTheme(theme) {

    document.documentElement.dataset.theme = theme;

    $("themeLabel").textContent =
        theme === "dark" ? "Light Mode" : "Dark Mode";

    try {

        localStorage.setItem("scamshield-theme", theme);

    } catch (error) {
        // Continue without theme storage.
    }

}

let savedTheme = "light";

try {

    savedTheme =
        localStorage.getItem("scamshield-theme") || "light";

} catch (error) {
    // Use default theme.
}

applyTheme(
    savedTheme === "dark" ? "dark" : "light"
);

$("themeToggle").addEventListener("click", () => {

    const current =
        document.documentElement.dataset.theme;

    applyTheme(
        current === "dark" ? "light" : "dark"
    );

});


/* HELPER FUNCTIONS */

function setText(id, value) {

    $(id).textContent = value ?? "—";

}

function showStatus(message, type = "info") {

    const status = $("statusMessage");

    status.textContent = message;
    status.className = `status-message ${type}`;
    status.hidden = false;

}

function clearStatus() {

    $("statusMessage").hidden = true;
    $("statusMessage").textContent = "";

}

function clampScore(value) {

    return Math.max(
        0,
        Math.min(100, Number(value) || 0)
    );

}

function percentage(value) {

    if (typeof value !== "number") {
        return "—";
    }

    return `${(value * 100).toFixed(2)}%`;

}

function updateCounter() {

    setText(
        "charCount",
        `${input.value.length.toLocaleString()} / 10,000 characters`
    );

}


/* RESET RESULT */

function resetResult() {

    if (scoreAnimation !== null) {

        cancelAnimationFrame(scoreAnimation);

        scoreAnimation = null;

    }

    $("emptyState").hidden = false;

    $("resultSection").hidden = true;

    $("detailsSection").hidden = true;

    $("scoreBar").style.width = "0%";

    $("scoreRing").style.setProperty(
        "--score",
        "0%"
    );

}


/* SAMPLE MESSAGES */

const sampleMessages = {

    prize:
        "Congratulations! You have won a cash prize of Rs. 50000. Pay a registration fee to claim your prize.",

    bank:
        "Urgent! Your bank account will be blocked. Verify your account immediately and share your OTP.",

    job:
        "Congratulations! You are selected for a guaranteed job. Pay the interview fee to receive your offer letter.",

    normal:
        "Hi, our meeting is scheduled for tomorrow at 10 AM. Please bring your project documents."

};

document.querySelectorAll("[data-sample]").forEach(button => {

    button.addEventListener("click", () => {

        if (analyzing) return;

        input.value =
            sampleMessages[button.dataset.sample] || "";

        updateCounter();

        resetResult();

        clearStatus();

        input.focus();

    });

});


input.addEventListener("input", () => {

    updateCounter();

    resetResult();

    clearStatus();

});


$("clearButton").addEventListener("click", () => {

    if (analyzing) return;

    input.value = "";

    updateCounter();

    resetResult();

    clearStatus();

    input.focus();

});


/* ANIMATED SPAM SCORE */

function animateScore(value) {

    const target = clampScore(value);

    const ring = $("scoreRing");

    const bar = $("scoreBar");

    if (scoreAnimation !== null) {
        cancelAnimationFrame(scoreAnimation);
    }

    function draw(score) {

        setText(
            "spamScore",
            `${score.toFixed(1)}%`
        );

        ring.style.setProperty(
            "--score",
            `${score}%`
        );

        bar.style.width = `${score}%`;

    }

    const reducedMotion = window.matchMedia(
        "(prefers-reduced-motion: reduce)"
    ).matches;

    if (reducedMotion) {

        draw(target);

        return;

    }

    const start = performance.now();

    function update(now) {

        const progress = Math.min(
            (now - start) / 900,
            1
        );

        const eased =
            1 - Math.pow(1 - progress, 3);

        draw(target * eased);

        if (progress < 1) {

            scoreAnimation =
                requestAnimationFrame(update);

        } else {

            scoreAnimation = null;

            draw(target);

        }

    }

    scoreAnimation =
        requestAnimationFrame(update);

}


/* SAFETY INDICATORS */

function renderIndicators(indicators) {

    const container = $("indicatorList");

    container.replaceChildren();

    if (!Array.isArray(indicators) || !indicators.length) {

        const text = document.createElement("p");

        text.className = "empty-text";

        text.textContent =
            "No predefined safety indicators detected. "
            + "This does not guarantee the message is safe.";

        container.appendChild(text);

        return;

    }

    indicators.forEach(indicator => {

        if (!indicator || typeof indicator !== "object") {
            return;
        }

        const item = document.createElement("div");

        item.className = "indicator-item";

        const title = document.createElement("h3");

        title.textContent = indicator.title;

        const advice = document.createElement("p");

        advice.textContent = indicator.advice;

        item.append(title, advice);

        container.appendChild(item);

    });

}


/* RECOMMENDATIONS */

function renderRecommendations(recommendations) {

    const container = $("recommendationList");

    container.replaceChildren();

    if (!Array.isArray(recommendations)) {
        return;
    }

    recommendations.forEach(text => {

        if (typeof text !== "string") return;

        const item = document.createElement("div");

        item.className = "recommendation-item";

        item.textContent = text;

        container.appendChild(item);

    });

}


/* DISPLAY ANALYSIS */

function renderAnalysis(data) {

    $("emptyState").hidden = true;

    $("resultSection").hidden = false;

    $("detailsSection").hidden = false;

    let risk = "low";
    let symbol = "✓";

    if (data.classification === "Potential Spam") {

        risk = "high";
        symbol = "!";

    } else if (
        data.classification === "Needs Verification"
    ) {

        risk = "caution";
        symbol = "!";

    }

    $("resultSection").dataset.risk = risk;

    setText("resultIcon", symbol);

    setText("classification", data.classification);

    setText("riskLevel", data.risk_level);

    setText("explanation", data.explanation);

    setText("modelName", data.model_name);

    setText("modelPrediction", data.model_prediction);

    setText("wordCount", data.word_count);

    setText(
        "analysisDisclaimer",
        data.disclaimer
    );

    animateScore(data.spam_score);

    renderIndicators(data.indicators);

    renderRecommendations(
        data.recommendations
    );

}


/* ANALYSIS API REQUEST */

form.addEventListener("submit", async event => {

    event.preventDefault();

    if (analyzing) return;

    const message = input.value.trim();

    if (message.length < 5) {

        showStatus(
            "Please enter at least 5 characters.",
            "error"
        );

        return;

    }

    if (message.length > 10000) {

        showStatus(
            "Message is too long.",
            "error"
        );

        return;

    }

    analyzing = true;

    resetResult();

    $("analyzeButton").disabled = true;

    $("clearButton").disabled = true;

    input.disabled = true;

    document.querySelectorAll(
        "[data-sample]"
    ).forEach(button => {

        button.disabled = true;

    });

    $("buttonLoader").hidden = false;

    setText(
        "buttonText",
        "Analyzing Message..."
    );

    showStatus(
        "Running machine learning prediction and safety checks..."
    );

    try {

        const response = await fetch("/api/analyze", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                message: message
            })

        });

        const result =
            await response.json().catch(() => null);

        if (
            !response.ok ||
            !result?.success ||
            !result.analysis
        ) {

            throw new Error(
                result?.error ||
                "The server could not analyze the message."
            );

        }

        renderAnalysis(result.analysis);

        showStatus(
            "Message analysis completed.",
            "success"
        );

        if (window.innerWidth <= 850) {

            $("resultSection").scrollIntoView({
                behavior: "smooth",
                block: "start"
            });

        }

    } catch (error) {

        showStatus(
            error.message ||
            "Unable to complete the analysis.",
            "error"
        );

    } finally {

        analyzing = false;

        input.disabled = false;

        $("clearButton").disabled = false;

        $("analyzeButton").disabled = false;

        $("buttonLoader").hidden = true;

        document.querySelectorAll(
            "[data-sample]"
        ).forEach(button => {

            button.disabled = false;

        });

        setText(
            "buttonText",
            "Analyze Message"
        );

    }

});


/* MODEL COMPARISON TABLE */

function renderComparison(metrics) {

    const table = $("modelComparison");

    const chart = $("modelChart");

    table.replaceChildren();

    chart.replaceChildren();

    const models = metrics.validation_results || {};

    Object.entries(models).forEach(([name, model]) => {

        const row = document.createElement("tr");

        if (name === metrics.best_model) {

            row.className = "selected-model";

        }

        const values = [

            name,

            percentage(model.accuracy),

            percentage(model.precision),

            percentage(model.recall),

            percentage(model.f1_score)

        ];

        values.forEach(value => {

            const cell = document.createElement("td");

            cell.textContent = value;

            row.appendChild(cell);

        });

        table.appendChild(row);


        /* Horizontal F1-score chart */

        const item = document.createElement("div");

        const label = document.createElement("div");

        label.className = "chart-label";

        const nameText = document.createElement("span");

        nameText.textContent = `${name} · F1-score`;

        const valueText = document.createElement("strong");

        valueText.textContent =
            percentage(model.f1_score);

        label.append(nameText, valueText);

        const track = document.createElement("div");

        track.className = "chart-track";

        const fill = document.createElement("div");

        fill.className = "chart-fill";

        if (name === metrics.best_model) {

            fill.classList.add("best");

        }

        fill.style.width =
            `${clampScore(model.f1_score * 100)}%`;

        track.appendChild(fill);

        item.append(label, track);

        chart.appendChild(item);

    });

}


/* DISPLAY PERFORMANCE DATA */

function renderMetrics(metrics) {

    setText("bestModel", metrics.best_model);

    setText("selectionMetric", metrics.selection_metric);

    setText(
        "totalMessages",
        Number(metrics.total_messages).toLocaleString()
    );

    setText(
        "legitimateMessages",
        Number(metrics.legitimate_messages).toLocaleString()
    );

    setText(
        "spamMessages",
        Number(metrics.spam_messages).toLocaleString()
    );

    setText(
        "testSamples",
        Number(metrics.testing_samples).toLocaleString()
    );

    const test = metrics.test_metrics || {};

    setText(
        "testAccuracy",
        percentage(test.accuracy)
    );

    setText(
        "testPrecision",
        percentage(test.precision)
    );

    setText(
        "testRecall",
        percentage(test.recall)
    );

    setText(
        "testF1",
        percentage(test.f1_score)
    );

    setText(
        "testAUC",
        percentage(test.roc_auc)
    );

    setText(
        "testAP",
        percentage(test.average_precision)
    );

    const matrix = test.confusion_matrix;

    setText(
        "trueNegative",
        matrix?.[0]?.[0]
    );

    setText(
        "falsePositive",
        matrix?.[0]?.[1]
    );

    setText(
        "falseNegative",
        matrix?.[1]?.[0]
    );

    setText(
        "truePositive",
        matrix?.[1]?.[1]
    );

    renderComparison(metrics);

    $("metricsContent").hidden = false;

}


/* PERFORMANCE API REQUEST */

async function loadMetrics() {

    if (metricsLoaded || metricsLoading) return;

    metricsLoading = true;

    const status = $("metricsStatus");

    status.hidden = false;

    status.className = "status-message";

    status.textContent =
        "Loading actual model performance data...";

    try {

        const response = await fetch("/api/metrics");

        const result =
            await response.json().catch(() => null);

        if (
            !response.ok ||
            !result?.success ||
            !result.metrics
        ) {

            throw new Error(
                result?.error ||
                "Model performance data unavailable."
            );

        }

        renderMetrics(result.metrics);

        metricsLoaded = true;

        status.hidden = true;

    } catch (error) {

        status.className =
            "status-message error";

        status.textContent = error.message;

    } finally {

        metricsLoading = false;

    }

}


/* PAGE NAVIGATION */

document.querySelectorAll("[data-view]").forEach(button => {

    button.addEventListener("click", () => {

        const selected = button.dataset.view;

        document.querySelectorAll(
            "[data-view]"
        ).forEach(item => {

            const active =
                item.dataset.view === selected;

            item.classList.toggle(
                "active",
                active
            );

            item.setAttribute(
                "aria-current",
                active ? "page" : "false"
            );

        });

        document.querySelectorAll(
            ".view-section"
        ).forEach(section => {

            section.hidden =
                section.id !== `view-${selected}`;

        });

        if (selected === "performance") {

            loadMetrics();

        }

        window.scrollTo({
            top: 0,
            behavior: "smooth"
        });

    });

});

updateCounter();
