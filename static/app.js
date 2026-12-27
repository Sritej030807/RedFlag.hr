const SAMPLES = {
  fake: {
    email: "hr.infosys.jobs@gmail.com",
    text: `Congratulations! You have been selected with NO INTERVIEW for a Remote Software Intern role.
Earn ₹15,000 per week working just 2 hours a day.
Pay ₹999 registration fee within 2 hours to confirm your seat.
Apply here: https://infosys-careers-portal.xyz/join
Contact HR on WhatsApp to claim your offer letter.`,
  },
  subtle: {
    email: "talent.rapidhire@gmail.com",
    text: `Hi there,
We saw your profile and shortlisted you for our Summer Tech Internship.
Please fill out your onboarding form right away: http://bit.ly/fast-intern-form
Looking forward to speaking soon,
Recruitment Team`,
  },
  real: {
    email: "priya@acme-software.com",
    text: `Hi Sritej,
Thank you for applying to the Software Engineering Internship at Acme Software.
We would like to invite you to a 45-minute technical interview next Tuesday via Google Meet.
Role details: https://careers.acme-software.com/internships
Best regards,
Priya, University Recruiting`,
  },
};

const form = document.getElementById("offer-form");
const senderInput = document.getElementById("sender-email");
const offerInput = document.getElementById("offer-text");
const analyzeBtn = document.getElementById("analyze-btn");
const clearBtn = document.getElementById("clear-btn");
const errorBox = document.getElementById("error-box");

const resultsSection = document.getElementById("results-section");
const verdictLabel = document.getElementById("verdict-label");
const scoreNumber = document.getElementById("score-number");
const scoreBarTrack = document.getElementById("score-bar-track");
const scoreBarFill = document.getElementById("score-bar-fill");
const flagCount = document.getElementById("flag-count");
const highlightedPreview = document.getElementById("highlighted-preview");
const flagsList = document.getElementById("flags-list");
const linksSection = document.getElementById("links-section");
const linksList = document.getElementById("links-list");
const nextStepsList = document.getElementById("next-steps-list");
const uploadZone = document.getElementById("upload-zone");
const screenshotInput = document.getElementById("screenshot-input");
const screenshotPreview = document.getElementById("screenshot-preview");
const ocrStatus = document.getElementById("ocr-status");
let currentPreviewUrl = null;
const domainChecksSection = document.getElementById("domain-checks-section");
const domainChecksList = document.getElementById("domain-checks-list");
const replySection = document.getElementById("reply-section");
const replyText = document.getElementById("reply-text");
const copyReplyBtn = document.getElementById("copy-reply-btn");
const scoreBreakdown = document.getElementById("score-breakdown");
const reportAgentSection = document.getElementById("report-agent-section");
const generateReportBtn = document.getElementById("generate-report-btn");
const reportStatus = document.getElementById("report-status");
const reportOutput = document.getElementById("report-output");
const reportMeta = document.getElementById("report-meta");
const mailtoLink = document.getElementById("mailto-link");
const downloadDossierBtn = document.getElementById("download-dossier-btn");
const copyCyberBtn = document.getElementById("copy-cyber-btn");
const cyberPreview = document.getElementById("cyber-preview");
let currentReport = null;
let lastScannedPayload = { text: "", sender_email: "" };

function loadSample(key) {
    const sample = SAMPLES[key];
    senderInput.value = sample.email;
    offerInput.value = sample.text;
    errorBox.hidden = true;
}

document.getElementById("sample-fake").addEventListener("click", () => loadSample("fake"));
document.getElementById("sample-subtle").addEventListener("click", () => loadSample("subtle"));
document.getElementById("sample-real").addEventListener("click", () => loadSample("real"));

// 4. Wire up the Clear button
clearBtn.addEventListener("click", () => {
  senderInput.value = "";
  offerInput.value = "";
  errorBox.hidden = true;
  resultsSection.hidden = true;
  offerInput.focus();
  screenshotInput.value = "";
  screenshotPreview.hidden = true;
  ocrStatus.hidden = true;
  reportOutput.hidden = true;
  reportStatus.hidden = true;
  currentReport = null;
  if (currentPreviewUrl) {
    URL.revokeObjectURL(currentPreviewUrl);
    currentPreviewUrl = null;
  }
});

// 5. Handle form submit -> send POST request to our Python backend
form.addEventListener("submit", async (event) => {
  event.preventDefault(); // stop the browser from reloading the whole page

  const text = offerInput.value.trim();
  const sender_email = senderInput.value.trim();

  if (!text) {
    showError("Please paste an offer message first.");
    return;
  }

  errorBox.hidden = true;
  analyzeBtn.disabled = true;
  analyzeBtn.textContent = "Scanning...";

  try {
    const response = await fetch("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, sender_email }),
    });

    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.detail || `Server error (${response.status})`);
    }

    renderResults(text, data);
  } catch (err) {
    showError(`Could not analyze offer: ${err.message}`);
  } finally {
    analyzeBtn.disabled = false;
    analyzeBtn.textContent = "Scan for Red Flags";
  }
});

function showError(message) {
  errorBox.textContent = message;
  errorBox.hidden = false;
}

// 6. Safely highlight matched clues inside the original message (no raw HTML injection!)
function renderHighlightedMessage(originalText, redFlags) {
  highlightedPreview.textContent = "";

  const lowerText = originalText.toLowerCase();
  const ranges = [];

  for (const flag of redFlags) {
    if (!flag.match) continue;
    const index = lowerText.indexOf(flag.match.toLowerCase());
    if (index !== -1) {
      ranges.push({
        start: index,
        end: index + flag.match.length,
        severity: flag.severity,
        title: flag.title,
      });
    }
  }

  // Sort left-to-right and skip overlapping matches so text is never duplicated
  ranges.sort((a, b) => a.start - b.start);

  let cursor = 0;
  for (const range of ranges) {
    if (range.start < cursor) continue;

    if (range.start > cursor) {
      highlightedPreview.appendChild(
        document.createTextNode(originalText.slice(cursor, range.start))
      );
    }

    const mark = document.createElement("mark");
    mark.className = `clue is-${range.severity}`;
    mark.title = range.title;
    mark.textContent = originalText.slice(range.start, range.end);
    highlightedPreview.appendChild(mark);

    cursor = range.end;
  }

  if (cursor < originalText.length) {
    highlightedPreview.appendChild(document.createTextNode(originalText.slice(cursor)));
  }
}

// 7. Render the full risk report on screen
function renderResults(originalText, data) {
  // Set color theme class based on verdict
  resultsSection.classList.remove("is-low", "is-medium", "is-high");
  if (data.verdict === "High Risk") {
    resultsSection.classList.add("is-high");
  } else if (data.verdict === "Suspicious") {
    resultsSection.classList.add("is-medium");
  } else {
    resultsSection.classList.add("is-low");
  }

  verdictLabel.textContent = data.verdict;
  scoreNumber.textContent = data.score;
  scoreBarTrack.setAttribute("aria-valuenow", String(data.score));

  // Reset width briefly so the bar smoothly animates every time you scan
  scoreBarFill.style.width = "0%";
  requestAnimationFrame(() => {
    requestAnimationFrame(() => {
      scoreBarFill.style.width = `${data.score}%`;
    });
  });

  const count = data.red_flags.length;
  flagCount.textContent =
    count === 0
      ? "0 red flags detected in this message."
      : `${count} red flag${count === 1 ? "" : "s"} detected.`;
    // Show hybrid ML vs Rule score breakdown
  const mlScore = data.ml_score ?? 0;
  const ruleScore = data.rule_score ?? data.score;
  scoreBreakdown.textContent =
    `Hybrid score — ML model (17,880 real postings): ${mlScore}/100 · Security rules: ${ruleScore}/100`;

  // Remember the latest scanned offer so the Reporting Agent can use it
  lastScannedPayload = {
    text: originalText,
    sender_email: senderInput.value.trim(),
  };

  // Show Reporting Agent only for Suspicious / High Risk offers
  reportOutput.hidden = true;
  reportStatus.hidden = true;
  currentReport = null;
  reportAgentSection.hidden = data.score < 25;
  // Highlighted message preview
  renderHighlightedMessage(originalText, data.red_flags);

  // Red flags list
  flagsList.textContent = "";
  if (count === 0) {
    const empty = document.createElement("li");
    empty.className = "empty-state";
    empty.textContent = "No common scam signals triggered. Still verify the company before sharing personal info.";
    flagsList.appendChild(empty);
  } else {
    for (const flag of data.red_flags) {
      const li = document.createElement("li");
      li.className = "flag-item";

      const top = document.createElement("div");
      top.className = "flag-item-top";

      const title = document.createElement("span");
      title.className = "flag-title";
      title.textContent = flag.title;

      const points = document.createElement("span");
      points.className = `flag-points is-${flag.severity}`;
      points.textContent = `+${flag.points} pts`;

      top.appendChild(title);
      top.appendChild(points);

      const match = document.createElement("code");
      match.className = "flag-match";
      match.textContent = flag.match;

      const reason = document.createElement("p");
      reason.className = "flag-reason";
      reason.textContent = flag.reason;

      li.appendChild(top);
      li.appendChild(match);
      li.appendChild(reason);
      flagsList.appendChild(li);
    }
  }

  // Links found (shown as plain text—never clickable—so users stay safe!)
  linksList.textContent = "";
  if (data.links_found && data.links_found.length > 0) {
    for (const link of data.links_found) {
      const li = document.createElement("li");
      li.textContent = link;
      linksList.appendChild(li);
    }
    linksSection.hidden = false;
  } else {
    linksSection.hidden = true;
  }

  // Next steps checklist
  nextStepsList.textContent = "";
  for (const step of data.next_steps) {
    const li = document.createElement("li");
    li.textContent = step;
    nextStepsList.appendChild(li);
  }
    // Live RDAP domain age badges
  domainChecksList.textContent = "";
  if (data.domain_checks && data.domain_checks.length > 0) {
    for (const check of data.domain_checks) {
      const li = document.createElement("li");
      let statusClass = "is-established";
      if (check.age_days < 30) {
        statusClass = "is-new";
      } else if (check.age_days < 180) {
        statusClass = "is-young";
      }
      li.className = `domain-check-item ${statusClass}`;

      const nameSpan = document.createElement("strong");
      nameSpan.textContent = check.domain;

      const ageSpan = document.createElement("span");
      ageSpan.textContent = `${formatAge(check.age_days)} (created ${check.created})`;

      li.appendChild(nameSpan);
      li.appendChild(ageSpan);
      domainChecksList.appendChild(li);
    }
    domainChecksSection.hidden = false;
  } else {
    domainChecksSection.hidden = true;
  }

  // Safe verification reply (shown only for Suspicious / High Risk offers)
  if (data.score >= 25) {
    replyText.textContent = buildSafeReply(data);
    copyReplyBtn.textContent = "Copy reply";
    copyReplyBtn.classList.remove("is-copied");
    replySection.hidden = false;
  } else {
    replySection.hidden = true;
  }
  resultsSection.hidden = false;
  resultsSection.scrollIntoView({ behavior: "smooth", block: "start" });
}
// 8. Screenshot upload + drag-and-drop -> read text with Tesseract.js
async function handleScreenshotFile(file) {
  if (!file) return;

  if (!file.type.startsWith("image/")) {
    ocrStatus.textContent = "Please upload an image file (PNG, JPG, or WebP).";
    ocrStatus.className = "ocr-status is-error";
    ocrStatus.hidden = false;
    return;
  }

  // Show instant thumbnail preview (and clean up any previous preview URL)
  if (currentPreviewUrl) {
    URL.revokeObjectURL(currentPreviewUrl);
  }
  currentPreviewUrl = URL.createObjectURL(file);
  screenshotPreview.src = currentPreviewUrl;
  screenshotPreview.hidden = false;

  ocrStatus.textContent = "Loading text reader (first time takes a few seconds)...";
  ocrStatus.className = "ocr-status";
  ocrStatus.hidden = false;
  analyzeBtn.disabled = true;

  try {
    const result = await Tesseract.recognize(file, "eng", {
      logger: (info) => {
        if (info.status === "recognizing text") {
          const pct = Math.round(info.progress * 100);
          ocrStatus.textContent = `Reading text from screenshot... ${pct}%`;
        }
      },
    });

    const extractedText = result.data.text.trim();
    if (!extractedText) {
      ocrStatus.textContent = "No readable text found. Try a clearer, brighter screenshot.";
      ocrStatus.className = "ocr-status is-error";
      return;
    }

    offerInput.value = extractedText;
    ocrStatus.textContent = "Text extracted! Scanning automatically — you can edit any typos below.";
    ocrStatus.className = "ocr-status is-ok";
    form.requestSubmit(); // reuses your exact existing /api/analyze logic!
  } catch (err) {
    ocrStatus.textContent = `Could not read image: ${err.message}`;
    ocrStatus.className = "ocr-status is-error";
  } finally {
    analyzeBtn.disabled = false;
  }
}

// File picker change
screenshotInput.addEventListener("change", (event) => {
  handleScreenshotFile(event.target.files[0]);
});

// Drag & drop support
uploadZone.addEventListener("dragover", (event) => {
  event.preventDefault(); // required so the browser lets you drop a file here
  uploadZone.classList.add("is-dragging");
});

uploadZone.addEventListener("dragleave", () => {
  uploadZone.classList.remove("is-dragging");
});

uploadZone.addEventListener("drop", (event) => {
  event.preventDefault();
  uploadZone.classList.remove("is-dragging");
  handleScreenshotFile(event.dataTransfer.files[0]);
});
// Turn raw days (e.g. 10694) into human text (e.g. "29 years old")
function formatAge(days) {
  if (days >= 365) {
    const years = Math.floor(days / 365);
    return `${years} year${years === 1 ? "" : "s"} old`;
  }
  if (days >= 30) {
    const months = Math.floor(days / 30);
    return `${months} month${months === 1 ? "" : "s"} old`;
  }
  return `${days} day${days === 1 ? "" : "s"} old`;
}

// Build a polite, context-aware verification reply based on what triggered
function buildSafeReply(data) {
  const titles = data.red_flags.map((f) => f.title.toLowerCase());
  const lines = [
    "Hi,",
    "",
    "Thank you for reaching out regarding this opportunity. Before I proceed or share any personal details, could you please confirm the following?",
    "",
    "1. Please send the role details from an official company email address.",
    "2. Share the direct link to this opening on your company's official Careers page.",
  ];

  if (titles.some((t) => t.includes("fee") || t.includes("payment"))) {
    lines.push("3. Confirm that there is no registration, training, or deposit fee required.");
  }
  if (titles.some((t) => t.includes("sensitive"))) {
    lines.push("• I am unable to share OTPs, banking details, or ID copies prior to a verified interview.");
  }

  lines.push("", "Thank you for understanding!");
  return lines.join("\n");
}

// Real Clipboard API copy button!
copyReplyBtn.addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(replyText.textContent);
    copyReplyBtn.textContent = "Copied!";
    copyReplyBtn.classList.add("is-copied");
    setTimeout(() => {
      copyReplyBtn.textContent = "Copy reply";
      copyReplyBtn.classList.remove("is-copied");
    }, 2000);
  } catch (err) {
    copyReplyBtn.textContent = "Select & Ctrl+C";
  }
});
// 9. Automated Scam-Reporting Agent (calls POST /api/report)
generateReportBtn.addEventListener("click", async () => {
  if (!lastScannedPayload.text) return;

  generateReportBtn.disabled = true;
  generateReportBtn.textContent = "Generating...";
  reportStatus.hidden = true;

  try {
    const response = await fetch("/api/report", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(lastScannedPayload),
    });
    const report = await response.json();
    if (!response.ok) {
      throw new Error(report.detail || `Server error (${response.status})`);
    }

    currentReport = report;
    reportMeta.textContent = `Report ID: ${report.report_id} · Generated: ${report.generated_at} · Review before submitting`;

    // Safety check: only assign href if it's truly a mailto: link
    if (report.mailto_url && report.mailto_url.startsWith("mailto:")) {
      mailtoLink.href = report.mailto_url;
    }

    cyberPreview.textContent = report.cybercrime_summary;
    copyCyberBtn.textContent = "Copy Cybercrime Summary";
    copyCyberBtn.classList.remove("is-copied");
    reportOutput.hidden = false;
    reportStatus.textContent = "Evidence dossier ready! Review every detail before filing or emailing.";
    reportStatus.className = "ocr-status is-ok";
    reportStatus.hidden = false;
  } catch (err) {
    reportStatus.textContent = `Could not generate report: ${err.message}`;
    reportStatus.className = "ocr-status is-error";
    reportStatus.hidden = false;
  } finally {
    generateReportBtn.disabled = false;
    generateReportBtn.textContent = "Generate Report Dossier";
  }
});

// Download the complete dossier as a .txt file using Blob + temporary link
downloadDossierBtn.addEventListener("click", () => {
  if (!currentReport) return;
  const blob = new Blob([currentReport.full_dossier_text], { type: "text/plain;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `${currentReport.report_id}-evidence.txt`;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
});

// Copy Cybercrime Complaint Summary
copyCyberBtn.addEventListener("click", async () => {
  if (!currentReport) return;
  try {
    await navigator.clipboard.writeText(currentReport.cybercrime_summary);
    copyCyberBtn.textContent = "Copied!";
    copyCyberBtn.classList.add("is-copied");
    setTimeout(() => {
      copyCyberBtn.textContent = "Copy Cybercrime Summary";
      copyCyberBtn.classList.remove("is-copied");
    }, 2000);
  } catch (err) {
    copyCyberBtn.textContent = "Select & Ctrl+C";
  }
});