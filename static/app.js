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

  resultsSection.hidden = false;
  resultsSection.scrollIntoView({ behavior: "smooth", block: "start" });
}