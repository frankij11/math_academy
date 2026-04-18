/* ============================================================================
   question.js — orchestrates the practice page.

   Flow:
     1. loadNext() -> GET /app/practice/:sid/next -> render question card
     2. user clicks a choice -> POST /app/practice/:sid/submit
     3. render review (correct/wrong + explanation) + show "Next question" button
     4. click next -> back to step 1
   ============================================================================ */

(function () {
  const studentId = window.STUDENT_ID;
  const qHost = document.getElementById("question-host");
  const rHost = document.getElementById("review-host");
  const nextBtn = document.getElementById("next-btn");

  let currentQuestion = null;
  let hintShown = false;

  // ---------- Rendering ----------

  function renderQuestion(q) {
    hintShown = false;
    const choicesHtml = q.choices.map((c, i) => `
      <button class="choice" data-choice="${c.choice_id}">
        <span class="choice__letter">${String.fromCharCode(65 + i)}</span>
        <span>${escapeHtml(c.text)}</span>
      </button>
    `).join("");

    const hintHtml = q.hint ? `
      <div style="margin-top:var(--space-4); text-align:center;">
        <button id="hint-btn" class="btn btn--ghost btn--sm">Show a hint</button>
        <div id="hint-text" style="display:none; margin-top:var(--space-3); padding:var(--space-3);
             background:var(--bg-brand-soft); border-radius:var(--radius-md);
             color:var(--brand-strong); font-size:0.95rem;">${escapeHtml(q.hint)}</div>
      </div>` : "";

    qHost.innerHTML = `
      <div class="question-card anim-fade-in-scale">
        <div class="question-card__text">${escapeHtml(q.question_text)}</div>
        <div class="question-card__choices">${choicesHtml}</div>
        ${hintHtml}
      </div>
    `;

    qHost.querySelectorAll(".choice").forEach(btn => {
      btn.addEventListener("click", () => submit(btn.dataset.choice, btn));
    });

    const hintBtn = document.getElementById("hint-btn");
    if (hintBtn) {
      hintBtn.addEventListener("click", () => {
        document.getElementById("hint-text").style.display = "block";
        hintBtn.style.display = "none";
        hintShown = true;
      });
    }

    rHost.style.display = "none";
    rHost.innerHTML = "";
    nextBtn.style.display = "none";
  }

  function renderReview(review) {
    // Highlight choices
    qHost.querySelectorAll(".choice").forEach(btn => {
      btn.disabled = true;
      const cid = btn.dataset.choice;
      if (cid === review.correct_answer) btn.classList.add("choice--correct");
      else if (cid === review.chosen_answer) btn.classList.add("choice--wrong");
    });

    const icon = review.is_correct ? "🎉" : "💡";
    const headline = review.is_correct ? "Correct!" : "Let's look at this";
    const animClass = review.is_correct ? "anim-pop" : "anim-shake";

    rHost.innerHTML = `
      <div class="card ${animClass}" style="border-left: 4px solid ${review.is_correct ? 'var(--color-success)' : 'var(--accent)'};">
        <div style="font-size:1.25rem; font-weight:700; margin-bottom:var(--space-2);">
          ${icon} ${headline}
        </div>
        <div style="color:var(--text-secondary); line-height:1.6; white-space:pre-wrap;">
          ${markdownish(review.explanation || "")}
        </div>
      </div>
    `;
    rHost.style.display = "block";
    nextBtn.style.display = "inline-flex";
  }

  function renderError(msg) {
    qHost.innerHTML = `
      <div class="card" style="text-align:center;">
        <p style="color:var(--color-error); margin:0 0 var(--space-3);">⚠️ ${escapeHtml(msg)}</p>
        <button class="btn btn--ghost" onclick="location.reload()">Try again</button>
      </div>
    `;
  }

  // ---------- Paywall ----------

  function renderPaywall(payload) {
    const upgradeUrl = (payload && payload.upgrade_url) || '/pricing';
    const msg = (payload && payload.message) ||
      "You've used your free practice questions.";
    qHost.innerHTML = `
      <div class="card anim-fade-in-scale" style="text-align:center;">
        <div style="font-size:2.5rem;margin-bottom:var(--space-3);">🏗️</div>
        <h3 style="margin:0 0 var(--space-2);">You've built the foundation.</h3>
        <p style="color:var(--text-secondary);max-width:400px;margin:0 auto var(--space-5);">
          ${escapeHtml(msg)}
        </p>
        <a href="${upgradeUrl}" class="btn btn--primary btn--lg">See plans</a>
      </div>
    `;
    rHost.style.display = "none";
    rHost.innerHTML = "";
    nextBtn.style.display = "none";
  }

  function renderQuotaHint(quota) {
    // quota is { used, limit, remaining } — only present for free tier
    if (!quota) return "";
    const remaining = quota.remaining;
    const color = remaining <= 3 ? 'var(--accent)' : 'var(--text-muted)';
    return `
      <div style="text-align:center;margin-top:var(--space-3);
                  color:${color};font-size:.85rem;font-weight:600;">
        ${remaining} free ${remaining === 1 ? 'question' : 'questions'} left
      </div>
    `;
  }

  // ---------- Network ----------

  async function loadNext() {
    qHost.innerHTML = `<div class="card skeleton" style="height: 320px;"></div>`;
    rHost.style.display = "none";
    nextBtn.style.display = "none";
    try {
      const q = await api.get(`/app/practice/${studentId}/next`);
      currentQuestion = q;
      renderQuestion(q);
      // Inject quota hint below the question card if present
      if (q.quota) {
        qHost.insertAdjacentHTML('beforeend', renderQuotaHint(q.quota));
      }
    } catch (e) {
      if (e.status === 402) { renderPaywall(e.payload); return; }
      renderError(e.message);
    }
  }

  async function submit(chosenAnswer, btnEl) {
    if (!currentQuestion) return;
    btnEl.classList.add("anim-pop");
    try {
      const res = await api.post(`/app/practice/${studentId}/submit`, {
        question_id: currentQuestion.question_id,
        chosen_answer: chosenAnswer,
        hint_used: hintShown,
      });
      renderReview(res.review);
      // After the last free question, preemptively switch the Next button
      // to an Upgrade CTA so the user isn't surprised by a paywall.
      if (res.quota && res.quota.limit_reached) {
        nextBtn.textContent = "See plans →";
        nextBtn.onclick = () => { window.location.href = "/pricing"; };
      }
    } catch (e) {
      if (e.status === 402) { renderPaywall(e.payload); return; }
      renderError(e.message);
    }
  }

  // ---------- Helpers ----------

  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, ch => ({
      "&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"
    }[ch]));
  }

  // Very light markdown-ish rendering for explanations (bold + code)
  function markdownish(s) {
    const esc = escapeHtml(s);
    return esc
      .replace(/```([\s\S]*?)```/g, '<pre style="background:var(--bg-muted); padding:var(--space-3); border-radius:var(--radius-md); overflow-x:auto;"><code>$1</code></pre>')
      .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
  }

  // ---------- Wire-up ----------

  nextBtn.addEventListener("click", loadNext);
  loadNext();
})();
