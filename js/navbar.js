import { auth } from './config.js';
import { onAuthStateChanged, signOut } from "https://www.gstatic.com/firebasejs/10.8.0/firebase-auth.js";


if (!document.querySelector('script[src*="bootstrap.bundle.min.js"]')) {
    const script = document.createElement('script');
    script.src = "https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js";
    document.body.appendChild(script);
}

// 1. HTML cho Menu
const navbarHTML = `
<nav class="navbar navbar-expand-lg fixed-top" style="background: rgba(255,255,255,0.95); backdrop-filter: blur(10px); border-bottom: 1px solid #eee;">
    <div class="container">
       <a class="navbar-brand fw-bold fs-3 d-flex align-items-center" href="/">
    <img src="logo.svg" alt="Logo" width="40" height="40" class="me-2 rounded-3 shadow-sm">
    
    <span style="background: linear-gradient(45deg, #2575fc, #6a11cb); -webkit-background-clip: text; -webkit-text-fill-color: transparent;">Vocab Master</span>
</a>
        <button class="navbar-toggler border-0 shadow-none" type="button" data-bs-toggle="collapse" data-bs-target="#navbarNav">
            <span class="bi bi-list fs-2 text-dark"></span>
        </button>
        <div class="collapse navbar-collapse" id="navbarNav">
            <ul class="navbar-nav ms-auto align-items-center gap-2" id="nav-links">
                </ul>
        </div>
    </div>
</nav>
`;

// 2. HTML cho Footer (Đã cập nhật Clean URLs)
const footerHTML = `
<footer class="bg-white py-5 mt-5 border-top">
    <div class="container">
        <div class="row gy-4">
            <div class="col-lg-5 col-md-12 text-center text-lg-start">
                <h5 class="fw-bold gradient-text mb-3">Vocab Master</h5>
                <p class="text-muted">Nền tảng học từ vựng tiếng Anh thông minh, giúp bạn làm chủ ngôn ngữ mỗi ngày.</p>
                <p class="small text-muted">Developed by <span class="fw-bold text-dark">Phạm Quốc Bảo</span></p>
            </div>

            <div class="col-lg-3 col-6">
                <h6 class="fw-bold text-dark mb-3">Liên kết</h6>
                <ul class="list-unstyled text-muted">
                    <li class="mb-2"><a href="/" class="text-decoration-none text-secondary">Trang chủ</a></li>
                    <li class="mb-2"><a href="list" class="text-decoration-none text-secondary">Kho từ vựng</a></li>
                    <li class="mb-2"><a href="game" class="text-decoration-none text-secondary">Trò chơi</a></li>
                </ul>
            </div>

            <div class="col-lg-4 col-6">
                <h6 class="fw-bold text-dark mb-3">Hỗ trợ & Báo lỗi</h6>
                <ul class="list-unstyled">
                    <li class="mb-3">
                        <a href="mailto:phambao141005@gmail.com?subject=[Báo Lỗi Vocab Master] - Tên lỗi&body=Mô tả vấn đề bạn gặp phải:" 
                           class="btn btn-outline-danger btn-sm rounded-pill px-3 fw-bold">
                            <i class="bi bi-bug-fill me-2"></i>Báo lỗi hệ thống
                        </a>
                    </li>
                    <li class="mb-2">
                        <a href="https://github.com/baopham1410" target="_blank" class="text-decoration-none text-secondary">
                            <i class="bi bi-github me-2"></i>Github: baopham1410
                        </a>
                    </li>
                    <li>
                        <a href="mailto:phambao141005@gmail.com" class="text-decoration-none text-secondary">
                            <i class="bi bi-envelope me-2"></i>phambao141005@gmail.com
                        </a>
                    </li>
                </ul>
            </div>
        </div>

        <hr class="my-4 text-muted">
        
        <div class="text-center small text-muted">
            © 2026 Vocab Master Project. All rights reserved.
        </div>
    </div>
</footer>
`;
// 3. Chèn Menu và Footer
document.body.insertAdjacentHTML('afterbegin', navbarHTML);
document.body.insertAdjacentHTML('beforeend', footerHTML);

// 4. Logic Đăng nhập & Link không đuôi .html
onAuthStateChanged(auth, (user) => {
    const navLinks = document.getElementById('nav-links');
    
    if (user) {
        const name = user.email.split('@')[0];
        
        navLinks.innerHTML = `
            <li class="nav-item">
                <a href="list" class="nav-link fw-bold text-dark"><i class="bi bi-database me-1"></i> Kho từ</a>
            </li>

            <li class="nav-item dropdown">
                <a class="nav-link dropdown-toggle fw-bold text-dark" href="#" role="button" data-bs-toggle="dropdown" aria-expanded="false">
                    <i class="bi bi-joystick me-1"></i> Game
                </a>
                <ul class="dropdown-menu border-0 shadow rounded-3 p-2">
                    <li>
                        <a class="dropdown-item rounded-2 py-2 mb-1" href="quiz">
                            <i class="bi bi-controller text-info me-2"></i>Trắc nghiệm (Quiz)
                        </a>
                    </li>
                    <li>
                        <a class="dropdown-item rounded-2 py-2" href="spelling">
                            <i class="bi bi-keyboard text-warning me-2"></i>Chính tả (Spelling)
                        </a>
                    </li>
                </ul>
            </li>

            <li class="nav-item">
                <a href="flashcard" class="btn btn-primary rounded-pill px-3 shadow-sm">
                    <i class="bi bi-lightning-charge-fill me-1"></i> Học
                </a>
            </li>

            <li class="nav-item d-flex gap-1">
                <a href="translate" class="btn btn-sm btn-outline-primary rounded-pill" title="Dịch thuật"><i class="bi bi-translate"></i></a>
                <a href="scan" class="btn btn-sm btn-outline-warning rounded-pill" title="Scan ảnh"><i class="bi bi-camera"></i></a>
                <a href="upload" class="btn btn-sm btn-outline-success rounded-pill" title="Nạp Excel"><i class="bi bi-file-earmark-spreadsheet"></i></a>
                <a href="help" class="btn btn-sm btn-outline-info rounded-pill" title="Hướng dẫn sử dụng"><i class="bi bi-question-circle"></i></a>
            </li>
            
            <li class="nav-item ms-lg-3 border-start ps-lg-3 d-flex align-items-center gap-2 mt-2 mt-lg-0">
                <span class="fw-bold text-primary small d-none d-lg-inline">${name}</span>
                <button id="btnLogout" class="btn btn-sm btn-danger rounded-pill shadow-sm px-3">
                    <i class="bi bi-box-arrow-right"></i> <span class="d-lg-none">Đăng xuất</span>
                </button>
            </li>
        `;
        
        setTimeout(() => {
            const btnLogout = document.getElementById('btnLogout');
            if(btnLogout) {
                btnLogout.addEventListener('click', () => {
                    signOut(auth).then(() => window.location.href = "login");
                });
            }
        }, 500);

    } else {
        navLinks.innerHTML = `
            <li class="nav-item"><a href="login" class="btn btn-outline-primary rounded-pill px-4 fw-bold me-2">Đăng Nhập</a></li>
            <li class="nav-item"><a href="register" class="btn btn-primary rounded-pill px-4 fw-bold shadow-sm">Đăng Ký</a></li>
        `;
    }
});