const startForm = document.querySelector('#start-form');
const form = document.querySelector('#quiz-form');
const startButton = document.querySelector('#start');
const nameInput = document.querySelector('#user-name');
const startStatus = document.querySelector('#start-status');
const previous = document.querySelector('#previous');
const next = document.querySelector('#next');
const submit = document.querySelector('#submit');
const retry = document.querySelector('#retry');
const DURATION_MS = 120000;
let questions = [];
let current = 0;
let answers = {};
let displayName = '';
let phase = 'start';
let deadline = 0;
let timerInterval = null;

function animate(element) {
  if (!matchMedia('(prefers-reduced-motion: reduce)').matches) {
    element.animate([{opacity: 0, transform: 'translateY(8px)'}, {opacity: 1, transform: 'translateY(0)'}], {duration: 230, easing: 'ease-out'});
  }
}

function showScreen(id) {
  document.querySelectorAll('.screen').forEach(screen => { screen.hidden = screen.id !== id; });
  window.scrollTo({top: 0, behavior: 'instant'});
  animate(document.getElementById(id));
}

async function api(url, options = {}) {
  // Bound pending requests so a missing service cannot trap the result screen.
  const response = await fetch(url, {...options, signal: AbortSignal.timeout(8000)});
  const body = await response.json();
  if (!response.ok) throw new Error(body.error || 'The service is unavailable.');
  return body;
}

function updateStart() {
  startButton.disabled = phase !== 'start' || questions.length !== 5 || !nameInput.value.trim();
}

function updateControls() {
  const selected = Object.hasOwn(answers, questions[current]?.id);
  previous.disabled = phase !== 'exam' || current === 0;
  next.disabled = phase !== 'exam' || !selected;
  submit.disabled = phase !== 'exam' || !selected;
  const last = current === questions.length - 1;
  next.hidden = last;
  submit.hidden = !last;
  document.querySelector('#answered').textContent = `${Object.keys(answers).length} of ${questions.length} answered`;
  document.querySelector('#progress-bar').value = Object.keys(answers).length;
}

function renderQuestion(focus = false) {
  const question = questions[current];
  const field = document.createElement('fieldset');
  const legend = document.createElement('legend');
  legend.tabIndex = -1;
  const topic = document.createElement('span');
  topic.className = 'topic'; topic.textContent = question.topic;
  const text = document.createElement('span');
  text.className = 'question-text'; text.textContent = question.text;
  legend.append(topic, text); field.append(legend);
  question.options.forEach((option, value) => {
    const label = document.createElement('label');
    label.className = 'answer-option';
    const input = document.createElement('input');
    input.type = 'radio'; input.name = question.id; input.value = value; input.required = true;
    input.checked = answers[question.id] === value;
    const letter = document.createElement('span');
    letter.className = 'option-letter'; letter.textContent = String.fromCharCode(65 + value);
    const wording = document.createElement('span');
    wording.className = 'option-text'; wording.textContent = option;
    const check = document.createElement('span');
    check.className = 'option-check'; check.textContent = '✓'; check.setAttribute('aria-hidden', 'true');
    label.append(input, letter, wording, check); field.append(label);
  });
  document.querySelector('#questions').replaceChildren(field);
  document.querySelector('#progress').textContent = `Question ${current + 1} of ${questions.length}`;
  updateControls();
  if (focus) legend.focus({preventScroll: true});
  animate(field);
}

function stopTimer() {
  clearInterval(timerInterval);
  timerInterval = null;
}

function tick() {
  if (phase !== 'exam') return;
  // A fixed deadline prevents drift and catches up after background tab throttling.
  const remaining = Math.max(0, Math.ceil((deadline - Date.now()) / 1000));
  document.querySelector('#timer-value').textContent = `${String(Math.floor(remaining / 60)).padStart(2, '0')}:${String(remaining % 60).padStart(2, '0')}`;
  document.querySelector('#timer').classList.toggle('urgent', remaining <= 30);
  document.querySelector('#timer').setAttribute('aria-label', `Time remaining: ${remaining} seconds`);
  document.querySelector('#time-warning').textContent = remaining <= 30 ? '30 seconds or less remaining. Your exam will finish automatically.' : '';
  if (remaining === 0) void finishExam(true);
}

function canInteract() {
  if (phase !== 'exam') return false;
  if (Date.now() >= deadline) { tick(); return false; }
  return true;
}

function showResult(score, total, percent, explanation) {
  document.querySelector('#result-details').hidden = false;
  document.querySelector('#result-screen').classList.remove('demo');
  document.querySelector('#score').textContent = `${score} / ${total}`;
  document.querySelector('#percentage').textContent = `${percent}%`;
  document.querySelector('#score-label').textContent = 'Your score';
  document.querySelector('#ring-caption').textContent = 'YOUR SCORE';
  document.querySelector('#result-mode').textContent = 'BACKEND RESULT';
  document.querySelector('#result-note').textContent = explanation;
  const circumference = 2 * Math.PI * 76;
  document.querySelector('#ring-value').setAttribute('stroke-dasharray', `${circumference * percent / 100} ${circumference}`);
  document.querySelector('.score-ring').setAttribute('aria-label', `Score: ${score} out of ${total}, ${percent} percent`);
  document.querySelector('#result-status').textContent = '';
  phase = 'result';
  retry.disabled = false;
}

async function finishExam(expired = false) {
  // Shared lock for the button, the timer and repeated submit events.
  if (phase !== 'exam') return;
  expired = expired || Date.now() >= deadline;
  phase = 'submitting';
  stopTimer();
  updateControls();
  form.querySelectorAll('input').forEach(input => { input.disabled = true; });
  document.querySelector('#result-name').textContent = displayName;
  document.querySelector('#completion-reason').textContent = expired ? 'Time is up. Your exam has ended automatically.' : 'You have reached the end of your security check.';
  document.querySelector('#result-status').textContent = 'Processing your result…';
  document.querySelector('#result-details').hidden = true;
  retry.disabled = true;
  showScreen('result-screen');
  document.querySelector('#result-title').focus({preventScroll: true});
  try {
    const result = await api('/api/results', {
      method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({answers})
    });
    if (!Number.isInteger(result.score) || result.total !== 5 || result.score < 0 || result.score > result.total ||
        !Number.isInteger(result.percentage) || result.percentage < 0 || result.percentage > 100) {
      throw new Error('The service returned an invalid result.');
    }
    const storageNote = result.saved === true ? 'This result was saved.' : 'This result was not saved.';
    showResult(result.score, result.total, result.percentage, `Your answers were graded by the server. ${storageNote} Your name stayed in this page and was not sent.`);
  } catch (error) {
    document.querySelector('#result-status').textContent = 'Your result could not be retrieved. No score is being displayed. Please try again.';
    document.querySelector('#result-details').hidden = true;
    phase = 'result'; retry.disabled = false;
  }
}

async function load() {
  try {
    const body = await api('/api/questions');
    if (!Array.isArray(body.questions) || body.questions.length !== 5 || body.questions.some(q => !Array.isArray(q.options) || q.options.length !== 4)) {
      throw new Error('The question set is unavailable.');
    }
    questions = body.questions;
    startStatus.textContent = '';
    updateStart();
  } catch (error) {
    startStatus.textContent = 'Questions could not be loaded. Refresh this page to try again.';
  }
}

nameInput.addEventListener('input', () => { nameInput.setCustomValidity(''); updateStart(); });
startForm.addEventListener('submit', event => {
  event.preventDefault();
  if (phase !== 'start' || questions.length !== 5) return;
  displayName = nameInput.value.trim();
  if (!displayName) {
    nameInput.setCustomValidity('Please enter your name or a nickname.'); nameInput.reportValidity(); return;
  }
  answers = {}; current = 0; phase = 'exam';
  deadline = Date.now() + DURATION_MS;
  renderQuestion(); showScreen('exam-screen'); tick();
  timerInterval = setInterval(tick, 250);
  document.querySelector('#exam-title').focus({preventScroll: true});
});
form.addEventListener('change', event => {
  if (!canInteract()) return;
  if (event.target.matches('input[type=radio]')) {
    answers[questions[current].id] = Number(event.target.value); updateControls();
  }
});
previous.addEventListener('click', () => {
  if (canInteract() && current > 0) { current--; renderQuestion(true); }
});
next.addEventListener('click', () => {
  if (canInteract() && current < questions.length - 1 && Object.hasOwn(answers, questions[current].id)) {
    current++; renderQuestion(true);
  }
});
form.addEventListener('submit', event => {
  event.preventDefault();
  if (!canInteract()) return;
  if (current < questions.length - 1) { next.click(); return; }
  if (questions.every(question => Object.hasOwn(answers, question.id))) void finishExam();
});
retry.addEventListener('click', () => {
  if (phase !== 'result') return;
  stopTimer(); answers = {}; current = 0; displayName = ''; deadline = 0; phase = 'start';
  startForm.reset(); nameInput.setCustomValidity('');
  document.querySelector('#questions').replaceChildren();
  document.querySelector('#timer-value').textContent = '02:00';
  document.querySelector('#timer').classList.remove('urgent');
  document.querySelector('#time-warning').textContent = '';
  document.querySelector('#progress-bar').value = 0;
  document.querySelector('#answered').textContent = '0 of 5 answered';
  document.querySelector('#progress').textContent = 'Question 1 of 5';
  document.querySelector('#result-name').textContent = '';
  document.querySelector('#result-details').hidden = true;
  document.querySelector('#result-screen').classList.remove('demo');
  document.querySelector('#result-status').textContent = '';
  updateStart(); showScreen('start-screen'); nameInput.focus({preventScroll: true});
});
document.addEventListener('visibilitychange', tick);
window.addEventListener('focus', tick);
load();
