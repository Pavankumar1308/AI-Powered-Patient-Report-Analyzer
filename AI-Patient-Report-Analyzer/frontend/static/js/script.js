/**
 * script.js
 * Handles frontend interactivity for the AI-Powered Patient Report Analyzer.
 * Sends report text to the Flask backend (/api/analyze) and renders the
 * structured NLP/NER results returned by the server.
 */

const analyzeBtn = document.getElementById("analyzeBtn");
const reportInput = document.getElementById("reportInput");
const loading = document.getElementById("loading");
const results = document.getElementById("results");
const summaryText = document.getElementById("summaryText");
const labTableBody = document.querySelector("#labTable tbody");
const keywordList = document.getElementById("keywordList");
const entityList = document.getElementById("entityList");

analyzeBtn.addEventListener("click", async () => {
  const text = reportInput.value.trim();

  if (!text) {
    alert("Please paste a patient report before analyzing.");
    return;
  }

  results.classList.add("hidden");
  loading.classList.remove("hidden");

  try {
    const response = await fetch("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ report_text: text }),
    });

    if (!response.ok) {
      const err = await response.json();
      throw new Error(err.error || "Something went wrong.");
    }

    const data = await response.json();
    renderResults(data);
  } catch (err) {
    alert("Error analyzing report: " + err.message);
  } finally {
    loading.classList.add("hidden");
  }
});

function renderResults(data) {
  summaryText.textContent = data.summary;

  // Lab values table
  labTableBody.innerHTML = "";
  if (data.lab_values.length === 0) {
    labTableBody.innerHTML = "<tr><td colspan='4'>No lab parameters detected.</td></tr>";
  } else {
    data.lab_values.forEach((item) => {
      const row = document.createElement("tr");
      row.innerHTML = `
        <td>${item.parameter}</td>
        <td>${item.value} ${item.unit}</td>
        <td>${item.normal_range}</td>
        <td class="status-${item.status}">${item.status}</td>
      `;
      labTableBody.appendChild(row);
    });
  }

  // Keyword findings
  keywordList.innerHTML = "";
  if (data.keyword_findings.length === 0) {
    keywordList.innerHTML = "<li>No critical clinical keywords detected.</li>";
  } else {
    data.keyword_findings.forEach((kw) => {
      const li = document.createElement("li");
      li.textContent = kw;
      keywordList.appendChild(li);
    });
  }

  // Generic entities (NER)
  entityList.innerHTML = "";
  if (data.generic_entities.length === 0) {
    entityList.innerHTML = "<li>No additional entities detected (or spaCy model not installed).</li>";
  } else {
    data.generic_entities.forEach((ent) => {
      const li = document.createElement("li");
      li.textContent = `${ent.text} (${ent.label})`;
      entityList.appendChild(li);
    });
  }

  results.classList.remove("hidden");
}
