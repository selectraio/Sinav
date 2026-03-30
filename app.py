import streamlit as st
import os
import json
import pickle
from pathlib import Path
import hashlib

st.set_page_config(
    page_title="Komite Soru-Slayt Eşleştirici",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.main-header {
    background: linear-gradient(135deg, #1e3a5f 0%, #2d6a9f 100%);
    padding: 2rem;
    border-radius: 12px;
    color: white;
    margin-bottom: 2rem;
    text-align: center;
}

.stat-card {
    background: white;
    border: 1px solid #e0e7ff;
    border-radius: 10px;
    padding: 1.2rem;
    text-align: center;
    box-shadow: 0 2px 8px rgba(0,0,0,0.06);
}

.stat-number {
    font-size: 2rem;
    font-weight: 700;
    color: #1e3a5f;
}

.stat-label {
    font-size: 0.85rem;
    color: #6b7280;
    margin-top: 0.2rem;
}

.match-card {
    background: white;
    border-left: 4px solid #2d6a9f;
    border-radius: 8px;
    padding: 1rem 1.2rem;
    margin-bottom: 1rem;
    box-shadow: 0 1px 6px rgba(0,0,0,0.07);
}

.match-score-high { border-left-color: #10b981; }
.match-score-mid  { border-left-color: #f59e0b; }
.match-score-low  { border-left-color: #ef4444; }

.score-badge {
    display: inline-block;
    padding: 0.2rem 0.6rem;
    border-radius: 20px;
    font-size: 0.8rem;
    font-weight: 600;
}

.badge-high { background: #d1fae5; color: #065f46; }
.badge-mid  { background: #fef3c7; color: #92400e; }
.badge-low  { background: #fee2e2; color: #991b1b; }

.question-box {
    background: #f0f7ff;
    border: 1px solid #bfdbfe;
    border-radius: 8px;
    padding: 1rem;
    margin-bottom: 0.5rem;
}

.answer-box {
    background: #f0fdf4;
    border: 1px solid #bbf7d0;
    border-radius: 8px;
    padding: 1rem;
    margin-bottom: 0.5rem;
}

.slide-box {
    background: #fefce8;
    border: 1px solid #fde68a;
    border-radius: 8px;
    padding: 1rem;
}

.progress-bar-container {
    background: #e5e7eb;
    border-radius: 10px;
    height: 8px;
    margin-top: 0.3rem;
}

.stButton > button {
    background: linear-gradient(135deg, #1e3a5f, #2d6a9f);
    color: white;
    border: none;
    border-radius: 8px;
    padding: 0.5rem 1.5rem;
    font-weight: 500;
    transition: all 0.2s;
}

.stButton > button:hover {
    transform: translateY(-1px);
    box-shadow: 0 4px 12px rgba(45,106,159,0.4);
}

.tab-content {
    padding: 1rem 0;
}

.keyword-chip {
    display: inline-block;
    background: #dbeafe;
    color: #1e40af;
    padding: 0.15rem 0.5rem;
    border-radius: 12px;
    font-size: 0.78rem;
    margin: 0.1rem;
}

div[data-testid="stExpander"] {
    border: 1px solid #e0e7ff;
    border-radius: 10px;
    margin-bottom: 0.5rem;
}
</style>
""", unsafe_allow_html=True)


def load_session_data():
    if 'processed_data' not in st.session_state:
        st.session_state.processed_data = {}
    if 'lessons' not in st.session_state:
        st.session_state.lessons = {}
    if 'processing_done' not in st.session_state:
        st.session_state.processing_done = False


def save_cache(data, cache_file="cache.pkl"):
    cache_path = Path("cache") / cache_file
    cache_path.parent.mkdir(exist_ok=True)
    with open(cache_path, "wb") as f:
        pickle.dump(data, f)


def load_cache(cache_file="cache.pkl"):
    cache_path = Path("cache") / cache_file
    if cache_path.exists():
        with open(cache_path, "rb") as f:
            return pickle.load(f)
    return None


def main():
    load_session_data()

    st.markdown("""
    <div class="main-header">
        <h1>🏥 Komite Soru-Slayt Eşleştirici</h1>
        <p style="margin:0; opacity:0.85;">PDF slaytlarınızı ve sınav sorularınızı yükleyin → Otomatik eşleştirme → Ders bazlı PDF çıktısı</p>
    </div>
    """, unsafe_allow_html=True)

    # Sidebar navigation
    with st.sidebar:
        st.image("https://img.icons8.com/fluency/96/medical-doctor.png", width=60)
        st.markdown("## 📚 Navigasyon")
        page = st.radio(
            "Sayfa seç:",
            ["🏠 Ana Sayfa", "📤 Dosya Yükle", "⚙️ İşlem & Analiz", "🔍 Eşleştirme Sonuçları", "📄 PDF Oluştur", "📊 İstatistikler"],
            label_visibility="collapsed"
        )
        st.markdown("---")
        st.markdown("### 💡 Nasıl Çalışır?")
        st.markdown("""
        1. **Slayt PDF'lerini** yükle  
        2. **Soru PDF'lerini** yükle  
        3. **Analiz et** butonuna bas  
        4. **Eşleştirmeleri** incele  
        5. **PDF indir**
        """)

        if st.session_state.processing_done:
            st.markdown("---")
            st.success("✅ Analiz tamamlandı!")
            data = st.session_state.processed_data
            st.metric("Toplam Soru", data.get('total_questions', 0))
            st.metric("Toplam Slayt", data.get('total_slides', 0))
            st.metric("Ders Sayısı", data.get('total_lessons', 0))

    # Page routing
    page_map = {
        "🏠 Ana Sayfa": page_home,
        "📤 Dosya Yükle": page_upload,
        "⚙️ İşlem & Analiz": page_process,
        "🔍 Eşleştirme Sonuçları": page_results,
        "📄 PDF Oluştur": page_generate_pdf,
        "📊 İstatistikler": page_stats,
    }
    page_map[page]()


def page_home():
    col1, col2, col3, col4 = st.columns(4)
    metrics = [
        ("📄", "Slayt PDF", st.session_state.processed_data.get('total_slides', 0)),
        ("❓", "Toplam Soru", st.session_state.processed_data.get('total_questions', 0)),
        ("🔗", "Eşleşme", st.session_state.processed_data.get('total_matches', 0)),
        ("📚", "Ders", st.session_state.processed_data.get('total_lessons', 0)),
    ]
    for col, (icon, label, val) in zip([col1, col2, col3, col4], metrics):
        col.markdown(f"""
        <div class="stat-card">
            <div style="font-size:1.8rem">{icon}</div>
            <div class="stat-number">{val}</div>
            <div class="stat-label">{label}</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("## 🚀 Nasıl Başlarsınız?")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.info("**Adım 1:** Sol menüden **'Dosya Yükle'** sayfasına gidin. Slayt PDF'lerinizi ve soru PDF'lerinizi yükleyin.")
    with c2:
        st.info("**Adım 2:** **'İşlem & Analiz'** sayfasında dersleri tanımlayın ve analizi başlatın.")
    with c3:
        st.info("**Adım 3:** **'PDF Oluştur'** sayfasından her ders için ayrı PDF indirin.")


def page_upload():
    st.markdown("## 📤 Dosya Yükleme")

    tab1, tab2 = st.tabs(["📊 Slayt PDF'leri", "❓ Soru PDF'leri"])

    with tab1:
        st.markdown("### Ders Slaytlarını Yükle")
        st.info("Her ders için ayrı PDF yükleyebilirsiniz ya da tüm slaytları tek PDF olarak yükleyin.")
        uploaded_slides = st.file_uploader(
            "Slayt PDF'lerini seçin",
            type=["pdf"],
            accept_multiple_files=True,
            key="slides_uploader",
            help="Birden fazla PDF seçebilirsiniz"
        )
        if uploaded_slides:
            st.success(f"✅ {len(uploaded_slides)} slayt PDF'i yüklendi")
            for f in uploaded_slides:
                st.markdown(f"- 📄 **{f.name}** ({f.size // 1024} KB)")
            if st.button("💾 Slaytları Kaydet", key="save_slides"):
                save_uploaded_files(uploaded_slides, "slides")
                st.session_state['slides_saved'] = [f.name for f in uploaded_slides]
                st.session_state['slides_files'] = uploaded_slides
                st.success("Slaytlar kaydedildi!")

    with tab2:
        st.markdown("### Sınav Sorularını Yükle")
        st.info("Komiteden çıkmış soruların bulunduğu PDF'leri yükleyin.")
        uploaded_questions = st.file_uploader(
            "Soru PDF'lerini seçin",
            type=["pdf"],
            accept_multiple_files=True,
            key="questions_uploader"
        )
        if uploaded_questions:
            st.success(f"✅ {len(uploaded_questions)} soru PDF'i yüklendi")
            for f in uploaded_questions:
                st.markdown(f"- ❓ **{f.name}** ({f.size // 1024} KB)")
            if st.button("💾 Soruları Kaydet", key="save_questions"):
                save_uploaded_files(uploaded_questions, "questions")
                st.session_state['questions_saved'] = [f.name for f in uploaded_questions]
                st.session_state['questions_files'] = uploaded_questions
                st.success("Sorular kaydedildi!")


def save_uploaded_files(files, folder):
    path = Path("uploads") / folder
    path.mkdir(parents=True, exist_ok=True)
    for f in files:
        with open(path / f.name, "wb") as out:
            out.write(f.getbuffer())


def page_process():
    st.markdown("## ⚙️ İşlem & Analiz")

    st.markdown("### 1️⃣ Ders Tanımları")
    st.info("Her derse bir isim verin. Sistem bu ismi kullanarak slaytları ve soruları gruplandıracak.")

    if 'lessons_config' not in st.session_state:
        st.session_state.lessons_config = [
            {"name": "Anatomi", "keywords": "kemik, kas, sinir, damar, organ"},
            {"name": "Fizyoloji", "keywords": "fonksiyon, mekanizma, homeostaz, refleks"},
            {"name": "Biyokimya", "keywords": "enzim, protein, DNA, metabolizma"},
        ]

    lessons_config = st.session_state.lessons_config

    # Add new lesson
    with st.expander("➕ Yeni Ders Ekle"):
        nc1, nc2 = st.columns([2, 3])
        new_name = nc1.text_input("Ders Adı", key="new_lesson_name")
        new_kw = nc2.text_input("Anahtar Kelimeler (virgülle ayırın)", key="new_lesson_kw")
        if st.button("Ekle"):
            if new_name:
                lessons_config.append({"name": new_name, "keywords": new_kw})
                st.session_state.lessons_config = lessons_config
                st.rerun()

    # Show existing lessons
    for i, lesson in enumerate(lessons_config):
        c1, c2, c3 = st.columns([2, 3, 1])
        lesson['name'] = c1.text_input(f"Ders {i+1}", value=lesson['name'], key=f"ln_{i}")
        lesson['keywords'] = c2.text_input("Anahtar kelimeler", value=lesson['keywords'], key=f"lk_{i}")
        if c3.button("🗑️", key=f"del_{i}"):
            lessons_config.pop(i)
            st.session_state.lessons_config = lessons_config
            st.rerun()

    st.markdown("---")
    st.markdown("### 2️⃣ Eşleştirme Ayarları")

    col1, col2 = st.columns(2)
    with col1:
        min_score = st.slider("Minimum Eşleşme Skoru (%)", 0, 100, 40,
                              help="Bu değerin altındaki eşleşmeler gösterilmez")
        method = st.selectbox("Eşleştirme Yöntemi",
                              ["TF-IDF + Cosine Similarity", "BM25", "Anahtar Kelime Tabanlı"],
                              help="TF-IDF en doğru sonucu verir")
    with col2:
        top_slides = st.slider("Soru başına max slayt sayısı", 1, 10, 3)
        dedup = st.checkbox("Tekrar soruları otomatik tespit et", value=True)

    st.markdown("---")
    st.markdown("### 3️⃣ Analizi Başlat")

    slides_ready = Path("uploads/slides").exists() and any(Path("uploads/slides").iterdir()) if Path("uploads/slides").exists() else False
    questions_ready = Path("uploads/questions").exists() and any(Path("uploads/questions").iterdir()) if Path("uploads/questions").exists() else False

    # Also check session state uploads
    slides_in_session = 'slides_files' in st.session_state
    questions_in_session = 'questions_files' in st.session_state

    if not (slides_ready or slides_in_session):
        st.warning("⚠️ Önce slayt PDF'lerini yükleyin!")
    if not (questions_ready or questions_in_session):
        st.warning("⚠️ Önce soru PDF'lerini yükleyin!")

    if st.button("🚀 ANALİZİ BAŞLAT", use_container_width=True):
        run_analysis(lessons_config, min_score, top_slides, dedup, method)


def run_analysis(lessons_config, min_score, top_slides, dedup, method):
    import time

    progress = st.progress(0)
    status = st.empty()

    status.info("📖 PDF'ler okunuyor...")
    progress.progress(10)
    time.sleep(0.5)

    # Extract text from uploaded PDFs
    slide_texts = extract_all_pdfs("slides")
    question_texts = extract_all_pdfs("questions")

    # Also from session state
    if 'slides_files' in st.session_state:
        for f in st.session_state['slides_files']:
            f.seek(0)
            texts = extract_pdf_text(f.read(), f.name)
            slide_texts.extend(texts)

    if 'questions_files' in st.session_state:
        for f in st.session_state['questions_files']:
            f.seek(0)
            texts = extract_pdf_text(f.read(), f.name)
            question_texts.extend(texts)

    status.info("🔍 Sorular analiz ediliyor...")
    progress.progress(30)
    time.sleep(0.5)

    questions = parse_questions(question_texts)
    if dedup:
        questions = deduplicate_questions(questions)

    status.info("📊 Slaytlar indeksleniyor...")
    progress.progress(50)
    time.sleep(0.5)

    slides = parse_slides(slide_texts)

    status.info("🔗 Eşleştirme yapılıyor...")
    progress.progress(70)
    time.sleep(0.5)

    matches = match_questions_to_slides(questions, slides, top_slides, min_score, method)

    status.info("📚 Ders grupları oluşturuluyor...")
    progress.progress(85)
    time.sleep(0.5)

    lessons = assign_to_lessons(matches, lessons_config)

    status.info("✅ Tamamlandı!")
    progress.progress(100)

    st.session_state.processed_data = {
        'total_questions': len(questions),
        'total_slides': len(slides),
        'total_matches': sum(len(m['matched_slides']) for m in matches),
        'total_lessons': len(lessons),
        'questions': questions,
        'slides': slides,
        'matches': matches,
        'lessons': lessons,
    }
    st.session_state.processing_done = True
    st.session_state.lessons_config = lessons_config

    st.success(f"✅ Analiz tamamlandı! {len(questions)} soru, {len(slides)} slayt, {len(lessons)} ders")
    st.balloons()


def extract_all_pdfs(folder):
    texts = []
    path = Path("uploads") / folder
    if not path.exists():
        return texts
    for pdf_file in path.glob("*.pdf"):
        with open(pdf_file, "rb") as f:
            page_texts = extract_pdf_text(f.read(), pdf_file.name)
            texts.extend(page_texts)
    return texts


def extract_pdf_text(pdf_bytes, filename="unknown.pdf"):
    """Extract text from PDF bytes, returns list of {page, text, source}"""
    pages = []
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        for i, page in enumerate(doc):
            text = page.get_text()
            if text.strip():
                pages.append({
                    'page': i + 1,
                    'text': text,
                    'source': filename
                })
        doc.close()
    except Exception as e:
        # Fallback: try pdfplumber
        try:
            import pdfplumber
            import io
            with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
                for i, page in enumerate(pdf.pages):
                    text = page.extract_text() or ""
                    if text.strip():
                        pages.append({
                            'page': i + 1,
                            'text': text,
                            'source': filename
                        })
        except Exception as e2:
            st.warning(f"PDF okunamadı: {filename} ({str(e2)[:60]})")
    return pages


def parse_questions(question_texts):
    """Parse questions from extracted text"""
    import re
    questions = []
    seen_hashes = set()

    for page_data in question_texts:
        text = page_data['text']
        source = page_data['source']

        # Try to detect numbered questions
        # Patterns: "1.", "1)", "Soru 1:", "Q1.", etc.
        patterns = [
            r'(?:^|\n)\s*(\d+)\s*[.)\-:]\s*(.+?)(?=\n\s*\d+\s*[.)\-:]|\Z)',
            r'(?:^|\n)\s*(?:Soru|SORU|Q)\s*(\d+)\s*[.)\-:]\s*(.+?)(?=\n\s*(?:Soru|SORU|Q)\s*\d+|\Z)',
        ]

        found = False
        for pattern in patterns:
            matches = re.findall(pattern, text, re.DOTALL | re.MULTILINE)
            if matches and len(matches) > 0:
                for num, q_text in matches:
                    q_text = q_text.strip()
                    if len(q_text) < 20:
                        continue
                    # Deduplicate by hash
                    q_hash = hashlib.md5(q_text[:100].encode()).hexdigest()
                    if q_hash not in seen_hashes:
                        seen_hashes.add(q_hash)
                        # Try to extract answer options
                        answer = extract_answer(q_text)
                        questions.append({
                            'id': len(questions) + 1,
                            'number': num,
                            'text': q_text,
                            'answer': answer,
                            'source': source,
                            'page': page_data['page'],
                            'hash': q_hash,
                            'keywords': extract_keywords(q_text),
                        })
                found = True

        if not found:
            # Treat entire page as one block, split by blank lines
            blocks = [b.strip() for b in text.split('\n\n') if len(b.strip()) > 30]
            for block in blocks:
                q_hash = hashlib.md5(block[:100].encode()).hexdigest()
                if q_hash not in seen_hashes:
                    seen_hashes.add(q_hash)
                    questions.append({
                        'id': len(questions) + 1,
                        'number': str(len(questions) + 1),
                        'text': block,
                        'answer': extract_answer(block),
                        'source': source,
                        'page': page_data['page'],
                        'hash': q_hash,
                        'keywords': extract_keywords(block),
                    })

    return questions


def extract_answer(text):
    """Try to extract answer from question text"""
    import re
    # Look for answer patterns like "Cevap: A", "Answer: B", "Yanıt: C"
    answer_patterns = [
        r'(?:Cevap|cevap|CEVAP|Yanıt|yanıt|Answer|answer)\s*[:\-]\s*([A-Ea-e])',
        r'\n\s*([A-E])\s*[\.\)]\s*(?:doğru|DOĞRU|correct|CORRECT)',
    ]
    for pattern in answer_patterns:
        match = re.search(pattern, text)
        if match:
            return match.group(1).upper()
    return None


def extract_keywords(text):
    """Extract meaningful keywords from text"""
    import re
    # Remove common Turkish stop words
    stop_words = {'ve', 'veya', 'ile', 'için', 'bu', 'bir', 'olan', 'olan', 'de', 'da',
                  'ne', 'mi', 'mı', 'mu', 'mü', 'ki', 'en', 'çok', 'az', 'her', 'hangi',
                  'the', 'a', 'an', 'is', 'are', 'was', 'were', 'of', 'in', 'on', 'at'}
    words = re.findall(r'\b[a-zA-ZçğıöşüÇĞİÖŞÜ]{4,}\b', text.lower())
    keywords = [w for w in words if w not in stop_words]
    # Return top 10 most frequent
    from collections import Counter
    freq = Counter(keywords)
    return [w for w, _ in freq.most_common(10)]


def deduplicate_questions(questions):
    """Remove duplicate questions using similarity"""
    seen = set()
    unique = []
    for q in questions:
        # Use first 80 chars as fingerprint
        fp = q['text'][:80].lower().strip()
        fp_hash = hashlib.md5(fp.encode()).hexdigest()
        if fp_hash not in seen:
            seen.add(fp_hash)
            unique.append(q)
    return unique


def parse_slides(slide_texts):
    """Parse slides from extracted text"""
    slides = []
    for page_data in slide_texts:
        text = page_data['text'].strip()
        if not text:
            continue
        lines = text.split('\n')
        title = next((l.strip() for l in lines if len(l.strip()) > 5), f"Slayt {page_data['page']}")
        slides.append({
            'id': len(slides) + 1,
            'title': title[:80],
            'text': text,
            'source': page_data['source'],
            'page': page_data['page'],
            'keywords': extract_keywords(text),
        })
    return slides


def match_questions_to_slides(questions, slides, top_n, min_score, method):
    """Match each question to most relevant slides"""
    if not questions or not slides:
        return []

    try:
        if method == "TF-IDF + Cosine Similarity":
            return tfidf_match(questions, slides, top_n, min_score)
        elif method == "BM25":
            return bm25_match(questions, slides, top_n, min_score)
        else:
            return keyword_match(questions, slides, top_n, min_score)
    except Exception as e:
        st.warning(f"Eşleştirme hatası: {e}. Anahtar kelime yöntemine geçiliyor.")
        return keyword_match(questions, slides, top_n, min_score)


def tfidf_match(questions, slides, top_n, min_score):
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    import numpy as np

    slide_texts = [s['text'] for s in slides]
    question_texts = [q['text'] for q in questions]

    all_texts = slide_texts + question_texts
    vectorizer = TfidfVectorizer(max_features=5000, ngram_range=(1, 2))
    tfidf_matrix = vectorizer.fit_transform(all_texts)

    slide_matrix = tfidf_matrix[:len(slides)]
    question_matrix = tfidf_matrix[len(slides):]

    similarities = cosine_similarity(question_matrix, slide_matrix)

    matches = []
    for i, q in enumerate(questions):
        scores = similarities[i]
        top_indices = np.argsort(scores)[::-1][:top_n]
        matched = []
        for idx in top_indices:
            score = float(scores[idx]) * 100
            if score >= min_score:
                matched.append({
                    'slide': slides[idx],
                    'score': round(score, 1)
                })
        matches.append({
            'question': q,
            'matched_slides': matched
        })
    return matches


def bm25_match(questions, slides, top_n, min_score):
    try:
        from rank_bm25 import BM25Okapi
        tokenized = [s['text'].lower().split() for s in slides]
        bm25 = BM25Okapi(tokenized)
        matches = []
        for q in questions:
            query = q['text'].lower().split()
            scores = bm25.get_scores(query)
            max_s = max(scores) if max(scores) > 0 else 1
            norm = [(i, (s / max_s) * 100) for i, s in enumerate(scores)]
            top = sorted(norm, key=lambda x: x[1], reverse=True)[:top_n]
            matched = [{'slide': slides[i], 'score': round(s, 1)} for i, s in top if s >= min_score]
            matches.append({'question': q, 'matched_slides': matched})
        return matches
    except ImportError:
        return keyword_match(questions, slides, top_n, min_score)


def keyword_match(questions, slides, top_n, min_score):
    matches = []
    for q in questions:
        q_keywords = set(q['keywords'])
        scored = []
        for s in slides:
            s_keywords = set(s['keywords'])
            if not q_keywords or not s_keywords:
                continue
            intersection = q_keywords & s_keywords
            union = q_keywords | s_keywords
            score = (len(intersection) / len(union)) * 100 if union else 0
            if score >= min_score:
                scored.append({'slide': s, 'score': round(score, 1)})
        scored.sort(key=lambda x: x['score'], reverse=True)
        matches.append({'question': q, 'matched_slides': scored[:top_n]})
    return matches


def assign_to_lessons(matches, lessons_config):
    """Assign matches to lessons based on keywords"""
    lessons = {l['name']: {'config': l, 'matches': []} for l in lessons_config}
    lessons['Diğer'] = {'config': {'name': 'Diğer', 'keywords': ''}, 'matches': []}

    for match in matches:
        q_text = match['question']['text'].lower()
        best_lesson = 'Diğer'
        best_score = 0

        for lesson_name, lesson_data in lessons.items():
            if lesson_name == 'Diğer':
                continue
            keywords = lesson_data['config']['keywords'].lower().split(',')
            score = sum(1 for kw in keywords if kw.strip() and kw.strip() in q_text)
            if score > best_score:
                best_score = score
                best_lesson = lesson_name

        lessons[best_lesson]['matches'].append(match)

    # Remove empty lessons
    return {k: v for k, v in lessons.items() if v['matches']}


def page_results():
    st.markdown("## 🔍 Eşleştirme Sonuçları")

    if not st.session_state.processing_done:
        st.warning("⚠️ Önce analizi çalıştırın!")
        return

    data = st.session_state.processed_data
    lessons = data.get('lessons', {})

    if not lessons:
        st.info("Henüz eşleşme yok.")
        return

    # Lesson selector
    lesson_names = list(lessons.keys())
    selected_lesson = st.selectbox("📚 Ders seçin:", lesson_names)

    lesson_data = lessons[selected_lesson]
    lesson_matches = lesson_data['matches']

    st.markdown(f"### 📖 {selected_lesson} — {len(lesson_matches)} soru")

    # Score filter
    min_display = st.slider("Minimum skor göster:", 0, 100, 30, key="result_filter")

    for match in lesson_matches:
        q = match['question']
        slides = [m for m in match['matched_slides'] if m['score'] >= min_display]

        q_text_short = q['text'][:120] + "..." if len(q['text']) > 120 else q['text']

        with st.expander(f"❓ Soru {q['id']}: {q_text_short}"):
            # Question box
            st.markdown(f"""
            <div class="question-box">
                <strong>📝 Soru:</strong><br>{q['text']}
            </div>
            """, unsafe_allow_html=True)

            if q.get('answer'):
                st.markdown(f"""
                <div class="answer-box">
                    <strong>✅ Cevap:</strong> {q['answer']}
                </div>
                """, unsafe_allow_html=True)

            # Keywords
            if q.get('keywords'):
                chips = ''.join([f'<span class="keyword-chip">{kw}</span>' for kw in q['keywords'][:8]])
                st.markdown(f"<div style='margin:0.5rem 0'>{chips}</div>", unsafe_allow_html=True)

            st.markdown(f"**Kaynak:** {q['source']} — Sayfa {q['page']}")

            if slides:
                st.markdown("---")
                st.markdown(f"**🔗 Eşleşen Slaytlar ({len(slides)} adet):**")
                for sm in slides:
                    slide = sm['slide']
                    score = sm['score']
                    badge_class = "badge-high" if score >= 70 else "badge-mid" if score >= 50 else "badge-low"
                    st.markdown(f"""
                    <div class="slide-box" style="margin-bottom:0.5rem">
                        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.3rem">
                            <strong>📊 {slide['title'][:60]}</strong>
                            <span class="score-badge {badge_class}">%{score}</span>
                        </div>
                        <small style="color:#6b7280">Kaynak: {slide['source']} — Sayfa {slide['page']}</small>
                        <br><small>{slide['text'][:200]}...</small>
                    </div>
                    """, unsafe_allow_html=True)
            else:
                st.info("Bu soru için yeterli skorda slayt bulunamadı.")


def page_generate_pdf():
    st.markdown("## 📄 PDF Oluştur")

    if not st.session_state.processing_done:
        st.warning("⚠️ Önce analizi çalıştırın!")
        return

    data = st.session_state.processed_data
    lessons = data.get('lessons', {})

    st.markdown("### Hangi dersler için PDF oluşturmak istiyorsunuz?")

    lesson_names = list(lessons.keys())
    selected = st.multiselect("Ders seçin:", lesson_names, default=lesson_names)

    col1, col2 = st.columns(2)
    with col1:
        include_slides = st.checkbox("Slayt içeriğini ekle", value=True)
        include_keywords = st.checkbox("Anahtar kelimeleri ekle", value=True)
    with col2:
        include_answers = st.checkbox("Cevapları ekle", value=True)
        include_source = st.checkbox("Kaynak bilgisini ekle", value=False)

    if st.button("🔨 PDF Oluştur", use_container_width=True):
        generate_pdfs(selected, lessons, include_slides, include_keywords, include_answers, include_source)


def generate_pdfs(selected_lessons, lessons, include_slides, include_keywords, include_answers, include_source):
    from fpdf import FPDF
    import tempfile
    import io

    progress = st.progress(0)

    for idx, lesson_name in enumerate(selected_lessons):
        progress.progress(int((idx / len(selected_lessons)) * 100))
        lesson_data = lessons[lesson_name]
        matches = lesson_data['matches']

        pdf = FPDF()
        pdf.set_auto_page_break(auto=True, margin=15)
        pdf.add_page()

        # Try to add Unicode font
        try:
            pdf.add_font('DejaVu', '', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', uni=True)
            pdf.add_font('DejaVu', 'B', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', uni=True)
            font_name = 'DejaVu'
        except:
            font_name = 'Helvetica'

        # Title page
        pdf.set_font(font_name, 'B', 20)
        pdf.set_fill_color(30, 58, 95)
        pdf.set_text_color(255, 255, 255)
        pdf.cell(0, 15, f"  {lesson_name}", ln=True, fill=True)
        pdf.ln(5)
        pdf.set_text_color(0, 0, 0)
        pdf.set_font(font_name, '', 12)
        pdf.cell(0, 8, f"Toplam Soru: {len(matches)}", ln=True)
        pdf.ln(5)
        pdf.line(10, pdf.get_y(), 200, pdf.get_y())
        pdf.ln(8)

        for i, match in enumerate(matches):
            q = match['question']

            # Question header
            pdf.set_fill_color(240, 247, 255)
            pdf.set_font(font_name, 'B', 11)
            q_header = f"Soru {i+1}"
            pdf.cell(0, 9, q_header, ln=True, fill=True)
            pdf.ln(2)

            # Question text
            pdf.set_font(font_name, '', 10)
            safe_text = q['text'].encode('latin-1', 'replace').decode('latin-1') if font_name == 'Helvetica' else q['text']
            pdf.multi_cell(0, 6, safe_text[:500])
            pdf.ln(2)

            # Answer
            if include_answers and q.get('answer'):
                pdf.set_font(font_name, 'B', 10)
                pdf.set_text_color(6, 95, 70)
                ans_text = f"Cevap: {q['answer']}"
                pdf.cell(0, 7, ans_text, ln=True)
                pdf.set_text_color(0, 0, 0)

            # Keywords
            if include_keywords and q.get('keywords'):
                pdf.set_font(font_name, '', 9)
                pdf.set_text_color(100, 100, 100)
                kw_text = "Anahtar: " + ", ".join(q['keywords'][:6])
                pdf.cell(0, 6, kw_text[:100], ln=True)
                pdf.set_text_color(0, 0, 0)

            # Matched slides
            if include_slides and match['matched_slides']:
                pdf.ln(2)
                pdf.set_font(font_name, 'B', 9)
                pdf.cell(0, 6, f"Ilgili Slaytlar ({len(match['matched_slides'])} eslesme):", ln=True)
                for sm in match['matched_slides'][:3]:
                    slide = sm['slide']
                    score = sm['score']
                    pdf.set_font(font_name, '', 9)
                    pdf.set_fill_color(255, 252, 232)
                    slide_header = f"  [{score}%] {slide['title'][:60]}"
                    pdf.cell(0, 6, slide_header, ln=True, fill=True)
                    if include_source:
                        pdf.set_font(font_name, '', 8)
                        pdf.set_text_color(150, 150, 150)
                        src = f"  Kaynak: {slide['source']} - Sayfa {slide['page']}"
                        pdf.cell(0, 5, src, ln=True)
                        pdf.set_text_color(0, 0, 0)
                    # Slide content preview
                    pdf.set_font(font_name, '', 8)
                    preview = slide['text'][:150].replace('\n', ' ')
                    safe_preview = preview.encode('latin-1', 'replace').decode('latin-1') if font_name == 'Helvetica' else preview
                    pdf.multi_cell(0, 5, f"  {safe_preview}...")
                    pdf.ln(1)

            pdf.ln(4)
            pdf.set_draw_color(200, 200, 200)
            pdf.line(10, pdf.get_y(), 200, pdf.get_y())
            pdf.ln(4)

        # Save PDF
        out_dir = Path("outputs")
        out_dir.mkdir(exist_ok=True)
        safe_name = lesson_name.replace(' ', '_').replace('/', '_')
        out_path = out_dir / f"{safe_name}_sorular.pdf"
        pdf.output(str(out_path))

        # Offer download
        with open(out_path, "rb") as f:
            pdf_bytes = f.read()

        st.download_button(
            label=f"⬇️ {lesson_name} PDF'ini İndir ({len(matches)} soru)",
            data=pdf_bytes,
            file_name=f"{safe_name}_sorular.pdf",
            mime="application/pdf",
            key=f"dl_{lesson_name}"
        )

    progress.progress(100)
    st.success("✅ Tüm PDF'ler oluşturuldu!")


def page_stats():
    st.markdown("## 📊 İstatistikler")

    if not st.session_state.processing_done:
        st.warning("⚠️ Önce analizi çalıştırın!")
        return

    data = st.session_state.processed_data
    lessons = data.get('lessons', {})

    if not lessons:
        return

    # Per lesson stats
    st.markdown("### 📚 Ders Bazlı İstatistikler")
    cols = st.columns(min(len(lessons), 4))

    for i, (name, ldata) in enumerate(lessons.items()):
        col = cols[i % len(cols)]
        n = len(ldata['matches'])
        avg_matches = sum(len(m['matched_slides']) for m in ldata['matches']) / max(n, 1)
        col.markdown(f"""
        <div class="stat-card">
            <div style="font-size:1.2rem">📖</div>
            <div style="font-weight:700; color:#1e3a5f; font-size:1.1rem">{name}</div>
            <div class="stat-number">{n}</div>
            <div class="stat-label">Soru</div>
            <div style="font-size:0.8rem; color:#6b7280">{avg_matches:.1f} ort. slayt/soru</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("---")

    # Score distribution
    st.markdown("### 📈 Eşleşme Skoru Dağılımı")
    matches = data.get('matches', [])
    if matches:
        scores = [sm['score'] for m in matches for sm in m['matched_slides']]
        if scores:
            high = sum(1 for s in scores if s >= 70)
            mid = sum(1 for s in scores if 40 <= s < 70)
            low = sum(1 for s in scores if s < 40)
            total = len(scores)

            sc1, sc2, sc3 = st.columns(3)
            sc1.metric("🟢 Yüksek Uyum (≥70%)", high, f"{high/total*100:.0f}%")
            sc2.metric("🟡 Orta Uyum (40-70%)", mid, f"{mid/total*100:.0f}%")
            sc3.metric("🔴 Düşük Uyum (<40%)", low, f"{low/total*100:.0f}%")

    # Questions without matches
    no_match = sum(1 for m in matches if not m['matched_slides'])
    if no_match > 0:
        st.warning(f"⚠️ {no_match} soru için uygun slayt bulunamadı. Anahtar kelimeler veya eşleştirme eşiğini düşürmeyi deneyin.")


if __name__ == "__main__":
    main()
