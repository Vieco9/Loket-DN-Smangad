# Cell 1: Instalasi Pustaka
# Instalasi Gradio, gTTS (untuk suara), dan pandas/matplotlib (untuk plot statistik)
!pip install -q gradio gtts pandas matplotlib

import gradio as gr
import time
import os
import json
import pandas as pd
import matplotlib.pyplot as plt
from collections import deque
from gtts import gTTS

# --- Inisialisasi Variabel Global & Konstanta ---
DATA_FILE = "data_antrian.json"
AUDIO_FOLDER = "audio_antrian"
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin"

# Buat folder audio jika belum ada
if not os.path.exists(AUDIO_FOLDER):
    os.makedirs(AUDIO_FOLDER)

# Fungsi Bantuan (Helper Functions) - Tidak banyak berubah, hanya adaptasi output

def hitung_rata_rata_waktu(daftar_waktu_layanan):
    if not daftar_waktu_layanan:
        return 0
    return sum(daftar_waktu_layanan) / len(daftar_waktu_layanan)

def format_waktu(detik):
    if detik < 60:
        return f"{int(detik)} detik"
    else:
        menit = int(detik // 60)
        detik_sisa = int(detik % 60)
        return f"{menit}m {detik_sisa}d"

def simpan_data(nomor_terakhir, antrian, daftar_waktu_layanan, sedang_dilayani):
    data = {
        "nomor_terakhir": nomor_terakhir,
        "antrian": list(antrian),
        "daftar_waktu_layanan": daftar_waktu_layanan,
        "sedang_dilayani": sedang_dilayani
    }
    try:
        with open(DATA_FILE, "w") as f:
            json.dump(data, f)
    except Exception as e:
        print(f"Error saving data: {e}")

def load_data():
    try:
        with open(DATA_FILE, "r") as f:
            data = json.load(f)
            nomor_terakhir = data.get("nomor_terakhir", 0)
            antrian = deque(data.get("antrian", []))
            daftar_waktu_layanan = data.get("daftar_waktu_layanan", [])
            tmp = data.get("sedang_dilayani", {1: 0, 2: 0})
            sedang_dilayani = {1: tmp.get("1", tmp.get(1, 0)), 2: tmp.get("2", tmp.get(2, 0))}
            waktu_mulai_layanan = {1: None, 2: None}
            print("Data loaded successfully.")
            return nomor_terakhir, antrian, daftar_waktu_layanan, sedang_dilayani, waktu_mulai_layanan
    except FileNotFoundError:
        return 0, deque(), [], {1: 0, 2: 0}, {1: None, 2: None}
    except Exception as e:
        print(f"Error loading data: {e}. Starting fresh.")
        return 0, deque(), [], {1: 0, 2: 0}, {1: None, 2: None}

def panggil_nomor_audio(nomor, loket):
    text = f"Nomor {nomor}, silakan menuju loket {loket}."
    filename = os.path.join(AUDIO_FOLDER, f"nomor_{nomor}_loket_{loket}.mp3")
    if not os.path.exists(filename):
        try:
            tts = gTTS(text=text, lang='id')
            tts.save(filename)
        except Exception as e:
            print(f"Error creating TTS file: {e}")
            return None
    return filename 

# --- Fungsi Tampilan (Dipertahankan dari versi interaktif sebelumnya) ---

def get_status_loket_html(loket_id, sedang_dilayani, waktu_mulai_layanan):
    nomor = sedang_dilayani.get(loket_id, 0)
    if nomor != 0:
        start_time = waktu_mulai_layanan.get(loket_id)
        durasi_text = f"⏱️ {format_waktu(time.time() - start_time)}" if start_time is not None else "⏱️ - "
        status_html = f"""
        <div style="text-align: center; padding: 10px; border: 2px solid #2ECC71; border-radius: 8px; background-color: #E9F7EF;">
            <h4 style="margin: 0; color: #2ECC71;">SEDANG DILAYANI</h4>
            <h1 style="margin: 5px 0; font-size: 3em; color: #1E8449;">{nomor}</h1>
            <p style="margin: 0; color: #5D6D7E;">{durasi_text}</p>
        </div>
        """
    else:
        status_html = """
        <div style="text-align: center; padding: 10px; border: 2px solid #F39C12; border-radius: 8px; background-color: #FCF3CF;">
            <h4 style="margin: 0; color: #B9770E;">KOSONG</h4>
            <h1 style="margin: 5px 0; font-size: 3em; color: #D68910;">-</h1>
            <p style="margin: 0; color: #5D6D7E;">Menunggu panggilan...</p>
        </div>
        """
    return status_html

def get_display_update(antrian, daftar_waktu_layanan, sedang_dilayani, waktu_mulai_layanan):
    antrian_text = f"Antrian Berikutnya: **{antrian[0]}**" if antrian else "Antrian Berikutnya: **Kosong**"
    total_dilayani = len(daftar_waktu_layanan)
    rata_rata = hitung_rata_rata_waktu(daftar_waktu_layanan)
    loket_1_html = get_status_loket_html(1, sedang_dilayani, waktu_mulai_layanan)
    loket_2_html = get_status_loket_html(2, sedang_dilayani, waktu_mulai_layanan)
    
    return len(antrian), antrian_text, total_dilayani, format_waktu(rata_rata), loket_1_html, loket_2_html

def create_stats_plot(daftar_waktu_layanan):
    if not daftar_waktu_layanan:
        fig, ax = plt.subplots(figsize=(6, 3))
        ax.text(0.5, 0.5, 'Belum ada data layanan untuk diplot.', horizontalalignment='center', verticalalignment='center', transform=ax.transAxes)
        ax.set_title("Tren Waktu Layanan")
        ax.set_xticks([])
        ax.set_yticks([])
        return fig

    df = pd.DataFrame({'Layanan Ke': range(1, len(daftar_waktu_layanan) + 1), 'Waktu (detik)': daftar_waktu_layanan})
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(df['Layanan Ke'], df['Waktu (detik)'], marker='o', linestyle='-', color='#3498DB')
    ax.axhline(y=df['Waktu (detik)'].mean(), color='r', linestyle='--', label='Rata-rata')
    ax.set_title('Tren Waktu Layanan (dalam Detik)', fontsize=14)
    ax.set_xlabel('Urutan Layanan', fontsize=12)
    ax.set_ylabel('Waktu Layanan (detik)', fontsize=12)
    ax.grid(True, linestyle=':', alpha=0.7)
    ax.legend()
    plt.close(fig)
    return fig

# --- Fungsi Inti (Diadaptasi) ---

# Menggunakan *args dan *kwargs agar kompatibel saat dipanggil dari berbagai tempat
def update_all_states_and_ui(nomor_terakhir, antrian, daftar_waktu_layanan, sedang_dilayani, waktu_mulai_layanan, admin_status):
    """Fungsi pembantu untuk mengemas semua state dan output UI."""
    simpan_data(nomor_terakhir, antrian, daftar_waktu_layanan, sedang_dilayani)
    
    # Update UI Display
    num_antri, antrian_text, total_dilayani, rata_waktu, loket_1_html, loket_2_html = get_display_update(antrian, daftar_waktu_layanan, sedang_dilayani, waktu_mulai_layanan)
    
    # Update Plot
    stats_plot = create_stats_plot(daftar_waktu_layanan)
    
    return [
        nomor_terakhir, antrian, daftar_waktu_layanan, sedang_dilayani, waktu_mulai_layanan,
        num_antri, antrian_text, total_dilayani, rata_waktu, loket_1_html, loket_2_html, stats_plot, admin_status
    ]

# --- FUNGSI BARU UNTUK ADMIN ---

def admin_login(username, password, current_admin_status):
    """Memeriksa kredensial admin."""
    if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
        return True, "✅ Login Berhasil! Anda memiliki akses penuh.", gr.update(visible=True)
    else:
        return False, "❌ Login Gagal. Username atau Password salah.", gr.update(visible=False)

def add_queue_manually(manual_num, nomor_terakhir, antrian, daftar_waktu_layanan, sedang_dilayani, waktu_mulai_layanan, is_admin_logged_in):
    """Menambah nomor antrian secara manual (Fitur 'Tambah')."""
    if not is_admin_logged_in:
        return *update_all_states_and_ui(nomor_terakhir, antrian, daftar_waktu_layanan, sedang_dilayani, waktu_mulai_layanan, is_admin_logged_in), "❌ Akses ditolak. Silakan login."
        
    num = int(manual_num)
    if num <= nomor_terakhir:
        msg = f"Nomor {num} sudah pernah diambil atau terlalu kecil. Menggunakan nomor {nomor_terakhir + 1}."
        antrian.append(nomor_terakhir + 1)
        nomor_terakhir += 1
    elif num in antrian:
        msg = f"Nomor {num} sudah ada dalam antrian."
    else:
        antrian.append(num)
        nomor_terakhir = max(nomor_terakhir, num) # Update nomor terakhir jika admin menambah nomor yang lebih besar
        msg = f"✅ Nomor **{num}** berhasil ditambahkan ke antrian."
        
    # Urutkan antrian setelah penambahan manual
    antrian = deque(sorted(list(antrian)))

    return *update_all_states_and_ui(nomor_terakhir, antrian, daftar_waktu_layanan, sedang_dilayani, waktu_mulai_layanan, is_admin_logged_in), msg

def remove_queue_manually(manual_num, nomor_terakhir, antrian, daftar_waktu_layanan, sedang_dilayani, waktu_mulai_layanan, is_admin_logged_in):
    """Menghapus nomor antrian secara manual (Fitur 'Kurangi')."""
    if not is_admin_logged_in:
        return *update_all_states_and_ui(nomor_terakhir, antrian, daftar_waktu_layanan, sedang_dilayani, waktu_mulai_layanan, is_admin_logged_in), "❌ Akses ditolak. Silakan login."
        
    num = int(manual_num)
    if num in antrian:
        antrian.remove(num)
        msg = f"✅ Nomor **{num}** berhasil dihapus dari antrian."
    else:
        msg = f"❌ Nomor **{num}** tidak ditemukan dalam antrian saat ini."

    return *update_all_states_and_ui(nomor_terakhir, antrian, daftar_waktu_layanan, sedang_dilayani, waktu_mulai_layanan, is_admin_logged_in), msg


# --- Fungsi Inti Lainnya (Diadaptasi untuk Mengembalikan Admin State) ---

def ambil_nomor_gradio(nomor_terakhir, antrian, daftar_waktu_layanan, sedang_dilayani, waktu_mulai_layanan, is_admin_logged_in):
    nomor_terakhir += 1
    antrian.append(nomor_terakhir)
    
    rata = hitung_rata_rata_waktu(daftar_waktu_layanan)
    estimasi_text = f"Perkiraan waktu tunggu: **{format_waktu((len(antrian) - 1) * rata / 2)}**" if rata > 0 and len(antrian) > 0 else "**Anda adalah yang pertama dalam antrian.**"
        
    output_text = f"""
    <div style="text-align: center; padding: 20px; border: 3px solid #3498DB; border-radius: 10px; background-color: #F8F9F9;">
        <h1 style="color: #2C3E50; margin-bottom: 5px;">NOMOR ANDA:</h1>
        <p style="font-size: 5em; font-weight: bold; color: #3498DB; margin-top: 0;">{nomor_terakhir}</p>
        <p style="color: #7F8C8D; font-size: 1.2em;">{estimasi_text}</p>
    </div>
    """
    
    # Simpan data dan update UI
    output_list = update_all_states_and_ui(nomor_terakhir, antrian, daftar_waktu_layanan, sedang_dilayani, waktu_mulai_layanan, is_admin_logged_in)
    
    return [output_text] + output_list

def panggil_nomor_gradio(loket, nomor_terakhir, antrian, daftar_waktu_layanan, sedang_dilayani, waktu_mulai_layanan, is_admin_logged_in):
    if sedang_dilayani.get(loket, 0) != 0:
        msg = f"⛔ Loket {loket} sedang melayani nomor {sedang_dilayani[loket]}. Selesaikan layanan saat ini."
        return antrian, sedang_dilayani, waktu_mulai_layanan, msg, None, *get_display_update(antrian, daftar_waktu_layanan, sedang_dilayani, waktu_mulai_layanan), is_admin_logged_in

    if not antrian:
        msg = "🔔 Antrian kosong."
        return antrian, sedang_dilayani, waktu_mulai_layanan, msg, None, *get_display_update(antrian, daftar_waktu_layanan, sedang_dilayani, waktu_mulai_layanan), is_admin_logged_in

    nomor_dipanggil = antrian.popleft()
    sedang_dilayani[loket] = nomor_dipanggil
    waktu_mulai_layanan[loket] = time.time()
    msg = f"📣 Panggilan: **NOMOR {nomor_dipanggil}** menuju Loket {loket}!"
    audio_path = panggil_nomor_audio(nomor_dipanggil, loket)
    
    output_list = update_all_states_and_ui(nomor_terakhir, antrian, daftar_waktu_layanan, sedang_dilayani, waktu_mulai_layanan, is_admin_logged_in)
    
    return [sedang_dilayani, waktu_mulai_layanan, msg, audio_path] + output_list

def selesaikan_layanan_gradio(loket, nomor_terakhir, antrian, daftar_waktu_layanan, sedang_dilayani, waktu_mulai_layanan, is_admin_logged_in):
    if sedang_dilayani.get(loket, 0) == 0:
        msg = f"❌ Tidak ada layanan yang sedang berlangsung di Loket {loket}."
        return daftar_waktu_layanan, sedang_dilayani, waktu_mulai_layanan, msg, *get_display_update(antrian, daftar_waktu_layanan, sedang_dilayani, waktu_mulai_layanan), create_stats_plot(daftar_waktu_layanan), is_admin_logged_in

    durasi = time.time() - waktu_mulai_layanan[loket]
    daftar_waktu_layanan.append(durasi)
    nomor_selesai = sedang_dilayani[loket]
    msg = f"✅ Layanan **Nomor {nomor_selesai}** di Loket {loket} selesai. Waktu: **{format_waktu(durasi)}**"
    sedang_dilayani[loket] = 0
    waktu_mulai_layanan[loket] = None
    
    output_list = update_all_states_and_ui(nomor_terakhir, antrian, daftar_waktu_layanan, sedang_dilayani, waktu_mulai_layanan, is_admin_logged_in)

    return [daftar_waktu_layanan, sedang_dilayani, waktu_mulai_layanan, msg] + output_list

def reset_data_gradio(is_admin_logged_in):
    """Fungsi untuk tombol 'Reset Data'."""
    if not is_admin_logged_in:
        return 0, deque(), [], {1: 0, 2: 0}, {1: None, 2: None}, None, 0, "Antrian Berikutnya: **Kosong**", 0, format_waktu(0), get_status_loket_html(1, {1: 0, 2: 0}, {1: None, 2: None}), get_status_loket_html(2, {1: 0, 2: 0}, {1: None, 2: None}), "❌ Akses ditolak. Silakan login.", None, create_stats_plot([]), is_admin_logged_in, gr.update(value="Silakan login.")

    if os.path.exists(DATA_FILE):
        os.remove(DATA_FILE)
    
    msg = "🗑️ Data berhasil direset!"
    
    # Mereset semua output
    return (
        0, deque(), [], {1: 0, 2: 0}, {1: None, 2: None}, 
        None, 0, "Antrian Berikutnya: **Kosong**", 0, format_waktu(0), 
        get_status_loket_html(1, {1: 0, 2: 0}, {1: None, 2: None}), 
        get_status_loket_html(2, {1: 0, 2: 0}, {1: None, 2: None}), 
        msg, 
        None, # Audio
        create_stats_plot([]),
        is_admin_logged_in,
        gr.update(value="Data berhasil direset!") # Reset login status text
    )

# --- Membangun Antarmuka Gradio ---
with gr.Blocks(theme=gr.themes.Soft(), title="Sistem Antrian SMAN 1 Ngadiluwih") as demo:
    
    # --- Definisi State Aplikasi ---
    nomor_terakhir_state = gr.State(0)
    antrian_state = gr.State(deque())
    daftar_waktu_layanan_state = gr.State([])
    sedang_dilayani_state = gr.State({1: 0, 2: 0})
    waktu_mulai_layanan_state = gr.State({1: None, 2: None}) 
    
    # STATE BARU UNTUK LOGIN
    is_admin_logged_in = gr.State(False) 

    gr.Markdown(
        """
        # ✨ Sistem Antrian Digital SMAN 1 NGADILUWIH
        Selamat datang! Akses tab Pengguna untuk mengambil nomor dan tab Operator untuk mengelola loket.
        """
    )
    
    # Bagian Tampilan Utama
    with gr.Row(variant="panel"):
        with gr.Column(scale=1):
            gr.Markdown("## 📋 Status Antrian Saat Ini")
            output_num_antri = gr.Number(label="Jumlah dalam Antrian", interactive=False, value=0)
            output_antrian_text = gr.Markdown("Antrian Berikutnya: **Kosong**")
            with gr.Group():
                gr.Markdown("### 📊 Ringkasan Layanan")
                output_total_dilayani = gr.Number(label="Total Pelanggan Dilayani", interactive=False, value=0)
                output_rata_waktu = gr.Markdown(f"Waktu Rata-rata Layanan: **{format_waktu(0)}**")

        with gr.Column(scale=2):
            gr.Markdown("## 🔔 Status Loket")
            with gr.Row():
                output_loket_1_html = gr.HTML(get_status_loket_html(1, {1: 0, 2: 0}, {1: None, 2: None}))
                output_loket_2_html = gr.HTML(get_status_loket_html(2, {1: 0, 2: 0}, {1: None, 2: None}))
            
            output_panggil = gr.Textbox(label="Status Operasi", interactive=False)
            audio_output = gr.Audio(label="Panggilan Suara", autoplay=True, visible=True)
    
    gr.Markdown("---")
    
    # --- Kolom Operasi (Tab) ---
    with gr.Row():
        
        # Tab 1: Pengguna
        with gr.Column(scale=1):
            with gr.Tab("Ambil Nomor (Pengguna) 🎟️"):
                gr.Markdown("### Dapatkan Nomor Antrian Anda")
                btn_ambil_nomor = gr.Button("Ambil Nomor Baru", variant="success", size="lg")
                output_ambil_nomor = gr.HTML(label="Nomor Anda", value="Tekan tombol di atas.")
                
        # Tab 2: Operator
        with gr.Column(scale=2):
            with gr.Tab("Operasi Loket (Operator) 🧑‍💼"):
                with gr.Row():
                    with gr.Column():
                        gr.Markdown("### Loket 1")
                        btn_panggil_1 = gr.Button("Panggil Antrian ke Loket 1", variant="primary")
                        btn_selesai_1 = gr.Button("Selesaikan Layanan Loket 1", variant="stop")
                    with gr.Column():
                        gr.Markdown("### Loket 2")
                        btn_panggil_2 = gr.Button("Panggil Antrian ke Loket 2", variant="primary")
                        btn_selesai_2 = gr.Button("Selesaikan Layanan Loket 2", variant="stop")
                        
            with gr.Tab("Visualisasi Statistik 📈"):
                gr.Markdown("### Tren Waktu Layanan")
                stats_plot = gr.Plot(create_stats_plot([]))
                
            # Tab BARU: Admin & Login
            with gr.Tab("Konfigurasi Admin 🔒"):
                gr.Markdown("## Akses Administrator")
                
                # --- Panel Login ---
                with gr.Group(visible=True) as login_panel:
                    username_input = gr.Textbox(label="Username", placeholder="admin", elem_id="admin_user")
                    password_input = gr.Textbox(label="Password", placeholder="admin", type="password", elem_id="admin_pass")
                    btn_login = gr.Button("Login", variant="primary")
                    login_status = gr.Textbox(label="Status Login", interactive=False, value="Silakan login.")
                
                # --- Panel Admin Terlindungi ---
                admin_group = gr.Group(visible=False)
                with admin_group:
                    gr.Markdown("---")
                    gr.Markdown("### 🛠️ Kontrol Data Antrian (Tambah/Kurang/Edit)")
                    
                    with gr.Row():
                        manual_queue_num = gr.Number(label="Nomor Antrian", value=1, precision=0)
                        
                    with gr.Row():
                        btn_add_manual = gr.Button("➕ Tambahkan Nomor ke Antrian", variant="secondary")
                        btn_remove_manual = gr.Button("➖ Hapus Nomor dari Antrian", variant="secondary")
                    
                    manual_output = gr.Textbox(label="Status Operasi Manual", interactive=False)
                    
                    gr.Markdown("---")
                    gr.Markdown("### ⚠️ Kontrol Utama")
                    gr.Markdown("Tekan ini untuk menghapus **SEMUA** data (Antrian, Statistik, Audio).")
                    btn_reset = gr.Button("⚠️ RESET SEMUA DATA SISTEM", variant="danger")
    
    # --- Koneksi Output ke Variabel UI ---
    
    all_states = [
        nomor_terakhir_state, antrian_state, daftar_waktu_layanan_state, 
        sedang_dilayani_state, waktu_mulai_layanan_state, is_admin_logged_in
    ]

    ui_outputs = [
        output_num_antri, output_antrian_text, output_total_dilayani, output_rata_waktu,
        output_loket_1_html, output_loket_2_html
    ]

    # Muat Data dan Inisiasi UI
    def load_app():
        nomor, antrian, daftar, sedang, waktu_mulai = load_data()
        num_antri, antrian_text, total_dilayani, rata_waktu, loket_1_html, loket_2_html = get_display_update(antrian, daftar, sedang, waktu_mulai)
        return (nomor, antrian, daftar, sedang, waktu_mulai, False, 
                num_antri, antrian_text, total_dilayani, rata_waktu, loket_1_html, loket_2_html,
                create_stats_plot(daftar))

    demo.load(
        fn=load_app,
        outputs=all_states + ui_outputs + [stats_plot]
    )
    
    # 1. Login Admin
    btn_login.click(
        fn=admin_login,
        inputs=[username_input, password_input, is_admin_logged_in],
        outputs=[is_admin_logged_in, login_status, admin_group]
    )
    
    # 2. Tombol Ambil Nomor (Pengguna)
    btn_ambil_nomor.click(
        fn=ambil_nomor_gradio,
        inputs=all_states,
        outputs=[output_ambil_nomor] + all_states + ui_outputs + [stats_plot]
    )
    
    # 3. Tombol Panggil (Operator)
    panggil_outputs = [sedang_dilayani_state, waktu_mulai_layanan_state, output_panggil, audio_output] + all_states + ui_outputs + [stats_plot]
    btn_panggil_1.click(fn=lambda *args: panggil_nomor_gradio(1, *args), inputs=all_states, outputs=panggil_outputs)
    btn_panggil_2.click(fn=lambda *args: panggil_nomor_gradio(2, *args), inputs=all_states, outputs=panggil_outputs)

    # 4. Tombol Selesai (Operator)
    selesai_outputs = [daftar_waktu_layanan_state, sedang_dilayani_state, waktu_mulai_layanan_state, output_panggil] + all_states + ui_outputs + [stats_plot]
    btn_selesai_1.click(fn=lambda *args: selesaikan_layanan_gradio(1, *args), inputs=all_states, outputs=selesai_outputs)
    btn_selesai_2.click(fn=lambda *args: selesaikan_layanan_gradio(2, *args), inputs=all_states, outputs=selesai_outputs)
    
    # 5. Tombol Tambah/Kurang (Admin)
    admin_manual_outputs = all_states + ui_outputs + [stats_plot] + [manual_output]
    
    btn_add_manual.click(
        fn=add_queue_manually,
        inputs=[manual_queue_num] + all_states,
        outputs=admin_manual_outputs
    )
    
    btn_remove_manual.click(
        fn=remove_queue_manually,
        inputs=[manual_queue_num] + all_states,
        outputs=admin_manual_outputs
    )

    # 6. Tombol Reset (Admin)
    btn_reset.click(
        fn=reset_data_gradio,
        inputs=[is_admin_logged_in],
        outputs=all_states + [output_ambil_nomor, output_num_antri, output_antrian_text, output_total_dilayani, output_rata_waktu, output_loket_1_html, output_loket_2_html, output_panggil, audio_output, stats_plot, login_status],
        js="() => confirm('PERINGATAN: Apakah Anda YAKIN ingin mereset SEMUA DATA SISTEM? Aksi ini tidak dapat dibatalkan.')"
    )

    # 7. Auto-refresh tampilan status loket setiap 1 detik
    demo.load(
        fn=get_display_update,
        inputs=[antrian_state, daftar_waktu_layanan_state, sedang_dilayani_state, waktu_mulai_layanan_state],
        outputs=ui_outputs,
        every=1
    )


# --- Jalankan Aplikasi ---
if __name__ == "__main__":
    demo.launch(debug=True)
