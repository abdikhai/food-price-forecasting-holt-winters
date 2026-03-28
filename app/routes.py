# routes.py
from flask import Blueprint, request, render_template, jsonify, redirect, url_for, flash, session, current_app
# from . import main
from app.models import Pangan, HargaPangan, Peramalan, User
# from app.models import Produk, Penjualan_produk, Prediksi, User   # pastikan path import sesuai struktur project
from datetime import datetime
from app import db
from sqlalchemy import case, func, extract, desc
import pandas as pd
import io
import numpy as np
import json
from statsmodels.tsa.holtwinters import ExponentialSmoothing as HWES
from dateutil.relativedelta import relativedelta
from werkzeug.security import generate_password_hash, check_password_hash
from app.lib.required_login import login_required
from werkzeug.utils import secure_filename
import os
from .peramalan import run_holt_winters_forecast




main = Blueprint('main', __name__)
# app.secret_key = 'kunci_rahasia_dev'

@main.route('/home')
def home():
    semua_pangan = Pangan.query.all()
    rata_rata_mape = 0.0

    data_for_frontend = {
        'actualData': {},
        'forecastData': {},
        'commMetadata': {},
        'allMonths': [],
        'currentIdx': -1, # Default -1 jika tidak ada data
        'latest_month_label': "Data Tidak Tersedia",
        'akurasi_model': 0.0,
        'mape_value': 0.0
    }

    all_labels_map = {} # Digunakan untuk mapping 'YYYY-MM-DD' ke 'Nov '25'
    raw_data_per_pangan = {}
    latest_date_overall = None

    # 1. Hitung Rata-rata MAPE terbaru
    latest_peramalan_subquery = db.session.query(
        Peramalan.pangan_id,
        func.max(Peramalan.tanggal_prediksi).label('max_tanggal')
    ).group_by(Peramalan.pangan_id).subquery()

    latest_mapes_query_results = db.session.query(Peramalan.mape).join(
        latest_peramalan_subquery,
        (Peramalan.pangan_id == latest_peramalan_subquery.c.pangan_id) &
        (Peramalan.tanggal_prediksi == latest_peramalan_subquery.c.max_tanggal)
    ).all()

    valid_mapes = [m[0] for m in latest_mapes_query_results if m[0] is not None]

    if valid_mapes:
        rata_rata_mape = sum(valid_mapes) / len(valid_mapes)
        data_for_frontend['mape_value'] = round(rata_rata_mape, 1)
        data_for_frontend['akurasi_model'] = round(100 - rata_rata_mape, 1)

    # 2. Kumpulkan semua tanggal unik dan data mentah dari DB
    for pangan in semua_pangan:
        pangan_id = pangan.id

        # Ambil data dari DB
        historical_data = HargaPangan.query.filter_by(pangan_id=pangan_id).order_by(
            HargaPangan.tanggal.asc()
        ).all()
        forecast_data = Peramalan.query.filter_by(pangan_id=pangan_id).order_by(
            Peramalan.tanggal_prediksi.asc()
        ).all()

        # Simpan data mentah sebagai dictionary untuk akses cepat
        raw_data_per_pangan[pangan_id] = {
            'actual': {d.tanggal.strftime('%Y-%m-%d'): d.harga for d in historical_data},
            'forecast': {p.tanggal_prediksi.strftime('%Y-%m-%d'): p.harga_prediksi for p in forecast_data},
            'latest_actual_date': historical_data[-1].tanggal if historical_data else None
        }

        # Kumpulkan semua label unik (berdasarkan string tanggal penuh YYYY-MM-DD)
        # Menggunakan YYYY-MM-DD sebagai kunci menjamin pengurutan kronologis
        all_data = historical_data + [p for p in forecast_data if p.tanggal_prediksi not in [d.tanggal for d in historical_data]]

        for d in all_data:
            date_obj = d.tanggal if hasattr(d, 'tanggal') else d.tanggal_prediksi
            date_key = date_obj.strftime('%Y-%m-%d')
            all_labels_map[date_key] = date_obj.strftime('%b \'%y')

        # Perbarui tanggal aktual terbaru secara keseluruhan
        if raw_data_per_pangan[pangan_id]['latest_actual_date'] and (latest_date_overall is None or raw_data_per_pangan[pangan_id]['latest_actual_date'] > latest_date_overall):
            latest_date_overall = raw_data_per_pangan[pangan_id]['latest_actual_date']


    # 3. Urutkan semua label
    sorted_date_keys = sorted(all_labels_map.keys())
    # Buat list allMonths yang terurut kronologis (e.g., ['Mei '25', 'Jun '25', 'Nov '25', ...])
    data_for_frontend['allMonths'] = [all_labels_map[key] for key in sorted_date_keys]

    # 4. Selaraskan data setiap pangan dengan allMonths yang terurut
    for pangan in semua_pangan:
        pangan_id = pangan.id
        # Kunci yang disederhanakan untuk JS
        key = pangan.nama.lower().replace(' ', '').replace('/', '').replace('-', '').replace('ras', '').strip()
        raw_data = raw_data_per_pangan[pangan_id]

        aligned_actual_prices = []
        aligned_forecast_prices = []

        for date_key in sorted_date_keys:
            # Ambil harga aktual dari map (None jika tidak ada)
            actual_price = raw_data['actual'].get(date_key)
            aligned_actual_prices.append(float(actual_price) if actual_price is not None else None)

            # Ambil harga prediksi dari map (None jika tidak ada)
            forecast_price = raw_data['forecast'].get(date_key)
            aligned_forecast_prices.append(float(forecast_price) if forecast_price is not None else None)

        data_for_frontend['actualData'][key] = aligned_actual_prices
        data_for_frontend['forecastData'][key] = aligned_forecast_prices

        # Simulasi metadata ikon dan warna
        simulated_icons = {
            'dagingsapi': {'icon': "fas fa-cow", 'color': "#dc3545"},
            'dagingayam': {'icon': "fas fa-drumstick-bite", 'color': "#ffb703"},
            'telurayam': {'icon': "fas fa-egg", 'color': "#2a9d8f"},
            'ikan': {'icon': "fas fa-fish", 'color': "#00a896"},
            'ikanmas': {'icon': "fas fa-fish", 'color': "#00a896"},
        }
        meta = simulated_icons.get(key, {'icon': "fas fa-chart-bar", 'color': "#457b9d"})

        data_for_frontend['commMetadata'][key] = {
            'id': key,
            'name': pangan.nama,
            'unit': pangan.satuan,
            'icon': meta['icon'],
            'color': meta['color'],
        }

    # 5. Tentukan currentIdx (Indeks data aktual terakhir yang benar)
    if latest_date_overall and data_for_frontend['allMonths']:
        # Label bulan terakhir yang benar, e.g., 'November 2025'
        data_for_frontend['latest_month_label'] = latest_date_overall.strftime('%B %Y')
        latest_date_key = latest_date_overall.strftime('%Y-%m-%d')

        try:
             # currentIdx adalah INDEX dari tanggal penuh di list sorted_date_keys
             current_idx = sorted_date_keys.index(latest_date_key)
             data_for_frontend['currentIdx'] = current_idx
        except ValueError:
             # Fallback jika tanggal terakhir tidak ditemukan di sorted_date_keys (seharusnya tidak terjadi)
             data_for_frontend['currentIdx'] = len(data_for_frontend['allMonths']) - 1
    else:
        data_for_frontend['currentIdx'] = -1


    return render_template('home.html', data=data_for_frontend)


@main.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            session['username'] = user.username
            return redirect(url_for('main.index'))
        else:
            flash("Email atau Passwor Salah!", "danger")
            return redirect(url_for('main.login'))

    return render_template('login.html')

@main.route('/register', methods=['GET', 'POST'])
def register():
        if request.method == 'POST':
            nama = request.form['nama']
            username = request.form['username']
            password = request.form['password']
            confirm_password = request.form['confirm_password']

            if password != confirm_password:
                flash("Password tidak sama!", "danger")
                return redirect(url_for('main.register'))

            hashed_password = generate_password_hash(password)

            if User.query.filter_by(username=username).first():
                flash("Username sudah dipakai!", "danger")
                return redirect(url_for('main.register'))

            new_user = User(
                nama=nama,
                username=username,
                password=hashed_password
            )
            db.session.add(new_user)
            db.session.commit()
            flash("Registrasi berhasil, silakan login.", "success")
            return redirect(url_for('main.login'))

        return render_template('register.html')

@main.route('/logout', methods=['POST'])
def logout():
    session.pop('user_id', None)
    session.pop('username', None)
    flash("Anda telah berhasil logout.", "success")
    return redirect(url_for('main.login'))

@main.route('/')
@login_required
def index():
    user_id = session.get('user_id')
    user = User.query.get(user_id)

    total_pangan = Pangan.query.count()

    # Mengambil rata-rata MAPE dari semua peramalan terbaru
    # (Logika ini tetap sama, menghitung rata-rata MAPE dari peramalan paling baru untuk setiap pangan)
    latest_peramalan_subquery = db.session.query(
        Peramalan.pangan_id,
        func.max(Peramalan.tanggal_prediksi).label('max_tanggal')
    ).group_by(Peramalan.pangan_id).subquery()

    latest_mapes_query_results = db.session.query(Peramalan.mape).join(
        latest_peramalan_subquery,
        (Peramalan.pangan_id == latest_peramalan_subquery.c.pangan_id) &
        (Peramalan.tanggal_prediksi == latest_peramalan_subquery.c.max_tanggal)
    ).all()

    rata_rata_mape = sum([m.mape for m in latest_mapes_query_results]) / len(latest_mapes_query_results) if latest_mapes_query_results else 0

    # Mengambil data untuk selisih harga terakhir di kartu informasi
    all_pangan_data = []
    semua_pangan = Pangan.query.all()

    for pangan in semua_pangan:
        # Ambil harga historis terakhir
        harga_terakhir = HargaPangan.query.filter_by(pangan_id=pangan.id).order_by(desc(HargaPangan.tanggal)).first()
        # Ambil peramalan terakhir
        peramalan_terakhir = Peramalan.query.filter_by(pangan_id=pangan.id).order_by(desc(Peramalan.tanggal_prediksi)).first()

        if harga_terakhir and peramalan_terakhir:
            selisih = float(peramalan_terakhir.harga_prediksi) - float(harga_terakhir.harga)
            all_pangan_data.append({
                'id': pangan.id,
                'nama': pangan.nama,
                'harga_terakhir': harga_terakhir.harga,
                'harga_peramalan': peramalan_terakhir.harga_prediksi,
                'selisih': selisih
            })

    # Ambil data peramalan terbaru untuk tabel
    peramalan_terbaru_list = db.session.query(
        Pangan.nama,
        Peramalan.tanggal_prediksi,
        Peramalan.harga_prediksi,
        Peramalan.mape
    ).join(Peramalan, Pangan.id == Peramalan.pangan_id).order_by(
        Peramalan.tanggal_prediksi.desc()
    ).limit(10).all()

    peramalan_for_table = [{
        'nama_pangan': item[0],
        'tanggal_prediksi': item[1],
        'harga_prediksi': item[2],
        'mape': item[3]
    } for item in peramalan_terbaru_list]

    # --- Data untuk Grafik Multi-Garis ---
    # Mengumpulkan semua label tanggal unik dari semua pangan
    all_dates = set()
    for pangan in semua_pangan:
        data_historis = HargaPangan.query.filter_by(pangan_id=pangan.id).order_by(HargaPangan.tanggal.asc()).all()
        data_prediksi = Peramalan.query.filter_by(pangan_id=pangan.id).order_by(Peramalan.tanggal_prediksi.asc()).all()

        for d in data_historis:
            all_dates.add(d.tanggal.strftime('%Y-%m-%d'))
        for p in data_prediksi:
            all_dates.add(p.tanggal_prediksi.strftime('%Y-%m-%d'))

    sorted_labels_grafik = sorted(list(all_dates))

    datasets_grafik = []
    colors = [
        "rgba(255, 99, 132, 1)", # Merah
        "rgba(54, 162, 235, 1)", # Biru
        "rgba(75, 192, 192, 1)", # Hijau
        "rgba(255, 159, 64, 1)", # Oranye
        "rgba(153, 102, 255, 1)", # Ungu
        "rgba(201, 203, 207, 1)", # Abu-abu
    ]
    color_index = 0

    for pangan in semua_pangan:
        data_historis = HargaPangan.query.filter_by(pangan_id=pangan.id).order_by(HargaPangan.tanggal.asc()).all()
        data_prediksi = Peramalan.query.filter_by(pangan_id=pangan.id).order_by(Peramalan.tanggal_prediksi.asc()).all()

        # Buat dictionary untuk mapping tanggal ke harga
        historis_map = {d.tanggal.strftime('%Y-%m-%d'): d.harga for d in data_historis}
        prediksi_map = {p.tanggal_prediksi.strftime('%Y-%m-%d'): p.harga_prediksi for p in data_prediksi}

        # Isi data untuk dataset ini berdasarkan semua_labels_grafik
        actual_data_for_pangan = []
        predicted_data_for_pangan = []
        for label_date in sorted_labels_grafik:
            actual_data_for_pangan.append(historis_map.get(label_date, None))
            predicted_data_for_pangan.append(prediksi_map.get(label_date, None))

        # Dataset Harga Aktual
        datasets_grafik.append({
            'label': f"Harga Aktual {pangan.nama}",
            'data': actual_data_for_pangan,
            'borderColor': colors[color_index % len(colors)],
            'backgroundColor': colors[color_index % len(colors)].replace('1)', '0.2)'),
            'fill': False,
            'pointRadius': 3,
            'pointHoverRadius': 5,
            'borderWidth': 1.5,
            'tension': 0.4,
            'spanGaps': True,
        })

        # Dataset Harga Peramalan
        datasets_grafik.append({
            'label': f"Peramalan {pangan.nama}",
            'data': predicted_data_for_pangan,
            'borderColor': colors[color_index % len(colors)], # Gunakan warna yang sama, tapi garis putus-putus
            'backgroundColor': colors[color_index % len(colors)].replace('1)', '0.2)'),
            'fill': False,
            'borderDash': [8, 4], # Garis putus-putus untuk peramalan
            'pointRadius': 3,
            'pointHoverRadius': 5,
            'borderWidth': 1.5,
            'tension': 0.4,
            'spanGaps': True,
        })
        color_index += 1

    return render_template('index.html',
                           user=user,
                           total_pangan=total_pangan,
                           rata_rata_mape=rata_rata_mape,
                           peramalan_terbaru=peramalan_for_table,
                           semua_pangan=semua_pangan,
                           all_pangan_data=all_pangan_data,
                           labels_grafik=sorted_labels_grafik, # Kirim label yang sudah diurutkan
                           datasets_grafik=datasets_grafik) # Kirim datasets

# Tambahkan rute baru untuk Kelola Pangan
@main.route("/pangan")
def pangan():
    # Ambil semua data dari tabel Pangan
    daftar_pangan = Pangan.query.all()
    # Kirim data tersebut ke template HTML
    return render_template("kelola-pangan.html", pangan_list=daftar_pangan)

@main.route("/tambah-pangan", methods=['GET', 'POST'])
def tambah_pangan():
    # Jika permintaan adalah POST, proses data formulir
    if request.method == 'POST':
        # Ambil data dari formulir
        nama_pangan = request.form.get('nama_pangan')
        satuan = request.form.get('satuan')
        deskripsi = request.form.get('deskripsi')

        # Buat instance baru dari model Pangan
        new_pangan = Pangan(
            nama=nama_pangan,
            satuan=satuan,
            deskripsi=deskripsi
        )

        try:
            # Tambahkan objek baru ke database session
            db.session.add(new_pangan)
            # Simpan perubahan ke database
            db.session.commit()
            flash(f'Pangan "{nama_pangan}" berhasil ditambahkan!', 'success')
            return redirect(url_for('main.pangan'))
        except Exception as e:
            db.session.rollback()
            flash(f'Terjadi kesalahan: {e}', 'danger')
            return redirect(url_for('main.tambah_pangan'))

    # Jika permintaan adalah GET, tampilkan halaman formulir
    return render_template("tambah-pangan.html")

@main.route("/edit-pangan/<int:id>", methods=['GET', 'POST'])
def edit_pangan(id):
    # Cari data pangan berdasarkan ID, atau tampilkan halaman 404 jika tidak ditemukan
    pangan_to_edit = Pangan.query.get_or_404(id)

    if request.method == 'POST':
        # Perbarui data dari formulir
        pangan_to_edit.nama = request.form.get('nama_pangan')
        pangan_to_edit.satuan = request.form.get('satuan')
        pangan_to_edit.deskripsi = request.form.get('deskripsi')

        try:
            # Simpan perubahan ke database
            db.session.commit()
            flash('Pangan berhasil diperbarui!', 'success')
            return redirect(url_for('main.pangan'))
        except Exception as e:
            db.session.rollback()
            flash(f'Terjadi kesalahan saat memperbarui: {e}', 'danger')
            return redirect(url_for('main.edit_pangan', id=id))

    # Jika metodenya GET, tampilkan formulir dengan data yang ada
    return render_template('edit-pangan.html', pangan=pangan_to_edit)

@main.route("/delete-pangan/<int:id>", methods=['POST'])
def delete_pangan(id):
    pangan_to_delete = Pangan.query.get_or_404(id)

    try:
        db.session.delete(pangan_to_delete)
        db.session.commit()
        flash('Pangan berhasil dihapus!', 'success')
        return redirect(url_for('main.pangan'))
    except Exception as e:
        db.session.rollback()
        flash(f'Terjadi kesalahan saat menghapus: {e}', 'danger')
        return redirect(url_for('main.pangan'))

@main.route("/pangan/<int:id>")
def detail_pangan(id):
    # Dapatkan objek pangan berdasarkan ID, atau tampilkan 404 jika tidak ditemukan
    pangan_item = Pangan.query.get_or_404(id)

    # Dapatkan semua data harga yang terkait dengan pangan tersebut
    # Diurutkan berdasarkan tanggal secara menaik (ASC)
    data_harga = HargaPangan.query.filter_by(pangan_id=id).order_by(HargaPangan.tanggal.asc()).all()

    labels_grafik = [harga.tanggal.strftime('%d %b %Y') for harga in data_harga]
    data_grafik = [harga.harga for harga in data_harga]

    # Kirim kedua objek (pangan dan data harga) ke template
    return render_template(
        'detail-pangan.html',
        pangan=pangan_item,
        data_harga=data_harga,
        labels_grafik=labels_grafik,
        data_grafik=data_grafik
    )

@main.route("/tambah-data-harga/<int:id>", methods=['GET', 'POST'])
def tambah_data_harga(id):
    pangan_item = Pangan.query.get_or_404(id)

    if request.method == 'POST':
        # Ambil data dari formulir
        tanggal_str = request.form.get('tanggal')
        harga = request.form.get('harga')

        # Konversi string tanggal (YYYY-MM) menjadi objek tanggal
        tanggal_obj = datetime.strptime(tanggal_str, '%Y-%m').date()

        # Buat instance baru dari model HargaPangan
        new_harga_data = HargaPangan(
            pangan_id=id,
            tanggal=tanggal_obj,
            harga=harga
        )

        try:
            db.session.add(new_harga_data)
            db.session.commit()
            flash('Data harga berhasil ditambahkan!', 'success')
            return redirect(url_for('main.detail_pangan', id=id))
        except Exception as e:
            db.session.rollback()
            flash(f'Terjadi kesalahan: {e}', 'danger')
            return redirect(url_for('main.tambah_data_harga', id=id))

    # Jika metodenya GET, tampilkan formulir
    return render_template("tambah-data-harga.html", pangan=pangan_item)

@main.route("/delete-data-harga/<int:pangan_id>/<int:harga_id>", methods=['POST'])
def delete_data_harga(pangan_id, harga_id):
    # Cari data harga berdasarkan ID, pastikan juga pangan_id-nya cocok untuk keamanan
    harga_to_delete = HargaPangan.query.filter_by(id=harga_id, pangan_id=pangan_id).first_or_404()

    try:
        db.session.delete(harga_to_delete)
        db.session.commit()
        flash('Data harga berhasil dihapus!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Terjadi kesalahan saat menghapus data harga: {e}', 'danger')

    return redirect(url_for('main.detail_pangan', id=pangan_id))

@main.route("/bulk-upload-harga/<int:pangan_id>", methods=['GET', 'POST'])
def bulk_upload_harga(pangan_id):
    pangan_item = Pangan.query.get_or_404(pangan_id)

    if request.method == 'POST':
        if 'file' not in request.files:
            flash('Tidak ada file yang diunggah', 'danger')
            return redirect(url_for('main.bulk_upload_harga', pangan_id=pangan_id))

        file = request.files['file']

        if file.filename == '':
            flash('Tidak ada file yang dipilih', 'danger')
            return redirect(url_for('main.bulk_upload_harga', pangan_id=pangan_id))

        # Validasi ekstensi untuk file CSV
        if not file.filename.endswith('.csv'):
            flash('Format file tidak didukung. Harap unggah file CSV.', 'danger')
            return redirect(url_for('main.bulk_upload_harga', pangan_id=pangan_id))

        try:
            # Baca file CSV menggunakan pandas
            # Pastikan untuk mendekode file agar pandas bisa membacanya
            stream = io.StringIO(file.stream.read().decode("UTF8"), newline=None)
            df = pd.read_csv(stream)

            if 'Tanggal' not in df.columns or 'Harga' not in df.columns:
                flash('File CSV harus memiliki kolom "Tanggal" dan "Harga".', 'danger')
                return redirect(url_for('main.bulk_upload_harga', pangan_id=pangan_id))

            new_harga_list = []
            for index, row in df.iterrows():
                if pd.notna(row['Tanggal']):
                    tanggal = datetime.strptime(str(row['Tanggal']), '%Y-%m-%d').date()
                else:
                    flash(f'Baris {index+2} di CSV memiliki Tanggal yang kosong.', 'danger')
                    return redirect(url_for('main.bulk_upload_harga', pangan_id=pangan_id))

                if pd.notna(row['Harga']):
                    harga = float(row['Harga'])
                else:
                    flash(f'Baris {index+2} di CSV memiliki Harga yang kosong.', 'danger')
                    return redirect(url_for('main.bulk_upload_harga', pangan_id=pangan_id))

                new_harga = HargaPangan(
                    pangan_id=pangan_id,
                    tanggal=tanggal,
                    harga=harga
                )
                new_harga_list.append(new_harga)

            db.session.add_all(new_harga_list)
            db.session.commit()

            flash(f'{len(new_harga_list)} data harga berhasil diunggah.', 'success')
            return redirect(url_for('main.detail_pangan', id=pangan_id))

        except Exception as e:
            db.session.rollback()
            flash(f'Terjadi kesalahan saat memproses file: {e}', 'danger')
            return redirect(url_for('main.bulk_upload_harga', pangan_id=pangan_id))

    return render_template('bulk-upload-harga.html', pangan=pangan_item)


@main.route("/peramalan")
def peramalan():
    # Ambil semua data pangan untuk ditampilkan di tabel daftar peramalan
    semua_pangan = Pangan.query.all()
    return render_template('peramalan.html', semua_pangan=semua_pangan)

@main.route("/peramalan/<int:id>")
@login_required
def detail_peramalan(id):
    pangan_item = Pangan.query.get_or_404(id)

    # Ambil semua data peramalan (historis + masa depan) yang sudah dihitung
    peramalan_data = Peramalan.query.filter_by(pangan_id=id).order_by(Peramalan.tanggal_prediksi.asc()).all()

    # Ambil data harga historis dari database
    harga_historis = HargaPangan.query.filter_by(pangan_id=id).order_by(HargaPangan.tanggal.asc()).all()

    # Gabungkan data untuk tabel dan chart
    combined_data = []

    # Buat dictionary dari data historis untuk akses cepat
    harga_dict = {d.tanggal.strftime('%Y-%m-%d'): d.harga for d in harga_historis}

    # Loop melalui data peramalan untuk membangun combined_data
    for p in peramalan_data:
        tanggal_str = p.tanggal_prediksi.strftime('%Y-%m-%d')
        harga_asli = harga_dict.get(tanggal_str, None) # Cari harga asli berdasarkan tanggal

        combined_data.append({
            'tanggal': tanggal_str,
            'harga_asli': harga_asli,
            'hasil_peramalan': p.harga_prediksi
        })

    # Ambil data peramalan terbaru untuk analisis
    data_peramalan = Peramalan.query.filter_by(pangan_id=id).order_by(Peramalan.tanggal_prediksi.desc()).first()

    return render_template('detail-peramalan.html',
                           pangan=pangan_item,
                           combined_data=combined_data,
                           data_peramalan=data_peramalan
    )

@main.route('/api/peramalan-data')
def get_peramalan_data():
    pangan_id = request.args.get('pangan_id', type=int)

    if not pangan_id:
        return jsonify({'error': 'Parameter pangan_id dibutuhkan'}), 400

    data_historis = HargaPangan.query.filter_by(pangan_id=pangan_id).order_by(HargaPangan.tanggal.asc()).all()
    data_prediksi = Peramalan.query.filter_by(pangan_id=pangan_id).order_by(Peramalan.tanggal_prediksi.asc()).all()

    labels_historis = [d.tanggal.strftime('%Y-%m-%d') for d in data_historis]
    labels_prediksi = [d.tanggal_prediksi.strftime('%Y-%m-%d') for d in data_prediksi]

    labels_gabungan = labels_historis + labels_prediksi
    harga_aktual = [d.harga for d in data_historis] + [None] * len(data_prediksi)
    harga_peramalan = [None] * len(data_historis) + [d.harga_prediksi for d in data_prediksi]

    return jsonify({
        'labels': labels_gabungan,
        'actual_data': harga_aktual,
        'predicted_data': harga_peramalan
    })

@main.route('/peramalan/run/<int:pangan_id>')
@login_required
def run_peramalan(pangan_id):
    success, message = run_holt_winters_forecast(pangan_id)
    if success:
        flash(message, 'success')
    else:
        flash(message, 'danger')
    return redirect(url_for('main.detail_peramalan', id=pangan_id))
