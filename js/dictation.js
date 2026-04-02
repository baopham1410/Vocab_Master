import { db } from './config.js';
import { collection, getDocs, query, limit } from "https://www.gstatic.com/firebasejs/10.8.0/firebase-firestore.js";
import './navbar.js';

let questions = [];
let currentIndex = 0;
let currentMode = 'eng'; // 'eng' hoặc 'vie'

// DOM Elements
const audioEl = document.getElementById('q-audio');
const imgEl = document.getElementById('q-image');
const userInput = document.getElementById('user-input');
const inputLabel = document.getElementById('input-label');
const resultBox = document.getElementById('result-box');
const btnCheck = document.getElementById('btn-check');
const btnNext = document.getElementById('btn-next');
const btnHint = document.getElementById('btn-hint');

// 1. Tải dữ liệu
async function loadData() {
    try {
        // Lấy tạm 10 câu toeic part 1 để luyện
        const q = query(collection(db, "toeic_part1"), limit(20));
        const snapshot = await getDocs(q);
        snapshot.forEach(doc => questions.push(doc.data()));
        
        if (questions.length > 0) {
            loadQuestion(0);
        }
    } catch (e) { console.error(e); }
}

// 2. Hiển thị câu hỏi
function loadQuestion(index) {
    currentIndex = index;
    const data = questions[index];
    
    // Reset giao diện
    userInput.value = "";
    userInput.disabled = false;
    userInput.classList.remove('is-valid', 'is-invalid');
    resultBox.classList.add('d-none');
    btnNext.disabled = true;
    btnCheck.disabled = false;
    document.getElementById('current-index').innerText = index + 1;

    // Load Audio & Ảnh
    audioEl.src = data.audioUrl;
    imgEl.src = data.imageUrl;
    
    // Tự động focus vào ô nhập
    userInput.focus();
}

// 3. Xử lý chuyển chế độ (Anh / Việt)
document.querySelectorAll('input[name="mode"]').forEach(radio => {
    radio.addEventListener('change', (e) => {
        currentMode = e.target.id === 'mode-eng' ? 'eng' : 'vie';
        // Đổi hướng dẫn
        if(currentMode === 'eng') {
            inputLabel.innerText = "Nghe và viết lại những gì bạn nghe thấy (Tiếng Anh):";
            userInput.placeholder = "Ví dụ: A woman is typing...";
        } else {
            inputLabel.innerText = "Nghe và dịch sang tiếng Việt:";
            userInput.placeholder = "Ví dụ: Một người phụ nữ đang gõ...";
        }
    });
});

// 4. Logic Kiểm tra (QUAN TRỌNG)
btnCheck.addEventListener('click', checkAnswer);
userInput.addEventListener('keypress', (e) => { if(e.key === 'Enter') { e.preventDefault(); checkAnswer(); }});

function checkAnswer() {
    const data = questions[currentIndex];
    const userText = userInput.value.trim();
    
    // Lấy đáp án dựa theo chế độ
    const correctAnswer = currentMode === 'eng' ? data.transcript : data.translation;
    
    if (!correctAnswer) {
        alert("Câu này chưa có dữ liệu đáp án cho chế độ này!");
        return;
    }

    // Chuẩn hóa chuỗi để so sánh (Bỏ dấu câu, viết thường, bỏ khoảng trắng thừa)
    const normUser = normalizeText(userText);
    const normCorrect = normalizeText(correctAnswer);

    resultBox.classList.remove('d-none');
    document.getElementById('correct-result-display').innerText = correctAnswer;
    document.getElementById('user-result-display').innerText = userText;

    if (normUser === normCorrect) {
        // ĐÚNG
        userInput.classList.add('is-valid');
        document.getElementById('result-title').innerHTML = '<span class="text-success"><i class="bi bi-check-circle"></i> Chính xác tuyệt đối!</span>';
        // Phát âm thanh 'ting' nếu muốn
    } else {
        // SAI HOẶC GẦN ĐÚNG
        userInput.classList.add('is-invalid');
        document.getElementById('result-title').innerHTML = '<span class="text-danger"><i class="bi bi-exclamation-triangle"></i> Chưa chính xác lắm</span>';
    }

    // Cho phép qua câu sau
    btnNext.disabled = false;
    btnCheck.disabled = true;
    userInput.disabled = true; // Khóa ô nhập
}

// Hàm chuẩn hóa chuỗi (Giúp so sánh thông minh hơn)
function normalizeText(text) {
    return text.toLowerCase()
               .replace(/[.,\/#!$%\^&\*;:{}=\-_`~()]/g,"") // Bỏ dấu câu
               .replace(/\s{2,}/g," ") // Bỏ khoảng trắng thừa
               .trim();
}

// 5. Nút Gợi ý (Hiện chữ cái đầu mỗi từ)
btnHint.addEventListener('click', () => {
    const data = questions[currentIndex];
    const target = currentMode === 'eng' ? data.transcript : data.translation;
    
    if(!target) return;

    // Logic: Biến "A woman is typing" thành "A w____ i_ t_____"
    const words = target.split(' ');
    const hintText = words.map(w => w[0] + '_'.repeat(w.length - 1)).join(' ');
    
    userInput.value = hintText;
    userInput.focus();
});

// 6. Nút ẩn/hiện ảnh
document.getElementById('btn-toggle-img').addEventListener('click', () => {
    const img = document.getElementById('q-image');
    img.style.display = img.style.display === 'none' ? 'block' : 'none';
});

// 7. Chuyển câu
btnNext.addEventListener('click', () => {
    if (currentIndex < questions.length - 1) {
        loadQuestion(currentIndex + 1);
    } else {
        alert("Đã hết bài luyện tập!");
    }
});

loadData();