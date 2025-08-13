# 💼 Simulasi Wawancara - PERUSAHAAN MATA

Aplikasi ini adalah simulasi wawancara berbasis web yang didukung oleh LLaMA 3.2 (via Ollama) dan LangChain. Kandidat akan diwawancarai secara otomatis oleh bot HR profesional berdasarkan posisi yang dilamar dan tingkat pendidikan.

## 🧩 Fitur Utama

- Wawancara interaktif berbasis Streamlit
- Evaluasi otomatis setiap jawaban kandidat
- Deteksi bahasa otomatis (ID/EN)
- Penilaian akhir dan keputusan rekrutmen
- Export laporan wawancara ke PDF

---

## ⚙️ Instalasi

### 1. **Clone repositori**

```bash
git clone https://github.com/namauser/namarepo.git
cd namarepo
```

### 2. **Buat dan aktifkan virtual environment (opsional tapi disarankan)**

```bash
python -m venv venv
source venv/bin/activate  # Linux/macOS
venv\Scripts\activate     # Windows
```

### 3. **Instalasi dependencies**

```bash
pip install -r requirements.txt
```

Jika file `requirements.txt` belum ada, gunakan ini:

```bash
pip install streamlit pandas fpdf langchain langchain-community langdetect
```

> ⚠️ Untuk menjalankan Ollama, pastikan Anda sudah menginstalnya dan memiliki model `llama3.2`:

```bash
ollama run llama3:3.2b
```

---

## 🚀 Cara Menjalankan Aplikasi

```bash
streamlit run main.py
```

Aplikasi akan terbuka otomatis di browser (biasanya di `http://localhost:8501`).

---

## 📝 Catatan

- Model default yang digunakan adalah `llama3.2` via Ollama. Jika tidak tersedia, aplikasi mencoba fallback ke `OpenAI` (jika ada), atau ke respons dummy untuk pengujian lokal.
- PDF wawancara akan tersedia untuk diunduh setelah wawancara selesai.

---

## 📂 Struktur Proyek

```
├── main.py             # UI Streamlit
├── logic.py            # Logika bot wawancara & evaluasi
├── README.md           # Panduan penggunaan
└── requirements.txt    # (Opsional) Daftar dependencies
```
