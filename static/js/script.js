// Quiz Data
const quizData = {
    phishing: [
        {
            question: "What is the most common goal of phishing emails?",
            options: [
                "To sell you products",
                "To steal your personal information",
                "To share important news",
                "To provide software updates"
            ],
            answer: 1,
            explanation: "Phishing emails typically aim to steal sensitive information like passwords or credit card numbers."
        },
        {
            question: "Which of these is NOT a red flag for phishing emails?",
            options: [
                "Urgent language demanding immediate action",
                "Generic greetings like 'Dear Customer'",
                "Links to well-known company websites",
                "Spelling and grammar mistakes"
            ],
            answer: 2,
            explanation: "Legitimate emails from reputable companies will link to their official websites, while phishing emails often use lookalike URLs."
        },
        {
            question: "What should you do if you receive a suspicious email?",
            options: [
                "Click on links to verify the sender",
                "Reply to ask if it's legitimate",
                "Report it to your IT department or email provider",
                "Forward it to friends to warn them"
            ],
            answer: 2,
            explanation: "Never interact with suspicious emails. Report them to the appropriate authorities in your organization or email provider."
        }
    ],
    malware: [
        {
            question: "What is the primary way malware spreads?",
            options: [
                "Through legitimate software updates",
                "Via social media platforms only",
                "Email attachments and malicious downloads",
                "Through Wi-Fi signals"
            ],
            answer: 2,
            explanation: "Malware commonly spreads through email attachments, malicious downloads, or compromised websites."
        },
        {
            question: "What does ransomware do?",
            options: [
                "Slows down your computer",
                "Encrypts your files and demands payment",
                "Steals your browser history",
                "Displays unwanted advertisements"
            ],
            answer: 1,
            explanation: "Ransomware encrypts files on your device and demands payment, usually in cryptocurrency, to decrypt them."
        },
        {
            question: "How can you best protect against malware?",
            options: [
                "Only download files from trusted sources",
                "Keep your operating system and software updated",
                "Use reputable antivirus software",
                "All of the above"
            ],
            answer: 3,
            explanation: "A combination of all these practices provides the best protection against malware."
        }
    ],
    password: [
        {
            question: "What makes a strong password?",
            options: [
                "Using your pet's name",
                "A combination of uppercase, lowercase, numbers, and symbols",
                "A common phrase with a number at the end",
                "Your birthdate spelled backwards"
            ],
            answer: 1,
            explanation: "Strong passwords include a mix of character types and are at least 12 characters long."
        },
        {
            question: "Why should you use a password manager?",
            options: [
                "It remembers all your passwords for you",
                "It can generate and store strong, unique passwords",
                "It helps protect against credential stuffing attacks",
                "All of the above"
            ],
            answer: 3,
            explanation: "Password managers offer all these benefits, greatly improving your online security."
        },
        {
            question: "What is two-factor authentication (2FA)?",
            options: [
                "Using two different passwords",
                "A security process where users provide two authentication factors",
                "A backup email address",
                "A type of password reset question"
            ],
            answer: 1,
            explanation: "2FA requires both something you know (password) and something you have (phone, token) for added security."
        }
    ],
    privacy: [
        {
            question: "What information should you avoid sharing on social media?",
            options: [
                "Your vacation plans",
                "Your home address",
                "Your birth date",
                "All of the above"
            ],
            answer: 3,
            explanation: "All this information can be used by criminals for identity theft or physical break-ins."
        },
        {
            question: "What is a VPN used for?",
            options: [
                "To make your internet connection faster",
                "To encrypt your internet traffic and hide your location",
                "To block all advertisements",
                "To scan for viruses"
            ],
            answer: 1,
            explanation: "VPNs encrypt your internet traffic and mask your IP address, enhancing privacy and security."
        },
        {
            question: "Why should you review app permissions?",
            options: [
                "To see which friends also use the app",
                "To limit what data the app can access",
                "To increase the app's performance",
                "To get more features from the app"
            ],
            answer: 1,
            explanation: "Reviewing permissions helps prevent apps from accessing unnecessary data on your device."
        }
    ]
};

// User data and game state
let user = {
    name: "Anonymous",
    score: 0,
    badges: [],
    completedQuizzes: []
};

let currentQuiz = {
    category: null,
    questions: [],
    currentQuestionIndex: 0,
    score: 0,
    selectedOption: null
};

// DOM Elements
const quizCards = document.querySelectorAll('.quiz-card');
const quizModal = document.getElementById('quizModal');
const quizTitle = document.getElementById('quizTitle');
const currentQuestion = document.getElementById('currentQuestion');
const totalQuestions = document.getElementById('totalQuestions');
const progressBar = document.getElementById('progressBar');
const questionText = document.getElementById('questionText');
const optionsContainer = document.getElementById('optionsContainer');
const nextQuestionBtn = document.getElementById('nextQuestion');
const quizContent = document.getElementById('quizContent');
const quizResult = document.getElementById('quizResult');
const resultIcon = document.getElementById('resultIcon');
const resultTitle = document.getElementById('resultTitle');
const resultFeedback = document.getElementById('resultFeedback');
const scoreBadge = document.getElementById('scoreBadge');
const retryQuizBtn = document.getElementById('retryQuiz');
const backToHomeBtn = document.getElementById('backToHome');
const closeQuizBtn = document.getElementById('closeQuiz');
const leaderboard = document.getElementById('leaderboard');

// Event Listeners
quizCards.forEach(card => {
    card.addEventListener('click', () => startQuiz(card.dataset.category));
});

nextQuestionBtn.addEventListener('click', showNextQuestion);
retryQuizBtn.addEventListener('click', retryQuiz);
backToHomeBtn.addEventListener('click', closeQuiz);
closeQuizBtn.addEventListener('click', closeQuiz);

// Initialize the app
document.addEventListener('DOMContentLoaded', () => {
    updateLeaderboard();
    feather.replace();
});

// Quiz Functions
function startQuiz(category) {
    currentQuiz = {
        category: category,
        questions: [...quizData[category]],
        currentQuestionIndex: 0,
        score: 0,
        selectedOption: null
    };
    
    // Randomize questions
    currentQuiz.questions = shuffleArray(currentQuiz.questions);
    
    // Set quiz title based on category
    const categoryNames = {
        phishing: "Phishing Awareness",
        malware: "Malware Defense",
        password: "Password Security",
        privacy: "Digital Privacy"
    };
    
    quizTitle.textContent = categoryNames[category];
    totalQuestions.textContent = `of ${currentQuiz.questions.length}`;
    
    showQuestion();
    quizModal.classList.remove('hidden');
}

function showQuestion() {
    const question = currentQuiz.questions[currentQuiz.currentQuestionIndex];
    
    // Update progress
    currentQuestion.textContent = `Question ${currentQuiz.currentQuestionIndex + 1}`;
    progressBar.style.width = `${((currentQuiz.currentQuestionIndex) / currentQuiz.questions.length) * 100}%`;
    
    // Set question text
    questionText.textContent = question.question;
    
    // Clear previous options
    optionsContainer.innerHTML = '';
    
    // Add new options
    question.options.forEach((option, index) => {
        const optionBtn = document.createElement('button');
        optionBtn.className = 'option-btn';
        optionBtn.textContent = option;
        optionBtn.addEventListener('click', () => selectOption(index));
        optionsContainer.appendChild(optionBtn);
    });
    
    // Reset next button
    nextQuestionBtn.textContent = 'Next Question';
    nextQuestionBtn.disabled = true;
    nextQuestionBtn.classList.remove('bg-green-600', 'bg-red-600');
    nextQuestionBtn.classList.add('bg-blue-600', 'hover:bg-blue-700');
    
    currentQuiz.selectedOption = null;
}

function selectOption(optionIndex) {
    // Reset all options
    document.querySelectorAll('.option-btn').forEach(btn => {
        btn.classList.remove('selected');
    });
    
    // Highlight selected option
    const selectedBtn = optionsContainer.children[optionIndex];
    selectedBtn.classList.add('selected');
    
    currentQuiz.selectedOption = optionIndex;
    nextQuestionBtn.disabled = false;
}

function showNextQuestion() {
    const question = currentQuiz.questions[currentQuiz.currentQuestionIndex];
    
    // Check if answer is correct
    const isCorrect = currentQuiz.selectedOption === question.answer;
    
    if (isCorrect) {
        currentQuiz.score++;
    }
    
    // Show feedback
    showFeedback(isCorrect, question.explanation);
    
    // Update UI based on answer
    document.querySelectorAll('.option-btn').forEach((btn, index) => {
        btn.disabled = true;
        if (index === question.answer) {
            btn.classList.add('correct');
        } else if (index === currentQuiz.selectedOption && !isCorrect) {
            btn.classList.add('incorrect');
        }
    });
    
    // Update next button
    nextQuestionBtn.textContent = isCorrect ? 'Correct! Next Question' : 'Incorrect! Next Question';
    nextQuestionBtn.classList.remove('bg-blue-600', 'hover:bg-blue-700');
    nextQuestionBtn.classList.add(isCorrect ? 'bg-green-600' : 'bg-red-600');
    
    // Move to next question or show results
    currentQuiz.currentQuestionIndex++;
    if (currentQuiz.currentQuestionIndex < currentQuiz.questions.length) {
        nextQuestionBtn.onclick = showQuestion;
    } else {
        nextQuestionBtn.textContent = 'Show Results';
        nextQuestionBtn.onclick = showResults;
    }
}

function showFeedback(isCorrect, explanation) {
    // This could be enhanced with animations or more detailed feedback
    const feedback = document.createElement('div');
    feedback.className = `mt-3 p-3 rounded-lg ${isCorrect ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'}`;
    feedback.innerHTML = `<strong>${isCorrect ? 'Correct!' : 'Incorrect!'}</strong> ${explanation}`;
    optionsContainer.appendChild(feedback);
}

function showResults() {
    const scorePercentage = Math.round((currentQuiz.score / currentQuiz.questions.length) * 100);
    
    // Update user data
    user.score += currentQuiz.score;
    if (!user.completedQuizzes.includes(currentQuiz.category)) {
        user.completedQuizzes.push(currentQuiz.category);
    }
    
    // Award badges based on performance
    if (scorePercentage >= 90) {
        awardBadge(`${currentQuiz.category}-expert`);
    } else if (scorePercentage >= 70) {
        awardBadge(`${currentQuiz.category}-intermediate`);
    }
    
    // Update UI
    quizContent.classList.add('hidden');
    quizResult.classList.remove('hidden');
    
    if (scorePercentage >= 70) {
        resultIcon.innerHTML = '<i data-feather="award" class="text-yellow-500"></i>';
        resultTitle.textContent = 'Great Job!';
        resultFeedback.textContent = `You scored ${currentQuiz.score} out of ${currentQuiz.questions.length}. Keep up the good work in protecting your digital life!`;
        feather.replace();
    } else {
        resultIcon.innerHTML = '<i data-feather="alert-circle" class="text-red-500"></i>';
        resultTitle.textContent = 'Good Effort!';
        resultFeedback.textContent = `You scored ${currentQuiz.score} out of ${currentQuiz.questions.length}. Consider reviewing the material and trying again.`;
        feather.replace();
    }
    
    scoreBadge.textContent = `Score: ${scorePercentage}%`;
    
    // Update leaderboard
    updateLeaderboard();
}

function retryQuiz() {
    startQuiz(currentQuiz.category);
    quizContent.classList.remove('hidden');
    quizResult.classList.add('hidden');
}

function closeQuiz() {
    quizModal.classList.add('hidden');
}

function awardBadge(badgeName) {
    if (!user.badges.includes(badgeName)) {
        user.badges.push(badgeName);
        // In a real app, you might show a notification here
    }
}

function updateLeaderboard() {
    // Mock leaderboard data - in a real app, this would come from a backend
    const leaderboardData = [
        { name: "CyberHero", score: 350 },
        { name: "SecureSam", score: 280 },
        { name: "PhishBuster", score: 240 },
        { name: user.name, score: user.score }
    ];
    
    // Sort by score descending
    leaderboardData.sort((a, b) => b.score - a.score);
    
    // Update UI
    leaderboard.innerHTML = '';
    leaderboardData.forEach((user, index) => {
        const userElement = document.createElement('div');
        userElement.className = 'flex items-center justify-between p-3 bg-gray-50 rounded-lg';
        userElement.innerHTML = `
            <div class="flex items-center">
                <span class="font-bold mr-4">${index + 1}</span>
                <span class="font-medium">${user.name}</span>
            </div>
            <span class="font-bold text-blue-600">${user.score} pts</span>
        `;
        
        if (user.name === "Anonymous") {
            userElement.classList.add('bg-blue-50');
        }
        
        leaderboard.appendChild(userElement);
    });
}

// Utility Functions
function shuffleArray(array) {
    const newArray = [...array];
    for (let i = newArray.length - 1; i > 0; i--) {
        const j = Math.floor(Math.random() * (i + 1));
        [newArray[i], newArray[j]] = [newArray[j], newArray[i]];
    }
    return newArray;
}