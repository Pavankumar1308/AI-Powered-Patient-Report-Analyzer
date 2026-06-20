"""
AI-Powered Patient Report Analyzer
-----------------------------------
Flask backend that performs NLP-based keyword extraction and Named Entity
Recognition (NER) on patient health reports to identify critical health
indicators, flag abnormal values, and generate preliminary insights.

Tech Stack: Python, Flask, spaCy (NLP/NER), Regex-based clinical pattern
matching, JavaScript (frontend interactivity).

Author: Pavan
"""

from flask import Flask, request, jsonify, render_template
import re
import os

from analyzer import ReportAnalyzer

app = Flask(__name__, template_folder="../frontend/templates",
            static_folder="../frontend/static")

analyzer = ReportAnalyzer()


@app.route("/")
def home():
    """Render the main upload/analyze page."""
    return render_template("index.html")


@app.route("/api/analyze", methods=["POST"])
def analyze_report():
    """
    Accepts patient report text (pasted or uploaded) and returns:
      - extracted medical entities (NER)
      - abnormal value flags
      - keyword-based health indicators
      - a preliminary plain-language insight summary
    """
    data = request.get_json(silent=True) or {}
    report_text = data.get("report_text", "").strip()

    if not report_text:
        return jsonify({"error": "No report text provided."}), 400

    result = analyzer.analyze(report_text)
    return jsonify(result), 200


@app.route("/api/health", methods=["GET"])
def health_check():
    """Simple health check endpoint for deployment monitoring."""
    return jsonify({"status": "ok", "service": "AI Patient Report Analyzer"})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(debug=True, host="0.0.0.0", port=port)
