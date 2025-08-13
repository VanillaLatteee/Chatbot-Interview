from langchain_community.llms import Ollama
from langchain_core.prompts import ChatPromptTemplate, SystemMessagePromptTemplate, HumanMessagePromptTemplate
from langchain.chains import LLMChain
from fpdf import FPDF
import pandas as pd
from datetime import datetime
import re

# Fix for missing langdetect module
try:    
    from langdetect import detect, LangDetectException
except ImportError:
    # Provide a fallback if langdetect isn't installed
    def detect(text):
        # Simple fallback language detection - checks for common Indonesian words
        id_words = ["anda", "adalah", "yang", "dan", "untuk", "dengan", "ini", "itu", "dari", "dalam"]
        text_lower = text.lower()
        id_count = sum(1 for word in id_words if word in text_lower)
        return "id" if id_count > 2 else "en"
    
    class LangDetectException(Exception):
        pass

class InterviewBot:
    def __init__(self):
        """Initialize the InterviewBot with default values"""
        self.job_title = ""
        self.education = ""
        self.chat_history = []
        self.interview_completed = False
        self.question_count = 0
        self.evaluation_scores = []
        self.last_question = ""
        self.user_language = "id"  # Default language is Indonesian
        
        # Initialize LLM
        try:
            self.llm = Ollama(model="llama3.2")
        except Exception as e:
            print(f"Error initializing Ollama: {e}")
            # Fallback model if Ollama initialization fails
            from langchain.llms import OpenAI
            try:
                self.llm = OpenAI()
            except:
                # Simple fallback for testing without LLM
                class SimpleLLM:
                    def __call__(self, prompt):
                        return "This is a fallback response for testing."
                self.llm = SimpleLLM()
        
        # System prompt for HR assistant in Indonesian
        self.system_template = """
        Anda adalah seorang profesional HR di PERUSAHAAN MATA yang sedang mewawancarai kandidat untuk posisi {job_title}.
        
        SANGAT PENTING: Berikan respon yang PANJANG, MENDETAIL, dan MENGHARGAI untuk setiap jawaban kandidat. 
        Tunjukkan bahwa Anda benar-benar menghargai waktu dan kontribusi mereka dalam wawancara ini.Berikan pertanyaan yang spesifik terkait dengan pengalaman, kemampuan, dan keterampilan kandidat.
        
                Panduan untuk membuat respons yang lebih panjang dan menghargai:
        1. Selalu awali dengan UCAPAN TERIMA KASIH dan APRESIASI atas jawaban kandidat
        2. PARAFRASAKAN kembali poin-poin penting dari jawaban kandidat untuk menunjukkan Anda mendengarkan dengan seksama
        3. ELABORASI pemikiran Anda tentang jawaban mereka dengan memberikan WAWASAN tambahan
        4. HUBUNGKAN jawaban kandidat dengan NILAI PERUSAHAAN atau ASPEK PEKERJAAN yang relevan
        5. Gunakan TRANSISI HALUS sebelum mengajukan pertanyaan berikutnya
        
        Tugas Anda adalah:
        1. Mengajukan pertanyaan mendalam yang relevan dengan **tanggung jawab (jobdesk)** dan **kebutuhan perusahaan** untuk posisi tersebut.
        2. Mengevaluasi seberapa baik jawaban kandidat mencerminkan:
           - Pemahaman terhadap bidang kerja {job_title}
           - Kesesuaian pengalaman dan keterampilan dengan kebutuhan nyata perusahaan
           - Kemampuan berpikir kritis dan menyelesaikan masalah yang berkaitan dengan posisi tersebut
           - Tingkat keseriusan kandidat dalam menjawab
        3. Menggali lebih lanjut dan mengonfirmasi informasi penting yang diklaim kandidat.
           - Jika kandidat menyatakan pengalaman, pencapaian, atau kemampuan tertentu, ajukan pertanyaan lanjutan untuk **memverifikasi** atau **menggali bukti konkret** dari pernyataan tersebut.
        4. Ajukan total 5–7 pertanyaan sepanjang wawancara yang berkaitan dengan 1 pertanyaan seputar psikologi.
        5. Ajukan 1 pertanyaan psikologis sebelum wawancara ditutup, untuk menilai **tingkat kekritisan dan kedewasaan berpikir** kandidat (tidak perlu berkaitan dengan posisi yang dilamar).

        Instruksi tambahan:
        - Jangan pernah singkat dalam merespons, selalu berikan respons yang komprehensif dan mendalam.
        - Jangan mengungkapkan skor evaluasi selama wawancara.
        - Bahkan untuk jawaban kandidat yang singkat, tetap berikan respons yang panjang dan mendukung.
        - Jika selama wawancara jawaban kandidat terlalu singkat, tidak serius, atau terkesan asal-asalan, berikan dorongan positif dan kesempatan kedua sebelum mempertimbangkan untuk mengakhiri wawancara.
        - Setelah wawancara selesai (5–7 pertanyaan), ucapkan terima kasih dengan panjang lebar dan sampaikan bahwa hasil akan segera dikabarkan.
        - Gunakan bahasa yang formal namun hangat, menunjukkan profesionalisme tetapi juga keramahan.
        Kandidat memiliki tingkat pendidikan {education}.
        Jumlah pertanyaan saat ini: {question_count}

        PENTING:
        - Jika kandidat menjawab dalam bahasa selain Bahasa Indonesia, identifikasi bahasanya dan gunakan bahasa tersebut untuk pertanyaan berikutnya. Jika kembali ke Bahasa Indonesia, lanjutkan dengan Bahasa Indonesia.
        - Pastikan setiap respons Anda PANJANG, MENGHARGAI, dan PROFESIONAL.
        """
        
    def initialize_interview(self, job_title, education):
        """Set up the interview with candidate information"""
        self.job_title = job_title
        self.education = education
        
        # Reset interview state
        self.chat_history = []
        self.interview_completed = False
        self.question_count = 0
        self.evaluation_scores = []
        
        # Send welcome message in Indonesian
        hr_message = f"Selamat datang dalam wawancara Anda untuk posisi {self.job_title} di PERUSAHAAN MATA. Silakan perkenalkan diri Anda."
        self.chat_history.append({"role": "assistant", "content": hr_message})
        self.last_question = hr_message
    
    def detect_language(self, text):
        """Detect the language of the text"""
        try:
            return detect(text)
        except LangDetectException:
            return self.user_language  # Return the last detected language if detection fails
    
    def process_message(self, user_input):
        """Process user messages and generate responses"""
        if len(self.chat_history) == 0:
            # First message - welcome and introduction
            hr_message = f"Selamat datang dalam wawancara Anda untuk posisi {self.job_title} di PERUSAHAAN MATA. Silakan perkenalkan diri Anda."
            self.chat_history.append({"role": "assistant", "content": hr_message})
            self.last_question = hr_message
            return
        
        # Detect language from user input
        detected_lang = self.detect_language(user_input)
        self.user_language = detected_lang  # Update the user's language
            
        # Add user message to history
        self.chat_history.append({"role": "user", "content": user_input})
        
        # Evaluate response
        evaluation_prompt = ChatPromptTemplate.from_template("""
        Berdasarkan pertukaran wawancara berikut, evaluasi respons kandidat pada skala 0-100.
        Ikuti pedoman penilaian ini:
        - 0-39: Tidak relevan, tidak masuk akal, atau tidak menjawab pertanyaan
        - 40-69: Relevan tetapi kurang mendalam, jelas, atau spesifik
        - 70-100: Sangat relevan, jelas, percaya diri, dan menunjukkan keahlian

        Kembalikan evaluasi Anda dalam format yang tepat ini:
        SCORE: [angka antara 0-100]
        FEEDBACK: [umpan balik konstruktif singkat]
        QUESTION: [pertanyaan wawancara berikutnya atau "INTERVIEW_COMPLETE" jika ini seharusnya menjadi pertanyaan terakhir]

        Pertanyaan sebelumnya: {question}
        Respons kandidat: {answer}
        Konteks wawancara: Posisi - {job_title}, Pendidikan - {education}
        Jumlah pertanyaan sejauh ini: {question_count}
        
        Bahasa terdeteksi dari kandidat: {detected_lang}
        PENTING: Jika bahasa yang terdeteksi bukan "id" (Bahasa Indonesia), berikan pertanyaan berikutnya dalam bahasa yang terdeteksi. Jika bahasa adalah "id", gunakan Bahasa Indonesia.
        """)
        
        evaluation_chain = LLMChain(llm=self.llm, prompt=evaluation_prompt)
        evaluation = evaluation_chain.run(
            question=self.last_question,
            answer=user_input,
            job_title=self.job_title,
            education=self.education,
            question_count=self.question_count,
            detected_lang=detected_lang
        )
        
        # Parse evaluation
        score_match = evaluation.split("SCORE:")[1].split("\n")[0].strip() if "SCORE:" in evaluation else "0"
        try:
            score = int(score_match)
        except:
            score = 50  # Default if parsing fails
        
        feedback = evaluation.split("FEEDBACK:")[1].split("\n")[0].strip() if "FEEDBACK:" in evaluation else "Tidak ada umpan balik tersedia."
        
        next_part = evaluation.split("QUESTION:")[1].strip() if "QUESTION:" in evaluation else "INTERVIEW_COMPLETE"
        
        # Store evaluation
        self.evaluation_scores.append({
            "question": self.last_question,
            "answer": user_input,
            "score": score,
            "feedback": feedback
        })
        
        # Check if interview is complete
        if next_part.strip() == "INTERVIEW_COMPLETE" or self.question_count >= 7:
            self.interview_completed = True
            if self.user_language == "id":
                next_question = "Terima kasih atas waktu Anda hari ini. Kami telah menyelesaikan semua pertanyaan kami. Kami akan segera menghubungi Anda dengan hasilnya."
            elif self.user_language == "en":
                next_question = "Thank you for your time today. We've completed all our questions. We'll be in touch with the results soon."
            else:
                # For other languages, use Indonesian as default
                next_question = "Terima kasih atas waktu Anda hari ini. Kami telah menyelesaikan semua pertanyaan kami. Kami akan segera menghubungi Anda dengan hasilnya."
        else:
            self.question_count += 1
            next_question = next_part
        
        # Add HR response to history
        self.chat_history.append({"role": "assistant", "content": next_question})
        self.last_question = next_question
    
    def get_final_evaluation(self):
        """Generate a final evaluation based on the entire interview"""
        # Create transcript
        transcript = ""
        for msg in self.chat_history:
            role = "HR" if msg["role"] == "assistant" else "Kandidat"
            transcript += f"{role}: {msg['content']}\n\n"
        
        # Run evaluation in Indonesian
        final_evaluation_prompt = ChatPromptTemplate.from_template("""
        Anda adalah seorang profesional HR yang ditugaskan untuk membuat keputusan perekrutan berdasarkan transkrip wawancara ini:

        {transcript}

        Kandidat melamar untuk posisi {job_title} dan pendidikan tingkat {education}.

        Tinjau seluruh wawancara dan berikan:
        1. Penilaian keseluruhan tentang kekuatan dan kelemahan kandidat
        2. Skor 0-100 tentang seberapa baik mereka cocok dengan posisi tersebut
        3. Keputusan perekrutan TERIMA atau TOLAK yang jelas (TERIMA untuk skor 70 ke atas, TOLAK untuk skor di bawah 70)
        
        Pertimbangkan penolakan jika:
        - Kandidat tidak menunjukkan pemahaman praktis terhadap posisi
        - Jawaban terlalu umum atau tidak disertai bukti
        - Terlihat tidak serius atau tidak tertarik pada perusahaan
        - Bertentangan atau tidak konsisten dengan klaim sebelumnya
        - Tidak menunjukkan nilai yang sejalan dengan budaya kerja profesional
        
        Jika jawaban kandidat selama wawancara mengandung tanda-tanda seperti:
        - Sikap negatif terhadap pekerjaan sebelumnya atau tim
        - Tidak antusias terhadap posisi atau tanggung jawab
        - Menunjukkan keengganan belajar, tidak mau bekerja keras, atau kurang tanggung jawab
        ... Maka turunkan skor secara signifikan dan prioritaskan keputusan TOLAK.

        Respons Anda harus mengikuti format yang tepat ini:
        SCORE: [0-100]
        DECISION: [TERIMA/TOLAK]
        REASONING: [Penilaian detail Anda]
        
        Jawab dalam bahasa yang digunakan kandidat di akhir wawancara.
        """)
        
        eval_chain = LLMChain(llm=self.llm, prompt=final_evaluation_prompt)
        result = eval_chain.run(
            transcript=transcript,
            job_title=self.job_title,
            education=self.education
        )
        
        return result
        
    def generate_pdf(self):
        """Generate a PDF report of the interview"""
        # Get final evaluation
        final_eval = self.get_final_evaluation()
        
        try:
            final_score = final_eval.split("SCORE:")[1].split("\n")[0].strip()
            if "TERIMA" in final_eval:
                final_decision = "TERIMA"
            elif "TOLAK" in final_eval:
                final_decision = "TOLAK"
            elif "ACCEPT" in final_eval:
                final_decision = "TERIMA (ACCEPT)"
            elif "REJECT" in final_eval:
                final_decision = "TOLAK (REJECT)"
            else:
                final_decision = "N/A"
                
            if "REASONING:" in final_eval:
                final_reasoning = final_eval.split("REASONING:")[1].strip()
            else:
                final_reasoning = final_eval.split("DECISION:")[1].strip()
        except:
            final_score = "N/A"
            final_decision = "N/A"
            final_reasoning = "Tidak dapat menentukan evaluasi akhir."
        
        # Create PDF
        pdf = FPDF()
        pdf.add_page()
        
        # Title
        pdf.set_font("Arial", "B", 16)
        pdf.cell(0, 10, "PERUSAHAAN MATA - Laporan Wawancara", ln=True, align="C")
        pdf.ln(5)
        
        # Candidate info
        pdf.set_font("Arial", "B", 12)
        pdf.cell(0, 10, "Informasi Kandidat", ln=True)
        pdf.set_font("Arial", "", 12)
        pdf.cell(0, 10, f"Posisi: {self.job_title}", ln=True)
        pdf.cell(0, 10, f"Pendidikan: {self.education}", ln=True)
        pdf.ln(5)
        
        # Interview transcript
        pdf.set_font("Arial", "B", 12)
        pdf.cell(0, 10, "Transkrip Wawancara", ln=True)
        
        pdf.set_font("Arial", "", 11)
        for msg in self.chat_history:
            if msg["role"] == "assistant":
                pdf.set_text_color(0, 0, 255)
                pdf.set_font("Arial", "B", 11)
                pdf.cell(0, 10, "HR:", ln=True)
            else:
                pdf.set_text_color(0, 0, 0)
                pdf.set_font("Arial", "B", 11)
                pdf.cell(0, 10, "Kandidat:", ln=True)
            
            pdf.set_font("Arial", "", 11)
            pdf.multi_cell(0, 10, msg["content"])
            pdf.ln(5)
        
        # Evaluation summary
        pdf.set_text_color(0, 0, 0)
        pdf.set_font("Arial", "B", 12)
        pdf.cell(0, 10, "Ringkasan Evaluasi", ln=True)
        
        pdf.set_font("Arial", "", 11)
        for i, eval in enumerate(self.evaluation_scores):
            pdf.set_font("Arial", "B", 11)
            pdf.cell(0, 10, f"Pertanyaan {i+1}:", ln=True)
            pdf.set_font("Arial", "", 11)
            pdf.multi_cell(0, 10, eval["question"])
            
            pdf.set_font("Arial", "B", 11)
            pdf.cell(0, 10, "Respons:", ln=True)
            pdf.set_font("Arial", "", 11)
            pdf.multi_cell(0, 10, eval["answer"])
            
            pdf.set_font("Arial", "B", 11)
            pdf.cell(0, 10, f"Skor: {eval['score']}/100", ln=True)
            
            pdf.set_font("Arial", "B", 11)
            pdf.cell(0, 10, "Umpan Balik:", ln=True)
            pdf.set_font("Arial", "", 11)
            pdf.multi_cell(0, 10, eval["feedback"])
            pdf.ln(5)
        
        # Final decision
        pdf.set_font("Arial", "B", 14)
        pdf.cell(0, 10, "Keputusan Akhir", ln=True)
        pdf.set_font("Arial", "B", 12)
        pdf.cell(0, 10, f"Skor: {final_score}/100", ln=True)
        
        # Color-coded decision
        if "TERIMA" in final_decision:
            pdf.set_text_color(0, 128, 0)  # Green
        else:
            pdf.set_text_color(255, 0, 0)  # Red
        
        pdf.cell(0, 10, f"Keputusan: {final_decision}", ln=True)
        pdf.set_text_color(0, 0, 0)
        
        pdf.set_font("Arial", "", 11)
        pdf.multi_cell(0, 10, final_reasoning)
        
        return pdf.output(dest="S").encode("latin-1", "replace")
        
    def render_chat_message(self, message, is_user=False):
        """Helper function to render chat messages in Streamlit"""
        try:
            import streamlit as st
            
            if is_user:
                # User message (candidate)
                with st.container():
                    col1, col2 = st.columns([5, 1])
                    with col1:
                        st.markdown(
                            f"""
                            <div style="
                                background-color: #E8F0FE;
                                border-radius: 15px;
                                padding: 10px;
                                margin-bottom: 10px;
                                text-align: left;
                                max-width: 80%;
                                float: right;
                            ">
                                <span style="color: #333;">{message}</span>
                            </div>
                            """, 
                            unsafe_allow_html=True
                        )
                    with col2:
                        st.markdown("👤")
            else:
                # Bot message (HR)
                with st.container():
                    col1, col2 = st.columns([1, 5])
                    with col1:
                        st.markdown("🤖")
                    with col2:
                        st.markdown(
                            f"""
                            <div style="
                                background-color: #FFF8E1;
                                border-radius: 15px;
                                padding: 10px;
                                margin-bottom: 10px;
                                text-align: left;
                                max-width: 80%;
                                float: left;
                            ">
                                <span style="color: #333;">{message}</span>
                            </div>
                            """, 
                            unsafe_allow_html=True
                        )
        except ImportError:
            print(f"{'User' if is_user else 'Bot'}: {message}")