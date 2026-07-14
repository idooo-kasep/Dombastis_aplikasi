from flask import Flask, render_template, request, redirect, url_for, flash, make_response, session
from flask_mysqldb import MySQL
from fpdf import FPDF
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import os
import re
import csv
import io
import requests as _req
import threading as _thread
from functools import wraps
from datetime import date, datetime

import config

app = Flask(__name__)
app.secret_key = 'kunci_rahasia_dombastis'

app.config['MYSQL_HOST'] = config.MYSQL_HOST
app.config['MYSQL_USER'] = config.MYSQL_USER
app.config['MYSQL_PASSWORD'] = config.MYSQL_PASSWORD
app.config['MYSQL_DB'] = config.MYSQL_DB

mysql = MySQL(app)

UPLOAD_FOLDER = 'static/uploads/kematian'
UPLOAD_MUTASI = 'static/uploads/mutasi'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(UPLOAD_MUTASI, exist_ok=True)

# =========================================================
# FILTER JINJA2 — untuk parse bobot di template HTML
# =========================================================
@app.template_filter('regex_search')
def regex_search_filter(value, pattern):
    m = re.search(pattern, str(value))
    return m if m else None


# =========================================================
# KONFIGURASI WHATSAPP (Fonnte)
# =========================================================
FONNTE_TOKEN = ""


def kirim_wa(nomor, pesan):
    if not FONNTE_TOKEN:
        return

    def _send():
        try:
            _req.post(
                "https://api.fonnte.com/send",
                headers={"Authorization": FONNTE_TOKEN},
                data={"target": nomor, "message": pesan},
                timeout=10
            )
        except Exception:
            pass

    _thread.Thread(target=_send, daemon=True).start()


def clean(text):
    if text is None:
        return ''
    return str(text).encode('latin-1', errors='replace').decode('latin-1')


def generate_no_struk(cur):
    try:
        hari_ini = date.today().strftime('%Y%m%d')
        prefix = f"JL-{hari_ini}-"
        cur.execute("SELECT COUNT(*) FROM penjualan WHERE no_struk LIKE %s", (prefix + '%',))
        urutan = cur.fetchone()[0] + 1
        return f"{prefix}{urutan:03d}"
    except Exception:
        cur.execute("SELECT COUNT(*) FROM penjualan")
        urutan = cur.fetchone()[0] + 1
        hari_ini = date.today().strftime('%Y%m%d')
        return f"JL-{hari_ini}-{urutan:03d}"


def generate_no_nota(cur):
    try:
        hari_ini = date.today().strftime('%Y%m%d')
        prefix = f"BL-{hari_ini}-"
        cur.execute("SELECT COUNT(*) FROM pembelian WHERE no_nota LIKE %s", (prefix + '%',))
        urutan = cur.fetchone()[0] + 1
        return f"{prefix}{urutan:03d}"
    except Exception:
        cur.execute("SELECT COUNT(*) FROM pembelian")
        urutan = cur.fetchone()[0] + 1
        hari_ini = date.today().strftime('%Y%m%d')
        return f"BL-{hari_ini}-{urutan:03d}"


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'loggedin' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


def admin_only(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get('role') != 'admin':
            flash('Akses ditolak! Fitur ini khusus untuk Superadmin.', 'danger')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function


# =========================================================
# HELPER — Parse keterangan_domba → list item dengan bobot
# Format baru : "Nama (35.50x Rp 85000)"   (bobot float)
# Format lama : "Nama (3x Rp 85000)"        (qty int)
# =========================================================
def _parse_keterangan(ket_raw, fallback_total, fallback_ekor):
    items = []
    raw_str = str(ket_raw) if ket_raw else ''
    raw_items = raw_str.split(' | ') if ' | ' in raw_str else ([raw_str] if raw_str else [])

    for raw in raw_items:
        item = raw.strip()
        if not item:
            continue
        m = re.search(r'\(([\d.,]+)x\s*Rp\s*([\d,. ]+)\)\s*$', item)
        if m:
            try:
                bobot_val = float(m.group(1).replace(',', '.'))
                hrg_str   = m.group(2).replace(' ', '')
                if hrg_str.count('.') > 1:
                    hrg_str = hrg_str.replace('.', '').replace(',', '')
                else:
                    hrg_str = hrg_str.replace(',', '')
                hrg_val  = float(hrg_str)
                sub_val  = bobot_val * hrg_val
                ket_disp = item[:item.rfind('(')].strip()
            except Exception:
                bobot_val = float(fallback_ekor or 1)
                hrg_val   = float(fallback_total or 0) / max(float(fallback_ekor or 1), 1)
                sub_val   = float(fallback_total or 0)
                ket_disp  = item
        else:
            bobot_val = float(fallback_ekor or 1)
            hrg_val   = float(fallback_total or 0) / max(float(fallback_ekor or 1), 1)
            sub_val   = float(fallback_total or 0)
            ket_disp  = item
        items.append({'ket': ket_disp, 'bobot': bobot_val, 'harga': hrg_val, 'sub': sub_val})

    if not items:
        items.append({
            'ket'  : '-',
            'bobot': float(fallback_ekor or 1),
            'harga': float(fallback_total or 0) / max(float(fallback_ekor or 1), 1),
            'sub'  : float(fallback_total or 0)
        })
    return items


# =========================================================
# 0. SETUP AWAL
# =========================================================
@app.route('/setup_admin')
def setup_admin():
    cur = mysql.connection.cursor()
    cur.execute("""CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(50) UNIQUE,
            password VARCHAR(255),
            role ENUM('admin','karyawan') DEFAULT 'karyawan'
        )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS domba (
            id INT AUTO_INCREMENT PRIMARY KEY,
            nama_domba VARCHAR(100),
            jenis_kelamin ENUM('Jantan','Betina'),
            berat_kg DECIMAL(10,2),
            ear_tag_id VARCHAR(50),
            jenis_domba VARCHAR(100),
            lokasi_kandang ENUM('Barat','Timur'),
            nomor_kamar INT
        )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS rekam_medis (
            id_medis INT AUTO_INCREMENT PRIMARY KEY,
            id_domba INT,
            tanggal_periksa DATE,
            diagnosa VARCHAR(255),
            obat VARCHAR(255),
            catatan TEXT
        )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS sop (
            id INT AUTO_INCREMENT PRIMARY KEY,
            kegiatan VARCHAR(255),
            waktu VARCHAR(50),
            takaran VARCHAR(255),
            instruksi TEXT,
            penanggung_jawab VARCHAR(100)
        )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS obat (
            id INT AUTO_INCREMENT PRIMARY KEY,
            nama_obat VARCHAR(100),
            brand VARCHAR(100),
            fungsi TEXT
        )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS keuangan (
            id_transaksi INT AUTO_INCREMENT PRIMARY KEY,
            no_invoice VARCHAR(50) UNIQUE,
            pelanggan VARCHAR(100),
            produk TEXT,
            jumlah INT,
            total_harga DECIMAL(15,2),
            terbayar DECIMAL(15,2),
            sisa_tagihan DECIMAL(15,2),
            tanggal DATE,
            keterangan TEXT
        )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS keuangan_kas (
            id INT AUTO_INCREMENT PRIMARY KEY,
            deskripsi VARCHAR(255),
            tipe ENUM('Masuk','Keluar'),
            kategori VARCHAR(100),
            tanggal DATE,
            nominal DECIMAL(15,2)
        )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS laporan_harian (
            id INT AUTO_INCREMENT PRIMARY KEY,
            sop_id INT,
            nama_karyawan VARCHAR(50),
            tanggal DATE,
            jam_selesai TIME,
            status ENUM('Selesai','Pending') DEFAULT 'Selesai'
        )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS referensi_medis (
            id INT AUTO_INCREMENT PRIMARY KEY,
            gejala TEXT,
            diagnosa_prediksi VARCHAR(100),
            kategori_obat VARCHAR(100),
            nama_obat_rekomendasi VARCHAR(100)
        )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS stok_pakan (
            id INT AUTO_INCREMENT PRIMARY KEY,
            nama_bahan VARCHAR(100),
            jenis_mutasi ENUM('Masuk','Keluar'),
            jumlah DECIMAL(10,2),
            tanggal DATE,
            keterangan TEXT
        )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS log_populasi (
            id INT AUTO_INCREMENT PRIMARY KEY,
            id_domba INT,
            tipe_mutasi ENUM('Masuk','Keluar'),
            alasan VARCHAR(50),
            tanggal DATE,
            keterangan TEXT,
            foto_bukti VARCHAR(255)
        )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS log_kerja (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT,
            tanggal DATE,
            lokasi_kandang ENUM('Barat','Timur'),
            buat_pakan TINYINT(1) DEFAULT 0,
            beri_pakan TINYINT(1) DEFAULT 0,
            sapu_kandang TINYINT(1) DEFAULT 0,
            cukur_domba INT DEFAULT 0,
            disinfektan TINYINT(1) DEFAULT 0,
            bersih_tandon TINYINT(1) DEFAULT 0,
            cek_garam TINYINT(1) DEFAULT 0,
            catatan TEXT
        )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS penjualan (
            id             INT AUTO_INCREMENT PRIMARY KEY,
            no_struk       VARCHAR(50) UNIQUE,
            nama_pembeli   VARCHAR(100),
            keterangan_domba TEXT,
            jumlah         INT,
            total_harga    DECIMAL(15,2),
            terbayar       DECIMAL(15,2) DEFAULT 0,
            sisa_tagihan   DECIMAL(15,2) DEFAULT 0,
            tanggal        DATE,
            no_hp          VARCHAR(20),
            catatan        TEXT,
            harga_per_ekor DECIMAL(15,2)
        )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS pembelian (
            id             INT AUTO_INCREMENT PRIMARY KEY,
            no_nota        VARCHAR(50) UNIQUE,
            nama_penjual   VARCHAR(100),
            keterangan_domba TEXT,
            jumlah         INT,
            total_harga    DECIMAL(15,2),
            terbayar       DECIMAL(15,2) DEFAULT 0,
            sisa_hutang    DECIMAL(15,2) DEFAULT 0,
            tanggal        DATE,
            no_hp          VARCHAR(20),
            catatan        TEXT,
            harga_per_ekor DECIMAL(15,2)
        )""")
    for sql in [
        "ALTER TABLE penjualan ADD COLUMN IF NOT EXISTS no_struk VARCHAR(50)",
        "ALTER TABLE penjualan ADD COLUMN IF NOT EXISTS nama_pembeli VARCHAR(100)",
        "ALTER TABLE penjualan ADD COLUMN IF NOT EXISTS no_hp VARCHAR(20)",
        "ALTER TABLE penjualan ADD COLUMN IF NOT EXISTS catatan TEXT",
        "ALTER TABLE penjualan ADD COLUMN IF NOT EXISTS harga_per_ekor DECIMAL(15,2)",
        "ALTER TABLE penjualan ADD COLUMN IF NOT EXISTS sisa_tagihan DECIMAL(15,2) DEFAULT 0",
        "ALTER TABLE penjualan ADD COLUMN IF NOT EXISTS terbayar DECIMAL(15,2) DEFAULT 0",
        "ALTER TABLE penjualan ADD COLUMN IF NOT EXISTS keterangan_domba TEXT",
        "ALTER TABLE log_populasi ADD COLUMN IF NOT EXISTS foto_bukti VARCHAR(255)",
    ]:
        try:
            cur.execute(sql)
            mysql.connection.commit()
        except Exception:
            pass
    cur.execute("SELECT COUNT(*) FROM referensi_medis")
    if cur.fetchone()[0] == 0:
        cur.execute("""INSERT INTO referensi_medis
                (gejala, diagnosa_prediksi, kategori_obat, nama_obat_rekomendasi) VALUES
                ('Lemas, lesu setelah melahirkan','Pemulihan Energi','ATP','BIO ENERGY'),
                ('Luka terbuka, infeksi bakteri','Infeksi','ANTIBIOTIK','NOVA TETRA'),
                ('Perut kiri membesar, sesak napas','Bloat (Kembung)','OBAT KEMBUNG','PLANTACID'),
                ('Kaki pincang, bengkak ringan','Cedera Otot','KECEKLUK','SALON PAS'),
                ('Pucat, kurang vitamin','Defisiensi Vitamin','AD3E','MULTIVITAMINS'),
                ('Gangguan syaraf, pertumbuhan terhambat','Nutrisi Saraf','B KOMPLEK','B PLEX'),
                ('Kulit gatal, bulu rontok, cacingan','Parasit','OBAT CACING','INVERMECTIN'),
                ('Mencret, kotoran cair','Diare / Scours','PENCERNAAN','COLIBACT'),
                ('Mata merah, berair, bengkak','Infeksi Mata','OBAT MATA','ERLAMECTIN'),
                ('Pencernaan tidak stabil','Optimasi Lambung','PREBIOTIK','PREBIOTIK')
            """)
        mysql.connection.commit()
    cur.execute("SELECT * FROM users WHERE username = 'admin'")
    if not cur.fetchone():
        pw_hash = generate_password_hash('admin123')
        cur.execute("INSERT INTO users (username,password,role) VALUES ('admin',%s,'admin')", (pw_hash,))
        mysql.connection.commit()
        cur.close()
        return "Setup Berhasil! Akun: admin | Pass: admin123"
    cur.close()
    return "Setup sudah pernah dilakukan. Semua tabel OK."


# =========================================================
# MIGRASI DATABASE
# =========================================================
@app.route('/migrasi_db')
def migrasi_db():
    cur = mysql.connection.cursor()
    pesan = []
    try:
        cur.execute("""CREATE TABLE IF NOT EXISTS pembelian (
                id               INT AUTO_INCREMENT PRIMARY KEY,
                no_nota          VARCHAR(50) UNIQUE,
                nama_penjual     VARCHAR(100),
                keterangan_domba TEXT,
                jumlah           INT,
                total_harga      DECIMAL(15,2),
                terbayar         DECIMAL(15,2) DEFAULT 0,
                sisa_hutang      DECIMAL(15,2) DEFAULT 0,
                tanggal          DATE,
                no_hp            VARCHAR(20),
                catatan          TEXT,
                harga_per_ekor   DECIMAL(15,2)
            )""")
        mysql.connection.commit()
        pesan.append(("OK", "Tabel <b>pembelian</b> berhasil dibuat / sudah ada"))
    except Exception as e:
        pesan.append(("ERROR", f"Tabel pembelian: {str(e)}"))

    for label, sql in [
        ("penjualan.no_struk", "ALTER TABLE penjualan ADD COLUMN no_struk VARCHAR(50) UNIQUE"),
        ("penjualan.nama_pembeli", "ALTER TABLE penjualan ADD COLUMN nama_pembeli VARCHAR(100)"),
        ("penjualan.no_hp", "ALTER TABLE penjualan ADD COLUMN no_hp VARCHAR(20)"),
        ("penjualan.catatan", "ALTER TABLE penjualan ADD COLUMN catatan TEXT"),
        ("penjualan.harga_per_ekor", "ALTER TABLE penjualan ADD COLUMN harga_per_ekor DECIMAL(15,2)"),
        ("penjualan.sisa_tagihan", "ALTER TABLE penjualan ADD COLUMN sisa_tagihan DECIMAL(15,2) DEFAULT 0"),
        ("penjualan.terbayar", "ALTER TABLE penjualan ADD COLUMN terbayar DECIMAL(15,2) DEFAULT 0"),
        ("penjualan.keterangan_domba", "ALTER TABLE penjualan ADD COLUMN keterangan_domba TEXT"),
        ("log_populasi.foto_bukti", "ALTER TABLE log_populasi ADD COLUMN foto_bukti VARCHAR(255)"),
    ]:
        try:
            cur.execute(sql)
            mysql.connection.commit()
            pesan.append(("OK", f"Kolom <b>{label}</b> ditambahkan"))
        except Exception as e:
            err = str(e)
            tipe = "SKIP" if "Duplicate column" in err or "already exists" in err.lower() else "ERROR"
            pesan.append((tipe, f"<b>{label}</b>: {err}"))

    cur.close()
    baris_html = ""
    for tipe, msg in pesan:
        warna = "#d4edda" if tipe == "OK" else ("#fff3cd" if tipe == "SKIP" else "#f8d7da")
        ikon = "OK" if tipe == "OK" else ("SKIP" if tipe == "SKIP" else "ERROR")
        baris_html += f'<tr style="background:{warna}"><td style="padding:8px 12px">{ikon} {tipe}</td><td style="padding:8px 12px">{msg}</td></tr>'

    return f"""<!DOCTYPE html>
    <html><head><meta charset="UTF-8">
    <style>
      body{{font-family:sans-serif;max-width:800px;margin:40px auto;padding:0 20px;background:#f5f5f5}}
      h2{{color:#0f4c3a}} table{{width:100%;border-collapse:collapse;background:#fff;border-radius:12px;overflow:hidden;box-shadow:0 2px 8px rgba(0,0,0,.1)}}
      th{{background:#0f4c3a;color:#ffc107;padding:10px 12px;text-align:left}}
      td{{border-bottom:1px solid #eee}}
      .btn{{display:inline-block;margin:8px 4px;padding:10px 20px;border-radius:8px;color:#fff;text-decoration:none;font-weight:700;font-size:13px}}
      .btn-green{{background:#0f4c3a}} .btn-orange{{background:#ea580c}}
    </style></head><body>
    <h2>Hasil Migrasi Database - Dombastis</h2>
    <table>
      <tr><th>Status</th><th>Keterangan</th></tr>
      {baris_html}
    </table>
    <br>
    <a href="/pembelian" class="btn btn-orange">Ke Halaman Pembelian</a>
    <a href="/penjualan" class="btn btn-green">Ke Halaman Penjualan</a>
    <a href="/" class="btn btn-green">Dashboard</a>
    </body></html>"""


# =========================================================
# 1. LOGIN & LOGOUT
# =========================================================
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM users WHERE username = %s", (username,))
        user = cur.fetchone()
        cur.close()
        if user:
            try:
                pw_col   = 3
                role_col = 5
                user_col = 2
                if check_password_hash(user[pw_col], password):
                    session['loggedin'] = True
                    session['id']       = user[0]
                    session['username'] = user[user_col]
                    session['role']     = user[role_col]
                    return redirect(url_for('dashboard'))
            except Exception:
                pass
        flash('Username atau Password salah!', 'danger')
    return render_template('login.html')


@app.route('/reset_password_admin')
def reset_password_admin():
    try:
        cur = mysql.connection.cursor()
        new_hash = generate_password_hash('admin123')
        cur.execute("UPDATE users SET password = %s WHERE username = 'admin'", (new_hash,))
        mysql.connection.commit()
        cur.close()
        return (
            "<h3>Password admin berhasil di-reset!</h3>"
            "<p>Username: <b>admin</b> | Password: <b>admin123</b></p>"
            "<p style='color:red'>Segera hapus/nonaktifkan route ini setelah login berhasil!</p>"
            "<a href='/login'>Ke Halaman Login</a>"
        )
    except Exception as e:
        return f"<h3>Gagal reset: {str(e)}</h3>"


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


# =========================================================
# 2. DASHBOARD
# =========================================================
@app.route('/')
@login_required
def dashboard():
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM domba ORDER BY lokasi_kandang ASC, nomor_kamar ASC")
    data_domba = cur.fetchall()
    cur.execute("SELECT COUNT(*) FROM domba")
    total_domba = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM domba WHERE jenis_kelamin='Jantan'")
    total_jantan = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM domba WHERE jenis_kelamin='Betina'")
    total_betina = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM domba WHERE lokasi_kandang='Barat'")
    total_barat = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM domba WHERE lokasi_kandang='Timur'")
    total_timur = cur.fetchone()[0]
    cur.execute("SELECT AVG(berat_kg) FROM domba")
    avg_berat_val = cur.fetchone()[0]
    avg_berat = float(avg_berat_val) if avg_berat_val else 0

    cur.execute("SELECT COALESCE(SUM(total_harga),0) FROM penjualan")
    total_pendapatan = float(cur.fetchone()[0])
    cur.execute("SELECT COALESCE(SUM(jumlah),0) FROM penjualan")
    total_terjual = cur.fetchone()[0]
    cur.execute("SELECT COALESCE(SUM(total_harga),0) FROM penjualan WHERE MONTH(tanggal)=MONTH(CURDATE()) AND YEAR(tanggal)=YEAR(CURDATE())")
    pendapatan_bulan = float(cur.fetchone()[0])
    cur.execute("SELECT COUNT(*) FROM penjualan WHERE sisa_tagihan > 0")
    belum_lunas = cur.fetchone()[0]

    try:
        cur.execute("SELECT COALESCE(SUM(total_harga),0) FROM pembelian")
        total_pembelian = float(cur.fetchone()[0])
        cur.execute("SELECT COALESCE(SUM(total_harga),0) FROM pembelian WHERE MONTH(tanggal)=MONTH(CURDATE()) AND YEAR(tanggal)=YEAR(CURDATE())")
        pembelian_bulan = float(cur.fetchone()[0])
    except Exception:
        total_pembelian = 0
        pembelian_bulan = 0

    try:
        cur.execute("SELECT COALESCE(SUM(nominal),0) FROM keuangan_kas WHERE tipe='Masuk'")
        kas_masuk = float(cur.fetchone()[0])
        cur.execute("SELECT COALESCE(SUM(nominal),0) FROM keuangan_kas WHERE tipe='Keluar'")
        kas_keluar = float(cur.fetchone()[0])
    except Exception:
        kas_masuk = 0
        kas_keluar = 0

    laba_bersih = (total_pendapatan + kas_masuk) - (total_pembelian + kas_keluar)

    cur.execute("""SELECT DATE_FORMAT(tanggal,'%b %Y') as bln, COALESCE(SUM(total_harga),0) as total
            FROM penjualan WHERE tanggal >= DATE_SUB(CURDATE(), INTERVAL 6 MONTH)
            GROUP BY DATE_FORMAT(tanggal,'%Y-%m') ORDER BY MIN(tanggal) ASC""")
    grafik_rows = cur.fetchall()
    grafik_labels    = [r[0] for r in grafik_rows] or ['Belum ada data']
    grafik_penjualan = [float(r[1]) for r in grafik_rows] or [0]

    try:
        cur.execute("""SELECT DATE_FORMAT(tanggal,'%b %Y') as bln,
                       SUM(CASE WHEN jenis_mutasi='Masuk' THEN jumlah ELSE -jumlah END) as delta
                FROM log_populasi WHERE tanggal >= DATE_SUB(CURDATE(), INTERVAL 6 MONTH)
                GROUP BY DATE_FORMAT(tanggal,'%Y-%m') ORDER BY MIN(tanggal) ASC""")
        stok_rows   = cur.fetchall()
        stok_labels = [r[0] for r in stok_rows] or grafik_labels
        stok_data   = [int(r[1]) for r in stok_rows] or [0]
    except Exception:
        stok_labels = grafik_labels
        stok_data   = [0]

    cur.execute("""SELECT d.nama_domba, d.ear_tag_id,
                   MAX(rm.tanggal_periksa) as last_check,
                   DATEDIFF(CURDATE(), MAX(rm.tanggal_periksa)) as hari_lalu
            FROM domba d LEFT JOIN rekam_medis rm ON d.id = rm.id_domba
            GROUP BY d.id, d.nama_domba, d.ear_tag_id
            HAVING last_check IS NULL OR hari_lalu > 30
            ORDER BY hari_lalu DESC LIMIT 5""")
    pengingat_vaksin = cur.fetchall()

    cur.execute("SELECT no_struk, nama_pembeli, total_harga, tanggal, sisa_tagihan FROM penjualan ORDER BY tanggal DESC, id DESC LIMIT 5")
    transaksi_terakhir = cur.fetchall()

    try:
        cur.execute("SELECT COALESCE(SUM(nominal),0) FROM keuangan_kas WHERE tipe='Keluar' AND MONTH(tanggal)=MONTH(CURDATE()) AND YEAR(tanggal)=YEAR(CURDATE())")
        biaya_ops_bulan = float(cur.fetchone()[0])
        cur.execute("SELECT kategori, SUM(nominal) as total FROM keuangan_kas WHERE tipe='Keluar' GROUP BY kategori ORDER BY total DESC LIMIT 5")
        biaya_per_kategori = cur.fetchall()
    except Exception:
        biaya_ops_bulan    = 0
        biaya_per_kategori = []

    cur.close()
    labels  = ["Minggu 1", "Minggu 2", "Minggu 3", "Minggu 4"]
    weights = [avg_berat * m for m in [0.85, 0.90, 0.95, 1.0]]

    return render_template('index.html',
                           domba_list=data_domba, total=total_domba,
                           jantan=total_jantan, betina=total_betina,
                           barat=total_barat, timur=total_timur,
                           rata_rata=round(avg_berat, 2),
                           chart_labels=labels, chart_data=weights,
                           total_pendapatan=total_pendapatan,
                           total_terjual=total_terjual,
                           pendapatan_bulan=pendapatan_bulan,
                           belum_lunas=belum_lunas,
                           total_pembelian=total_pembelian,
                           pembelian_bulan=pembelian_bulan,
                           laba_bersih=laba_bersih,
                           kas_masuk=kas_masuk,
                           kas_keluar=kas_keluar,
                           grafik_labels=grafik_labels,
                           grafik_penjualan=grafik_penjualan,
                           stok_labels=stok_labels,
                           stok_data=stok_data,
                           pengingat_vaksin=pengingat_vaksin,
                           transaksi_terakhir=transaksi_terakhir,
                           biaya_ops_bulan=biaya_ops_bulan,
                           biaya_per_kategori=biaya_per_kategori)


# =========================================================
# 3. MANAJEMEN USER
# =========================================================
@app.route('/users')
@login_required
@admin_only
def list_users():
    cur = mysql.connection.cursor()
    cur.execute("SELECT id, username, role FROM users ORDER BY id DESC")
    all_users = cur.fetchall()
    cur.close()
    return render_template('users.html', users=all_users)


@app.route('/register', methods=['GET', 'POST'])
@login_required
@admin_only
def register():
    if request.method == 'POST':
        username     = request.form.get('username', '').strip()
        password_raw = request.form.get('password', '').strip()
        role         = request.form.get('role', 'user')
        if not username or not password_raw:
            flash('Username dan password tidak boleh kosong!', 'danger')
            return render_template('register.html')
        cur = mysql.connection.cursor()
        cur.execute("SELECT id FROM users WHERE LOWER(username) = LOWER(%s)", (username,))
        if cur.fetchone():
            cur.close()
            flash(f'Username "{username}" sudah dipakai! Gunakan nama lain.', 'danger')
            return render_template('register.html')
        try:
            password = generate_password_hash(password_raw)
            cur.execute("INSERT INTO users (username,password,role) VALUES (%s,%s,%s)", (username, password, role))
            mysql.connection.commit()
            flash(f'Akun "{username}" berhasil didaftarkan sebagai {role}!', 'success')
            return redirect(url_for('list_users'))
        except Exception as e:
            mysql.connection.rollback()
            flash(f'Gagal mendaftarkan: {str(e)}', 'danger')
        finally:
            cur.close()
    return render_template('register.html')


@app.route('/hapus_user/<int:id>')
@login_required
@admin_only
def hapus_user(id):
    if id == session['id']:
        flash('Gagal! Kamu tidak bisa menghapus akunmu sendiri.', 'danger')
    else:
        cur = mysql.connection.cursor()
        cur.execute("DELETE FROM users WHERE id=%s", (id,))
        mysql.connection.commit()
        cur.close()
        flash('Akun karyawan berhasil dihapus.', 'warning')
    return redirect(url_for('list_users'))


# =========================================================
# 4. LOG KERJA KARYAWAN
# =========================================================
@app.route('/tugas', methods=['GET', 'POST'])
@login_required
def tugas():
    cur = mysql.connection.cursor()
    if request.method == 'POST':
        lokasi = request.form.get('lokasi_tugas')
        buat   = 1 if 'buat_pakan'   in request.form else 0
        beri   = 1 if 'beri_pakan'   in request.form else 0
        sapu   = 1 if 'sapu_kandang' in request.form else 0
        disin  = 1 if 'disinfektan'  in request.form else 0
        tandon = 1 if 'bersih_tandon'in request.form else 0
        garam  = 1 if 'cek_garam'    in request.form else 0
        cukur  = request.form.get('cukur_domba', 0)
        catatan= request.form.get('catatan', '')
        if not lokasi:
            flash('Harap pilih lokasi kandang.', 'danger')
            return redirect(url_for('tugas'))
        try:
            cur.execute("""INSERT INTO log_kerja
                    (user_id,tanggal,lokasi_kandang,buat_pakan,beri_pakan,
                     sapu_kandang,cukur_domba,disinfektan,bersih_tandon,cek_garam,catatan)
                    VALUES (%s,CURDATE(),%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                        (session['id'], lokasi, buat, beri, sapu, cukur, disin, tandon, garam, catatan))
            mysql.connection.commit()
            flash(f'Laporan tugas Kandang {lokasi} berhasil dikirim!', 'success')
        except Exception as e:
            flash(f'Terjadi kesalahan: {str(e)}', 'danger')
        return redirect(url_for('tugas'))
    if session['role'] == 'admin':
        cur.execute("SELECT l.*, u.username FROM log_kerja l JOIN users u ON l.user_id=u.id ORDER BY l.tanggal DESC, l.id DESC")
    else:
        cur.execute("SELECT * FROM log_kerja WHERE user_id=%s ORDER BY tanggal DESC,id DESC", (session['id'],))
    logs = cur.fetchall()
    cur.close()
    return render_template('tugas.html', logs=logs)


@app.route('/laporan_tugas')
@login_required
def laporan_tugas():
    cur = mysql.connection.cursor()
    if session['role'] == 'admin':
        cur.execute("""SELECT l.id,u.username,l.lokasi_kandang,l.tanggal,
                              l.buat_pakan,l.beri_pakan,l.sapu_kandang,l.cukur_domba,
                              l.disinfektan,l.bersih_tandon,l.cek_garam,l.catatan
                       FROM log_kerja l JOIN users u ON l.user_id=u.id
                       ORDER BY l.tanggal DESC,l.id DESC""")
    else:
        cur.execute("""SELECT l.id,u.username,l.lokasi_kandang,l.tanggal,
                              l.buat_pakan,l.beri_pakan,l.sapu_kandang,l.cukur_domba,
                              l.disinfektan,l.bersih_tandon,l.cek_garam,l.catatan
                       FROM log_kerja l JOIN users u ON l.user_id=u.id
                       WHERE l.user_id=%s ORDER BY l.tanggal DESC,l.id DESC""", (session['id'],))
    logs = cur.fetchall()
    cur.close()
    return render_template('laporan_tugas.html', logs=logs)


# =========================================================
# 5. KANDANG DETAIL
# =========================================================
@app.route('/kandang/barat')
@login_required
def kandang_barat():
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM domba WHERE lokasi_kandang='Barat' ORDER BY nomor_kamar ASC")
    data_domba = cur.fetchall()
    cur.execute("SELECT l.*,u.username FROM log_kerja l JOIN users u ON l.user_id=u.id WHERE l.lokasi_kandang='Barat' ORDER BY l.tanggal DESC LIMIT 5")
    logs_kandang = cur.fetchall()
    cur.execute("SELECT COUNT(*) FROM domba WHERE lokasi_kandang='Barat'")
    total = cur.fetchone()[0]
    cur.execute("SELECT nomor_kamar,AVG(berat_kg) FROM domba WHERE lokasi_kandang='Barat' GROUP BY nomor_kamar")
    stats = cur.fetchall()
    cur.close()
    return render_template('kandang_detail.html', domba_list=data_domba,
                           logs_kandang=logs_kandang, lokasi="Barat", total=total,
                           kamar_labels=[str(s[0]) for s in stats], kamar_weights=[float(s[1]) for s in stats])


@app.route('/kandang/timur')
@login_required
def kandang_timur():
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM domba WHERE lokasi_kandang='Timur' ORDER BY nomor_kamar ASC")
    data_domba = cur.fetchall()
    cur.execute("SELECT l.*,u.username FROM log_kerja l JOIN users u ON l.user_id=u.id WHERE l.lokasi_kandang='Timur' ORDER BY l.tanggal DESC LIMIT 5")
    logs_kandang = cur.fetchall()
    cur.execute("SELECT COUNT(*) FROM domba WHERE lokasi_kandang='Timur'")
    total = cur.fetchone()[0]
    cur.execute("SELECT nomor_kamar,AVG(berat_kg) FROM domba WHERE lokasi_kandang='Timur' GROUP BY nomor_kamar")
    stats = cur.fetchall()
    cur.close()
    return render_template('kandang_detail.html', domba_list=data_domba,
                           logs_kandang=logs_kandang, lokasi="Timur", total=total,
                           kamar_labels=[str(s[0]) for s in stats], kamar_weights=[float(s[1]) for s in stats])


# =========================================================
# 6. CRUD DOMBA
# =========================================================
@app.route('/tambah', methods=['GET', 'POST'])
@login_required
@admin_only
def tambah_ternak():
    if request.method == 'POST':
        cur = mysql.connection.cursor()
        cur.execute("""INSERT INTO domba
                (nama_domba,jenis_kelamin,berat_kg,ear_tag_id,jenis_domba,lokasi_kandang,nomor_kamar)
                VALUES (%s,%s,%s,%s,%s,%s,%s)""",
                    (request.form['nama'], request.form['jk'], request.form['berat'],
                     request.form.get('ear_tag', '-'), request.form.get('jenis', 'Lokal'),
                     request.form['lokasi'], request.form['kamar']))
        new_id = cur.lastrowid
        cur.execute("INSERT INTO log_populasi (id_domba,tipe_mutasi,alasan,tanggal) VALUES (%s,'Masuk','Pembelian/Kelahiran',CURDATE())", (new_id,))
        mysql.connection.commit()
        cur.close()
        flash('Data Domba berhasil ditambahkan!', 'success')
        return redirect(url_for('dashboard'))
    return render_template('tambah.html')


@app.route('/tambah_domba', methods=['GET', 'POST'])
@login_required
@admin_only
def tambah():
    return redirect(url_for('tambah_ternak'))


@app.route('/domba/<int:id>')
@login_required
def detail_domba(id):
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM domba WHERE id=%s", (id,))
    domba = cur.fetchone()
    cur.execute("SELECT tanggal_periksa,diagnosa,obat,catatan FROM rekam_medis WHERE id_domba=%s ORDER BY tanggal_periksa DESC", (id,))
    riwayat = cur.fetchall()
    cur.close()
    return render_template('detail_domba.html', domba=domba, riwayat=riwayat)


@app.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
@admin_only
def edit(id):
    cur = mysql.connection.cursor()
    if request.method == 'POST':
        try:
            cur.execute("""UPDATE domba SET nama_domba=%s,jenis_kelamin=%s,berat_kg=%s,
                    ear_tag_id=%s,jenis_domba=%s,lokasi_kandang=%s,nomor_kamar=%s WHERE id=%s""",
                        (request.form.get('nama'), request.form.get('jk'), request.form.get('berat'),
                         request.form.get('ear_tag'), request.form.get('jenis'),
                         request.form.get('lokasi'), request.form.get('kamar'), id))
            mysql.connection.commit()
            flash('Perubahan data berhasil disimpan!', 'success')
            return redirect(url_for('detail_domba', id=id))
        except Exception as e:
            flash(f'Gagal menyimpan: {str(e)}', 'danger')
        finally:
            cur.close()
    cur.execute("SELECT * FROM domba WHERE id=%s", (id,))
    domba = cur.fetchone()
    cur.close()
    return render_template('edit_domba.html', domba=domba)


@app.route('/hapus/<int:id>')
@login_required
@admin_only
def hapus(id):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM domba WHERE id=%s", (id,))
    mysql.connection.commit()
    cur.close()
    flash('Data Domba telah dihapus!', 'danger')
    return redirect(url_for('dashboard'))


# =========================================================
# 7. INVENTARIS + LAPOR KEMATIAN
# =========================================================
@app.route('/inventaris', methods=['GET', 'POST'])
@login_required
def inventaris():
    cur = mysql.connection.cursor()
    if request.method == 'POST':
        cur.execute("INSERT INTO stok_pakan (nama_bahan,jenis_mutasi,jumlah,tanggal,keterangan) VALUES (%s,%s,%s,%s,%s)",
                    (request.form.get('nama_bahan'), request.form.get('jenis_mutasi'),
                     request.form.get('jumlah'), request.form.get('tanggal'), request.form.get('keterangan')))
        mysql.connection.commit()
        flash('Data stok pakan berhasil diperbarui!', 'success')
        return redirect(url_for('inventaris'))
    cur.execute("SELECT * FROM stok_pakan ORDER BY tanggal DESC")
    pakan = cur.fetchall()
    cur.execute("SELECT id,nama_domba,ear_tag_id FROM domba")
    domba_list = cur.fetchall()
    cur.execute("SELECT lp.*,d.nama_domba FROM log_populasi lp LEFT JOIN domba d ON lp.id_domba=d.id ORDER BY lp.tanggal DESC")
    mutasi_domba = cur.fetchall()
    cur.close()
    return render_template('inventaris.html', pakan=pakan, domba_list=domba_list, mutasi_domba=mutasi_domba)


@app.route('/lapor_kematian', methods=['POST'])
@login_required
def lapor_kematian():
    id_domba = request.form.get('id_domba')
    tgl = request.form.get('tanggal')
    ket = request.form.get('keterangan')
    file = request.files.get('foto')
    filename = None
    if file and file.filename:
        filename = secure_filename(f"mati_{id_domba}_{file.filename}")
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
    cur = mysql.connection.cursor()
    cur.execute("INSERT INTO log_populasi (id_domba,tipe_mutasi,alasan,tanggal,keterangan,foto_bukti) VALUES (%s,'Keluar','Kematian',%s,%s,%s)", (id_domba, tgl, ket, filename))
    cur.execute("DELETE FROM domba WHERE id=%s", (id_domba,))
    mysql.connection.commit()
    cur.close()
    flash('Laporan kematian tersimpan. Data domba dihapus dari daftar aktif.', 'warning')
    return redirect(url_for('inventaris'))


# =========================================================
# 8. REKAM MEDIS
# =========================================================
@app.route('/rekam_medis')
@login_required
def list_rekam_medis():
    cur = mysql.connection.cursor()
    cur.execute("""SELECT rm.id_medis,d.nama_domba,rm.tanggal_periksa,rm.diagnosa,rm.obat,rm.catatan
                       FROM rekam_medis rm JOIN domba d ON rm.id_domba=d.id
                       ORDER BY rm.tanggal_periksa DESC""")
    data_medis = cur.fetchall()
    cur.execute("SELECT id,nama_domba FROM domba")
    daftar_domba = cur.fetchall()
    cur.close()
    return render_template('rekam_medis.html', medis_list=data_medis, domba_list=daftar_domba)


@app.route('/tambah_medis', methods=['POST'])
@login_required
def tambah_medis():
    cur = mysql.connection.cursor()
    cur.execute("INSERT INTO rekam_medis (id_domba,tanggal_periksa,diagnosa,obat,catatan) VALUES (%s,%s,%s,%s,%s)",
                (request.form['id_domba'], request.form['tanggal'],
                 request.form['diagnosa'], request.form['obat'], request.form['catatan']))
    mysql.connection.commit()
    cur.close()
    flash('Catatan medis berhasil ditambahkan.', 'success')
    return redirect(url_for('list_rekam_medis'))


@app.route('/cetak_pdf/<int:id>')
@login_required
def cetak_pdf(id):
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM domba WHERE id=%s", (id,))
    domba = cur.fetchone()
    cur.execute("SELECT tanggal_periksa,diagnosa,obat,catatan FROM rekam_medis WHERE id_domba=%s ORDER BY tanggal_periksa DESC", (id,))
    riwayat = cur.fetchall()
    cur.close()
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", 'B', 16)
    pdf.cell(190, 10, clean(f"LAPORAN KESEHATAN: {domba[1]}"), ln=True, align='C')
    pdf.set_fill_color(15, 76, 58)
    pdf.set_text_color(255, 255, 255)
    for h in ["Tanggal", "Diagnosa", "Obat", "Catatan"]:
        pdf.cell(47, 10, h, 1, 0, 'C', True)
    pdf.ln()
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Arial", '', 9)
    for r in riwayat:
        pdf.cell(47, 10, clean(str(r[0])), 1)
        pdf.cell(47, 10, clean(str(r[1])), 1)
        pdf.cell(47, 10, clean(str(r[2])), 1)
        pdf.cell(47, 10, clean(str(r[3])), 1, 1)
    response = make_response(pdf.output(dest='S').encode('latin-1'))
    response.headers.set('Content-Disposition', 'attachment', filename=clean(f'Laporan_{domba[1]}.pdf'))
    response.headers.set('Content-Type', 'application/pdf')
    return response


# =========================================================
# 9. SOP + REKAP TUGAS
# =========================================================
@app.route('/sop')
@login_required
def list_sop():
    cur = mysql.connection.cursor()
    cur.execute("SELECT id,kegiatan,waktu,takaran,penanggung_jawab,instruksi FROM sop ORDER BY waktu ASC")
    sops = cur.fetchall()
    cur.close()
    return render_template('list_sop.html', sops=sops)


@app.route('/tambah_sop', methods=['GET', 'POST'])
@login_required
@admin_only
def tambah_sop():
    if request.method == 'POST':
        cur = mysql.connection.cursor()
        cur.execute("INSERT INTO sop (kegiatan,waktu,takaran,instruksi,penanggung_jawab) VALUES (%s,%s,%s,%s,%s)",
                    (request.form['kegiatan'], request.form.get('waktu', '-'), request.form['takaran'],
                     request.form['instruksi'], request.form['penanggung_jawab']))
        mysql.connection.commit()
        cur.close()
        flash('Jadwal SOP baru berhasil ditambahkan!', 'success')
        return redirect(url_for('list_sop'))
    return render_template('tambah_sop.html')


@app.route('/edit_sop/<int:id>', methods=['GET', 'POST'])
@login_required
@admin_only
def edit_sop(id):
    cur = mysql.connection.cursor()
    if request.method == 'POST':
        cur.execute("UPDATE sop SET kegiatan=%s,waktu=%s,takaran=%s,instruksi=%s,penanggung_jawab=%s WHERE id=%s",
                    (request.form['kegiatan'], request.form.get('waktu', '-'), request.form['takaran'],
                     request.form['instruksi'], request.form['penanggung_jawab'], id))
        mysql.connection.commit()
        cur.close()
        flash('SOP berhasil diperbarui!', 'success')
        return redirect(url_for('list_sop'))
    cur.execute("SELECT * FROM sop WHERE id=%s", (id,))
    sop_item = cur.fetchone()
    cur.close()
    return render_template('edit_sop.html', sop=sop_item)


@app.route('/hapus_sop/<int:id>')
@login_required
@admin_only
def hapus_sop(id):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM sop WHERE id=%s", [id])
    mysql.connection.commit()
    cur.close()
    flash("SOP berhasil dihapus.", "warning")
    return redirect(url_for('list_sop'))


@app.route('/lapor_tugas', methods=['POST'])
@login_required
def lapor_tugas():
    cur = mysql.connection.cursor()
    cur.execute("INSERT INTO laporan_harian (sop_id,nama_karyawan,tanggal,jam_selesai) VALUES (%s,%s,CURDATE(),CURTIME())",
                (request.form.get('sop_id'), session.get('username')))
    mysql.connection.commit()
    cur.close()
    flash('Tugas berhasil ditandai sebagai Selesai!', 'success')
    return redirect(url_for('list_sop'))


@app.route('/rekap_tugas')
@login_required
@admin_only
def rekap_tugas():
    dari   = request.args.get('dari')
    sampai = request.args.get('sampai')
    cur    = mysql.connection.cursor()
    query  = "SELECT lh.tanggal,lh.jam_selesai,lh.nama_karyawan,s.kegiatan,s.penanggung_jawab FROM laporan_harian lh JOIN sop s ON lh.sop_id=s.id"
    params = []
    if dari and sampai:
        query += " WHERE lh.tanggal BETWEEN %s AND %s"
        params.extend([dari, sampai])
    query += " ORDER BY lh.tanggal DESC, lh.jam_selesai DESC"
    cur.execute(query, params)
    rekap = cur.fetchall()
    cur.close()
    return render_template('rekap_tugas.html', rekap=rekap, dari=dari, sampai=sampai)


# =========================================================
# 10. KATALOG OBAT
# =========================================================
@app.route('/obat')
@login_required
def list_obat():
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM obat ORDER BY nama_obat ASC")
    data_obat = cur.fetchall()
    cur.execute("SELECT * FROM referensi_medis")
    panduan_medis = cur.fetchall()
    cur.close()
    return render_template('obat.html', obat_list=data_obat, panduan=panduan_medis)


@app.route('/katalog_obat')
@login_required
def katalog_obat():
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM obat ORDER BY nama_obat ASC")
    data_obat = cur.fetchall()
    cur.close()
    return render_template('katalog_obat.html', obat_list=data_obat)


@app.route('/tambah_obat', methods=['GET', 'POST'])
@login_required
@admin_only
def tambah_obat():
    if request.method == 'POST':
        cur = mysql.connection.cursor()
        cur.execute("INSERT INTO obat (nama_obat,brand,fungsi) VALUES (%s,%s,%s)",
                    (request.form['nama'], request.form['brand'], request.form['fungsi']))
        mysql.connection.commit()
        cur.close()
        flash('Obat berhasil ditambahkan!', 'success')
        return redirect(url_for('katalog_obat'))
    return render_template('tambah_obat.html')


@app.route('/hapus_obat/<int:id>')
@login_required
@admin_only
def hapus_obat(id):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM obat WHERE id=%s", (id,))
    mysql.connection.commit()
    cur.close()
    flash('Obat berhasil dihapus.', 'warning')
    return redirect(url_for('katalog_obat'))


# =========================================================
# 11. KEUANGAN INVOICE
# =========================================================
@app.route('/keuangan')
@login_required
@admin_only
def list_keuangan_invoice():
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM keuangan ORDER BY tanggal DESC")
    transaksi = cur.fetchall()
    cur.close()
    return render_template('keuangan.html', transaksi=transaksi)


@app.route('/tambah_transaksi', methods=['POST'])
@login_required
@admin_only
def tambah_transaksi():
    no_inv    = request.form['no_invoice']
    pelanggan = request.form['pelanggan']
    produk    = request.form['produk']
    qty       = int(request.form['jumlah'])
    total     = float(request.form['total_harga'])
    bayar     = float(request.form['terbayar'])
    sisa      = total - bayar
    tgl       = request.form['tanggal']
    cur = mysql.connection.cursor()
    cur.execute("INSERT INTO keuangan (no_invoice,pelanggan,produk,jumlah,total_harga,terbayar,sisa_tagihan,tanggal) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
                (no_inv, pelanggan, produk, qty, total, bayar, sisa, tgl))
    mysql.connection.commit()
    cur.close()
    flash('Transaksi Berhasil Dicatat!', 'success')
    return redirect(url_for('list_keuangan_invoice'))


@app.route('/hapus_transaksi/<int:id>', methods=['POST'])
@login_required
@admin_only
def hapus_transaksi(id):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM keuangan WHERE id_transaksi=%s", (id,))
    mysql.connection.commit()
    cur.close()
    flash('Transaksi berhasil dihapus!', 'warning')
    return redirect(url_for('list_keuangan_invoice'))


@app.route('/struk_invoice/<int:id>')
@login_required
@admin_only
def struk_invoice(id):
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM keuangan WHERE id_transaksi=%s", (id,))
    t = cur.fetchone()
    cur.close()
    return render_template('struk_invoice.html', transaksi=t)


@app.route('/cetak_invoice/<int:id>')
@login_required
@admin_only
def cetak_invoice(id):
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM keuangan WHERE id_transaksi=%s", (id,))
    t = cur.fetchone()
    cur.close()
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", 'B', 20); pdf.set_text_color(15, 76, 58)
    pdf.cell(190, 10, "DOMBASTIS - HOUSE OF SHEEP", ln=True, align='L')
    pdf.set_font("Arial", '', 10); pdf.set_text_color(0, 0, 0)
    pdf.cell(190, 5, "Jl. Nglerep-Trayang, Kec Ngronggot, Nganjuk", ln=True)
    pdf.cell(190, 5, "Telp: 0877-8750-2950", ln=True)
    pdf.ln(10); pdf.set_font("Arial", 'B', 14)
    pdf.cell(190, 10, "INVOICE PEMBELIAN", ln=True, align='C')
    pdf.ln(5); pdf.set_font("Arial", 'B', 10)
    pdf.cell(40, 7, clean(f"No Invoice : {t[1]}"), ln=True)
    pdf.cell(40, 7, clean(f"Kepada     : {t[2]}"), ln=True)
    pdf.cell(40, 7, clean(f"Tanggal    : {t[8]}"), ln=True)
    pdf.ln(5)
    pdf.set_fill_color(15, 76, 58); pdf.set_text_color(255, 255, 255)
    for h in ["No", "Produk", "Jumlah", "Total"]:
        pdf.cell([10,80,30,70][["No","Produk","Jumlah","Total"].index(h)], 10, h, 1, 0, 'C', True)
    pdf.ln(); pdf.set_text_color(0, 0, 0); pdf.set_font("Arial", '', 10)
    pdf.cell(10, 10, "1", 1, 0, 'C')
    pdf.cell(80, 10, clean(str(t[3])), 1)
    pdf.cell(30, 10, str(t[4]), 1, 0, 'C')
    pdf.cell(70, 10, f"Rp {t[5]:,.0f}", 1, 1, 'R')
    pdf.ln(10); pdf.set_font("Arial", 'B', 10)
    pdf.cell(120, 7, "PEMBAYARAN MELALUI", 0, 0); pdf.cell(30, 7, "Total", 0, 0); pdf.cell(40, 7, f"Rp {t[5]:,.0f}", 0, 1, 'R')
    pdf.set_font("Arial", '', 10)
    pdf.cell(120, 7, "Bank Mandiri 1710006188174", 0, 0); pdf.set_font("Arial", 'B', 10)
    pdf.cell(30, 7, "Dibayar", 0, 0); pdf.set_text_color(15, 76, 58)
    pdf.cell(40, 7, f"Rp {t[6]:,.0f}", 0, 1, 'R'); pdf.set_text_color(255, 0, 0)
    pdf.cell(120, 7, "A/N FARAH FAWZYAH HUSNANIATI", 0, 0); pdf.set_text_color(0, 0, 0)
    pdf.set_font("Arial", 'B', 10); pdf.cell(30, 7, "Sisa", 0, 0); pdf.cell(40, 7, f"Rp {t[7]:,.0f}", 0, 1, 'R')
    response = make_response(pdf.output(dest='S').encode('latin-1'))
    response.headers.set('Content-Disposition', 'attachment', filename=clean(f'Invoice_{t[1]}.pdf'))
    response.headers.set('Content-Type', 'application/pdf')
    return response


# =========================================================
# 11b. PEMBELIAN DOMBA
# =========================================================
@app.route('/pembelian')
@login_required
@admin_only
def list_pembelian():
    cur = mysql.connection.cursor()
    cur.execute("""SELECT id, no_nota, nama_penjual, keterangan_domba, jumlah,
                   total_harga, terbayar, sisa_hutang, tanggal, no_hp, catatan, harga_per_ekor
            FROM pembelian ORDER BY tanggal DESC, id DESC""")
    pembelian_list    = cur.fetchall()
    cur.execute("SELECT COALESCE(SUM(total_harga),0) FROM pembelian")
    total_pengeluaran = float(cur.fetchone()[0])
    cur.execute("SELECT COALESCE(SUM(jumlah),0) FROM pembelian")
    total_dibeli      = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM pembelian WHERE sisa_hutang > 0")
    belum_lunas       = cur.fetchone()[0]
    no_nota_auto      = generate_no_nota(cur)
    cur.close()
    return render_template('pembelian.html',
                           pembelian_list=pembelian_list,
                           total_pengeluaran=total_pengeluaran,
                           total_dibeli=total_dibeli,
                           belum_lunas=belum_lunas,
                           no_nota_auto=no_nota_auto,
                           now=datetime.today())


@app.route('/tambah_pembelian', methods=['POST'])
@login_required
@admin_only
def tambah_pembelian():
    nama_penjual = request.form.get('nama_penjual', '').strip()
    no_hp        = request.form.get('no_hp', '').strip()
    tanggal      = request.form.get('tanggal') or date.today().isoformat()
    catatan      = request.form.get('catatan', '').strip()
    terbayar     = float(request.form.get('terbayar', 0) or 0)

    kets   = request.form.getlist('item_keterangan[]')
    bobots = request.form.getlist('item_bobot[]')
    hargs  = request.form.getlist('item_harga[]')

    total_ekor  = 0
    total_harga = 0.0
    baris_list  = []

    for k, b, h in zip(kets, bobots, hargs):
        k = k.strip()
        if not k:
            continue
        try:
            b_flt = float(str(b).replace(',', '.') or 0)
            h_flt = float(str(h).replace(',', '.') or 0)
        except ValueError:
            b_flt = 0.0
            h_flt = 0.0
        if b_flt <= 0 or h_flt <= 0:
            continue
        subtotal    = b_flt * h_flt
        total_ekor += 1
        total_harga += subtotal
        baris_list.append(f"{k} ({b_flt:.2f}x Rp {h_flt:,.0f})")

    if total_ekor == 0:
        flash('Gagal! Tidak ada item yang valid (bobot & harga harus > 0).', 'danger')
        return redirect(url_for('list_pembelian'))

    keterangan_domba = " | ".join(baris_list)
    harga_per_ekor   = total_harga / total_ekor if total_ekor > 0 else 0
    sisa_hutang      = max(0.0, total_harga - terbayar)

    cur = mysql.connection.cursor()
    try:
        no_nota = request.form.get('no_nota', '').strip() or generate_no_nota(cur)
        cur.execute("""INSERT INTO pembelian
                (no_nota, nama_penjual, keterangan_domba, jumlah,
                 total_harga, terbayar, sisa_hutang, tanggal,
                 no_hp, catatan, harga_per_ekor)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (no_nota, nama_penjual, keterangan_domba, total_ekor,
                     total_harga, terbayar, sisa_hutang, tanggal,
                     no_hp, catatan, harga_per_ekor))
        mysql.connection.commit()
        new_id = cur.lastrowid
        flash('Pembelian berhasil dicatat! Nota siap dicetak.', 'success')
        cur.close()
        return redirect(url_for('struk_pembelian', id=new_id))
    except Exception as e:
        mysql.connection.rollback()
        flash(f'Gagal menyimpan pembelian: {str(e)}', 'danger')
    finally:
        try:
            cur.close()
        except Exception:
            pass
    return redirect(url_for('list_pembelian'))


@app.route('/hapus_pembelian/<int:id>')
@login_required
@admin_only
def hapus_pembelian(id):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM pembelian WHERE id=%s", (id,))
    mysql.connection.commit()
    cur.close()
    flash('Transaksi pembelian berhasil dihapus.', 'warning')
    return redirect(url_for('list_pembelian'))


@app.route('/struk_pembelian/<int:id>')
@login_required
@admin_only
def struk_pembelian(id):
    cur = mysql.connection.cursor()
    cur.execute("""SELECT id, no_nota, nama_penjual, keterangan_domba,
                   jumlah, total_harga, terbayar, sisa_hutang,
                   tanggal, no_hp, catatan, harga_per_ekor
            FROM pembelian WHERE id=%s""", (id,))
    transaksi = cur.fetchone()
    cur.close()
    if not transaksi:
        flash('Data pembelian tidak ditemukan!', 'danger')
        return redirect(url_for('list_pembelian'))
    return render_template('struk_pembelian.html', transaksi=transaksi)


@app.route('/cetak_nota_pdf/<int:id>')
@login_required
@admin_only
def cetak_nota_pdf(id):
    cur = mysql.connection.cursor()
    cur.execute("""SELECT id, no_nota, nama_penjual, keterangan_domba,
                   jumlah, total_harga, terbayar, sisa_hutang,
                   tanggal, no_hp, catatan, harga_per_ekor
            FROM pembelian WHERE id=%s""", (id,))
    t = cur.fetchone()
    cur.close()
    if not t:
        flash('Data tidak ditemukan!', 'danger')
        return redirect(url_for('list_pembelian'))

    parsed      = _parse_keterangan(t[3], t[5], t[4])
    total_harga = sum(it['sub'] for it in parsed) or float(t[5] or 0)
    grand_bobot = sum(it['bobot'] for it in parsed)
    terbayar    = float(t[6] or 0)
    sisa        = float(t[7] or 0)

    # Palet warna
    G   = (45, 90, 39);   Y    = (255, 193, 7);   LG  = (237, 250, 237)
    BG  = (240, 250, 240); W   = (255, 255, 255);  BK  = (0, 0, 0)
    GR  = (150, 150, 150); GR2 = (200, 230, 200);  GR3 = (180, 215, 180)
    TBL_W = 180  # total lebar tabel
    # kolom: No | Keterangan | Bobot | Harga | Subtotal
    C_NO=10; C_KET=78; C_BOB=26; C_HRG=34; C_SUB=32; ROW_H=8
    LM = 15  # left margin

    pdf = FPDF(); pdf.add_page()
    pdf.set_margins(LM, 10, LM)
    pdf.set_auto_page_break(auto=True, margin=15)

    # ─────────────────────────────────────────────
    # KOP HEADER HIJAU (tinggi 42mm)
    # ─────────────────────────────────────────────
    KH = 42
    pdf.set_fill_color(*G); pdf.rect(0, 0, 210, KH, 'F')

    # Logo — cari file
    logo_path = None
    for _e in ['logo.png', 'logo.png.jpeg', 'logo.jpeg', 'logo.jpg']:
        _p = os.path.join('static', 'img', _e)
        if os.path.exists(_p):
            logo_path = _p; break

    # Kotak putih untuk logo (mirip Image 1)
    LX, LY, LS = LM, 5, 32   # x, y, size
    pdf.set_fill_color(*W)
    pdf.rect(LX, LY, LS, LS, 'F')
    # Border kuning
    pdf.set_draw_color(*Y); pdf.set_line_width(0.8)
    pdf.rect(LX, LY, LS, LS)
    pdf.set_draw_color(0, 0, 0); pdf.set_line_width(0.2)
    if logo_path:
        try: pdf.image(logo_path, x=LX+2, y=LY+2, w=LS-4, h=LS-4)
        except Exception: pass

    # Teks perusahaan (kanan dari logo)
    TX = LX + LS + 5
    pdf.set_xy(TX, 8)
    pdf.set_text_color(*Y); pdf.set_font("Arial", 'B', 18)
    pdf.cell(80, 9, "DOMBASTIS", ln=False)
    pdf.set_xy(TX, 17)
    pdf.set_text_color(*GR2); pdf.set_font("Arial", 'B', 8)
    pdf.cell(80, 5, "HOUSE OF SHEEP", ln=False)
    pdf.set_xy(TX, 23)
    pdf.set_text_color(*GR3); pdf.set_font("Arial", '', 7)
    pdf.cell(80, 5, "Jl. Nglerep-Trayang, Kec. Ngronggot, Nganjuk  |  WA: 0877-8750-2950", ln=False)

    # Nomor & tanggal (kanan)
    pdf.set_xy(110, 7)
    pdf.set_text_color(*GR3); pdf.set_font("Arial", 'B', 6)
    pdf.cell(85, 4, "Lembar 1 - Arsip Dombastis", align='R', ln=False)
    pdf.set_xy(110, 13)
    pdf.set_text_color(*Y); pdf.set_font("Arial", 'BI', 16)
    pdf.cell(85, 9, clean(str(t[1])), align='R', ln=False)
    pdf.set_xy(110, 32)
    pdf.set_text_color(*GR2); pdf.set_font("Arial", 'B', 8)
    pdf.cell(85, 5, str(t[8]), align='R', ln=False)

    # ─── Yellow bar ───
    pdf.set_y(KH)
    pdf.set_fill_color(*Y); pdf.set_text_color(*G); pdf.set_font("Arial", 'B', 9)
    pdf.cell(0, 7, "NOTA PEMBELIAN DOMBA", ln=True, align='C', fill=True)
    pdf.ln(4); pdf.set_text_color(*BK)

    # ─────────────────────────────────────────────
    # INFO PENJUAL (kotak hijau muda)
    # ─────────────────────────────────────────────
    iy = pdf.get_y()
    ih = 8 + (6 * (2 + (1 if t[9] else 0)))
    pdf.set_fill_color(*BG); pdf.rect(LM, iy, TBL_W, ih, 'F')
    pdf.set_draw_color(167, 243, 208); pdf.set_line_width(0.3)
    pdf.rect(LM, iy, TBL_W, ih)
    pdf.set_draw_color(0, 0, 0); pdf.set_line_width(0.2)
    pdf.set_xy(LM+2, iy+2)
    pdf.set_text_color(*G); pdf.set_font("Arial", 'B', 8)
    pdf.cell(0, 5, "  Informasi Penjual / Supplier", ln=True)
    pdf.set_text_color(*BK); pdf.set_font("Arial", '', 8)
    pdf.set_x(LM+4)
    pdf.cell(45, 6, "Nama Penjual"); pdf.cell(0, 6, clean(f": {t[2] or '-'}"), ln=True)
    if t[9]:
        pdf.set_x(LM+4)
        pdf.cell(45, 6, "No. HP"); pdf.cell(0, 6, clean(f": {t[9]}"), ln=True)
    pdf.set_x(LM+4)
    pdf.cell(45, 6, "Tanggal"); pdf.cell(0, 6, f": {t[8]}", ln=True)
    pdf.ln(4)

    # ─────────────────────────────────────────────
    # TABEL DETAIL
    # ─────────────────────────────────────────────
    pdf.set_text_color(*G); pdf.set_font("Arial", 'B', 8)
    pdf.cell(0, 6, "  Detail Produk (Hitung: Bobot x Harga/Kg)", ln=True)
    pdf.set_text_color(*BK)

    def _tabel_header_nota(pdf):
        pdf.set_fill_color(*G); pdf.set_text_color(*W); pdf.set_font("Arial", 'B', 7)
        pdf.cell(C_NO,  ROW_H, "No",               1, 0, 'C', True)
        pdf.cell(C_KET, ROW_H, "Keterangan / Jenis Domba", 1, 0, 'C', True)
        pdf.cell(C_BOB, ROW_H, "Bobot (kg)",        1, 0, 'C', True)
        pdf.cell(C_HRG, ROW_H, "Harga/Kg (Rp)",     1, 0, 'C', True)
        pdf.cell(C_SUB, ROW_H, "Subtotal (Rp)",      1, 1, 'C', True)

    _tabel_header_nota(pdf)
    pdf.set_text_color(*BK); pdf.set_font("Arial", '', 7)
    for i, it in enumerate(parsed):
        fill = (i % 2 == 0)
        pdf.set_fill_color(247, 253, 247) if fill else pdf.set_fill_color(*W)
        ket_txt = clean(it['ket'])
        n_lines = max(1, -(-len(ket_txt) // 38))
        bh = max(ROW_H, n_lines * 6)
        ys = pdf.get_y()
        if ys + bh > pdf.page_break_trigger:
            pdf.add_page(); _tabel_header_nota(pdf)
            pdf.set_text_color(*BK); pdf.set_font("Arial", '', 7)
            fill = (i % 2 == 0)
            pdf.set_fill_color(247, 253, 247) if fill else pdf.set_fill_color(*W)
            ys = pdf.get_y()
        pdf.set_fill_color(247, 253, 247) if fill else pdf.set_fill_color(*W)
        pdf.set_xy(LM, ys);                                 pdf.cell(C_NO,  bh, str(i+1), 1, 0, 'C', fill)
        pdf.set_xy(LM+C_NO, ys);                            pdf.cell(C_KET, bh, '',       1, 0, 'L', fill)
        pdf.set_xy(LM+C_NO+1, ys+1);                        pdf.multi_cell(C_KET-2, 5.5, ket_txt, 0, 'L')
        pdf.set_xy(LM+C_NO+C_KET, ys);                      pdf.cell(C_BOB, bh, f"{it['bobot']:.2f}", 1, 0, 'C', fill)
        pdf.set_xy(LM+C_NO+C_KET+C_BOB, ys);                pdf.cell(C_HRG, bh, f"{it['harga']:,.0f}", 1, 0, 'R', fill)
        pdf.set_xy(LM+C_NO+C_KET+C_BOB+C_HRG, ys)
        pdf.set_text_color(*G); pdf.cell(C_SUB, bh, f"{it['sub']:,.0f}", 1, 0, 'R', fill)
        pdf.set_text_color(*BK); pdf.set_xy(LM, ys + bh)

    # Footer tabel
    pdf.set_fill_color(*LG); pdf.set_text_color(*G); pdf.set_font("Arial", 'B', 7)
    pdf.cell(C_NO+C_KET, ROW_H, f"  Total: {t[4]} Ekor  |  Total Bobot: {grand_bobot:.2f} kg", 1, 0, 'L', True)
    pdf.cell(C_BOB,             ROW_H, f"{grand_bobot:.2f}", 1, 0, 'C', True)
    pdf.cell(C_HRG,             ROW_H, "TOTAL",              1, 0, 'R', True)
    pdf.cell(C_SUB,             ROW_H, f"{total_harga:,.0f}", 1, 1, 'R', True)
    pdf.set_text_color(*BK); pdf.ln(5)

    # ─────────────────────────────────────────────
    # RINCIAN PEMBAYARAN
    # ─────────────────────────────────────────────
    ry = pdf.get_y()
    # Label section
    pdf.set_fill_color(*BG); pdf.set_text_color(*G); pdf.set_font("Arial", 'B', 8)
    pdf.cell(0, 7, "  Rincian Pembayaran", ln=True, fill=True)
    pdf.set_text_color(*BK); pdf.set_font("Arial", '', 9)
    pdf.cell(140, 7, "Total Pembelian")
    pdf.set_font("Arial", 'B', 9)
    pdf.cell(0, 7, f"Rp {total_harga:,.0f}", ln=True, align='R')
    pdf.set_font("Arial", '', 9)
    pdf.cell(140, 7, "Sudah Dibayar")
    pdf.set_text_color(*G); pdf.set_font("Arial", 'B', 9)
    pdf.cell(0, 7, f"Rp {terbayar:,.0f}", ln=True, align='R')
    pdf.set_text_color(*BK); pdf.ln(2)
    # Badge status
    if sisa > 0:
        pdf.set_fill_color(255, 230, 230)
        pdf.set_draw_color(252, 165, 165); pdf.set_line_width(0.4)
        sy = pdf.get_y()
        pdf.rect(LM, sy, TBL_W, 10, 'FD')
        pdf.set_draw_color(0,0,0); pdf.set_line_width(0.2)
        pdf.set_xy(LM+4, sy+1)
        pdf.set_text_color(200, 0, 0); pdf.set_font("Arial", 'B', 9)
        pdf.cell(100, 8, "SISA HUTANG")
        pdf.set_xy(LM, sy+1)
        pdf.cell(TBL_W-4, 8, f"Rp {sisa:,.0f}", 0, 1, 'R')
    else:
        pdf.set_fill_color(220, 252, 231)
        pdf.set_draw_color(74, 222, 128); pdf.set_line_width(0.4)
        sy = pdf.get_y()
        pdf.rect(LM, sy, TBL_W, 10, 'FD')
        pdf.set_draw_color(0,0,0); pdf.set_line_width(0.2)
        pdf.set_xy(LM, sy+1)
        pdf.set_text_color(22, 101, 52); pdf.set_font("Arial", 'B', 11)
        pdf.cell(TBL_W, 8, "STATUS: LUNAS", 0, 1, 'C')
    pdf.set_text_color(*BK); pdf.ln(3)
    if t[10]:
        pdf.set_font("Arial", 'B', 8); pdf.cell(0, 5, "Catatan:", ln=True)
        pdf.set_font("Arial", 'I', 8); pdf.multi_cell(0, 5, clean(str(t[10]))); pdf.ln(2)

    # ─── TTD ───
    pdf.ln(8); pdf.set_font("Arial", '', 8); pdf.set_text_color(*BK)
    pdf.cell(90, 5, "Penjual / Supplier,", 0, 0, 'C')
    pdf.cell(90, 5, "Penerima / Pembeli,", 0, 1, 'C')
    pdf.ln(16)
    pdf.cell(90, 5, "( ________________________ )", 0, 0, 'C')
    pdf.cell(90, 5, "( ________________________ )", 0, 1, 'C')
    pdf.ln(4); pdf.set_font("Arial", 'I', 6); pdf.set_text_color(*GR)
    pdf.cell(0, 5, "Nota pembelian digenerate oleh sistem DOMBASTIS Farm.", ln=True, align='C')

    response = make_response(pdf.output(dest='S').encode('latin-1'))
    response.headers.set('Content-Disposition', 'attachment', filename=clean(f'Nota_{t[1]}.pdf'))
    response.headers.set('Content-Type', 'application/pdf')
    return response


@app.route('/export_pdf_pembelian')
@login_required
@admin_only
def export_pdf_pembelian():
    dari   = request.args.get('dari', '')
    sampai = request.args.get('sampai', '')
    cur    = mysql.connection.cursor()
    query  = "SELECT id, no_nota, nama_penjual, keterangan_domba, jumlah, total_harga, terbayar, sisa_hutang, tanggal FROM pembelian WHERE 1=1"
    params = []
    if dari:   query += " AND tanggal >= %s"; params.append(dari)
    if sampai: query += " AND tanggal <= %s"; params.append(sampai)
    query += " ORDER BY tanggal ASC, id ASC"
    cur.execute(query, params)
    data = cur.fetchall()
    cur.close()

    total_pembelian = sum(float(r[5]) for r in data)
    total_terbayar  = sum(float(r[6]) for r in data)
    total_hutang    = sum(float(r[7]) for r in data)
    tanggal_cetak   = datetime.now().strftime("%d %B %Y, %H:%M")

    pdf = FPDF('P', 'mm', 'A4')
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.set_fill_color(180, 70, 20); pdf.rect(0, 0, 210, 38, 'F')
    pdf.set_text_color(255, 255, 255); pdf.set_font("Arial", 'B', 20); pdf.set_y(8)
    pdf.cell(0, 9, "DOMBASTIS - HOUSE OF SHEEP", ln=True, align='C')
    pdf.set_font("Arial", '', 9)
    pdf.cell(0, 5, "Jl. Nglerep-Trayang, Kec. Ngronggot, Nganjuk  |  WA: 0877-8750-2950", ln=True, align='C')
    pdf.set_font("Arial", 'B', 11)
    pdf.cell(0, 7, "LAPORAN PEMBELIAN DOMBA", ln=True, align='C')
    pdf.set_text_color(0, 0, 0); pdf.set_y(43); pdf.set_font("Arial", '', 8)
    pdf.set_fill_color(255, 245, 230); pdf.rect(14, 42, 182, 14, 'F'); pdf.set_x(15)
    filter_str = f"Periode: {dari} s/d {sampai}" if dari and sampai else "Semua Transaksi"
    pdf.cell(90, 7, f"Dicetak: {tanggal_cetak}", ln=False)
    pdf.cell(90, 7, f"Total: {len(data)} transaksi  |  {filter_str}", ln=True)
    col_w = 58
    pdf.set_y(60)
    for x, bg, tc, label, val in [
        (14,  (255,235,210), (180,70,20),  "TOTAL PEMBELIAN", total_pembelian),
        (76,  (220,245,230), (15,76,58),   "SUDAH DIBAYAR",   total_terbayar),
        (138, (255,235,235) if total_hutang>0 else (220,245,230),
              (180,30,30)   if total_hutang>0 else (15,76,58),
              "SISA HUTANG", total_hutang),
    ]:
        pdf.set_fill_color(*bg); pdf.rect(x, 60, col_w, 24, 'F')
        pdf.set_text_color(*tc); pdf.set_font("Arial", 'B', 8); pdf.set_xy(x+1, 62)
        pdf.cell(col_w-2, 5, label, ln=True, align='C')
        pdf.set_font("Arial", 'B', 13); pdf.set_x(x+1)
        pdf.cell(col_w-2, 8, f"Rp {val:,.0f}", ln=True, align='C')
    pdf.set_y(90); pdf.set_text_color(180, 70, 20); pdf.set_font("Arial", 'B', 10)
    pdf.cell(0, 7, "RIWAYAT TRANSAKSI PEMBELIAN", ln=True); pdf.ln(2)
    COL     = [10, 28, 22, 50, 30, 35, 25]
    HEADERS = ["No", "Tanggal", "No. Nota", "Penjual/Supplier", "Jumlah", "Total (Rp)", "Status"]
    pdf.set_fill_color(180, 70, 20); pdf.set_text_color(255, 255, 255); pdf.set_font("Arial", 'B', 7.5)
    for h, w in zip(HEADERS, COL):
        pdf.cell(w, 8, h, border=1, align='C', fill=True)
    pdf.ln(); pdf.set_font("Arial", '', 7)
    for idx, row in enumerate(data):
        fill_color = (255, 250, 240) if idx % 2 == 0 else (255, 255, 255)
        pdf.set_fill_color(*fill_color); pdf.set_text_color(0, 0, 0)
        sisa_r  = float(row[7]) if row[7] else 0
        status  = "LUNAS" if sisa_r <= 0 else f"Sisa {sisa_r:,.0f}"
        s_color = (15, 120, 60) if sisa_r <= 0 else (180, 30, 30)
        pdf.cell(COL[0], 7, str(idx+1),                                    border='LRB', align='C', fill=True)
        pdf.cell(COL[1], 7, str(row[8]) if row[8] else "-",                border='LRB', align='C', fill=True)
        pdf.cell(COL[2], 7, clean(str(row[1]))[:10] if row[1] else "-",    border='LRB', align='C', fill=True)
        pdf.cell(COL[3], 7, clean(str(row[2]))[:22] if row[2] else "-",    border='LRB', align='L', fill=True)
        pdf.cell(COL[4], 7, f"{row[4]} ekor" if row[4] else "-",           border='LRB', align='C', fill=True)
        pdf.cell(COL[5], 7, f"{float(row[5]):,.0f}" if row[5] else "0",    border='LRB', align='R', fill=True)
        pdf.set_text_color(*s_color); pdf.set_font("Arial", 'B', 7)
        pdf.cell(COL[6], 7, status,                                         border='LRB', align='C', fill=True)
        pdf.set_text_color(0, 0, 0); pdf.set_font("Arial", '', 7); pdf.ln()
    total_w = sum(COL[:6])
    pdf.set_fill_color(180, 70, 20); pdf.set_text_color(255, 255, 255); pdf.set_font("Arial", 'B', 8)
    pdf.cell(total_w, 8, "TOTAL KESELURUHAN", border=1, align='R', fill=True)
    pdf.cell(COL[6], 8, f"{total_pembelian:,.0f}", border=1, align='R', fill=True); pdf.ln(10)
    pdf.set_text_color(150, 150, 150); pdf.set_font("Arial", 'I', 7)
    pdf.cell(0, 5, f"Laporan digenerate otomatis oleh sistem DOMBASTIS pada {tanggal_cetak}", ln=True, align='C')

    ld       = dari.replace('-', '') if dari else 'awal'
    ls       = sampai.replace('-', '') if sampai else 'akhir'
    nama_file = f"Laporan_Pembelian_Dombastis_{ld}_{ls}.pdf"
    response  = make_response(pdf.output(dest='S').encode('latin-1'))
    response.headers.set('Content-Disposition', 'attachment', filename=nama_file)
    response.headers.set('Content-Type', 'application/pdf')
    return response


# =========================================================
# 12. KEUANGAN KAS
# =========================================================
@app.route('/keuangan_kas')
@login_required
@admin_only
def list_keuangan_kas():
    cur = mysql.connection.cursor()
    cur.execute("SELECT id,deskripsi,tipe,kategori,tanggal,nominal FROM keuangan_kas ORDER BY tanggal DESC,id DESC")
    data_transaksi = cur.fetchall()
    cur.execute("SELECT SUM(nominal) FROM keuangan_kas WHERE tipe='Masuk'")
    total_masuk  = cur.fetchone()[0] or 0
    cur.execute("SELECT SUM(nominal) FROM keuangan_kas WHERE tipe='Keluar'")
    total_keluar = cur.fetchone()[0] or 0
    cur.close()
    return render_template('list_keuangan.html', transaksi=data_transaksi,
                           saldo=total_masuk - total_keluar, masuk=total_masuk, keluar=total_keluar)


@app.route('/tambah_keuangan', methods=['GET', 'POST'])
@login_required
@admin_only
def tambah_keuangan():
    if request.method == 'POST':
        cur = mysql.connection.cursor()
        cur.execute("INSERT INTO keuangan_kas (deskripsi,tipe,kategori,nominal,tanggal) VALUES (%s,%s,%s,%s,%s)",
                    (request.form['deskripsi'], request.form['tipe'],
                     request.form['kategori'], request.form['nominal'], request.form['tanggal']))
        mysql.connection.commit()
        cur.close()
        flash('Transaksi kas berhasil dicatat!', 'success')
        return redirect(url_for('list_keuangan_kas'))
    return render_template('tambah_keuangan.html')


@app.route('/keuangan_kas/detail/<int:id>')
@login_required
@admin_only
def detail_keuangan(id):
    cur = mysql.connection.cursor()
    cur.execute("SELECT id,deskripsi,tipe,kategori,tanggal,nominal FROM keuangan_kas WHERE id=%s", (id,))
    transaksi = cur.fetchone()
    cur.close()
    if not transaksi:
        flash("Data tidak ditemukan!", "danger")
        return redirect(url_for('list_keuangan_kas'))
    return render_template("detail_keuangan.html", transaksi=transaksi)


@app.route('/keuangan_kas/hapus/<int:id>')
@login_required
@admin_only
def hapus_keuangan(id):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM keuangan_kas WHERE id=%s", (id,))
    mysql.connection.commit()
    cur.close()
    flash("Transaksi kas berhasil dihapus!", "warning")
    return redirect(url_for('list_keuangan_kas'))


@app.route('/keuangan_list')
@login_required
@admin_only
def list_keuangan():
    return redirect(url_for('list_keuangan_kas'))


@app.route('/keuangan_kas/export_pdf')
@app.route('/keuangan_kas/export')
@app.route('/export_pdf_keuangan')
@login_required
@admin_only
def export_pdf_keuangan():
    dari     = request.args.get('dari', '')
    sampai   = request.args.get('sampai', '')
    tipe     = request.args.get('tipe', '')
    kategori = request.args.get('kategori', '')

    cur    = mysql.connection.cursor()
    query  = "SELECT id, deskripsi, tipe, kategori, tanggal, nominal FROM keuangan_kas WHERE 1=1"
    params = []
    if dari:     query += " AND tanggal >= %s";    params.append(dari)
    if sampai:   query += " AND tanggal <= %s";    params.append(sampai)
    if tipe:     query += " AND tipe = %s";        params.append(tipe)
    if kategori: query += " AND kategori LIKE %s"; params.append(f'%{kategori}%')
    query += " ORDER BY tanggal ASC, id ASC"
    cur.execute(query, params)
    data = cur.fetchall()
    cur.close()

    total_masuk  = sum(float(r[5]) for r in data if r[2] == 'Masuk')
    total_keluar = sum(float(r[5]) for r in data if r[2] == 'Keluar')
    saldo        = total_masuk - total_keluar
    tanggal_cetak= datetime.now().strftime("%d %B %Y, %H:%M")

    pdf = FPDF('P', 'mm', 'A4')
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.set_fill_color(15, 76, 58); pdf.rect(0, 0, 210, 38, 'F')
    pdf.set_text_color(255, 193, 7); pdf.set_font("Arial", 'B', 20); pdf.set_y(8)
    pdf.cell(0, 9, "DOMBASTIS - HOUSE OF SHEEP", ln=True, align='C')
    pdf.set_text_color(200, 230, 210); pdf.set_font("Arial", '', 9)
    pdf.cell(0, 5, "Jl. Nglerep-Trayang, Kec. Ngronggot, Nganjuk  |  WA: 0877-8750-2950", ln=True, align='C')
    pdf.set_text_color(255, 255, 255); pdf.set_font("Arial", 'B', 11)
    pdf.cell(0, 7, "LAPORAN KEUANGAN KAS", ln=True, align='C')
    pdf.set_text_color(0, 0, 0); pdf.set_y(43); pdf.set_font("Arial", '', 8)
    pdf.set_fill_color(245, 250, 245); pdf.rect(14, 42, 182, 14, 'F'); pdf.set_x(15)
    filter_parts = []
    if dari and sampai: filter_parts.append(f"Periode: {dari} s/d {sampai}")
    elif dari:          filter_parts.append(f"Dari: {dari}")
    elif sampai:        filter_parts.append(f"Sampai: {sampai}")
    if tipe:            filter_parts.append(f"Tipe: {tipe}")
    if kategori:        filter_parts.append(f"Kategori: {kategori}")
    filter_str = "  |  ".join(filter_parts) if filter_parts else "Semua Transaksi"
    pdf.cell(90, 7, f"Dicetak: {tanggal_cetak}", ln=False)
    pdf.cell(90, 7, f"Total: {len(data)} data  |  {filter_str}", ln=True)
    col_w = 58
    pdf.set_y(60)
    pdf.set_fill_color(220, 245, 230); pdf.rect(14, 60, col_w, 24, 'F')
    pdf.set_text_color(15, 76, 58); pdf.set_font("Arial", 'B', 8); pdf.set_xy(15, 62)
    pdf.cell(col_w-2, 5, "TOTAL PEMASUKAN", ln=True, align='C')
    pdf.set_font("Arial", 'B', 13); pdf.set_x(15)
    pdf.cell(col_w-2, 8, f"Rp {total_masuk:,.0f}", ln=True, align='C')
    pdf.set_fill_color(255, 235, 235); pdf.rect(76, 60, col_w, 24, 'F')
    pdf.set_text_color(180, 30, 30); pdf.set_font("Arial", 'B', 8); pdf.set_xy(77, 62)
    pdf.cell(col_w-2, 5, "TOTAL PENGELUARAN", ln=True, align='C')
    pdf.set_font("Arial", 'B', 13); pdf.set_x(77)
    pdf.cell(col_w-2, 8, f"Rp {total_keluar:,.0f}", ln=True, align='C')
    saldo_bg    = (220, 245, 230) if saldo >= 0 else (255, 235, 235)
    saldo_color = (15, 76, 58)    if saldo >= 0 else (180, 30, 30)
    pdf.set_fill_color(*saldo_bg); pdf.rect(138, 60, col_w, 24, 'F')
    pdf.set_text_color(*saldo_color); pdf.set_font("Arial", 'B', 8); pdf.set_xy(139, 62)
    pdf.cell(col_w-2, 5, "SALDO AKHIR", ln=True, align='C')
    pdf.set_font("Arial", 'B', 13); pdf.set_x(139)
    pdf.cell(col_w-2, 8, f"Rp {saldo:,.0f}", ln=True, align='C')
    pdf.set_y(90); pdf.set_text_color(15, 76, 58); pdf.set_font("Arial", 'B', 10)
    pdf.cell(0, 7, "RIWAYAT TRANSAKSI KAS", ln=True); pdf.ln(2)
    pdf.set_fill_color(15, 76, 58); pdf.set_text_color(255, 255, 255); pdf.set_font("Arial", 'B', 8)
    COL     = [10, 22, 65, 28, 28, 33]
    HEADERS = ["No", "Tanggal", "Deskripsi", "Kategori", "Tipe", "Nominal (Rp)"]
    for h, w in zip(HEADERS, COL):
        pdf.cell(w, 8, h, border=1, align='C', fill=True)
    pdf.ln(); pdf.set_font("Arial", '', 7.5)
    for idx, row in enumerate(data):
        rid, deskripsi, tipe_r, kategori_r, tanggal, nominal = row
        nominal_f   = float(nominal) if nominal else 0
        fill_color  = (250, 253, 250) if idx % 2 == 0 else (255, 255, 255)
        pdf.set_fill_color(*fill_color); pdf.set_text_color(0, 0, 0)
        pdf.cell(COL[0], 7, str(idx+1),                                     border='LRB', align='C', fill=True)
        pdf.cell(COL[1], 7, str(tanggal) if tanggal else "-",               border='LRB', align='C', fill=True)
        pdf.cell(COL[2], 7, clean(str(deskripsi))[:38] if deskripsi else "-",border='LRB', align='L', fill=True)
        pdf.cell(COL[3], 7, clean(str(kategori_r))[:16] if kategori_r else "-",border='LRB', align='C', fill=True)
        if tipe_r == 'Masuk': pdf.set_text_color(15, 120, 60)
        else:                 pdf.set_text_color(180, 30, 30)
        pdf.set_font("Arial", 'B', 7.5)
        pdf.cell(COL[4], 7, f"  {tipe_r}", border='LRB', align='L', fill=True)
        pdf.set_text_color(0, 0, 0); pdf.set_font("Arial", '', 7.5)
        pdf.cell(COL[5], 7, f"{nominal_f:,.0f}", border='LRB', align='R', fill=True); pdf.ln()
    total_w = sum(COL[:5])
    pdf.set_fill_color(15, 76, 58); pdf.set_text_color(255, 255, 255); pdf.set_font("Arial", 'B', 8)
    pdf.cell(total_w, 8, "SALDO AKHIR", border=1, align='R', fill=True)
    pdf.set_text_color(255, 230, 100) if saldo >= 0 else pdf.set_text_color(255, 150, 150)
    pdf.cell(COL[5], 8, f"{saldo:,.0f}", border=1, align='R', fill=True); pdf.ln()
    pdf.set_fill_color(240, 250, 240); pdf.set_text_color(15, 76, 58); pdf.set_font("Arial", 'B', 7.5)
    pdf.cell(total_w, 6, "Total Pemasukan", border='LRB', align='R', fill=True)
    pdf.set_text_color(15, 120, 60)
    pdf.cell(COL[5], 6, f"{total_masuk:,.0f}", border='LRB', align='R', fill=True); pdf.ln()
    pdf.set_fill_color(255, 245, 245); pdf.set_text_color(180, 30, 30); pdf.set_font("Arial", 'B', 7.5)
    pdf.cell(total_w, 6, "Total Pengeluaran", border='LRB', align='R', fill=True)
    pdf.cell(COL[5], 6, f"{total_keluar:,.0f}", border='LRB', align='R', fill=True); pdf.ln(10)
    pdf.set_text_color(150, 150, 150); pdf.set_font("Arial", 'I', 7)
    pdf.cell(0, 5, f"Laporan digenerate otomatis oleh sistem DOMBASTIS pada {tanggal_cetak}", ln=True, align='C')
    pdf.set_text_color(15, 76, 58); pdf.set_font("Arial", 'B', 7)
    pdf.cell(0, 5, "DOMBASTIS Farm - Nglerep-Trayang, Ngronggot, Nganjuk", ln=True, align='C')

    ld        = dari.replace('-', '') if dari else 'awal'
    ls        = sampai.replace('-', '') if sampai else 'akhir'
    nama_file = f"Laporan_Kas_Dombastis_{ld}_{ls}.pdf"
    response  = make_response(pdf.output(dest='S').encode('latin-1'))
    response.headers.set('Content-Disposition', 'attachment', filename=nama_file)
    response.headers.set('Content-Type', 'application/pdf')
    return response


# =========================================================
# 13. PENJUALAN
# =========================================================
@app.route('/penjualan')
@login_required
@admin_only
def list_penjualan():
    cur = mysql.connection.cursor()
    cur.execute("""SELECT id, no_struk, nama_pembeli, keterangan_domba, jumlah,
                   total_harga, terbayar, sisa_tagihan, tanggal, no_hp, catatan, harga_per_ekor
            FROM penjualan ORDER BY tanggal DESC, id DESC""")
    penjualan_list   = cur.fetchall()
    cur.execute("SELECT COALESCE(SUM(total_harga),0) FROM penjualan")
    total_pendapatan = float(cur.fetchone()[0])
    cur.execute("SELECT COALESCE(SUM(jumlah),0) FROM penjualan")
    total_terjual    = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM penjualan WHERE sisa_tagihan > 0")
    belum_lunas      = cur.fetchone()[0]
    cur.execute("SELECT id,nama_domba,jenis_kelamin,berat_kg,ear_tag_id,jenis_domba FROM domba ORDER BY nama_domba ASC")
    domba_tersedia   = cur.fetchall()
    no_struk_auto    = generate_no_struk(cur)
    cur.close()
    return render_template('penjualan.html',
                           penjualan_list=penjualan_list,
                           total_pendapatan=total_pendapatan,
                           total_terjual=total_terjual,
                           belum_lunas=belum_lunas,
                           domba_tersedia=domba_tersedia,
                           no_struk_auto=no_struk_auto,
                           now=datetime.today())


@app.route('/tambah_penjualan', methods=['POST'])
@login_required
@admin_only
def tambah_penjualan():
    nama_pembeli = request.form.get('nama_pembeli', '').strip()
    no_hp        = request.form.get('no_hp', '').strip()
    tanggal      = request.form.get('tanggal') or date.today().isoformat()
    catatan      = request.form.get('catatan', '').strip()
    terbayar     = float(request.form.get('terbayar', 0) or 0)

    kets   = request.form.getlist('item_keterangan[]')
    bobots = request.form.getlist('item_bobot[]')
    hargs  = request.form.getlist('item_harga[]')

    total_ekor  = 0
    total_harga = 0.0
    baris_list  = []

    for k, b, h in zip(kets, bobots, hargs):
        k = k.strip()
        if not k:
            continue
        try:
            b_flt = float(str(b).replace(',', '.') or 0)
            h_flt = float(str(h).replace(',', '.') or 0)
        except ValueError:
            b_flt = 0.0
            h_flt = 0.0
        if b_flt <= 0 or h_flt <= 0:
            continue
        subtotal    = b_flt * h_flt
        total_ekor += 1
        total_harga += subtotal
        baris_list.append(f"{k} ({b_flt:.2f}x Rp {h_flt:,.0f})")

    if total_ekor == 0:
        flash('Gagal! Tidak ada item produk yang valid (bobot & harga harus > 0).', 'danger')
        return redirect(url_for('list_penjualan'))

    keterangan_domba = " | ".join(baris_list)
    harga_per_ekor   = total_harga / total_ekor if total_ekor > 0 else 0
    sisa_tagihan     = max(0.0, total_harga - terbayar)

    cur = mysql.connection.cursor()
    try:
        no_struk = request.form.get('no_struk', '').strip() or generate_no_struk(cur)
        cur.execute("""INSERT INTO penjualan
                (no_struk, nama_pembeli, keterangan_domba, jumlah,
                 total_harga, terbayar, sisa_tagihan, tanggal,
                 no_hp, catatan, harga_per_ekor)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (no_struk, nama_pembeli, keterangan_domba, total_ekor,
                     total_harga, terbayar, sisa_tagihan, tanggal,
                     no_hp, catatan, harga_per_ekor))
        mysql.connection.commit()
        new_id = cur.lastrowid
        flash('Penjualan berhasil dicatat! Struk siap dicetak.', 'success')
        cur.close()
        return redirect(url_for('struk_penjualan', id=new_id))
    except Exception as e:
        mysql.connection.rollback()
        flash(f'Gagal menyimpan transaksi: {str(e)}', 'danger')
    finally:
        try:
            cur.close()
        except Exception:
            pass
    return redirect(url_for('list_penjualan'))


@app.route('/hapus_penjualan/<int:id>')
@login_required
@admin_only
def hapus_penjualan(id):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM penjualan WHERE id=%s", (id,))
    mysql.connection.commit()
    cur.close()
    flash('Transaksi penjualan berhasil dihapus.', 'warning')
    return redirect(url_for('list_penjualan'))


@app.route('/struk_penjualan/<int:id>')
@login_required
@admin_only
def struk_penjualan(id):
    cur = mysql.connection.cursor()
    cur.execute("""SELECT id, no_struk, nama_pembeli, keterangan_domba,
                   jumlah, total_harga, terbayar, sisa_tagihan,
                   tanggal, no_hp, catatan, harga_per_ekor
            FROM penjualan WHERE id=%s""", (id,))
    transaksi = cur.fetchone()
    cur.close()
    if not transaksi:
        flash('Data penjualan tidak ditemukan!', 'danger')
        return redirect(url_for('list_penjualan'))
    return render_template('struk_penjualan.html', transaksi=transaksi)


@app.route('/cetak_struk_pdf/<int:id>')
@login_required
@admin_only
def cetak_struk_pdf(id):
    cur = mysql.connection.cursor()
    cur.execute("""SELECT id, no_struk, nama_pembeli, keterangan_domba,
                   jumlah, total_harga, terbayar, sisa_tagihan,
                   tanggal, no_hp, catatan, harga_per_ekor
            FROM penjualan WHERE id=%s""", (id,))
    t = cur.fetchone()
    cur.close()
    if not t:
        flash('Data tidak ditemukan!', 'danger')
        return redirect(url_for('list_penjualan'))

    parsed      = _parse_keterangan(t[3], t[5], t[4])
    total_harga = sum(it['sub'] for it in parsed) or float(t[5] or 0)
    grand_bobot = sum(it['bobot'] for it in parsed)
    terbayar    = float(t[6] or 0)
    sisa        = float(t[7] or 0)

    # Palet warna
    G   = (45, 90, 39);   Y    = (255, 193, 7);   LG  = (237, 250, 237)
    BG  = (240, 250, 240); W   = (255, 255, 255);  BK  = (0, 0, 0)
    GR  = (150, 150, 150); GR2 = (200, 230, 200);  GR3 = (180, 215, 180)
    TBL_W = 180
    C_NO=10; C_KET=78; C_BOB=26; C_HRG=34; C_SUB=32; ROW_H=8
    LM = 15

    pdf = FPDF(); pdf.add_page()
    pdf.set_margins(LM, 10, LM)
    pdf.set_auto_page_break(auto=True, margin=15)

    # ─────────────────────────────────────────────
    # KOP HEADER HIJAU
    # ─────────────────────────────────────────────
    KH = 42
    pdf.set_fill_color(*G); pdf.rect(0, 0, 210, KH, 'F')

    # Logo — cari file
    logo_path = None
    for _e in ['logo.png', 'logo.png.jpeg', 'logo.jpeg', 'logo.jpg']:
        _p = os.path.join('static', 'img', _e)
        if os.path.exists(_p):
            logo_path = _p; break

    # Kotak putih untuk logo
    LX, LY, LS = LM, 5, 32
    pdf.set_fill_color(*W)
    pdf.rect(LX, LY, LS, LS, 'F')
    pdf.set_draw_color(*Y); pdf.set_line_width(0.8)
    pdf.rect(LX, LY, LS, LS)
    pdf.set_draw_color(0, 0, 0); pdf.set_line_width(0.2)
    if logo_path:
        try: pdf.image(logo_path, x=LX+2, y=LY+2, w=LS-4, h=LS-4)
        except Exception: pass

    # Teks perusahaan
    TX = LX + LS + 5
    pdf.set_xy(TX, 8)
    pdf.set_text_color(*Y); pdf.set_font("Arial", 'B', 18)
    pdf.cell(80, 9, "DOMBASTIS", ln=False)
    pdf.set_xy(TX, 17)
    pdf.set_text_color(*GR2); pdf.set_font("Arial", 'B', 8)
    pdf.cell(80, 5, "HOUSE OF SHEEP", ln=False)
    pdf.set_xy(TX, 23)
    pdf.set_text_color(*GR3); pdf.set_font("Arial", '', 7)
    pdf.cell(80, 5, "Jl. Nglerep-Trayang, Kec. Ngronggot, Nganjuk  |  WA: 0877-8750-2950", ln=False)

    # Nomor & tanggal (kanan)
    pdf.set_xy(110, 7)
    pdf.set_text_color(*GR3); pdf.set_font("Arial", 'B', 6)
    pdf.cell(85, 4, "Lembar 1 - Penjual (Dombastis)", align='R', ln=False)
    pdf.set_xy(110, 13)
    pdf.set_text_color(*Y); pdf.set_font("Arial", 'BI', 16)
    pdf.cell(85, 9, clean(str(t[1])), align='R', ln=False)
    pdf.set_xy(110, 32)
    pdf.set_text_color(*GR2); pdf.set_font("Arial", 'B', 8)
    pdf.cell(85, 5, str(t[8]), align='R', ln=False)

    # Yellow bar
    pdf.set_y(KH)
    pdf.set_fill_color(*Y); pdf.set_text_color(*G); pdf.set_font("Arial", 'B', 9)
    pdf.cell(0, 7, "STRUK PENJUALAN DOMBA", ln=True, align='C', fill=True)
    pdf.ln(4); pdf.set_text_color(*BK)

    # ─────────────────────────────────────────────
    # INFO PEMBELI
    # ─────────────────────────────────────────────
    iy = pdf.get_y()
    ih = 8 + (6 * (2 + (1 if t[9] else 0)))
    pdf.set_fill_color(*BG); pdf.rect(LM, iy, TBL_W, ih, 'F')
    pdf.set_draw_color(167, 243, 208); pdf.set_line_width(0.3)
    pdf.rect(LM, iy, TBL_W, ih)
    pdf.set_draw_color(0, 0, 0); pdf.set_line_width(0.2)
    pdf.set_xy(LM+2, iy+2)
    pdf.set_text_color(*G); pdf.set_font("Arial", 'B', 8)
    pdf.cell(0, 5, "  Informasi Pembeli", ln=True)
    pdf.set_text_color(*BK); pdf.set_font("Arial", '', 8)
    pdf.set_x(LM+4)
    pdf.cell(45, 6, "Nama Pembeli"); pdf.cell(0, 6, clean(f": {t[2] or '-'}"), ln=True)
    if t[9]:
        pdf.set_x(LM+4)
        pdf.cell(45, 6, "No. HP"); pdf.cell(0, 6, clean(f": {t[9]}"), ln=True)
    pdf.set_x(LM+4)
    pdf.cell(45, 6, "Tanggal"); pdf.cell(0, 6, f": {t[8]}", ln=True)
    pdf.ln(4)

    # ─────────────────────────────────────────────
    # TABEL DETAIL
    # ─────────────────────────────────────────────
    pdf.set_text_color(*G); pdf.set_font("Arial", 'B', 8)
    pdf.cell(0, 6, "  Detail Produk (Hitung: Bobot x Harga/Kg)", ln=True)
    pdf.set_text_color(*BK)

    def _tabel_header_struk(pdf):
        pdf.set_fill_color(*G); pdf.set_text_color(*W); pdf.set_font("Arial", 'B', 7)
        pdf.cell(C_NO,  ROW_H, "No",               1, 0, 'C', True)
        pdf.cell(C_KET, ROW_H, "Keterangan / Jenis Domba", 1, 0, 'C', True)
        pdf.cell(C_BOB, ROW_H, "Bobot (kg)",        1, 0, 'C', True)
        pdf.cell(C_HRG, ROW_H, "Harga/Kg (Rp)",     1, 0, 'C', True)
        pdf.cell(C_SUB, ROW_H, "Subtotal (Rp)",      1, 1, 'C', True)

    _tabel_header_struk(pdf)
    pdf.set_text_color(*BK); pdf.set_font("Arial", '', 7)
    for i, it in enumerate(parsed):
        fill = (i % 2 == 0)
        pdf.set_fill_color(247, 253, 247) if fill else pdf.set_fill_color(*W)
        ket_txt = clean(it['ket'])
        n_lines = max(1, -(-len(ket_txt) // 38))
        bh = max(ROW_H, n_lines * 6)
        ys = pdf.get_y()
        if ys + bh > pdf.page_break_trigger:
            pdf.add_page(); _tabel_header_struk(pdf)
            pdf.set_text_color(*BK); pdf.set_font("Arial", '', 7)
            fill = (i % 2 == 0)
            pdf.set_fill_color(247, 253, 247) if fill else pdf.set_fill_color(*W)
            ys = pdf.get_y()
        pdf.set_fill_color(247, 253, 247) if fill else pdf.set_fill_color(*W)
        pdf.set_xy(LM, ys);                                 pdf.cell(C_NO,  bh, str(i+1), 1, 0, 'C', fill)
        pdf.set_xy(LM+C_NO, ys);                            pdf.cell(C_KET, bh, '',       1, 0, 'L', fill)
        pdf.set_xy(LM+C_NO+1, ys+1);                        pdf.multi_cell(C_KET-2, 5.5, ket_txt, 0, 'L')
        pdf.set_xy(LM+C_NO+C_KET, ys);                      pdf.cell(C_BOB, bh, f"{it['bobot']:.2f}", 1, 0, 'C', fill)
        pdf.set_xy(LM+C_NO+C_KET+C_BOB, ys);                pdf.cell(C_HRG, bh, f"{it['harga']:,.0f}", 1, 0, 'R', fill)
        pdf.set_xy(LM+C_NO+C_KET+C_BOB+C_HRG, ys)
        pdf.set_text_color(*G); pdf.cell(C_SUB, bh, f"{it['sub']:,.0f}", 1, 0, 'R', fill)
        pdf.set_text_color(*BK); pdf.set_xy(LM, ys + bh)

    # Footer tabel
    pdf.set_fill_color(*LG); pdf.set_text_color(*G); pdf.set_font("Arial", 'B', 7)
    pdf.cell(C_NO+C_KET, ROW_H, f"  Total: {t[4]} Ekor  |  Total Bobot: {grand_bobot:.2f} kg", 1, 0, 'L', True)
    pdf.cell(C_BOB,             ROW_H, f"{grand_bobot:.2f}", 1, 0, 'C', True)
    pdf.cell(C_HRG,             ROW_H, "TOTAL",              1, 0, 'R', True)
    pdf.cell(C_SUB,             ROW_H, f"{total_harga:,.0f}", 1, 1, 'R', True)
    pdf.set_text_color(*BK); pdf.ln(5)

    # ─────────────────────────────────────────────
    # RINCIAN PEMBAYARAN
    # ─────────────────────────────────────────────
    pdf.set_fill_color(*BG); pdf.set_text_color(*G); pdf.set_font("Arial", 'B', 8)
    pdf.cell(0, 7, "  Rincian Pembayaran", ln=True, fill=True)
    pdf.set_text_color(*BK); pdf.set_font("Arial", '', 9)
    pdf.cell(140, 7, "Total Harga")
    pdf.set_font("Arial", 'B', 9)
    pdf.cell(0, 7, f"Rp {total_harga:,.0f}", ln=True, align='R')
    pdf.set_font("Arial", '', 9)
    pdf.cell(140, 7, "Jumlah Dibayar")
    pdf.set_text_color(*G); pdf.set_font("Arial", 'B', 9)
    pdf.cell(0, 7, f"Rp {terbayar:,.0f}", ln=True, align='R')
    pdf.set_text_color(*BK); pdf.ln(2)
    # Badge status
    if sisa > 0:
        pdf.set_fill_color(255, 230, 230)
        pdf.set_draw_color(252, 165, 165); pdf.set_line_width(0.4)
        sy = pdf.get_y()
        pdf.rect(LM, sy, TBL_W, 10, 'FD')
        pdf.set_draw_color(0,0,0); pdf.set_line_width(0.2)
        pdf.set_xy(LM+4, sy+1)
        pdf.set_text_color(200, 0, 0); pdf.set_font("Arial", 'B', 9)
        pdf.cell(100, 8, "SISA TAGIHAN")
        pdf.set_xy(LM, sy+1)
        pdf.cell(TBL_W-4, 8, f"Rp {sisa:,.0f}", 0, 1, 'R')
    else:
        pdf.set_fill_color(220, 252, 231)
        pdf.set_draw_color(74, 222, 128); pdf.set_line_width(0.4)
        sy = pdf.get_y()
        pdf.rect(LM, sy, TBL_W, 10, 'FD')
        pdf.set_draw_color(0,0,0); pdf.set_line_width(0.2)
        pdf.set_xy(LM, sy+1)
        pdf.set_text_color(22, 101, 52); pdf.set_font("Arial", 'B', 11)
        pdf.cell(TBL_W, 8, "STATUS: LUNAS", 0, 1, 'C')
    pdf.set_text_color(*BK); pdf.ln(3)
    if t[10]:
        pdf.set_font("Arial", 'B', 8); pdf.cell(0, 5, "Catatan:", ln=True)
        pdf.set_font("Arial", 'I', 8); pdf.multi_cell(0, 5, clean(str(t[10]))); pdf.ln(2)

    # ─── TTD ───
    pdf.ln(8); pdf.set_font("Arial", '', 8); pdf.set_text_color(*BK)
    pdf.cell(90, 5, "Hormat Kami,", 0, 0, 'C')
    pdf.cell(90, 5, "Pembeli,", 0, 1, 'C')
    pdf.ln(16)
    pdf.cell(90, 5, "( ________________________ )", 0, 0, 'C')
    pdf.cell(90, 5, "( ________________________ )", 0, 1, 'C')
    pdf.ln(4); pdf.set_font("Arial", 'I', 6); pdf.set_text_color(*GR)
    pdf.cell(0, 5, "Terima kasih telah berbelanja di Dombastis Farm.", ln=True, align='C')

    response = make_response(pdf.output(dest='S').encode('latin-1'))
    response.headers.set('Content-Disposition', 'attachment', filename=clean(f'Struk_{t[1]}.pdf'))
    response.headers.set('Content-Type', 'application/pdf')
    return response


# =========================================================
# 14. MUTASI POPULASI DOMBA
# =========================================================
@app.route('/mutasi_populasi')
@login_required
def mutasi_populasi():
    cur = mysql.connection.cursor()
    cur.execute("""SELECT lp.id, lp.tipe_mutasi, lp.alasan, lp.tanggal,
                   lp.keterangan, lp.foto_bukti,
                   COALESCE(d.nama_domba,'-')     AS nama_domba,
                   COALESCE(d.jenis_kelamin,'-')  AS jk,
                   COALESCE(d.berat_kg,0)         AS berat,
                   COALESCE(d.ear_tag_id,'-')     AS ear_tag,
                   COALESCE(d.jenis_domba,'-')    AS jenis,
                   COALESCE(d.lokasi_kandang,'-') AS lokasi,
                   lp.id_domba
            FROM log_populasi lp LEFT JOIN domba d ON lp.id_domba=d.id
            ORDER BY lp.tanggal DESC, lp.id DESC""")
    log_list = cur.fetchall()
    cur.execute("SELECT COUNT(*) FROM log_populasi WHERE tipe_mutasi='Masuk'")
    total_masuk = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM log_populasi WHERE tipe_mutasi='Keluar'")
    total_keluar = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM domba")
    total_aktif = cur.fetchone()[0]
    cur.execute("SELECT id,nama_domba,ear_tag_id,jenis_kelamin,berat_kg,lokasi_kandang,nomor_kamar FROM domba ORDER BY nama_domba ASC")
    domba_aktif = cur.fetchall()
    cur.execute("""SELECT DATE_FORMAT(tanggal,'%Y-%m') AS bulan, tipe_mutasi, COUNT(*) AS jml
            FROM log_populasi WHERE tanggal >= DATE_SUB(CURDATE(), INTERVAL 6 MONTH)
            GROUP BY bulan, tipe_mutasi ORDER BY bulan ASC""")
    chart_raw = cur.fetchall()
    cur.close()
    bulan_set    = sorted(set(r[0] for r in chart_raw))
    chart_masuk  = {r[0]: r[2] for r in chart_raw if r[1] == 'Masuk'}
    chart_keluar = {r[0]: r[2] for r in chart_raw if r[1] == 'Keluar'}
    return render_template('mutasi_populasi.html',
                           log_list=log_list,
                           total_masuk=total_masuk, total_keluar=total_keluar, total_aktif=total_aktif,
                           domba_aktif=domba_aktif,
                           chart_labels=[b for b in bulan_set],
                           data_masuk=[chart_masuk.get(b, 0) for b in bulan_set],
                           data_keluar=[chart_keluar.get(b, 0) for b in bulan_set],
                           now=datetime.today())


@app.route('/mutasi_masuk', methods=['POST'])
@login_required
@admin_only
def mutasi_masuk():
    nama  = request.form.get('nama_domba', '').strip(); jk     = request.form.get('jenis_kelamin', 'Jantan')
    berat = request.form.get('berat_kg', 0);             ear_tag= request.form.get('ear_tag_id', '-').strip()
    jenis = request.form.get('jenis_domba', 'Lokal').strip(); lokasi = request.form.get('lokasi_kandang', 'Barat')
    kamar = request.form.get('nomor_kamar', 1);          alasan = request.form.get('alasan', 'Pembelian')
    tanggal    = request.form.get('tanggal') or date.today().isoformat()
    keterangan = request.form.get('keterangan', '').strip()
    foto_file  = request.files.get('foto_bukti'); filename = None
    if foto_file and foto_file.filename:
        ext      = os.path.splitext(secure_filename(foto_file.filename))[1]
        filename = secure_filename(f"masuk_{nama}_{tanggal}{ext}")
        foto_file.save(os.path.join(UPLOAD_MUTASI, filename))
    cur = mysql.connection.cursor()
    try:
        cur.execute("INSERT INTO domba (nama_domba,jenis_kelamin,berat_kg,ear_tag_id,jenis_domba,lokasi_kandang,nomor_kamar) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                    (nama, jk, berat, ear_tag, jenis, lokasi, kamar))
        new_id = cur.lastrowid
        cur.execute("INSERT INTO log_populasi (id_domba,tipe_mutasi,alasan,tanggal,keterangan,foto_bukti) VALUES (%s,'Masuk',%s,%s,%s,%s)",
                    (new_id, alasan, tanggal, keterangan, filename))
        mysql.connection.commit()
        flash(f'Domba "{nama}" berhasil dicatat masuk kandang!', 'success')
    except Exception as e:
        mysql.connection.rollback(); flash(f'Gagal mencatat: {str(e)}', 'danger')
    finally:
        cur.close()
    return redirect(url_for('mutasi_populasi'))


@app.route('/mutasi_keluar', methods=['POST'])
@login_required
@admin_only
def mutasi_keluar():
    id_domba   = request.form.get('id_domba'); alasan = request.form.get('alasan', 'Kematian')
    tanggal    = request.form.get('tanggal') or date.today().isoformat()
    keterangan = request.form.get('keterangan', '').strip()
    foto_file  = request.files.get('foto_bukti'); filename = None
    if foto_file and foto_file.filename:
        ext      = os.path.splitext(secure_filename(foto_file.filename))[1]
        filename = secure_filename(f"keluar_{id_domba}_{tanggal}{ext}")
        foto_file.save(os.path.join(UPLOAD_MUTASI, filename))
    cur = mysql.connection.cursor()
    try:
        cur.execute("SELECT nama_domba FROM domba WHERE id=%s", (id_domba,))
        row  = cur.fetchone(); nama = row[0] if row else f'ID {id_domba}'
        cur.execute("INSERT INTO log_populasi (id_domba,tipe_mutasi,alasan,tanggal,keterangan,foto_bukti) VALUES (%s,'Keluar',%s,%s,%s,%s)",
                    (id_domba, alasan, tanggal, keterangan, filename))
        cur.execute("DELETE FROM domba WHERE id=%s", (id_domba,))
        mysql.connection.commit()
        flash(f'Domba "{nama}" tercatat keluar ({alasan}).', 'warning')
    except Exception as e:
        mysql.connection.rollback(); flash(f'Gagal mencatat: {str(e)}', 'danger')
    finally:
        cur.close()
    return redirect(url_for('mutasi_populasi'))


@app.route('/mutasi_hapus/<int:id>')
@login_required
@admin_only
def mutasi_hapus(id):
    cur = mysql.connection.cursor()
    cur.execute("SELECT foto_bukti FROM log_populasi WHERE id=%s", (id,))
    row = cur.fetchone()
    if row and row[0]:
        path = os.path.join(UPLOAD_MUTASI, row[0])
        if os.path.exists(path): os.remove(path)
    cur.execute("DELETE FROM log_populasi WHERE id=%s", (id,))
    mysql.connection.commit(); cur.close()
    flash('Log mutasi berhasil dihapus.', 'warning')
    return redirect(url_for('mutasi_populasi'))


# =========================================================
# ALIAS ROUTES
# =========================================================
@app.route('/penjualan/tambah', methods=['POST'])
@login_required
@admin_only
def tambah_penjualan_v2():
    return tambah_penjualan()

@app.route('/penjualan/struk/<int:id>')
@login_required
@admin_only
def struk_penjualan_v2(id):
    return struk_penjualan(id)

@app.route('/penjualan/cetak_pdf/<int:id>')
@login_required
@admin_only
def cetak_struk_pdf_v2(id):
    return cetak_struk_pdf(id)

@app.route('/penjualan/hapus/<int:id>')
@login_required
@admin_only
def hapus_penjualan_v2(id):
    return hapus_penjualan(id)


# =========================================================
# FITUR BARU 1: NOTIFIKASI WHATSAPP
# =========================================================
@app.route('/notifikasi', methods=['GET', 'POST'])
@login_required
@admin_only
def notifikasi():
    cur = mysql.connection.cursor()
    if request.method == 'POST':
        aksi = request.form.get('aksi')
        if aksi == 'test_wa':
            nomor = request.form.get('nomor_test', '').strip()
            if nomor:
                kirim_wa(nomor, "TEST dari DOMBASTIS - Sistem notifikasi WhatsApp aktif! Dombastis Farm")
                flash(f'Pesan test dikirim ke {nomor}!', 'success')
        elif aksi == 'kirim_vaksin':
            cur.execute("""SELECT d.nama_domba, d.ear_tag_id,
                              DATEDIFF(CURDATE(), MAX(rm.tanggal_periksa)) as hari
                       FROM domba d LEFT JOIN rekam_medis rm ON d.id = rm.id_domba
                       GROUP BY d.id, d.nama_domba, d.ear_tag_id
                       HAVING hari IS NULL OR hari > 30 ORDER BY hari DESC""")
            domba_vaksin  = cur.fetchall()
            nomor_admin   = request.form.get('nomor_admin', '').strip()
            if nomor_admin and domba_vaksin:
                daftar = "\n".join([f"- {d[0]} (#{d[1]}) : {'Belum pernah' if not d[2] else str(d[2])+' hari lalu'}" for d in domba_vaksin])
                kirim_wa(nomor_admin, f"PENGINGAT CEK MEDIS DOMBASTIS\n\n{len(domba_vaksin)} domba perlu dicek:\n{daftar}\n\nDombastis Farm")
                flash(f'Reminder vaksin dikirim ke {nomor_admin}!', 'success')
            elif not domba_vaksin:
                flash('Semua domba sudah tercek!', 'success')
        elif aksi == 'kirim_hutang':
            cur.execute("SELECT nama_pembeli, no_hp, sisa_tagihan, no_struk, tanggal FROM penjualan WHERE sisa_tagihan > 0 AND no_hp IS NOT NULL AND no_hp != ''")
            hutang_list = cur.fetchall()
            sent = 0
            for h in hutang_list:
                kirim_wa(h[1], f"TAGIHAN DOMBASTIS\n\nYth. {h[0]},\nSisa tagihan No.{h[3]} tanggal {h[4]}: Rp {float(h[2]):,.0f}\nMohon segera diselesaikan.\nDombastis Farm")
                sent += 1
            flash(f'Reminder hutang dikirim ke {sent} pembeli!' if sent else 'Tidak ada hutang dengan no HP.', 'success' if sent else 'warning')

    cur.execute("""SELECT d.nama_domba, d.ear_tag_id, MAX(rm.tanggal_periksa) as last_check,
                   DATEDIFF(CURDATE(), MAX(rm.tanggal_periksa)) as hari_lalu
            FROM domba d LEFT JOIN rekam_medis rm ON d.id = rm.id_domba
            GROUP BY d.id, d.nama_domba, d.ear_tag_id
            HAVING last_check IS NULL OR hari_lalu > 30 ORDER BY hari_lalu DESC""")
    domba_vaksin = cur.fetchall()
    cur.execute("SELECT nama_pembeli, no_hp, sisa_tagihan, no_struk, tanggal FROM penjualan WHERE sisa_tagihan > 0 ORDER BY sisa_tagihan DESC")
    hutang_list = cur.fetchall()
    cur.close()
    return render_template('notifikasi.html', domba_vaksin=domba_vaksin, hutang_list=hutang_list, fonnte_aktif=bool(FONNTE_TOKEN))


# =========================================================
# FITUR BARU 2: STOK PAKAN CERDAS
# =========================================================
@app.route('/stok_pakan_cerdas')
@login_required
def stok_pakan_cerdas():
    cur = mysql.connection.cursor()
    cur.execute("SELECT COUNT(*) FROM domba")
    total_domba = cur.fetchone()[0]
    cur.execute("""SELECT nama_bahan,
                   SUM(CASE WHEN jenis_mutasi='Masuk' THEN jumlah ELSE -jumlah END) as stok_sekarang,
                   MAX(tanggal) as last_update
            FROM stok_pakan GROUP BY nama_bahan ORDER BY nama_bahan""")
    stok_list = cur.fetchall()
    cur.execute("""SELECT nama_bahan, SUM(CASE WHEN jenis_mutasi='Keluar' THEN jumlah ELSE 0 END) as total_keluar
            FROM stok_pakan WHERE tanggal >= DATE_SUB(CURDATE(), INTERVAL 30 DAY) GROUP BY nama_bahan""")
    konsumsi_30hr = {r[0]: float(r[1]) for r in cur.fetchall()}
    cur.execute("SELECT * FROM stok_pakan ORDER BY tanggal DESC LIMIT 20")
    riwayat = cur.fetchall()
    stok_dengan_analisis = []
    for s in stok_list:
        nama         = s[0]
        stok_now     = float(s[1]) if s[1] else 0
        konsumsi_bln = konsumsi_30hr.get(nama, 0)
        konsumsi_hari= konsumsi_bln / 30 if konsumsi_bln else 0
        estimasi_habis = int(stok_now / konsumsi_hari) if konsumsi_hari > 0 else 999
        stok_min     = konsumsi_hari * 7
        status       = 'aman' if stok_now > stok_min * 2 else ('warning' if stok_now > stok_min else 'kritis')
        stok_dengan_analisis.append({'nama': nama, 'stok': stok_now, 'konsumsi_30hr': konsumsi_bln,
                                     'konsumsi_hari': round(konsumsi_hari, 1),
                                     'estimasi_habis': estimasi_habis, 'stok_min': round(stok_min, 1),
                                     'status': status, 'last_update': s[2]})
    cur.close()
    return render_template('stok_pakan_cerdas.html', stok_list=stok_dengan_analisis, riwayat=riwayat,
                           total_domba=total_domba, now=date.today())


@app.route('/stok_pakan_cerdas/tambah', methods=['POST'])
@login_required
def tambah_stok_cerdas():
    cur = mysql.connection.cursor()
    cur.execute("INSERT INTO stok_pakan (nama_bahan,jenis_mutasi,jumlah,tanggal,keterangan) VALUES (%s,%s,%s,%s,%s)",
                (request.form['nama_bahan'], request.form['jenis_mutasi'],
                 request.form['jumlah'], request.form.get('tanggal') or date.today().isoformat(),
                 request.form.get('keterangan', '')))
    mysql.connection.commit()
    cur.close()
    flash('Stok pakan berhasil diperbarui!', 'success')
    return redirect(url_for('stok_pakan_cerdas'))


# =========================================================
# FITUR BARU 3: SCORING KARYAWAN
# =========================================================
@app.route('/scoring_karyawan')
@login_required
@admin_only
def scoring_karyawan():
    try:
        cur   = mysql.connection.cursor()
        bulan = request.args.get('bulan', date.today().strftime('%Y-%m'))
        cur.execute("""SELECT u.id, u.username,
                       COUNT(lk.id) as total_hari,
                       COALESCE(SUM(lk.buat_pakan + lk.beri_pakan + lk.sapu_kandang +
                           lk.disinfektan + lk.bersih_tandon + lk.cek_garam), 0) as total_tugas,
                       COALESCE(SUM(lk.cukur_domba), 0) as total_cukur,
                       MAX(lk.tanggal) as last_laporan,
                       COALESCE(SUM(CASE WHEN lk.lokasi_kandang='Barat' THEN 1 ELSE 0 END), 0) as shift_barat,
                       COALESCE(SUM(CASE WHEN lk.lokasi_kandang='Timur' THEN 1 ELSE 0 END), 0) as shift_timur
                FROM users u LEFT JOIN log_kerja lk ON u.id = lk.user_id
                    AND DATE_FORMAT(lk.tanggal, '%%Y-%%m') = %s
                WHERE u.role = 'karyawan'
                GROUP BY u.id, u.username ORDER BY total_tugas DESC""", (bulan,))
        karyawan_list = cur.fetchall()
        cur.execute("""SELECT u.username, lk.tanggal, lk.lokasi_kandang,
                       (lk.buat_pakan + lk.beri_pakan + lk.sapu_kandang +
                        lk.disinfektan + lk.bersih_tandon + lk.cek_garam) as skor_hari,
                       lk.cukur_domba
                FROM log_kerja lk JOIN users u ON lk.user_id = u.id
                WHERE DATE_FORMAT(lk.tanggal, '%%Y-%%m') = %s
                ORDER BY lk.tanggal DESC, u.username""", (bulan,))
        detail_log = cur.fetchall()
        cur.execute("SELECT DATE_FORMAT(tanggal,'%%Y-%%m') as bln FROM log_kerja GROUP BY bln ORDER BY bln DESC LIMIT 12")
        bulan_list = [r[0] for r in cur.fetchall()]
        if bulan not in bulan_list:
            bulan_list.insert(0, bulan)
        cur.close()
        scoring = []
        for k in karyawan_list:
            total_hari  = int(k[2] or 0)
            total_tugas = int(k[3] or 0)
            max_tugas   = total_hari * 6
            persen      = round((total_tugas / max_tugas * 100) if max_tugas > 0 else 0)
            grade       = 'A' if persen >= 90 else ('B' if persen >= 75 else ('C' if persen >= 60 else 'D'))
            scoring.append({'id': k[0], 'username': k[1], 'total_hari': total_hari,
                            'total_tugas': total_tugas, 'total_cukur': int(k[4] or 0),
                            'last_laporan': k[5], 'shift_barat': int(k[6] or 0),
                            'shift_timur': int(k[7] or 0), 'persen': persen, 'grade': grade})
        return render_template('scoring_karyawan.html', scoring=scoring, detail_log=detail_log,
                               bulan=bulan, bulan_list=bulan_list)
    except Exception as e:
        flash(f'Terjadi kesalahan pada halaman scoring: {str(e)}', 'danger')
        return redirect(url_for('dashboard'))


# =========================================================
# FITUR BARU 4: KATALOG DOMBA PUBLIC
# =========================================================
@app.route('/katalog_domba')
@app.route('/katalog')
def katalog_domba():
    cur = mysql.connection.cursor()
    cur.execute("SELECT id, nama_domba, jenis_kelamin, berat_kg, ear_tag_id, jenis_domba, lokasi_kandang FROM domba ORDER BY berat_kg DESC")
    domba_list = cur.fetchall()
    cur.execute("SELECT COUNT(*) FROM domba");     total   = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM domba WHERE jenis_kelamin='Jantan'"); jantan = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM domba WHERE jenis_kelamin='Betina'"); betina = cur.fetchone()[0]
    cur.execute("SELECT AVG(berat_kg) FROM domba"); avg_berat = float(cur.fetchone()[0] or 0)
    cur.close()
    return render_template('katalog_publik.html', domba_list=domba_list,
                           total=total, jantan=jantan, betina=betina, avg_berat=round(avg_berat, 1))


# =========================================================
# FITUR BARU 5: EXPORT CSV & CENTER
# =========================================================
@app.route('/export/penjualan_csv')
@login_required
@admin_only
def export_penjualan_csv():
    cur = mysql.connection.cursor()
    cur.execute("SELECT no_struk,nama_pembeli,jumlah,total_harga,terbayar,sisa_tagihan,tanggal,no_hp,catatan FROM penjualan ORDER BY tanggal DESC")
    rows = cur.fetchall(); cur.close()
    output = io.StringIO(); writer = csv.writer(output)
    writer.writerow(['No Struk','Nama Pembeli','Jumlah','Total Harga','Terbayar','Sisa Tagihan','Tanggal','No HP','Catatan'])
    for r in rows: writer.writerow(r)
    response = make_response(output.getvalue())
    response.headers['Content-Type'] = 'text/csv; charset=utf-8'
    response.headers['Content-Disposition'] = f'attachment; filename=penjualan_{date.today()}.csv'
    return response


@app.route('/export/pembelian_csv')
@login_required
@admin_only
def export_pembelian_csv():
    cur = mysql.connection.cursor()
    cur.execute("SELECT no_nota,nama_penjual,jumlah,total_harga,terbayar,sisa_hutang,tanggal,no_hp,catatan FROM pembelian ORDER BY tanggal DESC")
    rows = cur.fetchall(); cur.close()
    output = io.StringIO(); writer = csv.writer(output)
    writer.writerow(['No Nota','Nama Penjual','Jumlah','Total Harga','Terbayar','Sisa Hutang','Tanggal','No HP','Catatan'])
    for r in rows: writer.writerow(r)
    response = make_response(output.getvalue())
    response.headers['Content-Type'] = 'text/csv; charset=utf-8'
    response.headers['Content-Disposition'] = f'attachment; filename=pembelian_{date.today()}.csv'
    return response


@app.route('/export/keuangan_csv')
@login_required
@admin_only
def export_keuangan_csv():
    cur = mysql.connection.cursor()
    cur.execute("SELECT deskripsi,tipe,kategori,nominal,tanggal FROM keuangan_kas ORDER BY tanggal DESC")
    rows = cur.fetchall(); cur.close()
    output = io.StringIO(); writer = csv.writer(output)
    writer.writerow(['Deskripsi','Tipe','Kategori','Nominal','Tanggal'])
    for r in rows: writer.writerow(r)
    response = make_response(output.getvalue())
    response.headers['Content-Type'] = 'text/csv; charset=utf-8'
    response.headers['Content-Disposition'] = f'attachment; filename=keuangan_{date.today()}.csv'
    return response


@app.route('/export/domba_csv')
@login_required
def export_domba_csv():
    cur = mysql.connection.cursor()
    cur.execute("SELECT nama_domba,jenis_kelamin,berat_kg,ear_tag_id,jenis_domba,lokasi_kandang,nomor_kamar FROM domba ORDER BY lokasi_kandang,nomor_kamar")
    rows = cur.fetchall(); cur.close()
    output = io.StringIO(); writer = csv.writer(output)
    writer.writerow(['Nama','Jenis Kelamin','Berat (kg)','Ear Tag','Jenis Domba','Lokasi','Kamar'])
    for r in rows: writer.writerow(r)
    response = make_response(output.getvalue())
    response.headers['Content-Type'] = 'text/csv; charset=utf-8'
    response.headers['Content-Disposition'] = f'attachment; filename=domba_{date.today()}.csv'
    return response


@app.route('/export_center')
@login_required
@admin_only
def export_center():
    return render_template('export_center.html')


# =========================================================
# RUN
# =========================================================
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8001, debug=True)