/* --- BIẾN TOÀN CỤC --- */
let currentIndex = 0;
let vocabList = [];

/* --- 1. HÀM LƯU TIẾN ĐỘ --- */
function saveProgress(wordId, status) {
    if (!wordId) return;
    
    // Gọi API để lưu vào Database
    fetch('/api/update_progress', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ id: wordId, status: status })
    })
    .then(res => res.json())
    .then(data => console.log(`Đã lưu ID ${wordId}: ${status}`));
}

/* --- 2. LOGIC FLASHCARD (SRS) --- */
function initFlashcards(data) {
    vocabList = data;
    if (vocabList.length > 0) {
        renderCard(currentIndex);
    }
}

function renderCard(index) {
    if (vocabList.length === 0) return;
    
    const wordObj = vocabList[index];
    const cardElement = document.getElementById('flashcard-element');
    const actionButtons = document.getElementById('action-buttons');

    // Reset trạng thái: Úp thẻ lại, ẩn nút chọn
    cardElement.classList.remove('flipped');
    if (actionButtons) {
        actionButtons.style.opacity = '0';
        actionButtons.style.pointerEvents = 'none';
    }
    
    setTimeout(() => {
        document.getElementById('card-word').innerText = wordObj.word;
        document.getElementById('card-phonetic').innerText = `${wordObj.phonetic || ''} (${wordObj.type || ''})`;
        document.getElementById('card-meaning').innerText = wordObj.meaning;
    }, 200);
}

function toggleFlip() {
    const card = document.getElementById('flashcard-element');
    card.classList.toggle('flipped');

    if (card.classList.contains('flipped')) {
        const currentWord = vocabList[currentIndex].word;
        playAudio(currentWord);

        const btns = document.getElementById('action-buttons');
        if (btns) {
            btns.style.opacity = '1';
            btns.style.pointerEvents = 'auto';
        }
    }
}

// Xử lý khi bấm nút "Đã thuộc" hoặc "Chưa thuộc" ở Flashcard
function handleResult(status) {
    if (vocabList.length === 0) return;
    const currentWord = vocabList[currentIndex];

    // Lưu vào DB
    saveProgress(currentWord.id, status);

    // Chuyển từ tiếp theo
    currentIndex++;
    if (currentIndex >= vocabList.length) {
        window.location.reload();
    } else {
        renderCard(currentIndex);
    }
}

/* --- 3. LOGIC ÂM THANH (AI TTS) --- */
function playAudio(word) {
    if (!word) return;

    fetch('/api/audio', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ word: word })
    })
    .then(response => response.blob())
    .then(blob => {
        const audioUrl = URL.createObjectURL(blob);
        const audio = new Audio(audioUrl);
        audio.play();
    })
    .catch(err => console.error("Lỗi phát âm:", err));
}

/* --- 4. LOGIC QUIZ GAME (ĐÃ CẬP NHẬT: THẮNG LÀ TĂNG LEVEL) --- */
function checkQuizAnswer(selectedOption, correctOption, btnElement, wordId) {
    const buttons = document.querySelectorAll('.option-btn');
    buttons.forEach(btn => btn.disabled = true);

    let streak = parseInt(localStorage.getItem('quizStreak') || '0');

    if (selectedOption === correctOption) {
        // --- ĐÚNG ---
        // [QUAN TRỌNG] Thêm dòng này để tăng Level
        saveProgress(wordId, 'known'); 

        btnElement.classList.remove('btn-outline-dark');
        btnElement.classList.add('btn-success');
        
        // Cộng điểm Streak
        streak++;
        localStorage.setItem('quizStreak', streak);
        document.getElementById('streak-display').innerText = streak;

    } else {
        // --- SAI ---
        // Lưu là chưa thuộc
        saveProgress(wordId, 'unknown');

        btnElement.classList.remove('btn-outline-dark');
        btnElement.classList.add('btn-danger');
        btnElement.classList.add('shake');
        
        // Reset Streak
        streak = 0;
        localStorage.setItem('quizStreak', 0);
        document.getElementById('streak-display').innerText = 0;
        
        // Hiện đáp án đúng
        buttons.forEach(btn => {
            if (btn.innerText.trim() === correctOption) {
                btn.classList.remove('btn-outline-dark');
                btn.classList.add('btn-success');
            }
        });
    }
    
    setTimeout(() => {
        location.reload(); 
    }, 1500);
}

/* --- 5. LOGIC GAME SPELLING (ĐÃ CẬP NHẬT: THẮNG LÀ TĂNG LEVEL) --- */
function checkSpelling(correctWord, wordId) {
    const inputEl = document.getElementById('user-input');
    const checkBtn = document.getElementById('btn-check');
    const nextBtn = document.getElementById('btn-next');
    const feedbackEl = document.getElementById('correct-answer');

    const userAns = inputEl.value.trim().toLowerCase();
    const correctAns = correctWord.trim().toLowerCase();

    if (userAns === correctAns) {
        // --- ĐÚNG ---
        // [QUAN TRỌNG] Thêm dòng này để tăng Level
        saveProgress(wordId, 'known');

        inputEl.classList.add('is-valid');
        inputEl.classList.remove('is-invalid');
        
        checkBtn.style.display = 'none';
        nextBtn.style.display = 'block';
        
    } else {
        // --- SAI ---
        saveProgress(wordId, 'unknown');

        inputEl.classList.add('is-invalid');
        inputEl.classList.add('shake');
        setTimeout(() => inputEl.classList.remove('shake'), 500);
        
        feedbackEl.style.display = 'block';
        
        checkBtn.style.display = 'none';
        nextBtn.style.display = 'block';
        nextBtn.classList.remove('btn-success');
        nextBtn.classList.add('btn-secondary');
    }
}
