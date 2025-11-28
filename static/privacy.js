// =========================
// Digital Privacy Quiz Logic with Dynamic Questions from Backend
// =========================

(() => {
    // --------------------------
    // Questions (Fetched from backend)
    // --------------------------
    let privacyQuestions = [];

    // --------------------------
    // State + DOM refs
    // --------------------------
    let vIndex = 0;
    let vScore = 0;
    let vTimer = null;
    let vTimeLeft = 30;

    const vQuizContainer = document.getElementById("quiz-container");
    const vTimerDisplay = document.getElementById("time");

    // --------------------------
    // Username handling
    // --------------------------
    let username = sessionStorage.getItem("username") || "";
    if (!username) {
        if (window.GLOBAL_USERNAME) username = window.GLOBAL_USERNAME;
    }
    if (!username) {
        username = prompt("Enter your name (this will appear on the leaderboard):") || "Anonymous";
    }
    if (username) sessionStorage.setItem("username", username);

    // --------------------------
    // Badge assignment (score-based 0-10)
    // 0-3 -> Privacy Rookie
    // 4-7 -> Data Defender  
    // 8-10 -> Privacy Expert
    // --------------------------
    function assignPrivacyBadge(score, total) {
        if (score <= 3) return "Privacy Rookie 🥉";
        if (score <= 7) return "Data Defender 🥈";
        return "Privacy Expert 🏆";
    }

    // --------------------------
    // Fetch questions from backend
    // --------------------------
    async function fetchQuestions() {
        try {
            showLoadingState();
            
            const response = await fetch('/api/get_questions?category=privacy');
            const data = await response.json();
            
            if (data.success && data.questions && data.questions.length > 0) {
                // Transform backend questions to frontend format
                privacyQuestions = data.questions.map(q => ({
                    question: q.question,
                    options: [q.options.A, q.options.B, q.options.C, q.options.D],
                    answer: ['A','B','C','D'].indexOf(q.correct_answer),
                    explanation: q.explanation,
                    points: q.points || 1
                }));
                
                console.log(`✅ Loaded ${privacyQuestions.length} privacy questions from backend`);
                vLoadQuestion();
            } else {
                // Show error message if no questions available
                showNoQuestionsError();
            }
            
        } catch (error) {
            console.error('Error fetching privacy questions:', error);
            showNoQuestionsError();
        }
    }

    // --------------------------
    // No questions available error
    // --------------------------
    function showNoQuestionsError() {
        vQuizContainer.innerHTML = `
            <div class="text-center py-8">
                <i class="fas fa-exclamation-triangle text-3xl text-purple-500 mb-4"></i>
                <h3 class="text-xl font-semibold text-gray-800 mb-2">No Questions Available</h3>
                <p class="text-gray-600 mb-4">There are no digital privacy questions in the database yet.</p>
                <p class="text-sm text-gray-500">Please contact an administrator to add questions.</p>
                <button onclick="window.location.href='/'" class="mt-4 px-6 py-2 bg-purple-600 text-white rounded-lg hover:bg-purple-700 transition duration-150">
                    Return to Home
                </button>
            </div>
        `;
    }

    // --------------------------
    // Loading state
    // --------------------------
    function showLoadingState() {
        vQuizContainer.innerHTML = `
            <div class="text-center py-8">
                <div class="animate-spin rounded-full h-12 w-12 border-b-2 border-purple-600 mx-auto mb-4"></div>
                <p class="text-gray-600">Loading digital privacy questions...</p>
                <p class="text-sm text-gray-500">Preparing your privacy awareness assessment</p>
            </div>
        `;
    }

    // --------------------------
    // Render question
    // --------------------------
    function vLoadQuestion() {
        clearInterval(vTimer);

        // End-of-quiz check MUST come before trying to access questions[vIndex]
        if (vIndex >= privacyQuestions.length) {
            vShowResults();
            return;
        }

        const q = privacyQuestions[vIndex];
        vTimeLeft = 30;

        // Build options HTML
        const optionsHtml = q.options.map((opt, i) =>
            `<button class="option-btn w-full border-2 border-gray-200 rounded-lg px-4 py-3 my-2 text-left transition-all duration-200 hover:border-purple-500 hover:bg-purple-50 hover:shadow-md" data-choice="${i}">
                <span class="font-medium mr-2">${String.fromCharCode(65 + i)}.</span>${opt}
            </button>`
        ).join("");

        vQuizContainer.innerHTML = `
            <div class="quiz-card fade-in">
                <div class="flex justify-between items-start mb-4">
                    <h3 class="question font-semibold text-xl text-gray-800">${q.question}</h3>
                    <span class="bg-purple-100 text-purple-800 text-sm font-medium px-3 py-1 rounded-full">
                        ${q.points} point${q.points !== 1 ? 's' : ''}
                    </span>
                </div>
                <div class="options space-y-2" id="options-area">${optionsHtml}</div>
                <p id="v-feedback" class="mt-4 p-3 rounded-lg hidden"></p>
                <div class="meta mt-6 pt-4 border-t border-gray-200 flex justify-between items-center text-sm text-gray-600">
                    <div>
                        Question <span class="font-semibold">${vIndex + 1}</span> of <span class="font-semibold">${privacyQuestions.length}</span>
                    </div>
                    <div class="flex items-center space-x-4">
                        <span>Score: <span id="v-score-display" class="font-semibold">${vScore}</span></span>
                        <div class="flex items-center text-gray-800">
                            <i class="fas fa-clock mr-2"></i>
                            <span id="v-time" class="font-mono">${vTimeLeft}</span>s
                        </div>
                    </div>
                </div>
            </div>
        `;

        // attach listeners
        const optionButtons = vQuizContainer.querySelectorAll(".option-btn");
        optionButtons.forEach(btn => {
            btn.addEventListener("click", (e) => {
                const selected = parseInt(e.currentTarget.getAttribute("data-choice"), 10);
                vHandleAnswer(selected, e.currentTarget);
            });
        });

        // update main timer display if present
        if (vTimerDisplay) vTimerDisplay.textContent = vTimeLeft;

        vStartTimer();
    }

    // --------------------------
    // Timer logic
    // --------------------------
    function vStartTimer() {
        const timeEl = document.getElementById("v-time");
        clearInterval(vTimer);
        vTimer = setInterval(() => {
            vTimeLeft--;
            if (timeEl) timeEl.textContent = vTimeLeft;
            if (vTimerDisplay) vTimerDisplay.textContent = vTimeLeft;
            if (vTimeLeft <= 0) {
                clearInterval(vTimer);
                vHandleTimeout();
            }
        }, 1000);
    }

    function vDisableOptionButtons() {
        const btns = vQuizContainer.querySelectorAll(".option-btn");
        btns.forEach(b => { 
            b.disabled = true;
            b.classList.remove('hover:border-purple-500', 'hover:bg-purple-50', 'hover:shadow-md');
            b.classList.add('cursor-not-allowed', 'opacity-75');
        });
    }

    // --------------------------
    // Answer handling
    // --------------------------
    function vHandleAnswer(selected, btnEl) {
        clearInterval(vTimer);
        const q = privacyQuestions[vIndex];
        const feedbackEl = document.getElementById("v-feedback");
        vDisableOptionButtons();

        // Visual feedback on chosen button
        if (selected === q.answer) {
            vScore += q.points || 1;
            btnEl.classList.add("bg-green-100", "border-green-500", "text-green-800");
            if (feedbackEl) { 
                feedbackEl.textContent = "✅ Correct! " + (q.explanation || "Great privacy knowledge!");
                feedbackEl.className = "mt-4 p-3 rounded-lg bg-green-100 border border-green-300 text-green-800";
                feedbackEl.classList.remove('hidden');
            }
            const scoreDisplay = document.getElementById("v-score-display");
            if (scoreDisplay) scoreDisplay.textContent = vScore;
        } else {
            btnEl.classList.add("bg-red-100", "border-red-500", "text-red-800");
            // Highlight correct answer
            const correctBtn = vQuizContainer.querySelector(`.option-btn[data-choice="${q.answer}"]`);
            if (correctBtn) {
                correctBtn.classList.add("bg-green-100", "border-green-500", "text-green-800");
            }
            if (feedbackEl) { 
                feedbackEl.textContent = `❌ Incorrect! ${q.explanation || `Correct answer: ${q.options[q.answer]}`}`;
                feedbackEl.className = "mt-4 p-3 rounded-lg bg-red-100 border border-red-300 text-red-800";
                feedbackEl.classList.remove('hidden');
            }
        }

        // increment index BEFORE calling vLoadQuestion so we don't re-process same index
        vIndex++;
        setTimeout(vLoadQuestion, 2500);
    }

    // --------------------------
    // Timeout handling
    // --------------------------
    function vHandleTimeout() {
        const q = privacyQuestions[vIndex];
        const feedbackEl = document.getElementById("v-feedback");
        vDisableOptionButtons();
        
        // Highlight correct answer
        const correctBtn = vQuizContainer.querySelector(`.option-btn[data-choice="${q.answer}"]`);
        if (correctBtn) {
            correctBtn.classList.add("bg-green-100", "border-green-500", "text-green-800");
        }
        
        if (feedbackEl) { 
            feedbackEl.textContent = `⏰ Time's up! ${q.explanation || `Correct answer: ${q.options[q.answer]}`}`;
            feedbackEl.className = "mt-4 p-3 rounded-lg bg-orange-100 border border-orange-300 text-orange-800";
            feedbackEl.classList.remove('hidden');
        }

        vIndex++;
        setTimeout(vLoadQuestion, 2500);
    }

    // --------------------------
    // Show results, badges and submit to backend
    // --------------------------
    function vShowResults() {
        clearInterval(vTimer);

        const total = privacyQuestions.length;
        const badge = assignPrivacyBadge(vScore, total);
        const percentage = Math.round((vScore / total) * 100);

        // Render results UI
        vQuizContainer.innerHTML = `
            <div class="results-card text-center fade-in">
                <div class="bg-gradient-to-r from-purple-600 to-indigo-600 text-white p-8 rounded-t-xl">
                    <h2 class="text-3xl font-bold mb-2">Privacy Quiz Completed!</h2>
                    <p class="text-purple-100">Digital Privacy Awareness Assessment</p>
                </div>
                
                <div class="bg-white p-8 rounded-b-xl shadow-lg">
                    <div class="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
                        <div class="text-center">
                            <div class="text-2xl font-bold text-gray-800">${vScore}</div>
                            <div class="text-sm text-gray-600">Score</div>
                        </div>
                        <div class="text-center">
                            <div class="text-2xl font-bold text-gray-800">${total}</div>
                            <div class="text-sm text-gray-600">Total</div>
                        </div>
                        <div class="text-center">
                            <div class="text-2xl font-bold ${percentage >= 80 ? 'text-green-600' : percentage >= 60 ? 'text-yellow-600' : 'text-red-600'}">${percentage}%</div>
                            <div class="text-sm text-gray-600">Percentage</div>
                        </div>
                    </div>

                    <div class="mb-6">
                        <p class="text-gray-700 mb-2">Player: <strong class="text-gray-900">${escapeHtml(username)}</strong></p>
                        <p class="text-sm text-gray-600">Privacy awareness level: 
                            <span class="font-semibold ${percentage >= 80 ? 'text-green-600' : percentage >= 60 ? 'text-yellow-600' : 'text-red-600'}">
                                ${percentage >= 80 ? 'Expert' : percentage >= 60 ? 'Intermediate' : 'Beginner'}
                            </span>
                        </p>
                    </div>

                    <div id="v-earned-badge" class="mb-8"></div>
                    
                    <div class="space-y-3 md:space-y-0 md:space-x-3 md:flex md:justify-center">
                        <button id="v-restart-quiz" class="w-full md:w-auto px-6 py-3 rounded-lg bg-purple-600 text-white hover:bg-purple-700 transition duration-150 font-medium">
                            <i class="fas fa-redo mr-2"></i>Restart Quiz
                        </button>
                        <button id="v-go-home" class="w-full md:w-auto px-6 py-3 rounded-lg bg-gray-600 text-white hover:bg-gray-700 transition duration-150 font-medium">
                            <i class="fas fa-home mr-2"></i>Back to Home
                        </button>
                        <button id="v-view-board" class="w-full md:w-auto px-6 py-3 rounded-lg bg-green-600 text-white hover:bg-green-700 transition duration-150 font-medium">
                            <i class="fas fa-trophy mr-2"></i>View Leaderboard
                        </button>
                    </div>

                    <!-- Privacy Protection Tips -->
                    <div class="mt-8 p-4 bg-blue-50 border border-blue-200 rounded-lg">
                        <h4 class="font-semibold text-blue-800 mb-2 flex items-center justify-center">
                            <i class="fas fa-user-shield mr-2"></i>Privacy Protection Tips
                        </h4>
                        <div class="grid grid-cols-1 md:grid-cols-2 gap-2 text-sm text-blue-700">
                            <div class="flex items-center">
                                <i class="fas fa-check-circle text-green-500 mr-2"></i>
                                <span>Use strong, unique passwords</span>
                            </div>
                            <div class="flex items-center">
                                <i class="fas fa-check-circle text-green-500 mr-2"></i>
                                <span>Enable two-factor authentication</span>
                            </div>
                            <div class="flex items-center">
                                <i class="fas fa-check-circle text-green-500 mr-2"></i>
                                <span>Review app permissions regularly</span>
                            </div>
                            <div class="flex items-center">
                                <i class="fas fa-check-circle text-green-500 mr-2"></i>
                                <span>Use VPN on public Wi-Fi</span>
                            </div>
                            <div class="flex items-center">
                                <i class="fas fa-check-circle text-green-500 mr-2"></i>
                                <span>Read privacy policies</span>
                            </div>
                            <div class="flex items-center">
                                <i class="fas fa-check-circle text-green-500 mr-2"></i>
                                <span>Limit social media sharing</span>
                            </div>
                        </div>
                    </div>

                    <!-- Data Rights Information -->
                    <div class="mt-4 p-4 bg-green-50 border border-green-200 rounded-lg">
                        <h4 class="font-semibold text-green-800 mb-2 flex items-center justify-center">
                            <i class="fas fa-gavel mr-2"></i>Know Your Data Rights
                        </h4>
                        <div class="text-sm text-green-700 space-y-1">
                            <p><strong>Right to Access:</strong> You can request copies of your personal data</p>
                            <p><strong>Right to Erasure:</strong> You can request deletion of your personal data</p>
                            <p><strong>Right to Object:</strong> You can opt-out of data processing</p>
                            <p><strong>Right to Portability:</strong> You can transfer your data between services</p>
                        </div>
                    </div>
                </div>
            </div>
        `;

        // display badge visually
        const badgeEl = document.getElementById("v-earned-badge");
        if (badgeEl) {
            let badgeClass = "bg-gradient-to-r from-gray-400 to-gray-600 text-white";
            let icon = "🔒";
            
            if (badge.includes("Expert")) {
                badgeClass = "bg-gradient-to-r from-yellow-400 to-yellow-600 text-white";
                icon = "🏆";
            } else if (badge.includes("Defender")) {
                badgeClass = "bg-gradient-to-r from-blue-500 to-blue-700 text-white";
                icon = "🥈";
            } else if (badge.includes("Rookie")) {
                badgeClass = "bg-gradient-to-r from-green-500 to-green-700 text-white";
                icon = "🥉";
            }
            
            badgeEl.innerHTML = `
                <div class="inline-block transform hover:scale-105 transition-transform duration-200">
                    <div class="text-lg font-semibold mb-2 text-gray-700">🎉 Privacy Assessment Complete! You Earned:</div>
                    <div class="badge-display ${badgeClass} text-xl py-4 px-8 rounded-full inline-block font-bold shadow-lg border-2 border-white">
                        ${icon} ${escapeHtml(badge)}
                    </div>
                </div>
            `;
        }

        // Hook buttons
        document.getElementById("v-restart-quiz").addEventListener("click", () => {
            vIndex = 0; 
            vScore = 0;
            fetchQuestions(); // Reload questions from database
        });
        document.getElementById("v-go-home").addEventListener("click", () => window.location.href = "/");
        document.getElementById("v-view-board").addEventListener("click", () => window.location.href = "/simple_leaderboard");

        // Prepare payload to backend — include both 'badge' and 'badges' for compatibility
        const payload = {
            name: username || "Anonymous",
            category: "privacy",
            score: vScore,
            total: total,
            badge: badge,
            badges: [badge]
        };

        // Send to backend (credentials included so Flask session cookie is passed)
        fetch("/api/submit_score", {
            method: "POST",
            credentials: "same-origin",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        })
        .then(res => {
            // ignore response content; leaderboard page will read DB
            if (!res.ok) {
                console.warn("Server returned non-OK when saving score:", res.status);
            }
            return res.json().catch(() => ({}));
        })
        .catch(err => {
            console.error("Failed to save score to server:", err);
        });
    }

    // --------------------------
    // Utility: basic HTML escaper to prevent injection if username contains markup
    // --------------------------
    function escapeHtml(str) {
        if (!str) return "";
        return String(str)
            .replace(/&/g, "&amp;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#39;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;");
    }

    // --------------------------
    // Start quiz - Fetch questions first, then start
    // --------------------------
    fetchQuestions();

    // Expose small API for debugging if needed
    window.__privacyQuiz = {
        getState: () => ({ vIndex, vScore, vTimeLeft, totalQuestions: privacyQuestions.length }),
        restart: () => { vIndex = 0; vScore = 0; fetchQuestions(); },
        getQuestions: () => privacyQuestions
    };

    // Add CSS for fade-in animation
    const style = document.createElement('style');
    style.textContent = `
        @keyframes fadeIn {
            from { opacity: 0; transform: translateY(10px); }
            to { opacity: 1; transform: translateY(0); }
        }
        .fade-in {
            animation: fadeIn 0.5s ease-in;
        }
        .option-btn.correct {
            background-color: #d1fae5 !important;
            border-color: #10b981 !important;
            color: #065f46 !important;
        }
        .option-btn.incorrect {
            background-color: #fee2e2 !important;
            border-color: #ef4444 !important;
            color: #7f1d1d !important;
        }
    `;
    document.head.appendChild(style);
})();