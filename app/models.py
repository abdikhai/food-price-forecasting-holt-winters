from app import db
from datetime import datetime

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nama = db.Column(db.String(100), nullable=False)
    username = db.Column(db.String(100), nullable=False, unique=True)
    password = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

class Pangan(db.Model):
    __tablename__ = 'pangan'
    id = db.Column(db.Integer, primary_key=True)
    nama = db.Column(db.String(100), nullable=False)
    satuan = db.Column(db.String(50), nullable=False)
    deskripsi = db.Column(db.Text, nullable=True)
    harga_historis = db.relationship('HargaPangan', backref='pangan', lazy=True)

    def __repr__(self):
        return f"<Pangan {self.nama}>"

class HargaPangan(db.Model):
    __tablename__ = 'harga_pangan'
    id = db.Column(db.Integer, primary_key=True)

    # Keterkaitan dengan model Pangan
    pangan_id = db.Column(db.Integer, db.ForeignKey('pangan.id'), nullable=False)

    tanggal = db.Column(db.Date, nullable=False)
    harga = db.Column(db.Float, nullable=False)

    def __repr__(self):
        return f"<HargaPangan Pangan_ID: {self.pangan_id} - Tanggal: {self.tanggal} - Harga: {self.harga}>"

class Peramalan(db.Model):
    __tablename__ = 'peramalan'
    id = db.Column(db.Integer, primary_key=True)

    # Keterkaitan dengan model Pangan
    pangan_id = db.Column(db.Integer, db.ForeignKey('pangan.id'), nullable=False)

    tanggal_prediksi = db.Column(db.Date, nullable=False)
    harga_prediksi = db.Column(db.Numeric(precision=15, scale=3), nullable=True)
    mape = db.Column(db.Float, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    def __repr__(self):
        return f"<Peramalan Pangan_ID: {self.pangan_id} - Tanggal: {self.tanggal_prediksi} - Hasil: {self.harga_prediksi}>"

# class Produk(db.Model):
#     id = db.Column(db.Integer, primary_key=True)
#     nama = db.Column(db.String(100), nullable=False)
#     harga = db.Column(db.Numeric(precision=12, scale=2), nullable=False)
#     foto = db.Column(db.String(255), nullable=True)
#     netto = db.Column(db.Float, nullable=False)
#     unit = db.Column(db.String(255), nullable=False)
#     kategori = db.Column(db.String(100), nullable=False)
#     created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

# class Penjualan_produk(db.Model):
#     id = db.Column(db.Integer, primary_key=True)
#     produk_id = db.Column(db.Integer, nullable=False)
#     bulan = db.Column(db.String(100), nullable=False)
#     tahun = db.Column(db.Integer, nullable=False)
#     jumlah_penjualan = db.Column(db.Float)
#     created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

# class Prediksi(db.Model):
#     id = db.Column(db.Integer, primary_key=True)
#     produk_id = db.Column(db.Integer, nullable=False)
#     bulan_prediksi = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
#     hasil_prediksi = db.Column(db.Float, nullable=True)
#     mape = db.Column(db.Float, nullable=False)
#     created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
