import fs from 'node:fs/promises';
import path from 'node:path';

function renderBlock(block, esc, lockedHrefs) {
  switch (block.type) {
    case 'heading':
      return `<h3>${esc(block.text)}</h3>`;
    case 'formula':
      return `<p class="prep-formula"><code>${esc(block.text)}</code></p>`;
    case 'links': {
      const links = block.items.filter(({ href }) => !lockedHrefs.has(href));
      if (!links.length) return '';
      return `<ul class="prep-materials" aria-label="Class materials">${links.map(({ label, href }) => `<li><a href="${esc(href)}">${esc(label)}</a></li>`).join('')}</ul>`;
    }
    case 'callout':
      return `<aside class="prep-tip"><strong>${esc(block.label)}</strong><p>${esc(block.text)}</p>${block.steps ? `<p class="prep-flow">${block.steps.map((step) => `<span>${esc(step)}</span>`).join(`<b aria-hidden="true">${esc(block.connector)}</b>`)}</p>` : ''}</aside>`;
    default: {
      const label = block.text.match(/^(Worked check|Test yourself|\d+\.|M(?:\d{2}(?:–M\d{2}| DCF)?)[.]) (.+)$/);
      return `<p>${label ? `<strong>${esc(label[1])}</strong> ${esc(label[2])}` : esc(block.text)}</p>`;
    }
  }
}

function questionMarkup(question, esc) {
  const { number, prompt, choices, correct, explanation } = question;
  const letters = 'ABCD';
  return `<article class="prep-question" data-question aria-labelledby="question-${number}">
  <h3 id="question-${number}"><span class="prep-number">${number}.</span> ${esc(prompt)}</h3>
  <div class="prep-choices" role="group" aria-labelledby="question-${number}">${choices.map((choice, i) => `<button type="button" data-choice="${letters[i]}" aria-pressed="false"><span class="prep-letter">${letters[i]}.</span> <span>${esc(choice)}</span></button>`).join('')}</div>
  <div class="prep-feedback" data-feedback aria-live="polite" aria-atomic="true"></div>
  <template data-response="${esc(correct)}"><p><strong data-result-text></strong> Correct answer: <strong>${esc(correct)}. ${esc(choices[letters.indexOf(correct)])}</strong></p><p>${esc(explanation)}</p></template>
</article>`;
}

export async function buildStudyPrep({ root, prep, term, esc, siteAssetVersion, lockedHrefs }) {
  const { notes, practice } = JSON.parse(await fs.readFile(path.join(root, prep.source), 'utf8'));
  const questions = practice.flatMap(({ questions }) => questions);
  for (const [i, question] of questions.entries()) {
    if (question.number !== i + 1 || question.choices.length !== 4 || !/^[A-D]$/.test(question.correct) || !question.explanation.trim()) {
      throw new Error(`Invalid study practice question at position ${i + 1}`);
    }
  }
  const noteSections = notes.map(({ id, title, blocks }) => `<details class="prep-panel" id="${esc(id)}"><summary>${esc(title)}</summary><div class="prep-note-body">${blocks.map((block) => renderBlock(block, esc, lockedHrefs)).filter(Boolean).join('\n')}</div></details>`).join('\n');
  const practiceSections = practice.map(({ title, questions }, i) => `<details class="prep-panel prep-topic"${i === 0 ? ' open' : ''}><summary><span>${esc(title)}</span><small>${questions.length} questions</small></summary><div class="prep-question-list">${questions.map((question) => questionMarkup(question, esc)).join('\n')}</div></details>`).join('\n');
  const page = `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="${esc(prep.summary)}">
  <title>BUS311 · ${esc(prep.title)} · ${esc(term.label)}</title>
  <link rel="icon" href="data:,">
  <link rel="stylesheet" href="../assets/index.css?v=${siteAssetVersion}">
  <link rel="stylesheet" href="prep.css?v=20261206-reset">
  <script defer src="practice.js?v=20261206-reset"></script>
</head>
<body class="prep-page">
  <a class="skip-link" href="#exam-prep-content">Skip to Exam prep</a>
  <header class="prep-header">
    <div class="prep-header-inner">
      <nav aria-label="Breadcrumb"><a href="../">BUS311 course hub</a><span aria-hidden="true"> / </span><span>${esc(prep.title)}</span></nav>
      <p class="eyebrow">${esc(term.label)} · Corporate Finance</p>
      <h1>${esc(prep.title)}</h1>
      <p class="prep-header-summary">${esc(prep.summary)}</p>
      <nav class="prep-jumps" aria-label="Exam prep sections">
        <a href="#sketchnote">Sketchnote</a>
        <a href="#study-notes">Study notes</a>
        <a href="#practice">Practice questions</a>
      </nav>
    </div>
  </header>
  <main id="exam-prep-content" class="prep-shell">
    <section class="prep-section" id="sketchnote" aria-labelledby="sketchnote-title">
      <div class="prep-section-heading"><h2 id="sketchnote-title">The semester at a glance</h2><a href="../${esc(prep.image)}">Open full-size sketchnote</a></div>
      <figure class="prep-sketch"><img src="../${esc(prep.image)}" width="1672" height="941" decoding="async" alt="BUS311 Corporate Finance Fall 2026 sketchnote. An eight-topic summary follows."></figure>
      <details class="prep-panel prep-transcript">
        <summary>Sketchnote text summary</summary>
        <ul>
          <li><strong>Markets and the CFO</strong> · Invest, finance, and pay out.</li>
          <li><strong>Statements and ratios</strong> · Assets = liabilities + equity.</li>
          <li><strong>Time value of money</strong> · Match PV, FV, and RATE to the cash-flow timeline.</li>
          <li><strong>Bonds and stocks</strong> · Bond price falls as required yield rises. An IPO can issue new shares.</li>
          <li><strong>Project selection</strong> · Positive NPV indicates expected value creation. IRR and payback add context.</li>
          <li><strong>Risk and cost of capital</strong> · Beta informs CAPM. The cost of equity feeds WACC.</li>
          <li><strong>Company valuation</strong> · Discount FCFF at WACC and bridge enterprise value to equity value.</li>
          <li><strong>Funding choices</strong> · Pecking-order theory prioritizes internal funds, then debt, then equity.</li>
        </ul>
      </details>
    </section>
    <section class="prep-section" id="study-notes" aria-labelledby="notes-title">
      <div class="prep-section-heading"><h2 id="notes-title">Study notes</h2></div>
      ${noteSections}
    </section>
    <section class="prep-section" id="practice" aria-labelledby="practice-title">
      <div class="prep-section-heading"><h2 id="practice-title">Multiple-choice practice</h2><div class="prep-practice-actions"><span class="prep-progress" data-practice-progress role="status" hidden>0 of ${questions.length} answered</span><button type="button" class="prep-reset" data-practice-reset hidden>Reset practice</button></div></div>
      <p>Choose an answer to see the correct choice and a brief explanation. Open a module or try the mixed cumulative set.</p>
      <noscript><p>Enable JavaScript to check your choices and reveal explanations.</p></noscript>
      <div data-practice>${practiceSections}</div>
    </section>
  </main>
  <footer><strong>BUS311 · ${esc(prep.title)}</strong><a href="../">Return to the course hub</a></footer>
</body>
</html>`;
  await fs.writeFile(path.join(root, prep.path, 'index.html'), page);
}
