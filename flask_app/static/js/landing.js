/* ============================================================================
   landing.js — inline 3-question demo for the landing page.
   Entirely anonymous, client-side only, zero Supabase calls.
   Just marketing. Real questions start after signup.
   ============================================================================ */

(function () {
  const host = document.getElementById("demo-host");
  if (!host) return;                         // no demo on this page, bail

  const demoQuestions = [
    {
      concept: "a1",
      text: "Which number is bigger: <strong>5</strong> or <strong>8</strong>?",
      choices: [
        { id: "a", text: "5" }, { id: "b", text: "8" },
        { id: "c", text: "Same" }, { id: "d", text: "Can't tell" }
      ],
      correct: "b",
      explanation: "Counting from 1 to 10, <strong>8</strong> comes after <strong>5</strong>, so 8 is bigger. <em>This builds Number Sense.</em>",
    },
    {
      concept: "a2",
      text: "What is <strong>7 × 8</strong>?",
      choices: [
        { id: "a", text: "54" }, { id: "b", text: "56" },
        { id: "c", text: "63" }, { id: "d", text: "58" }
      ],
      correct: "b",
      explanation: "7 × 7 = 49. One more 7 gives you <strong>49 + 7 = 56</strong>. <em>This builds Basic Operations.</em>",
    },
    {
      concept: "a3",
      text: "What is <strong>-3 + 5</strong>?",
      choices: [
        { id: "a", text: "-8" }, { id: "b", text: "-2" },
        { id: "c", text: "2" }, { id: "d", text: "8" }
      ],
      correct: "c",
      explanation: "Start at -3 on a number line, move 5 to the right: -3 → -2 → -1 → 0 → 1 → <strong>2</strong>. <em>This builds Integer Operations.</em>",
    },
  ];

  let index = 0;
  let correct = 0;

  function render() {
    const q = demoQuestions[index];
    host.innerHTML = `
      <div style="color:var(--text-muted);font-size:.82rem;margin-bottom:var(--space-3);font-weight:600;">
        Question ${index + 1} of ${demoQuestions.length}
      </div>
      <div style="font-size:1.2rem;font-weight:600;margin-bottom:var(--space-4);line-height:1.4;">
        ${q.text}
      </div>
      <div class="question-card__choices">
        ${q.choices.map((c, i) => `
          <button class="choice demo-choice" data-choice="${c.id}">
            <span class="choice__letter">${String.fromCharCode(65 + i)}</span>
            <span>${c.text}</span>
          </button>`).join("")}
      </div>
      <div id="demo-review" style="margin-top:var(--space-4);"></div>
    `;
    host.querySelectorAll(".demo-choice").forEach(btn =>
      btn.onclick = () => submit(btn.dataset.choice));
  }

  function submit(chosen) {
    const q = demoQuestions[index];
    const isCorrect = chosen === q.correct;
    if (isCorrect) correct++;

    document.querySelectorAll(".demo-choice").forEach(btn => {
      btn.disabled = true;
      if (btn.dataset.choice === q.correct) btn.classList.add("choice--correct");
      else if (btn.dataset.choice === chosen) btn.classList.add("choice--wrong");
    });

    const blk = document.getElementById("demo-blk-" + q.concept);
    if (blk) {
      blk.classList.remove("blk--empty");
      if (isCorrect) blk.classList.add("blk--mastered", "anim-pop");
      else blk.classList.add("blk--weak");
    }

    const icon = isCorrect ? "🎉" : "💡";
    const headline = isCorrect ? "Nice — a block lit up!" : "Close — here's why";
    const isLast = index === demoQuestions.length - 1;
    const nextLabel = isLast ? "Create free account to keep going →" : "Next question →";

    document.getElementById("demo-review").innerHTML = `
      <div class="anim-slide-up" style="border-left:4px solid ${isCorrect ? "var(--color-success)" : "var(--accent)"};
           background:${isCorrect ? "#ecfdf5" : "#fff7ed"};padding:var(--space-4);
           border-radius:var(--radius-md);">
        <div style="font-weight:700;margin-bottom:4px;">${icon} ${headline}</div>
        <div style="color:var(--text-secondary);">${q.explanation}</div>
      </div>
      <div style="text-align:center;margin-top:var(--space-4);">
        <button class="btn btn--primary" id="demo-next">${nextLabel}</button>
      </div>
    `;

    document.getElementById("demo-next").onclick = () => {
      index++;
      if (index < demoQuestions.length) render();
      else window.location.href = window.SIGNUP_URL || "/auth/signup";
    };
  }

  // Smooth-scroll for in-page anchors
  document.querySelectorAll("[data-scroll]").forEach(el => {
    el.addEventListener("click", e => {
      e.preventDefault();
      const tgt = document.getElementById(el.dataset.scroll);
      if (tgt) tgt.scrollIntoView({ behavior: "smooth", block: "start" });
    });
  });

  render();
})();
