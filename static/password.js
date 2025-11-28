// =========================
// Password Security Quiz Logic with Dynamic Questions from Backend
// =========================

(() => {
    // --------------------------
    // Questions (Fetched from backend)
    // --------------------------
    let passwordQuestions = [];

    // --------------------------
    // State + DOM refs
    // --------------------------
    let pIndex = 0;
    let pScore = 0;
    let pTimer = null;
    let pTimeLeft = 30;

    const pQuizContainer = document.getElementById("quiz-container");
    const pTimerDisplay = document.getElementById("time");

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
    // 0-3 -> Password Rookie
    // 4-7 -> Security Defender  
    // 8-10 -> Password Pro
    // --------------------------
    function assignPasswordBadge(score, total) {
        if (score <= 3) return "Password Rookie 🥉";
        if (score <= 7) return "Security Defender 🥈";
        return "Password Pro 🏆";
    }

    // --------------------------
    // Fetch questions from backend
    // --------------------------
    async function fetchQuestions() {
        try {
            showLoadingState();
            
            const response = await fetch('/api/get_questions?category=password');
            const data = await response.json();
            
            if (data.success && data.questions && data.questions.length > 0) {
                // Transform backend questions to frontend format
                passwordQuestions = data.questions.map(q => ({
                    question: q.question,
                    options: [q.options.A, q.options.B, q.options.C, q.options.D],
                    answer: ['A','B','C','D'].indexOf(q.correct_answer),
                    explanation: q.explanation,
                    points: q.points || 1
                }));
                
                console.log(`✅ Loaded ${passwordQuestions.length} password security questions from backend`);
                pLoadQuestion();
            } else {
                // Show error message if no questions available
                showNoQuestionsError();
            }
            
        } catch (error) {
            console.error('Error fetching password questions:', error);
            showNoQuestionsError();
        }
    }

    // --------------------------
    // No questions available error
    // --------------------------
    function showNoQuestionsError() {
        pQuizContainer.innerHTML = `
            <div class="text-center py-8">
                <i class="fas fa-exclamation-triangle text-3xl text-green-500 mb-4"></i>
                <h3 class="text-xl font-semibold text-gray-800 mb-2">No Questions Available</h3>
                <p class="text-gray-600 mb-4">There are no password security questions in the database yet.</p>
                <p class="text-sm text-gray-500">Please contact an administrator to add questions.</p>
                <button onclick="window.location.href='/'" class="mt-4 px-6 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 transition duration-150">
                    Return to Home
                </button>
            </div>
        `;
    }

    // --------------------------
    // Loading state
    // --------------------------
    function showLoadingState() {
        pQuizContainer.innerHTML = `
            <div class="text-center py-8">
                <div class="animate-spin rounded-full h-12 w-12 border-b-2 border-green-600 mx-auto mb-4"></div>
                <p class="text-gray-600">Loading password security questions...</p>
                <p class="text-sm text-gray-500">Preparing your authentication security assessment</p>
            </div>
        `;
    }

    // --------------------------
    // Render question
    // --------------------------
    function pLoadQuestion() {
        clearInterval(pTimer);

        // End-of-quiz check MUST come before trying to access questions[pIndex]
        if (pIndex >= passwordQuestions.length) {
            pShowResults();
            return;
        }

        const q = passwordQuestions[pIndex];
        pTimeLeft = 30;

        // Build options HTML
        const optionsHtml = q.options.map((opt, i) =>
            `<button class="option-btn w-full border-2 border-gray-200 rounded-lg px-4 py-3 my-2 text-left transition-all duration-200 hover:border-green-500 hover:bg-green-50 hover:shadow-md" data-choice="${i}">
                <span class="font-medium mr-2">${String.fromCharCode(65 + i)}.</span>${opt}
            </button>`
        ).join("");

        pQuizContainer.innerHTML = `
            <div class="quiz-card fade-in">
                <div class="flex justify-between items-start mb-4">
                    <h3 class="question font-semibold text-xl text-gray-800">${q.question}</h3>
                    <span class="bg-green-100 text-green-800 text-sm font-medium px-3 py-1 rounded-full">
                        ${q.points} point${q.points !== 1 ? 's' : ''}
                    </span>
                </div>
                <div class="options space-y-2" id="options-area">${optionsHtml}</div>
                <p id="p-feedback" class="mt-4 p-3 rounded-lg hidden"></p>
                <div class="meta mt-6 pt-4 border-t border-gray-200 flex justify-between items-center text-sm text-gray-600">
                    <div>
                        Question <span class="font-semibold">${pIndex + 1}</span> of <span class="font-semibold">${passwordQuestions.length}</span>
                    </div>
                    <div class="flex items-center space-x-4">
                        <span>Score: <span id="p-score-display" class="font-semibold">${pScore}</span></span>
                        <div class="flex items-center text-gray-800">
                            <i class="fas fa-clock mr-2"></i>
                            <span id="p-time" class="font-mono">${pTimeLeft}</span>s
                        </div>
                    </div>
                </div>
            </div>
        `;

        // attach listeners
        const optionButtons = pQuizContainer.querySelectorAll(".option-btn");
        optionButtons.forEach(btn => {
            btn.addEventListener("click", (e) => {
                const selected = parseInt(e.currentTarget.getAttribute("data-choice"), 10);
                pHandleAnswer(selected, e.currentTarget);
            });
        });

        // update main timer display if present
        if (pTimerDisplay) pTimerDisplay.textContent = pTimeLeft;

        pStartTimer();
    }

    // --------------------------
    // Timer logic
    // --------------------------
    function pStartTimer() {
        const timeEl = document.getElementById("p-time");
        clearInterval(pTimer);
        pTimer = setInterval(() => {
            pTimeLeft--;
            if (timeEl) timeEl.textContent = pTimeLeft;
            if (pTimerDisplay) pTimerDisplay.textContent = pTimeLeft;
            if (pTimeLeft <= 0) {
                clearInterval(pTimer);
                pHandleTimeout();
            }
        }, 1000);
    }

    function pDisableOptionButtons() {
        const btns = pQuizContainer.querySelectorAll(".option-btn");
        btns.forEach(b => { 
            b.disabled = true;
            b.classList.remove('hover:border-green-500', 'hover:bg-green-50', 'hover:shadow-md');
            b.classList.add('cursor-not-allowed', 'opacity-75');
        });
    }

    // --------------------------
    // Answer handling
    // --------------------------
    function pHandleAnswer(selected, btnEl) {
        clearInterval(pTimer);
        const q = passwordQuestions[pIndex];
        const feedbackEl = document.getElementById("p-feedback");
        pDisableOptionButtons();

        // Visual feedback on chosen button
        if (selected === q.answer) {
            pScore += q.points || 1;
            btnEl.classList.add("bg-green-100", "border-green-500", "text-green-800");
            if (feedbackEl) { 
                feedbackEl.textContent = "✅ Correct! " + (q.explanation || "Excellent password security knowledge!");
                feedbackEl.className = "mt-4 p-3 rounded-lg bg-green-100 border border-green-300 text-green-800";
                feedbackEl.classList.remove('hidden');
            }
            const scoreDisplay = document.getElementById("p-score-display");
            if (scoreDisplay) scoreDisplay.textContent = pScore;
        } else {
            btnEl.classList.add("bg-red-100", "border-red-500", "text-red-800");
            // Highlight correct answer
            const correctBtn = pQuizContainer.querySelector(`.option-btn[data-choice="${q.answer}"]`);
            if (correctBtn) {
                correctBtn.classList.add("bg-green-100", "border-green-500", "text-green-800");
            }
            if (feedbackEl) { 
                feedbackEl.textContent = `❌ Incorrect! ${q.explanation || `Correct answer: ${q.options[q.answer]}`}`;
                feedbackEl.className = "mt-4 p-3 rounded-lg bg-red-100 border border-red-300 text-red-800";
                feedbackEl.classList.remove('hidden');
            }
        }

        // increment index BEFORE calling pLoadQuestion so we don't re-process same index
        pIndex++;
        setTimeout(pLoadQuestion, 2500);
    }

    // --------------------------
    // Timeout handling
    // --------------------------
    function pHandleTimeout() {
        const q = passwordQuestions[pIndex];
        const feedbackEl = document.getElementById("p-feedback");
        pDisableOptionButtons();
        
        // Highlight correct answer
        const correctBtn = pQuizContainer.querySelector(`.option-btn[data-choice="${q.answer}"]`);
        if (correctBtn) {
            correctBtn.classList.add("bg-green-100", "border-green-500", "text-green-800");
        }
        
        if (feedbackEl) { 
            feedbackEl.textContent = `⏰ Time's up! ${q.explanation || `Correct answer: ${q.options[q.answer]}`}`;
            feedbackEl.className = "mt-4 p-3 rounded-lg bg-orange-100 border border-orange-300 text-orange-800";
            feedbackEl.classList.remove('hidden');
        }

        pIndex++;
        setTimeout(pLoadQuestion, 2500);
    }

    // --------------------------
    // Show results, badges and submit to backend
    // --------------------------
    function pShowResults() {
        clearInterval(pTimer);

        const total = passwordQuestions.length;
        const badge = assignPasswordBadge(pScore, total);
        const percentage = Math.round((pScore / total) * 100);

        // Render results UI
        pQuizContainer.innerHTML = `
            <div class="results-card text-center fade-in">
                <div class="bg-gradient-to-r from-green-600 to-teal-600 text-white p-8 rounded-t-xl">
                    <h2 class="text-3xl font-bold mb-2">Password Security Quiz Completed!</h2>
                    <p class="text-green-100">Authentication Security Assessment</p>
                </div>
                
                <div class="bg-white p-8 rounded-b-xl shadow-lg">
                    <div class="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
                        <div class="text-center">
                            <div class="text-2xl font-bold text-gray-800">${pScore}</div>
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
                        <p class="text-sm text-gray-600">Password security level: 
                            <span class="font-semibold ${percentage >= 80 ? 'text-green-600' : percentage >= 60 ? 'text-yellow-600' : 'text-red-600'}">
                                ${percentage >= 80 ? 'Expert' : percentage >= 60 ? 'Intermediate' : 'Beginner'}
                            </span>
                        </p>
                    </div>

                    <div id="p-earned-badge" class="mb-8"></div>
                    
                    <div class="space-y-3 md:space-y-0 md:space-x-3 md:flex md:justify-center">
                        <button id="p-restart-quiz" class="w-full md:w-auto px-6 py-3 rounded-lg bg-green-600 text-white hover:bg-green-700 transition duration-150 font-medium">
                            <i class="fas fa-redo mr-2"></i>Restart Quiz
                        </button>
                        <button id="p-go-home" class="w-full md:w-auto px-6 py-3 rounded-lg bg-gray-600 text-white hover:bg-gray-700 transition duration-150 font-medium">
                            <i class="fas fa-home mr-2"></i>Back to Home
                        </button>
                        <button id="p-view-board" class="w-full md:w-auto px-6 py-3 rounded-lg bg-blue-600 text-white hover:bg-blue-700 transition duration-150 font-medium">
                            <i class="fas fa-trophy mr-2"></i>View Leaderboard
                        </button>
                    </div>

                    <!-- Password Strength Assessment -->
                    <div class="mt-8 p-4 bg-blue-50 border border-blue-200 rounded-lg">
                        <h4 class="font-semibold text-blue-800 mb-2 flex items-center justify-center">
                            <i class="fas fa-key mr-2"></i>Your Password Security Level
                        </h4>
                        <div class="space-y-3">
                            <div class="flex items-center justify-between">
                                <span class="text-sm text-blue-700">Password Knowledge</span>
                                <div class="w-32 bg-gray-200 rounded-full h-2">
                                    <div class="bg-green-600 h-2 rounded-full" style="width: ${percentage}%"></div>
                                </div>
                                <span class="text-sm font-medium text-blue-800">${percentage}%</span>
                            </div>
                            <div class="text-xs text-blue-600 text-center">
                                ${percentage >= 80 ? 'Excellent! You have strong password security knowledge.' : 
                                  percentage >= 60 ? 'Good! Continue improving your password practices.' : 
                                  'Keep learning! Review password security best practices.'}
                            </div>
                        </div>
                    </div>

                    <!-- Password Security Checklist -->
                    <div class="mt-4 p-4 bg-green-50 border border-green-200 rounded-lg">
                        <h4 class="font-semibold text-green-800 mb-3 flex items-center justify-center">
                            <i class="fas fa-check-circle mr-2"></i>Password Security Checklist
                        </h4>
                        <div class="grid grid-cols-1 md:grid-cols-2 gap-2 text-sm text-green-700">
                            <div class="flex items-center ${pScore >= 8 ? 'text-green-600' : 'text-gray-400'}">
                                <i class="fas fa-${pScore >= 8 ? 'check' : 'times'}-circle mr-2"></i>
                                <span>Use 12+ character passwords</span>
                            </div>
                            <div class="flex items-center ${pScore >= 7 ? 'text-green-600' : 'text-gray-400'}">
                                <i class="fas fa-${pScore >= 7 ? 'check' : 'times'}-circle mr-2"></i>
                                <span>Enable two-factor authentication</span>
                            </div>
                            <div class="flex items-center ${pScore >= 6 ? 'text-green-600' : 'text-gray-400'}">
                                <i class="fas fa-${pScore >= 6 ? 'check' : 'times'}-circle mr-2"></i>
                                <span>Use a password manager</span>
                            </div>
                            <div class="flex items-center ${pScore >= 5 ? 'text-green-600' : 'text-gray-400'}">
                                <i class="fas fa-${pScore >= 5 ? 'check' : 'times'}-circle mr-2"></i>
                                <span>Avoid password reuse</span>
                            </div>
                            <div class="flex items-center ${pScore >= 4 ? 'text-green-600' : 'text-gray-400'}">
                                <i class="fas fa-${pScore >= 4 ? 'check' : 'times'}-circle mr-2"></i>
                                <span>Update passwords regularly</span>
                            </div>
                            <div class="flex items-center ${pScore >= 3 ? 'text-green-600' : 'text-gray-400'}">
                                <i class="fas fa-${pScore >= 3 ? 'check' : 'times'}-circle mr-2"></i>
                                <span>Use passphrases when possible</span>
                            </div>
                        </div>
                    </div>

                    <!-- Quick Security Actions -->
                    <div class="mt-4 p-4 bg-purple-50 border border-purple-200 rounded-lg">
                        <h4 class="font-semibold text-purple-800 mb-2 flex items-center justify-center">
                            <i class="fas fa-bolt mr-2"></i>Quick Security Actions
                        </h4>
                        <div class="text-sm text-purple-700 space-y-2">
                            <p><strong>🔒 Enable 2FA</strong> on your important accounts today</p>
                            <p><strong>📱 Install a password manager</strong> like Bitwarden or 1Password</p>
                            <p><strong>🔄 Update weak passwords</strong> starting with email and banking</p>
                            <p><strong>📧 Check haveibeenpwned.com</strong> for compromised accounts</p>
                        </div>
                    </div>
                </div>
            </div>
        `;

        // display badge visually
        const badgeEl = document.getElementById("p-earned-badge");
        if (badgeEl) {
            let badgeClass = "bg-gradient-to-r from-gray-400 to-gray-600 text-white";
            let icon = "🔑";
            
            if (badge.includes("Pro")) {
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
                    <div class="text-lg font-semibold mb-2 text-gray-700">🎉 Password Security Complete! You Earned:</div>
                    <div class="badge-display ${badgeClass} text-xl py-4 px-8 rounded-full inline-block font-bold shadow-lg border-2 border-white">
                        ${icon} ${escapeHtml(badge)}
                    </div>
                </div>
            `;
        }

        // Hook buttons
        document.getElementById("p-restart-quiz").addEventListener("click", () => {
            pIndex = 0; 
            pScore = 0;
            fetchQuestions(); // Reload questions from database
        });
        document.getElementById("p-go-home").addEventListener("click", () => window.location.href = "/");
        document.getElementById("p-view-board").addEventListener("click", () => window.location.href = "/simple_leaderboard");

        // Prepare payload to backend — include both 'badge' and 'badges' for compatibility
        const payload = {
            name: username || "Anonymous",
            category: "password",
            score: pScore,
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
    window.__passwordQuiz = {
        getState: () => ({ pIndex, pScore, pTimeLeft, totalQuestions: passwordQuestions.length }),
        restart: () => { pIndex = 0; pScore = 0; fetchQuestions(); },
        getQuestions: () => passwordQuestions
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