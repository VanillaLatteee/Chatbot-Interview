import streamlit as st
import pandas as pd
from datetime import datetime
from fpdf import FPDF
from logic import InterviewBot
import base64

# ====== PAGE CONFIGURATION ======
st.set_page_config(page_title="MATA CORPORATION Interview", page_icon="👔", layout="wide")
st.title("Simulasi Wawancara - PERUSAHAAN MATA")
st.caption("Didukung oleh LLaMA 3.2 3B via Ollama + LangChain")
st.markdown("<div style='margin-top: 30px;'></div>", unsafe_allow_html=True)
# Initialize interview bot
if "interview_bot" not in st.session_state:
    st.session_state.interview_bot = InterviewBot()

# ====== SIDEBAR ======
with st.sidebar:
    st.header("⚙️ Pengaturan")
    
    if "chat_started" not in st.session_state or not st.session_state.chat_started:
        st.session_state.job_title = st.text_input("Posisi yang dilamar:", value="Fullstack Developer")
        st.session_state.education = st.selectbox(
            "Tingkat pendidikan:",
            ["SMA/SMK", "Diploma", "Sarjana (S1)", "Magister (S2)", "Doktor (S3)"]
        )
        
        if st.button("Mulai Wawancara", type="primary"):
            st.session_state.chat_started = True
            # Initialize the interview bot with the candidate profile
            st.session_state.interview_bot.initialize_interview(
                st.session_state.job_title,
                st.session_state.education
            )
            st.rerun()
    
    else:
        # Display candidate profile
        st.subheader("Profil Kandidat")
        st.write(f"Posisi: {st.session_state.job_title}")
        st.write(f"Pendidikan: {st.session_state.education}")
        
        # Interview progress
        if hasattr(st.session_state.interview_bot, "chat_history") and len(st.session_state.interview_bot.chat_history) > 0:
            progress = min(len(st.session_state.interview_bot.chat_history) / 14, 1.0)
            st.progress(progress)
            st.write(f"Kemajuan wawancara: {int(progress * 100)}%")
        
        if st.button("Mulai Ulang Wawancara"):
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()

# ====== PDF GENERATOR ======
def generate_pdf():
    """Generate PDF report for download"""
    try:
        # Use the built-in PDF generation method from InterviewBot
        pdf_bytes = st.session_state.interview_bot.generate_pdf()
        
        # Encode PDF for download
        b64_pdf = base64.b64encode(pdf_bytes).decode('utf-8')
        
        # Create download link
        pdf_display = f'<a href="data:application/pdf;base64,{b64_pdf}" download="interview_report.pdf">📥 Download Laporan PDF</a>'
        
        return pdf_display
    except Exception as e:
        st.error(f"Error generating PDF: {e}")
        return None

# ====== RENDER CHAT UI ======
def render_chat_message(message, is_user=False):
    if is_user:
        # User message (candidate)
        with st.container():
            col1, col2 = st.columns([12, 1])
            with col1:
                st.markdown(
                    f"""
                    <div style="
                        background-color: #E8F0FE;
                        border-radius: 15px;
                        padding: 10px;
                        margin-bottom: 10px;
                        margin-left: auto;
                        margin-right: 10px
                        text-align: right;
                        max-width: 85%;
                        float: right;
                    ">
                        <span style="color: #333;">{message}</span>
                    </div>
                    """, 
                    unsafe_allow_html=True
                )
            with col2:
                st.markdown("<div style='margin-top: 8px;'>👤</div>",unsafe_allow_html=True)
    else:
        # Bot message (HR)
        with st.container():
            col1, col2 = st.columns([1, 12])
            with col1:
                st.markdown("<div style='margin-top: 8px;'>🤖</div>", unsafe_allow_html=True)
            with col2:
                st.markdown(
                    f"""
                    <div style="
                        background-color: #FFF8E1;
                        border-radius: 15px;
                        padding:10px;
                        margin-bottom: 10px;
                        margin-right: auto;
                        margin-left: -70px;
                        text-align: left;
                        max-width: 85%;
                        float: left;
                    ">
                        <span style="color: #333;">{message}</span>
                    </div>
                    """, 
                    unsafe_allow_html=True
                )

# ====== MAIN UI ======
if not st.session_state.get("chat_started", False):
    # Display welcome screen and tips
    st.info("Silakan isi profil Anda di sidebar dan klik 'Mulai Wawancara' untuk memulai.")
    
    st.subheader("Tips Wawancara:")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        **Persiapan**
        - Riset perusahaan
        - Tinjau deskripsi pekerjaan
        - Siapkan contoh kerja Anda
        """)
    
    with col2:
        st.markdown("""
        **Selama Wawancara**
        - Berikan contoh konkret
        - Gunakan metode STAR untuk menjawab
        - Tunjukkan antusiasme
        """)
    
    with col3:
        st.markdown("""
        **Tindak Lanjut**
        - Ajukan pertanyaan yang relevan
        - Ucapkan terima kasih kepada pewawancara
        - Ungkapkan minat berkelanjutan
        """)
else:
    # Display chat history
    bot = st.session_state.interview_bot
    for msg in bot.chat_history:
        render_chat_message(msg["content"], msg["role"] == "user")
    
    # Display results if interview is complete
    if bot.interview_completed:
        st.markdown("---")
        st.markdown("### Wawancara Selesai")
        
        with st.spinner("Menghasilkan evaluasi akhir..."):
            final_evaluation = bot.get_final_evaluation()
            
            try:
                final_score = final_evaluation.split("SCORE:")[1].split("\n")[0].strip()
                
                if "TERIMA" in final_evaluation:
                    final_decision = "TERIMA"
                elif "TOLAK" in final_evaluation:
                    final_decision = "TOLAK"
                elif "ACCEPT" in final_evaluation:
                    final_decision = "TERIMA (ACCEPT)"
                elif "REJECT" in final_evaluation:
                    final_decision = "TOLAK (REJECT)"
                else:
                    final_decision = "N/A"
                    
                if "REASONING:" in final_evaluation:
                    final_reasoning = final_evaluation.split("REASONING:")[1].strip()
                else:
                    final_reasoning = final_evaluation.split("DECISION:")[1].strip()
                
                col1, col2 = st.columns(2)
                with col1:
                    st.metric("Skor Akhir", f"{final_score}/100")
                with col2:
                    decision_color = "green" if "TERIMA" in final_decision else "red"
                    st.markdown(f"<h3 style='color: {decision_color};'>Keputusan: {final_decision}</h3>", unsafe_allow_html=True)
                
                st.markdown("#### Penilaian:")
                st.markdown(final_reasoning)
                
                # PDF Download button
                st.markdown("#### Unduh Laporan Wawancara")
                pdf_link = generate_pdf()
                if pdf_link:
                    st.markdown(pdf_link, unsafe_allow_html=True)
            
            except Exception as e:
                st.error(f"Error menampilkan hasil: {e}")
    
    else:
        # Chat input for ongoing interview
        user_input = st.chat_input("Ketik respons Anda di sini...")
        if user_input:
            bot.process_message(user_input)
            st.rerun()