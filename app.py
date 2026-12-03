import streamlit as st
import pandas as pd
from datetime import datetime, date
from database import (
    init_db, authenticate_user, get_dashboard_stats, get_bins,
    add_bin, update_bin, delete_bin, mark_collected,
    get_schedules, add_schedule, delete_schedule,
    get_waste_logs, add_waste_log, get_users, add_user
)

st.set_page_config(
    page_title="Sistem Pengelolaan Sampah",
    page_icon="♻️",
    layout="wide"
)

init_db()

# -----------------------------
# SESSION
# -----------------------------
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "username" not in st.session_state:
    st.session_state.username = ""
if "role" not in st.session_state:
    st.session_state.role = ""

def logout():
    st.session_state.logged_in = False
    st.session_state.username = ""
    st.session_state.role = ""
    st.rerun()

def login_page():
    
def login_page():
    st.title("♻️ Sistem Pengelolaan Sampah")
    st.caption("Silakan login atau buat akun baru untuk menggunakan sistem.")

    tab_login, tab_register = st.tabs([
        "🔐 Login",
        "📝 Buat Akun Baru"
    ])

    # =========================
    # HALAMAN LOGIN
    # =========================
    with tab_login:
        st.subheader("Login Pengguna")

        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input(
                "Password",
                type="password"
            )

            submitted = st.form_submit_button(
                "Login",
                type="primary",
                use_container_width=True
            )

        if submitted:
            user = authenticate_user(
                username.strip(),
                password
            )

            if user:
                st.session_state.logged_in = True
                st.session_state.username = user["username"]
                st.session_state.role = user["role"]

                st.success("Login berhasil!")
                st.rerun()
            else:
                st.error("Username atau password salah.")

        with st.expander("Akun awal untuk pengujian"):
            st.write("Username: `admin`")
            st.write("Password: `admin123`")

    # =========================
    # HALAMAN BUAT AKUN BARU
    # =========================
    with tab_register:
        st.subheader("📝 Registrasi Pengguna")
        st.write("Silakan isi formulir untuk membuat akun baru.")

        with st.form("register_form", clear_on_submit=True):

            new_username = st.text_input(
                "Buat Username",
                placeholder="Masukkan username"
            )

            new_password = st.text_input(
                "Buat Password",
                type="password",
                placeholder="Minimal 8 karakter"
            )

            confirm_password = st.text_input(
                "Konfirmasi Password",
                type="password",
                placeholder="Masukkan ulang password"
            )

            register = st.form_submit_button(
                "Buat Akun Baru",
                type="primary",
                use_container_width=True
            )

        if register:

            if not new_username.strip():
                st.error("Username wajib diisi.")

            elif len(new_username.strip()) < 3:
                st.error("Username minimal 3 karakter.")

            elif len(new_password) < 8:
                st.error("Password minimal 8 karakter.")

            elif new_password != confirm_password:
                st.error("Konfirmasi password tidak cocok.")

            else:
                # Semua akun baru otomatis menjadi petugas
                berhasil = add_user(
                    new_username.strip(),
                    new_password,
                    "petugas"
                )

                if berhasil:
                    st.success(
                        "Akun berhasil dibuat! "
                        "Silakan masuk menggunakan akun baru."
                    )
                else:
                    st.error(
                        "Username sudah digunakan. "
                        "Silakan gunakan username lain."
                    )

    

   

def dashboard_page():
    st.title("📊 Dashboard")
    st.caption("Ringkasan kondisi tempat sampah dan aktivitas pengangkutan.")
    stats = get_dashboard_stats()

    a, b, c, d = st.columns(4)
    a.metric("Total Tempat Sampah", stats["total"])
    b.metric("Penuh", stats["full"])
    c.metric("Hampir Penuh", stats["almost"])
    d.metric("Aman", stats["safe"])

    st.divider()
    st.subheader("Kondisi Tempat Sampah")
    bins = get_bins()
    if bins.empty:
        st.info("Belum ada data tempat sampah.")
    else:
        st.dataframe(bins, use_container_width=True, hide_index=True)

    st.subheader("Notifikasi yang Perlu Ditindaklanjuti")
    if bins.empty:
        st.info("Belum ada notifikasi.")
    else:
        alerts = bins[bins["Kapasitas (%)"] >= 80]
        if alerts.empty:
            st.success("Tidak ada tempat sampah yang mencapai 80%.")
        else:
            for _, row in alerts.iterrows():
                st.warning(
                    f'{row["ID"]} — {row["Lokasi"]}: '
                    f'{row["Kapasitas (%)"]}% ({row["Jenis"]})'
                )

def sorting_page():
    st.title("♻️ Pemilahan Sampah")
    st.write("Catat jenis dan jumlah sampah yang dipilah.")
    with st.form("sorting_form", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            waste_type = st.selectbox(
                "Jenis Sampah", ["Organik", "Anorganik", "B3", "Residu"]
            )
            quantity = st.number_input("Jumlah (kg)", min_value=0.1, value=1.0, step=0.1)
        with col2:
            location = st.text_input("Lokasi")
            notes = st.text_input("Keterangan (opsional)")
        submitted = st.form_submit_button("Simpan Data Pemilahan", type="primary")

    if submitted:
        if not location.strip():
            st.error("Lokasi harus diisi.")
        else:
            add_waste_log(waste_type, float(quantity), location.strip(), notes.strip(),
                          st.session_state.username)
            st.success("Data pemilahan berhasil disimpan.")

    st.divider()
    st.subheader("Riwayat Pemilahan")
    logs = get_waste_logs()
    if logs.empty:
        st.info("Belum ada riwayat pemilahan.")
    else:
        st.dataframe(logs, use_container_width=True, hide_index=True)

def notifications_page():
    st.title("🚨 Notifikasi Sampah Penuh")
    st.caption("Tempat sampah dengan kapasitas 80% atau lebih akan ditampilkan sebagai peringatan.")
    bins = get_bins()
    if bins.empty:
        st.info("Belum ada data tempat sampah. Tambahkan data pada menu Data Tempat Sampah.")
        return

    col1, col2 = st.columns(2)
    with col1:
        threshold = st.slider("Ambang notifikasi (%)", 50, 100, 80, 5)
    with col2:
        status_filter = st.selectbox("Filter", ["Semua", "Penuh", "Hampir Penuh", "Aman"])

    def status(capacity):
        if capacity >= threshold:
            return "Penuh"
        if capacity >= threshold - 15:
            return "Hampir Penuh"
        return "Aman"

    bins["Status Kapasitas"] = bins["Kapasitas (%)"].apply(status)
    full = bins[bins["Kapasitas (%)"] >= threshold]
    almost = bins[
        (bins["Kapasitas (%)"] < threshold) &
        (bins["Kapasitas (%)"] >= threshold - 15)
    ]
    x, y, z = st.columns(3)
    x.metric("Penuh", len(full))
    y.metric("Hampir Penuh", len(almost))
    z.metric("Total Titik", len(bins))

    st.subheader("Peringatan Aktif")
    if full.empty:
        st.success(f"Tidak ada tempat sampah dengan kapasitas minimal {threshold}%.")
    else:
        for _, row in full.iterrows():
            st.error(f'{row["ID"]} — {row["Lokasi"]}: {row["Kapasitas (%)"]}%')

    if status_filter != "Semua":
        bins = bins[bins["Status Kapasitas"] == status_filter]
    st.subheader("Monitoring Kapasitas")
    st.dataframe(bins, use_container_width=True, hide_index=True)

def bins_page():
    st.title("🗑️ Data Tempat Sampah")
    st.caption("Tambah dan kelola titik tempat sampah.")

    with st.expander("➕ Tambah Tempat Sampah", expanded=False):
        with st.form("add_bin_form", clear_on_submit=True):
            col1, col2 = st.columns(2)
            with col1:
                bin_id = st.text_input("ID Tempat Sampah", placeholder="TS-05")
                location = st.text_input("Lokasi")
            with col2:
                waste_type = st.selectbox("Jenis", ["Organik", "Anorganik", "Campuran"])
                capacity = st.number_input("Kapasitas (%)", 0, 100, 0)
            submitted = st.form_submit_button("Tambah Data", type="primary")
        if submitted:
            if not bin_id.strip() or not location.strip():
                st.error("ID dan lokasi wajib diisi.")
            elif add_bin(bin_id.strip().upper(), location.strip(), waste_type, int(capacity)):
                st.success("Data tempat sampah berhasil ditambahkan.")
                st.rerun()
            else:
                st.error("ID sudah digunakan. Gunakan ID yang berbeda.")

    bins = get_bins()
    st.subheader("Daftar Tempat Sampah")
    if bins.empty:
        st.info("Belum ada data.")
        return
    st.dataframe(bins, use_container_width=True, hide_index=True)

    st.subheader("Perbarui Kapasitas")
    ids = bins["ID"].tolist()
    selected_id = st.selectbox("Pilih ID", ids)
    selected = bins[bins["ID"] == selected_id].iloc[0]
    with st.form("update_bin_form"):
        new_location = st.text_input("Lokasi", value=selected["Lokasi"])
        new_type = st.selectbox(
            "Jenis Sampah", ["Organik", "Anorganik", "Campuran"],
            index=["Organik", "Anorganik", "Campuran"].index(selected["Jenis"])
        )
        new_capacity = st.slider("Kapasitas (%)", 0, 100, int(selected["Kapasitas (%)"]))
        submitted = st.form_submit_button("Simpan Perubahan")
    if submitted:
        update_bin(selected_id, new_location.strip(), new_type, new_capacity)
        st.success("Data berhasil diperbarui.")
        st.rerun()

    col1, col2 = st.columns(2)
    with col1:
        if st.button("Tandai Sudah Diangkut (Reset 0%)"):
            mark_collected(selected_id)
            st.success("Tempat sampah ditandai sudah diangkut.")
            st.rerun()
    with col2:
        if st.session_state.role == "admin":
            if st.button("Hapus Tempat Sampah", type="secondary"):
                st.session_state["confirm_delete_bin"] = selected_id

    if st.session_state.get("confirm_delete_bin") == selected_id:
        st.warning(f"Yakin ingin menghapus {selected_id}?")
        yes, no = st.columns(2)
        with yes:
            if st.button("Ya, hapus", key="yes_delete"):
                delete_bin(selected_id)
                st.session_state.pop("confirm_delete_bin", None)
                st.rerun()
        with no:
            if st.button("Batal", key="no_delete"):
                st.session_state.pop("confirm_delete_bin", None)
                st.rerun()

def schedule_page():
    st.title("🚛 Jadwal Pengangkutan Sampah")
    if st.session_state.role in ("admin", "petugas"):
        with st.expander("➕ Tambah Jadwal"):
            with st.form("schedule_form", clear_on_submit=True):
                col1, col2 = st.columns(2)
                with col1:
                    schedule_date = st.date_input("Tanggal", value=date.today())
                    location = st.text_input("Lokasi")
                with col2:
                    schedule_time = st.time_input("Jam")
                    officer = st.text_input("Petugas")
                notes = st.text_input("Keterangan")
                submitted = st.form_submit_button("Simpan Jadwal", type="primary")
            if submitted:
                if not location.strip():
                    st.error("Lokasi harus diisi.")
                else:
                    add_schedule(str(schedule_date), str(schedule_time), location.strip(),
                                 officer.strip(), notes.strip())
                    st.success("Jadwal berhasil ditambahkan.")
                    st.rerun()

    schedules = get_schedules()
    if schedules.empty:
        st.info("Belum ada jadwal pengangkutan.")
    else:
        st.dataframe(schedules, use_container_width=True, hide_index=True)
        if st.session_state.role == "admin":
            schedule_ids = schedules["ID"].tolist()
            delete_id = st.selectbox("Pilih ID jadwal untuk dihapus", schedule_ids)
            if st.button("Hapus Jadwal"):
                delete_schedule(int(delete_id))
                st.success("Jadwal dihapus.")
                st.rerun()

def users_page():
    st.title("👥 Manajemen Pengguna")
    if st.session_state.role != "admin":
        st.error("Halaman ini hanya dapat diakses admin.")
        return

    with st.expander("➕ Tambah Pengguna"):
        with st.form("user_form", clear_on_submit=True):
            username = st.text_input("Username baru")
            password = st.text_input("Password baru", type="password")
            role = st.selectbox("Peran", ["petugas", "admin"])
            submitted = st.form_submit_button("Buat Akun", type="primary")
        if submitted:
            if len(username.strip()) < 3 or len(password) < 8:
                st.error("Username minimal 3 karakter dan password minimal 8 karakter.")
            elif add_user(username.strip(), password, role):
                st.success("Akun berhasil dibuat.")
                st.rerun()
            else:
                st.error("Username sudah digunakan.")

    st.subheader("Daftar Pengguna")
    st.dataframe(get_users(), use_container_width=True, hide_index=True)

# -----------------------------
# APP ROUTER
# -----------------------------
if not st.session_state.logged_in:
    login_page()
else:
    st.sidebar.title("♻️ Pengelolaan Sampah")
    st.sidebar.write(f"Pengguna: **{st.session_state.username}**")
    st.sidebar.caption(f"Peran: {st.session_state.role}")

    menu_items = [
        "Dashboard",
        "Pemilahan Sampah",
        "Notifikasi Sampah Penuh",
        "Data Tempat Sampah",
        "Jadwal Pengangkutan"
    ]
    if st.session_state.role == "admin":
        menu_items.append("Manajemen Pengguna")

    selected_page = st.sidebar.radio("Navigasi", menu_items)
    st.sidebar.divider()
    if st.sidebar.button("Logout", use_container_width=True):
        logout()

    if selected_page == "Dashboard":
        dashboard_page()
    elif selected_page == "Pemilahan Sampah":
        sorting_page()
    elif selected_page == "Notifikasi Sampah Penuh":
        notifications_page()
    elif selected_page == "Data Tempat Sampah":
        bins_page()
    elif selected_page == "Jadwal Pengangkutan":
        schedule_page()
    elif selected_page == "Manajemen Pengguna":
        users_page()

    st.sidebar.caption("Sistem Pengelolaan Sampah • Versi 1.0")
