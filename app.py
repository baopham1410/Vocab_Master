from flask import Flask, render_template, request, redirect, url_for, session, jsonify, send_file, flash
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import or_ 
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

# --- CẤU HÌNH DATABASE & UPLOAD ---
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///vocab.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'uploads'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# --- CẤU HÌNH TESSERACT OCR ---
# Đảm bảo đường dẫn này đúng với máy bạn (Ổ C)
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

db = SQLAlchemy(app)

# --- MODEL ---
class Word(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    word = db.Column(db.String(100), nullable=False)
    phonetic = db.Column(db.String(100))
    type = db.Column(db.String(50))
    meaning = db.Column(db.String(200), nullable=False)
    level = db.Column(db.Integer, default=0)
    next_review = db.Column(db.DateTime, default=datetime.now)

with app.app_context():
    db.create_all()

# --- ROUTES CHÍNH ---

@app.route('/')
def index():
    count = Word.query.count()
    due_count = Word.query.filter(Word.next_review <= datetime.now()).count()
    return render_template('index.html', count=count, due_count=due_count)

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files: return redirect(request.url)
    file = request.files['file']
    if file.filename == '': return redirect(request.url)
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
    file.save(filepath)
    try:
        if filepath.endswith('.csv'): df = pd.read_csv(filepath)
        else: df = pd.read_excel(filepath)
        for _, row in df.iterrows():
            if not Word.query.filter_by(word=row['word']).first():
                new_word = Word(
                    word=str(row['word']),
                    phonetic=str(row.get('phonetic', '')),
                    type=str(row.get('type', '')),
                    meaning=str(row['meaning'])
                )
                db.session.add(new_word)
        db.session.commit()
    except Exception as e:
        print(f"Lỗi: {e}")
    return redirect(url_for('index'))

@app.route('/flashcard')
def flashcard():
    words = Word.query.filter(Word.next_review <= datetime.now()).all()
    if not words: return render_template('flashcard.html', words=[], finished=True)
    words_dict = [{
        'id': w.id, 'word': w.word, 'phonetic': w.phonetic, 
        'type': w.type, 'meaning': w.meaning
    } for w in words]
    return render_template('flashcard.html', words=words_dict, finished=False)

# --- ROUTES GAME ---

@app.route('/game/quiz')
def quiz_game():
    words = Word.query.all()
    if len(words) < 4: return "Cần ít nhất 4 từ vựng!", 400
    question_word = random.choice(words)
    distractors = random.sample([w.meaning for w in words if w.id != question_word.id], 3)
    options = distractors + [question_word.meaning]
    random.shuffle(options)
    q_dict = {'id': question_word.id, 'word': question_word.word}
    return render_template('quiz.html', word=q_dict, options=options, correct=question_word.meaning)

@app.route('/game/spelling')
def spelling_game():
    words = Word.query.all()
    if len(words) < 1: return "Cần ít nhất 1 từ vựng!", 400
    target_word = random.choice(words)
    word_dict = {
        'id': target_word.id, 'word': target_word.word, 'meaning': target_word.meaning,
        'type': target_word.type, 'phonetic': target_word.phonetic
    }
    return render_template('spelling.html', word=word_dict)

# --- TÍNH NĂNG SCAN ẢNH (OCR) ---

@app.route('/scan')
def scan_page():
    return render_template('scan.html')

@app.route('/api/ocr', methods=['POST'])
def extract_text_from_image():
    if 'image' not in request.files: return jsonify({'error': 'Không có ảnh'}), 400
    file = request.files['image']
    img = Image.open(file)
    try:
        text = pytesseract.image_to_string(img, lang='eng')
        # Giữ lại xuống dòng để hiển thị đẹp
        lines = [line.strip() for line in text.split('\n')]
        clean_text = "\n".join(lines)
        return jsonify({'text': clean_text})
    except Exception as e:
        print(f"Lỗi OCR: {e}")
        return jsonify({'error': 'Lỗi xử lý ảnh!'}), 500

# --- TÍNH NĂNG DỊCH THUẬT ---

@app.route('/translate')
def translate_page():
    return render_template('translate.html')

@app.route('/api/quick_translate', methods=['POST'])
def quick_translate():
    data = request.json
    text = data.get('text', '').strip()
    if not text: return jsonify({'error': 'Vui lòng nhập từ'}), 400
    existing_word = Word.query.filter(Word.word.ilike(text)).first()
    exists = True if existing_word else False
    translator = Translator()
    meaning, word_type = "", "noun"
    try:
        translated = translator.translate(text, src='en', dest='vi')
        meaning = translated.text
        if translated.extra_data and 'all-parts-of-speech' in translated.extra_data:
             word_type = translated.extra_data['all-parts-of-speech'][0]
    except: meaning = "Không tìm thấy nghĩa"
    phonetic_ipa = ipa.convert(text) 
    if "*" in phonetic_ipa: phonetic_ipa = "" 
    else: phonetic_ipa = f"/{phonetic_ipa}/"
    return jsonify({
        'word': text, 'meaning': meaning, 'type': word_type,
        'phonetic': phonetic_ipa, 'exists': exists
    })

@app.route('/save_translation', methods=['POST'])
def save_translation():
    word = request.form.get('word')
    meaning = request.form.get('meaning')
    word_type = request.form.get('type')
    phonetic = request.form.get('phonetic') or ""
    if Word.query.filter_by(word=word).first():
        flash('Từ này đã có trong từ điển rồi!', 'warning')
    else:
        new_word = Word(word=word, meaning=meaning, type=word_type, phonetic=phonetic)
        db.session.add(new_word)
        db.session.commit()
        flash('Đã lưu từ mới thành công!', 'success')
    return redirect(url_for('vocabulary_list'))

# --- [MỚI] API LƯU TỪ KHÔNG LOAD LẠI TRANG (AJAX) ---
@app.route('/api/save_word_async', methods=['POST'])
def save_word_async():
    data = request.json
    word = data.get('word')
    meaning = data.get('meaning')
    word_type = data.get('type')
    phonetic = data.get('phonetic')

    if Word.query.filter_by(word=word).first():
        return jsonify({'success': False, 'message': 'Từ này đã có rồi!'})
    
    try:
        new_word = Word(word=word, meaning=meaning, type=word_type, phonetic=phonetic)
        db.session.add(new_word)
        db.session.commit()
        return jsonify({'success': True, 'message': 'Đã lưu thành công!'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

# --- APIs HỆ THỐNG ---

@app.route('/api/update_progress', methods=['POST'])
def update_progress():
    data = request.json
    word = Word.query.get(data.get('id'))
    if not word: return jsonify({'success': False})
    if data.get('status') == 'known':
        interval = 1 if word.level == 0 else (3 if word.level == 1 else (7 if word.level == 2 else 14 * (word.level - 2)))
        word.level += 1
        word.next_review = datetime.now() + timedelta(days=interval)
    else:
        word.level = 0
        word.next_review = datetime.now()
    db.session.commit()
    return jsonify({'success': True})

@app.route('/api/audio', methods=['POST'])
def get_audio():
    data = request.json
    word = data.get('word', '')
    if not word: return "No word provided", 400
    try:
        fp = BytesIO()
        gTTS(text=word, lang='en').write_to_fp(fp)
        fp.seek(0)
        return send_file(fp, mimetype='audio/mpeg')
    except Exception: return "Error", 500

@app.route('/api/check_answer', methods=['POST'])
def check_answer():
    data = request.json
    is_correct = data['user_answer'] == data['correct_answer']
    return jsonify({'result': is_correct})

# --- DANH SÁCH TỪ VỰNG ---

@app.route('/vocabulary')
def vocabulary_list():
    search_query = request.args.get('q', '').strip()
    filter_level = request.args.get('level', '')
    sort_by = request.args.get('sort', 'newest')
    query = Word.query
    if search_query:
        query = query.filter(or_(Word.word.ilike(f'%{search_query}%'), Word.meaning.ilike(f'%{search_query}%')))
    if filter_level.isdigit():
        query = query.filter(Word.level == int(filter_level))
    if sort_by == 'alpha_asc': query = query.order_by(Word.word.asc())
    elif sort_by == 'alpha_desc': query = query.order_by(Word.word.desc())
    elif sort_by == 'oldest': query = query.order_by(Word.id.asc())
    elif sort_by == 'level_desc': query = query.order_by(Word.level.desc())
    else: query = query.order_by(Word.id.desc())
    words = query.all()
    return render_template('list.html', words=words, now=datetime.now())

@app.route('/delete/<int:id>')
def delete_word(id):
    word = Word.query.get_or_404(id)
    db.session.delete(word)
    db.session.commit()
    return redirect(url_for('vocabulary_list'))

if __name__ == '__main__':
    app.run(debug=True)