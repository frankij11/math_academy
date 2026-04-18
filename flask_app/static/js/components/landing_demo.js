/* ============================================================================
   landing_demo.js
   ----------------------------------------------------------------------------
   Three hardcoded sample questions used ONLY on the marketing landing page.
   This is client-side only — answers are NOT tracked, NOT persisted, NOT
   counted against the real 10-question free tier. Its only job is to give
   unauthenticated visitors a taste of the question-answer-review loop.

   The real practice flow (authenticated, tracked in Supabase, rate-limited at
   10 questions on the free tier) lives in components/question.js, served by
   the /app/practice/<student_id>/... routes.
   ============================================================================ */

(function () {
  const demoQuestions = [
    {
      concept: 'a1',
      text: 'Which number is bigger: <strong>5</strong> or <strong>8</strong>?',
      choices: [
        { id: 'a', text: '5' }, { id: 'b', text: '8' },
        { id: 'c', text: 'Same' }, { id: 'd', text: "Can't tell" },
      ],
      correct: 'b',
      explanation: 'Counting from 1 to 10, <strong>8</strong> comes after <strong>5</strong>, so 8 is bigger. <em>This builds Number Sense.</em>',
    },
    {
      concept: 'a2',
      text: 'What is <strong>7 × 8</strong>?',
      choices: [
        { id: 'a', text: '54' }, { id: 'b', text: '56' },
        { id: 'c', text: '63' }, { id: 'd', text: '58' },
      ],
      correct: 'b',
      explanation: '7 × 7 = 49. One more 7 gives you <strong>49 + 7 = 56</strong>. <em>This builds Basic Operations.</em>',
    },
    {
      concept: 'a3',
      text: 'What is <strong>-3 + 5</strong>?',
      choices: [
        { id: 'a', text: '-8' }, { id: 'b', text: '-2' },
        { id: 'c', text: '2' }, { id: 'd', text: '8' },
      ],
      correct: 'c',
      explanation: 'Start at -3 on a number line, move 5 to the right: -3 → -2 → -1 → 0 → 1 → <strong>2</strong>. <em>This builds Integer Operations.</em>',
    },
  ];

  const host = document.getElementById('demo-host');
  if (!host) return; // not on the landing page

  let idx = 0;

  function render() {
    const q = demoQuestions[idx];
    host.innerHTML = `
      <div style="color:var(--text-muted);font-size:.82rem;margin-bottom:var(--space-3);font-weight:600;">
        Sample ${idx + 1} of ${demoQuestions.length}
      </div>
      <div style="font-size:1.2rem;font-weight:600;margin-bottom:var(--space-4);line-height:1.4;">
        ${q.text}
      </div>
      <div class="question-card__choices">
        ${q.choices.map((c, i) => `
          <button class="choice demo-choice" data-choice="${c.id}">
            <span class="choice__letter">${String.fromCharCode(65 + i)}</span>
            <span>${c.text}</span>
          </button>`).join('')}
      </div>
      <div id="demo-review" style="margin-top:var(--space-4);"></div>
    `;
    host.querySelectorAll('.demo-choice').forEach(btn =>
      btn.addEventListener('click', () => submit(btn.dataset.choice))
    );
  }

  function submit(chosen) {
    const q = demoQuestions[idx];
    const isCorrect = chosen === q.correct;

    document.querySelectorAll('.demo-choice').forEach(btn => {
      btn.disabled = true;
      if (btn.dataset.choice === q.correct) btn.classList.add('choice--correct');
      else if (btn.dataset.choice === chosen) btn.classList.add('choice--wrong');
    });

    const blk = document.getElementById('demo-blk-' + q.concept);
    if (blk) {
      blk.classList.remove('blk--empty');
      if (isCorrect) blk.classList.add('blk--mastered', 'anim-pop');
      else blk.classList.add('blk--weak');
    }

    const icon = isCorrect ? '🎉' : '💡';
    const headline = isCorrect ? 'Nice — a block lit up!' : "Close — here's why";
    const nextLabel = idx < demoQuestions.length - 1 ? 'Next sample →' : 'See what this means →';
    const reviewBg = isCorrect ? '#ecfdf5' : '#fff7ed';
    const reviewAccent = isCorrect ? 'var(--color-success)' : 'var(--accent)';

    document.getElementById('demo-review').innerHTML = `
      <div class="anim-slide-up"
           style="border-left:4px solid ${reviewAccent};background:${reviewBg};
                  padding:var(--space-4);border-radius:var(--radius-md);">
        <div style="font-weight:700;margin-bottom:4px;">${icon} ${headline}</div>
        <div style="color:var(--text-secondary);">${q.explanation}</div>
      </div>
      <div style="text-align:center;margin-top:var(--space-4);">
        <button class="btn btn--primary" id="demo-next">${nextLabel}</button>
      </div>
    `;
    document.getElementById('demo-next').addEventListener('click', () => {
      idx++;
      if (idx < demoQuestions.length) render();
      else renderComplete();
    });
  }

  function renderComplete() {
    const lit = document.querySelectorAll('#demo-mini-tower .blk--mastered').length;
    const signupUrl = host.dataset.signupUrl || '/auth/signup';
    host.innerHTML = `
      <div style="text-align:center;padding:var(--space-4) 0;" class="anim-fade-in-scale">
        <div style="font-size:3rem;margin-bottom:var(--space-2);">🏗️</div>
        <h3 style="margin:0 0 var(--space-2);">You laid ${lit} of 3 foundation blocks.</h3>
        <p style="color:var(--text-secondary);max-width:400px;margin:0 auto var(--space-4);">
          Those were samples. Sign up free to get
          <strong>10 real adaptive questions</strong> — and start building
          your kid's actual pyramid.
        </p>
        <div class="row" style="justify-content:center;">
          <a href="${signupUrl}" class="btn btn--primary btn--lg">Create free account</a>
        </div>
        <p style="color:var(--text-muted);font-size:.85rem;margin-top:var(--space-3);">
          Email only · No credit card
        </p>
      </div>
    `;
  }

  render();
})();
