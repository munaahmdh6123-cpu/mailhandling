from flask import Flask, render_template, request, redirect
from flask_sqlalchemy import SQLAlchemy
import os
from datetime import datetime
from dotenv import load_dotenv

# Memuat variabel dari file .env (untuk testing lokal)
load_dotenv()

app = Flask(__name__)

# --- PENGATURAN DATABASE NEON ---
db_url = os.environ.get('DATABASE_URL')

# Memperbaiki format URL agar sesuai dengan SQLAlchemy dan psycopg3
if db_url:
    if db_url.startswith("postgres://"):
        db_url = db_url.replace("postgres://", "postgresql+psycopg://", 1)
    elif db_url.startswith("postgresql://"):
        db_url = db_url.replace("postgresql://", "postgresql+psycopg://", 1)

app.config['SQLALCHEMY_DATABASE_URI'] = db_url
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
# Menambahkan SECRET_KEY untuk keamanan form di Render
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'kunci-rahasia-default')

db = SQLAlchemy(app)
# --------------------------------

# ==========================================
# MODEL TABEL DATABASE (2 TABEL)
# ==========================================

class SuratMasuk(db.Model):
    __tablename__ = 'surat_masuk'
    id = db.Column(db.Integer, primary_key=True)
    no_surat = db.Column(db.String(100), nullable=False)
    pengirim = db.Column(db.String(255), nullable=False)
    tgl_diterima = db.Column(db.String(50), nullable=False)
    perihal = db.Column(db.String(255), nullable=False)

class SuratKeluar(db.Model):
    __tablename__ = 'surat_keluar'
    id = db.Column(db.Integer, primary_key=True)
    no_surat = db.Column(db.String(100), nullable=False)
    alamat_surat = db.Column(db.String(255), nullable=False)
    tgl_dibuat = db.Column(db.String(50), nullable=False)
    tgl_dikirim = db.Column(db.String(50), nullable=False)
    perihal = db.Column(db.String(255), nullable=False)

# Membuat tabel di database secara otomatis
with app.app_context():
    db.create_all()

# ==========================================
# FUNGSI GENERATE NOMOR SURAT OTOMATIS
# ==========================================

def generate_no_surat_masuk():
    total = SuratMasuk.query.count() + 1
    bulan_romawi = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"]
    sekarang = datetime.now()
    bulan = bulan_romawi[sekarang.month - 1]
    tahun = sekarang.year
    # Format: 001/SM-HMPS-PAI/XI/2025
    return f"{total:03d}/SM-HMPS-PAI/{bulan}/{tahun}"

def generate_no_surat_keluar():
    total = SuratKeluar.query.count() + 1
    bulan_romawi = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"]
    sekarang = datetime.now()
    bulan = bulan_romawi[sekarang.month - 1]
    tahun = sekarang.year
    # Format: 001/SK-HMPS-PAI/01/A-0/XI/2025
    return f"{total:03d}/SK-HMPS-PAI/01/A-0/{bulan}/{tahun}"

# ==========================================
# ROUTING APLIKASI
# ==========================================

@app.route('/')
def index():
    # Mengambil data dari kedua tabel, diurutkan dari yang terbaru
    data_masuk = SuratMasuk.query.order_by(SuratMasuk.id.desc()).all()
    data_keluar = SuratKeluar.query.order_by(SuratKeluar.id.desc()).all()
    
    no_otomatis_masuk = generate_no_surat_masuk() 
    no_otomatis_keluar = generate_no_surat_keluar() 
    
    return render_template('index.html', 
                           surat_masuk=data_masuk, 
                           surat_keluar=data_keluar, 
                           no_otomatis_masuk=no_otomatis_masuk,
                           no_otomatis_keluar=no_otomatis_keluar)

# --- ROUTE SURAT MASUK ---
@app.route('/tambah_masuk', methods=['POST'])
def tambah_masuk():
    pengirim = request.form['pengirim']
    tgl_diterima = request.form['tgl_diterima']
    perihal = request.form['perihal']
    
    no_surat_input = request.form.get('no_surat_masuk', '').strip()
    no_surat = no_surat_input if no_surat_input else generate_no_surat_masuk()

    surat_baru = SuratMasuk(no_surat=no_surat, pengirim=pengirim, tgl_diterima=tgl_diterima, perihal=perihal)
    db.session.add(surat_baru)
    db.session.commit()
    return redirect('/')

@app.route('/hapus_masuk/<int:id>')
def hapus_masuk(id):
    surat = SuratMasuk.query.get_or_404(id)
    db.session.delete(surat)
    db.session.commit()
    return redirect('/')

@app.route('/hapus_semua_masuk')
def hapus_semua_masuk():
    db.session.query(SuratMasuk).delete()
    db.session.commit()
    return redirect('/')

# --- ROUTE SURAT KELUAR ---
@app.route('/tambah_keluar', methods=['POST'])
def tambah_keluar():
    alamat = request.form['alamat_surat']
    tgl_dibuat = request.form['tgl_dibuat']
    tgl_dikirim = request.form['tgl_dikirim']
    perihal = request.form['perihal']
    
    no_surat_input = request.form.get('no_surat_keluar', '').strip()
    no_surat = no_surat_input if no_surat_input else generate_no_surat_keluar()

    surat_baru = SuratKeluar(no_surat=no_surat, alamat_surat=alamat, tgl_dibuat=tgl_dibuat, tgl_dikirim=tgl_dikirim, perihal=perihal)
    db.session.add(surat_baru)
    db.session.commit()
    return redirect('/')

@app.route('/hapus_keluar/<int:id>')
def hapus_keluar(id):
    surat = SuratKeluar.query.get_or_404(id)
    db.session.delete(surat)
    db.session.commit()
    return redirect('/')

@app.route('/hapus_semua_keluar')
def hapus_semua_keluar():
    db.session.query(SuratKeluar).delete()
    db.session.commit()
    return redirect('/')

# ==========================================
# PENGATURAN JALAN APLIKASI (UNTUK RENDER)
# ==========================================
if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)