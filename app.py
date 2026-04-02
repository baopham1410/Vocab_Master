from flask import Flask, render_template, request, redirect, url_for, session, jsonify, send_file, flash
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import or_ 
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from gtts import gTTS
from io import BytesIO
from datetime import datetime, timedelta
from googletrans import Translator
import eng_to_ipa as ipa
import pandas as pd
import os
import random
import pytesseract
from PIL import Image

app = Flask(__name__)
app.secret_key = 'bao_secret_key'

# --- CẤU HÌNH ---
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///vocab.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'uploads'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Đường dẫn Tesseract (Sửa lại nếu cần)
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

db = SQLAlchemy(app)

# --- CẤU HÌNH ĐĂNG NHẬP ---
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login' # Nếu chưa đăng nhập thì đá về trang login

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# --- MODELS ---

# 1. Bảng Người dùng (MỚI)
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    # Quan hệ: 1 User có nhiều Word
    words = db.relationship('Word', backref='owner', lazy=True)

# 2. Bảng Từ vựng (Cập nhật có user_id)
class Word(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    word = db.Column(db.String(100), nullable=False)
    phonetic = db.Column(db.String(100))
    type = db.Column(db.String(50))
    meaning = db.Column(db.String(200), nullable=False)
    level = db.Column(db.Integer, default=0)
    next_review = db.Column(db.DateTime, default=datetime.now)
    # [QUAN TRỌNG] Từ này của ai?
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

with app.app_context():
    db.create_all()

# --- ROUTES ĐĂNG NHẬP / ĐĂNG KÝ ---

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        # Kiểm tra trùng tên
        if User.query.filter_by(username=username).first():
            flash('Tên đăng nhập đã tồn tại!', 'danger')
            return redirect(url_for('register'))
        
        # Tạo user mới (Mã hóa mật khẩu)
        hashed_pw = generate_password_hash(password, method='pbkdf2:sha256')
        new_user = User(username=username, password_hash=hashed_pw)
        db.session.add(new_user)
        db.session.commit()
        
        flash('Đăng ký thành công! Hãy đăng nhập.', 'success')
        return redirect(url_for('login'))
        
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            return redirect(url_for('index'))
        else:
            flash('Sai tên đăng nhập hoặc mật khẩu', 'danger')
            
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Đã đăng xuất', 'info')
    return redirect(url_for('login'))

# --- ROUTES CHÍNH (Đã thêm @login_required và lọc theo user) ---

@app.route('/')
@login_required # Bắt buộc đăng nhập mới được vào
def index():
    # Chỉ đếm từ của người đang đăng nhập
    count = Word.query.filter_by(user_id=current_user.id).count()
    due_count = Word.query.filter_by(user_id=current_user.id).filter(Word.next_review <= datetime.now()).count()
    return render_template('index.html', count=count, due_count=due_count, user=current_user)

@app.route('/upload', methods=['POST'])
@login_required
def upload_file():
    if 'file' not in request.files: return redirect(request.url)
    file = request.files['file']
    if file.filename == '': return redirect(request.url)
    
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
    file.save(filepath)
    
    try:
        if filepath.endswith('.csv'): df = pd.read_csv(filepath)
        else: df = pd.read_excel(filepath)
        
        count_added = 0
        for _, row in df.iterrows():
            # Chỉ kiểm tra trùng trong từ điển của user hiện tại
            if not Word.query.filter_by(user_id=current_user.id, word=row['word']).first():
                new_word = Word(
                    word=str(row['word']),
                    phonetic=str(row.get('phonetic', '')),
                    type=str(row.get('type', '')),
                    meaning=str(row['meaning']),
                    owner=current_user # Gán chủ sở hữu
                )
                db.session.add(new_word)
                count_added += 1
        db.session.commit()
        flash(f'Đã thêm {count_added} từ mới!', 'success')
    except Exception as e:
        print(e)
        flash('Lỗi đọc file!', 'danger')
        
    return redirect(url_for('index'))

@app.route('/vocabulary')
@login_required
def vocabulary_list():
    q = request.args.get('q', '').strip()
    level = request.args.get('level', '')
    sort = request.args.get('sort', 'newest')

    # [QUAN TRỌNG] Luôn bắt đầu bằng việc lọc theo User hiện tại
    query = Word.query.filter_by(user_id=current_user.id)

    if q:
        query = query.filter(or_(Word.word.ilike(f'%{q}%'), Word.meaning.ilike(f'%{q}%')))
    if level.isdigit():
        query = query.filter(Word.level == int(level))

    if sort == 'alpha_asc': query = query.order_by(Word.word.asc())
    elif sort == 'alpha_desc': query = query.order_by(Word.word.desc())
    elif sort == 'level_desc': query = query.order_by(Word.level.desc())
    else: query = query.order_by(Word.id.desc())

    words = query.all()
    return render_template('list.html', words=words, now=datetime.now())

# ... CÁC ROUTES KHÁC (Flashcard, Game...) CŨNG CẦN SỬA TƯƠNG TỰ ...
# (Mình viết ngắn gọn các route còn lại đã được update logic user)

@app.route('/flashcard')
@login_required
def flashcard():
    # Lọc từ của User
    words = Word.query.filter_by(user_id=current_user.id).filter(Word.next_review <= datetime.now()).all()
    if not words: return render_template('flashcard.html', words=[], finished=True)
    
    words_dict = [{'id': w.id, 'word': w.word, 'phonetic': w.phonetic, 'meaning': w.meaning} for w in words]
    return render_template('flashcard.html', words=words_dict, finished=False)

@app.route('/save_translation', methods=['POST'])
@login_required
def save_translation():
    word = request.form.get('word')
    # Chỉ check trùng của user này
    if Word.query.filter_by(user_id=current_user.id, word=word).first():
        flash('Đã có rồi!', 'warning')
    else:
        new_word = Word(
            word=word, 
            meaning=request.form.get('meaning'), 
            type=request.form.get('type'), 
            phonetic=request.form.get('phonetic'),
            owner=current_user # [QUAN TRỌNG]
        )
        db.session.add(new_word)
        db.session.commit()
        flash('Đã lưu!', 'success')
    return redirect(url_for('vocabulary_list'))

@app.route('/api/save_word_async', methods=['POST'])
@login_required
def save_word_async():
    data = request.json
    word = data.get('word')
    
    if Word.query.filter_by(user_id=current_user.id, word=word).first():
        return jsonify({'success': False, 'message': 'Từ này đã có trong kho của bạn!'})
    
    try:
        new_word = Word(
            word=word, 
            meaning=data.get('meaning'), 
            type=data.get('type'), 
            phonetic=data.get('phonetic'),
            owner=current_user
        )
        db.session.add(new_word)
        db.session.commit()
        return jsonify({'success': True, 'message': 'Đã lưu!'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

# Các API OCR, Audio, Translate giữ nguyên (không cần user_id vì nó là công cụ chung)
@app.route('/scan')
@login_required
def scan_page(): return render_template('scan.html')

@app.route('/translate')
@login_required
def translate_page(): return render_template('translate.html')

# (Giữ nguyên các hàm API /api/ocr, /api/audio, /api/quick_translate như cũ)
# ... Bạn copy lại các hàm API đó vào đây ...
# Để code gọn, mình chỉ note là các API logic không đổi, chỉ thêm @login_required nếu muốn chặn người ngoài

# ... (Copy lại đoạn API OCR, Audio, Translate từ code cũ vào đây) ...
# Lưu ý: Nhớ thêm dòng này vào đầu các hàm API để bảo mật:
# @login_required 

# API OCR
@app.route('/api/ocr', methods=['POST'])
def extract_text_from_image():
    if 'image' not in request.files: return jsonify({'error': 'No image'}), 400
    img = Image.open(request.files['image'])
    text = pytesseract.image_to_string(img, lang='eng')
    return jsonify({'text': "\n".join([line.strip() for line in text.split('\n')])})

# API Audio
@app.route('/api/audio', methods=['POST'])
def get_audio():
    try:
        fp = BytesIO()
        gTTS(text=request.json.get('word'), lang='en').write_to_fp(fp)
        fp.seek(0)
        return send_file(fp, mimetype='audio/mpeg')
    except: return "Error", 500

# API Translate
@app.route('/api/quick_translate', methods=['POST'])
def quick_translate():
    text = request.json.get('text', '').strip()
    if not text: return jsonify({'error': 'Empty'}), 400
    
    # Kiểm tra xem User hiện tại có từ này chưa
    exists = False
    if current_user.is_authenticated:
        exists = True if Word.query.filter_by(user_id=current_user.id, word=text).first() else False
        
    translator = Translator()
    try:
        t = translator.translate(text, src='en', dest='vi')
        meaning, w_type = t.text, "noun"
        if t.extra_data and 'all-parts-of-speech' in t.extra_data: w_type = t.extra_data['all-parts-of-speech'][0]
    except: meaning, w_type = "Error", "noun"
    
    ipa_txt = ipa.convert(text)
    phonetic = "" if "*" in ipa_txt else f"/{ipa_txt}/"
    
    return jsonify({'word': text, 'meaning': meaning, 'type': w_type, 'phonetic': phonetic, 'exists': exists})

# Các hàm xóa, update tiến độ cũng cần filter theo user_id
@app.route('/api/update_progress', methods=['POST'])
@login_required
def update_progress():
    data = request.json
    # Chỉ update nếu từ đó thuộc về user hiện tại
    word = Word.query.filter_by(id=data.get('id'), user_id=current_user.id).first()
    if word:
        if data.get('status') == 'known':
            interval = 1 if word.level == 0 else (3 if word.level == 1 else (7 if word.level == 2 else 14 * (word.level - 2)))
            word.level += 1; word.next_review = datetime.now() + timedelta(days=interval)
        else: word.level = 0; word.next_review = datetime.now()
        db.session.commit()
    return jsonify({'success': True})

@app.route('/delete/<int:id>')
@login_required
def delete_word(id):
    # Chỉ xóa được từ của mình
    word = Word.query.filter_by(id=id, user_id=current_user.id).first_or_404()
    db.session.delete(word)
    db.session.commit()
    return redirect(url_for('vocabulary_list'))

# Game Route (Tạm thời lấy word của user đó để chơi)
@app.route('/game/quiz')
@login_required
def quiz_game():
    words = Word.query.filter_by(user_id=current_user.id).all()
    if len(words) < 4: return render_template('layout.html', content="Bạn cần nạp ít nhất 4 từ vựng để chơi!") # Xử lý tạm
    
    q_word = random.choice(words)
    distractors = random.sample([w.meaning for w in words if w.id != q_word.id], 3)
    options = distractors + [q_word.meaning]
    random.shuffle(options)
    return render_template('quiz.html', word={'id': q_word.id, 'word': q_word.word}, options=options, correct=q_word.meaning)

@app.route('/game/spelling')
@login_required
def spelling_game():
    words = Word.query.filter_by(user_id=current_user.id).all()
    if len(words) < 1: return "Cần ít nhất 1 từ vựng"
    t_word = random.choice(words)
    return render_template('spelling.html', word={'id': t_word.id, 'word': t_word.word, 'meaning': t_word.meaning, 'type': t_word.type, 'phonetic': t_word.phonetic})

if __name__ == '__main__':
    app.run(debug=True)