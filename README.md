# Sistem Peramalan Harga Pangan Hewani Kota Medan Menggunakan Metode Holt-Winters Exponential Smoothing
 
Aplikasi web untuk meramalkan harga pangan hewani di Kota Medan berbasis metode Holt-Winters Exponential Smoothing.
 
---
 
## Tech Stack
 
- **Python** + **Flask**
- **MySQL** + **Flask-SQLAlchemy** + **Flask-Migrate**
- **Pandas**, **NumPy**, **Statsmodels**, **Scikit-learn**
 
---
 
## Struktur Folder
 
```
├── app/            # Source code utama (routes, models, views)
├── assets/         # File statis (gambar, dll)
├── css/            # Stylesheet
├── js/             # JavaScript
├── migrations/     # Migrasi database
├── app.py          # Inisialisasi aplikasi
├── run.py          # Entry point
└── requirements.txt
```
 
---
 
## Instalasi & Menjalankan
 
**1. Clone repository**
```bash
git clone https://github.com/username/nama-repo.git
cd nama-repo
```
 
**2. Aktifkan virtual environment**
```bash
# Windows
venv\Scripts\activate
 
# Linux/Mac
source venv/bin/activate
```
 
**3. Install dependensi**
```bash
pip install -r requirements.txt
```
 
**4. Konfigurasi database**
 
Salin file konfigurasi dan sesuaikan dengan kredensial MySQL kamu:
```bash
cp config_example.py config.py
```
 
**5. Jalankan migrasi database**
```bash
flask db upgrade
```
 
**6. Import database**
 
Import file `.sql` yang tersedia ke **phpMyAdmin**
 
**7. Jalankan aplikasi**
```bash
python run.py
```
 
**8. Buka di browser**
```
http://localhost:5000
```
 
---
 
## Author
 
**Khairul Abdi**  
Tugas Akhir — Universitas Negeri Medan
