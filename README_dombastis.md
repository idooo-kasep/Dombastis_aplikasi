# Dombastis

Platform web untuk usaha peternakan domba — menghadirkan profil usaha, katalog produk, dan kanal komunikasi pelanggan dalam satu aplikasi yang mudah dikelola melalui panel admin.

> 🔗 **Demo langsung:** http://202.10.34.60/login
> **Akun demo:** `admin` / `admin123`

## Fitur Utama

- **Profil usaha** — informasi lengkap tentang peternakan
- **Katalog produk** — pengelolaan daftar produk/ternak melalui panel admin
- **Panel admin** — autentikasi login dan manajemen konten
- **Kanal komunikasi pelanggan** — memudahkan calon pembeli menghubungi pemilik usaha
- **Arsitektur MVC Laravel** — struktur kode terorganisir dan mudah dikembangkan

## Teknologi

| Komponen | Teknologi |
|---|---|
| Framework | Laravel |
| Bahasa | PHP 8.x |
| Database | MySQL |
| Frontend | Blade, CSS, JavaScript |

## Instalasi & Menjalankan Lokal

```bash
# 1. Clone repositori
git clone https://github.com/idooo-kasep/<nama-repo-dombastis>.git
cd <nama-repo-dombastis>

# 2. Install dependensi PHP
composer install

# 3. Konfigurasi environment
copy .env.example .env        # Windows (cp di Linux/macOS)
php artisan key:generate
#    Edit .env: isi DB_DATABASE, DB_USERNAME, DB_PASSWORD

# 4. Siapkan database
#    Buat database MySQL, lalu:
php artisan migrate --seed
#    atau impor manual: mysql -u root -p nama_database < database/schema.sql

# 5. Jalankan
php artisan serve
# Aplikasi tersedia di http://localhost:8000
```

## Akun Demo

| Peran | Username | Password |
|---|---|---|
| Admin | admin | admin123 |

> ⚠️ Akun di atas hanya untuk lingkungan demo/pengembangan. Pada deployment nyata, gunakan kredensial yang kuat.

## Lisensi

Dikembangkan oleh [Ridho Firdaus Lubis](https://github.com/idooo-kasep). Silakan gunakan sebagai referensi pembelajaran.
