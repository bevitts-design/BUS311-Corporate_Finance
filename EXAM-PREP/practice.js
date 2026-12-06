const practice = document.querySelector('[data-practice]');
const progress = document.querySelector('[data-practice-progress]');
const total = practice.querySelectorAll('[data-question]').length;
let answered = 0;
progress.hidden = false;

practice.addEventListener('click', (event) => {
  const button = event.target.closest('button[data-choice]');
  if (!button) return;

  const question = button.closest('[data-question]');
  const template = question.querySelector('template[data-response]');
  const feedback = question.querySelector('[data-feedback]');
  const correctChoice = template.dataset.response;
  const isCorrect = button.dataset.choice === correctChoice;
  const response = template.content.cloneNode(true);
  response.querySelector('[data-result-text]').textContent = isCorrect ? 'Correct.' : 'Not quite.';

  if (!feedback.hasChildNodes()) {
    answered += 1;
    progress.textContent = `${answered} of ${total} answered`;
  }

  for (const option of question.querySelectorAll('button[data-choice]')) {
    option.setAttribute('aria-pressed', String(option === button));
    option.dataset.result = option.dataset.choice === correctChoice
      ? 'correct'
      : option === button ? 'incorrect' : '';
  }

  feedback.dataset.result = isCorrect ? 'correct' : 'incorrect';
  feedback.replaceChildren(response);
});
