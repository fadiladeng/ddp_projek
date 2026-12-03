# Sistem Pengelolaan Sampah

## Isi proyek
- `app.py`: aplikasi Streamlit.
- `database.py`: fungsi database SQLite.
- `requirements.txt`: dependensi Python.
- `sampah.db`: dibuat otomatis saat aplikasi pertama kali dijalankan.

## Menjalankan di komputer
1. Instal Python.
2. Buka terminal pada folder proyek.
3. Jalankan: `pip install -r requirements.txt`
4. Jalankan: `streamlit run app.py`
5. Buka alamat lokal yang muncul di terminal.

## Login awal
- Username: `admin`
- Password: `admin123`

Segera buat akun petugas dan amankan akses admin sebelum membagikan aplikasi.

## Deploy ke Streamlit Community Cloud
1. Unggah `app.py`, `database.py`, dan `requirements.txt` ke repository GitHub.
2. Buka https://share.streamlit.io/
3. Pilih repository, branch, dan file utama `app.py`.
4. Deploy.

## Catatan penyimpanan
SQLite disimpan sebagai file `sampah.db` di folder aplikasi. Pada hosting berbasis filesystem sementara, data lokal dapat hilang saat restart, rebuild, atau redeploy. Untuk data publik yang harus permanen dan dipakai banyak pengguna, pindahkan database ke layanan database online seperti Supabase/PostgreSQL.
