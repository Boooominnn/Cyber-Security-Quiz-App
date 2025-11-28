// =========================
// Phishing Quiz Logic with 30-Second Timer and Leaderboard Integration
// =========================

const phishingQuestions = [
  {
    question: "1. What is the main goal of a phishing attack?",
    options: [
      "To steal sensitive information",
      "To speed up your computer",
      "To install antivirus software",
      "To provide software updates"
    ],
    answer: 0
  },
  {
    question: "2. A phishing email often:",
    options: [
      "Uses generic greetings like 'Dear Customer'",
      "Comes from official company addresses only",
      "Contains no links or attachments",
      "Is always grammatically correct"
    ],
    answer: 0
  },
  {
    question: "3. What should you do if you suspect an email is a phishing attempt?",
    options: [
      "Click the link to confirm it’s fake",
      "Reply and ask for clarification",
      "Report it to your IT department or provider",
      "Ignore and delete all your emails"
    ],
    answer: 2
  },
  {
    question: "4. A legitimate organization will usually:",
    options: [
      "Ask for your password via email",
      "Request personal info over insecure links",
      "Provide official communication channels",
      "Use shortened URLs for security"
    ],
    answer: 2
  },
  {
    question: "5. Which of these is a sign of a phishing website?",
    options: [
      "The site has a padlock symbol (HTTPS)",
      "Unusual domain name or misspellings",
      "It matches the company’s official domain",
      "It redirects to the secure site"
    ],
    answer: 1
  },
  {
    question: "6. What should you check before entering credentials online?",
    options: [
      "The site design only",
      "The sender’s name in email",
      "The URL for correctness and HTTPS",
      "How fast the site loads"
    ],
    answer: 2
  },
  {
    question: "7. Phishing is mainly done through:",
    options: [
      "Email and fake websites",
      "Physical mail only",
      "Phone calls from friends",
      "Software updates"
    ],
    answer: 0
  },
  {
    question: "8. What’s a common tactic used by phishing attackers?",
    options: [
      "Creating urgency or fear",
      "Offering free security software",
      "Fixing your device remotely",
      "Providing real-time support"
    ],
    answer: 0
  },
  {
    question: "9. You should hover over links in emails to:",
    options: [
      "Click them faster",
      "Preview the true destination URL",
      "Report them to social media",
      "Change your password"
    ],
    answer: 1
  },
  {
    question: "10. Multi-factor authentication helps prevent phishing by:",
    options: [
      "Making passwords unnecessary",
      "Adding another layer of verification",
      "Disabling phishing emails",
      "Encrypting all messages"
    ],
    answer: 1
  }
];

let currentQuestion = 0;
let score = 0;
let timer;
let timeLeft = 30;

// Retrieve username from session or prompt user
let username = sessionStorage.getItem("username") || prompt("Enter your name:");
if (username) sessionStorage.setItem("username", username);

const quizContainer = document.getElementById("quiz-container");

// =========================
// Load Questions
// =========================
function loadQuestion() {
  clearInterval(timer);

  if (currentQuestion >= phishingQuestions.length) {
    showResults();
    return;
  }

  const q = phishingQuestions[currentQuestion];
  timeLeft = 30;

  quizContainer.innerHTML = `
    <div class="question space-y-3">
      <h3 class="font-semibold text-lg">${q.question}</h3>
      <div class="options space-y-2">
        ${q.options
          .map(
            (opt, i) =>
              `<button class="option-btn w-full border border-gray-300 rounded px-4 py-2 hover:bg-blue-100" onclick="checkAnswer(${i})">${opt}</button>`
          )
          .join("")}
      </div>
      <p id="feedback" class="font-medium"></p>
      <p class="progress text-gray-600">Question ${currentQuestion + 1} of ${phishingQuestions.length}</p>
      <p class="score text-gray-600">Score: ${score}</p>
      <p class="timer text-gray-800 font-semibold">⏱ Time left: <span id="time">${timeLeft}</span>s</p>
    </div>
  `;

  startTimer();
}

// =========================
// Start Timer
// =========================
function startTimer() {
  timer = setInterval(() => {
    timeLeft--;
    document.getElementById("time").textContent = timeLeft;

    if (timeLeft <= 0) {
      clearInterval(timer);
      const feedback = document.getElementById("feedback");
      const q = phishingQuestions[currentQuestion];
      feedback.textContent = `⏰ Time's up! Correct answer: ${q.options[q.answer]}`;
      feedback.style.color = "orange";

      currentQuestion++;
      setTimeout(loadQuestion, 1500);
    }
  }, 1000);
}

// =========================
// Check Answer
// =========================
function checkAnswer(selected) {
  clearInterval(timer);
  const q = phishingQuestions[currentQuestion];
  const feedback = document.getElementById("feedback");

  if (selected === q.answer) {
    feedback.textContent = "✅ Correct!";
    feedback.style.color = "green";
    score++;
  } else {
    feedback.textContent = `❌ Incorrect! Correct answer: ${q.options[q.answer]}`;
    feedback.style.color = "red";
  }

  currentQuestion++;
  setTimeout(loadQuestion, 1500);
}

// =========================
// Show Results and Save to Database
// =========================
function showResults() {
  clearInterval(timer);

  // Determine badge
  let badge = "";
  if (score === 10) badge = "Phishing Master 🏆";
  else if (score >= 7) badge = "Cyber Defender 🥇";
  else if (score >= 4) badge = "Security Learner 🥈";
  else badge = "Rookie 🥉";

  // Save score to backend
  fetch("/api/submit_score", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({
      name: username,
      category: "phishing",
      score: score,
      badge: badge
    })
  })
  .then(res => res.json())
  .then(data => {
    quizContainer.innerHTML = `
      <div class="text-center space-y-4">
        <h2 class="text-2xl font-bold text-gray-800">Quiz Completed!</h2>
        <p class="text-lg">Your final score is <strong>${score}</strong> out of ${phishingQuestions.length}</p>
        <p class="text-md">Badge Earned: <span class="font-semibold">${badge}</span></p>
        <button onclick="restartQuiz()" class="px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700 transition">Restart Quiz</button>
        <button onclick="window.location.href='/'" class="px-4 py-2 bg-gray-600 text-white rounded hover:bg-gray-700 transition">Return Home</button>
        <button onclick="window.location.href='/leaderboard'" class="px-4 py-2 bg-green-600 text-white rounded hover:bg-green-700 transition">View Leaderboard</button>
      </div>
    `;
  })
  .catch(err => {
    console.error("Error saving score:", err);
    quizContainer.innerHTML += `<p class="text-red-600 mt-4">⚠️ Could not save score. Please try again later.</p>`;
  });
}

// =========================
// Restart Quiz
// =========================
function restartQuiz() {
  currentQuestion = 0;
  score = 0;
  loadQuestion();
}

// =========================
// Start
// =========================
loadQuestion();
