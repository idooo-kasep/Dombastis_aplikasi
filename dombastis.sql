-- phpMyAdmin SQL Dump
-- version 5.2.1
-- https://www.phpmyadmin.net/
--
-- Host: 127.0.0.1
-- Generation Time: Feb 21, 2026 at 01:05 PM
-- Server version: 10.4.32-MariaDB
-- PHP Version: 8.2.12

SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
START TRANSACTION;
SET time_zone = "+00:00";


/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;

--
-- Database: `dombastis`
--

-- --------------------------------------------------------

--
-- Table structure for table `domba`
--

CREATE TABLE `domba` (
  `id` int(11) NOT NULL,
  `ear_tag_id` varchar(50) DEFAULT NULL,
  `nama_domba` varchar(100) DEFAULT NULL,
  `jenis_kelamin` enum('Jantan','Betina') DEFAULT NULL,
  `jenis_domba` varchar(50) DEFAULT NULL,
  `lokasi_kandang` varchar(50) DEFAULT NULL,
  `nomor_kamar` varchar(20) DEFAULT NULL,
  `tgl_lahir` date DEFAULT NULL,
  `berat_kg` float DEFAULT NULL,
  `tanggal_lahir` date DEFAULT NULL,
  `status_kesehatan` varchar(50) DEFAULT NULL,
  `created_at` timestamp NOT NULL DEFAULT current_timestamp(),
  `induk_jantan` varchar(100) DEFAULT NULL,
  `induk_betina` varchar(100) DEFAULT NULL,
  `status_ternak` varchar(50) DEFAULT 'Sehat',
  `kandang` varchar(50) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Dumping data for table `domba`
--

INSERT INTO `domba` (`id`, `ear_tag_id`, `nama_domba`, `jenis_kelamin`, `jenis_domba`, `lokasi_kandang`, `nomor_kamar`, `tgl_lahir`, `berat_kg`, `tanggal_lahir`, `status_kesehatan`, `created_at`, `induk_jantan`, `induk_betina`, `status_ternak`, `kandang`) VALUES
(5, 'Timur', 'dorper', 'Jantan', 'Barat', 'Barat', '4', NULL, 36, NULL, NULL, '2026-02-15 01:57:38', NULL, NULL, 'Sehat', NULL),
(6, '32523523', '32423545', 'Betina', 'lokal', 'Barat', 'B2', NULL, 24, NULL, NULL, '2026-02-15 17:24:27', NULL, NULL, 'Sehat', NULL),
(7, '287', 'dpr', 'Jantan', 'Dorper', 'Timur', 'A1', NULL, 27, NULL, NULL, '2026-02-18 21:59:34', NULL, NULL, 'Sehat', NULL),
(8, '424', 'sdasd', 'Jantan', 'fasfaf', 'Barat', '434', NULL, 23, NULL, NULL, '2026-02-19 18:00:12', NULL, NULL, 'Sehat', NULL);

-- --------------------------------------------------------

--
-- Table structure for table `keuangan`
--

CREATE TABLE `keuangan` (
  `id_transaksi` int(11) NOT NULL,
  `no_invoice` varchar(50) DEFAULT NULL,
  `pelanggan` varchar(100) DEFAULT NULL,
  `produk` text DEFAULT NULL,
  `jumlah` int(11) DEFAULT NULL,
  `total_harga` decimal(15,2) DEFAULT NULL,
  `terbayar` decimal(15,2) DEFAULT NULL,
  `sisa_tagihan` decimal(15,2) DEFAULT NULL,
  `tanggal` date DEFAULT NULL,
  `keterangan` text DEFAULT NULL,
  `items_json` longtext DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Dumping data for table `keuangan`
--

INSERT INTO `keuangan` (`id_transaksi`, `no_invoice`, `pelanggan`, `produk`, `jumlah`, `total_harga`, `terbayar`, `sisa_tagihan`, `tanggal`, `keterangan`, `items_json`) VALUES
(13, 'INV-002', 'pak maidi', 'afkjiejrn (27kg) Rp 2.160.000 | egtyerhrth (22kg) Rp 1.760.000 | pakan (1200kg) Rp 3.500.000', 3, 7420000.00, 120000.00, 7300000.00, '2026-02-21', NULL, NULL);

-- --------------------------------------------------------

--
-- Table structure for table `keuangan_invoice`
--

CREATE TABLE `keuangan_invoice` (
  `id` int(11) NOT NULL,
  `tanggal` date NOT NULL,
  `nama` varchar(150) NOT NULL,
  `keterangan` text DEFAULT NULL,
  `total` decimal(15,2) NOT NULL DEFAULT 0.00,
  `status` enum('Belum Dibayar','Sudah Dibayar') NOT NULL DEFAULT 'Belum Dibayar'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- --------------------------------------------------------

--
-- Table structure for table `keuangan_kas`
--

CREATE TABLE `keuangan_kas` (
  `id` int(11) NOT NULL,
  `deskripsi` varchar(255) DEFAULT NULL,
  `tipe` enum('Masuk','Keluar') DEFAULT NULL,
  `kategori` varchar(100) DEFAULT NULL,
  `tanggal` date DEFAULT NULL,
  `nominal` decimal(15,2) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- --------------------------------------------------------

--
-- Table structure for table `laporan_harian`
--

CREATE TABLE `laporan_harian` (
  `id` int(11) NOT NULL,
  `sop_id` int(11) DEFAULT NULL,
  `nama_karyawan` varchar(50) DEFAULT NULL,
  `tanggal` date DEFAULT NULL,
  `jam_selesai` time DEFAULT NULL,
  `status` enum('Selesai','Pending') DEFAULT 'Selesai'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- --------------------------------------------------------

--
-- Table structure for table `laporan_tugas`
--

CREATE TABLE `laporan_tugas` (
  `id` int(11) NOT NULL,
  `id_karyawan` int(11) DEFAULT NULL,
  `nama_tugas` varchar(255) DEFAULT NULL,
  `status` varchar(50) DEFAULT NULL,
  `tanggal` datetime DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- --------------------------------------------------------

--
-- Table structure for table `log_kematian`
--

CREATE TABLE `log_kematian` (
  `id` int(11) NOT NULL,
  `user_id` int(11) DEFAULT NULL,
  `tanggal` date DEFAULT NULL,
  `nama_domba` varchar(100) DEFAULT NULL,
  `penyebab` varchar(100) DEFAULT NULL,
  `keterangan` text DEFAULT NULL,
  `foto` varchar(255) DEFAULT NULL,
  `created_at` timestamp NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- --------------------------------------------------------

--
-- Table structure for table `log_kerja`
--

CREATE TABLE `log_kerja` (
  `id` int(11) NOT NULL,
  `user_id` int(11) DEFAULT NULL,
  `tanggal` date DEFAULT NULL,
  `lokasi_kandang` enum('Barat','Timur') DEFAULT NULL,
  `buat_pakan` tinyint(1) DEFAULT 0,
  `foto_buat_pakan` varchar(255) DEFAULT NULL,
  `beri_pakan` tinyint(1) DEFAULT 0,
  `foto_beri_pakan` varchar(255) DEFAULT NULL,
  `sapu_kandang` tinyint(1) DEFAULT 0,
  `foto_sapu_kandang` varchar(255) DEFAULT NULL,
  `cukur_domba` int(11) DEFAULT 0,
  `foto_cukur` varchar(255) DEFAULT NULL,
  `disinfektan` tinyint(1) DEFAULT 0,
  `foto_disinfektan` varchar(255) DEFAULT NULL,
  `bersih_tandon` tinyint(1) DEFAULT 0,
  `foto_bersih_tandon` varchar(255) DEFAULT NULL,
  `cek_garam` tinyint(1) DEFAULT 0,
  `foto_cek_garam` varchar(255) DEFAULT NULL,
  `catatan` text DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- --------------------------------------------------------

--
-- Table structure for table `log_populasi`
--

CREATE TABLE `log_populasi` (
  `id` int(11) NOT NULL,
  `id_domba` int(11) DEFAULT NULL,
  `tipe_mutasi` enum('Masuk','Keluar') DEFAULT NULL,
  `alasan` enum('Pembelian','Kelahiran','Penjualan','Kematian','Lainnya') DEFAULT NULL,
  `tanggal` date DEFAULT NULL,
  `keterangan` text DEFAULT NULL,
  `foto_bukti` varchar(255) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Dumping data for table `log_populasi`
--

INSERT INTO `log_populasi` (`id`, `id_domba`, `tipe_mutasi`, `alasan`, `tanggal`, `keterangan`, `foto_bukti`) VALUES
(3, 11, 'Masuk', 'Pembelian', '2026-02-20', '', 'masuk_dasf_2026-02-20.jpeg'),
(4, 11, 'Keluar', 'Kematian', '2026-02-20', 'masuk angin', 'keluar_11_2026-02-20.jpeg');

-- --------------------------------------------------------

--
-- Table structure for table `log_populasi_masuk`
--

CREATE TABLE `log_populasi_masuk` (
  `id` int(11) NOT NULL,
  `user_id` int(11) DEFAULT NULL,
  `tanggal` date DEFAULT NULL,
  `jenis` varchar(100) DEFAULT NULL,
  `jumlah` int(11) DEFAULT 1,
  `asal` varchar(255) DEFAULT NULL,
  `keterangan` text DEFAULT NULL,
  `created_at` timestamp NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- --------------------------------------------------------

--
-- Table structure for table `obat`
--

CREATE TABLE `obat` (
  `id` int(11) NOT NULL,
  `nama_obat` varchar(100) DEFAULT NULL,
  `brand` varchar(100) DEFAULT NULL,
  `fungsi` text DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- --------------------------------------------------------

--
-- Table structure for table `pembelian`
--

CREATE TABLE `pembelian` (
  `id` int(11) NOT NULL,
  `no_nota` varchar(50) DEFAULT NULL,
  `nama_penjual` varchar(100) DEFAULT NULL,
  `keterangan_domba` text DEFAULT NULL,
  `jumlah` int(11) DEFAULT NULL,
  `total_harga` decimal(15,2) DEFAULT NULL,
  `terbayar` decimal(15,2) DEFAULT 0.00,
  `sisa_hutang` decimal(15,2) DEFAULT 0.00,
  `tanggal` date DEFAULT NULL,
  `no_hp` varchar(20) DEFAULT NULL,
  `catatan` text DEFAULT NULL,
  `harga_per_ekor` decimal(15,2) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Dumping data for table `pembelian`
--

INSERT INTO `pembelian` (`id`, `no_nota`, `nama_penjual`, `keterangan_domba`, `jumlah`, `total_harga`, `terbayar`, `sisa_hutang`, `tanggal`, `no_hp`, `catatan`, `harga_per_ekor`) VALUES
(1, 'BL-20260220-001', 'kaim', 'fasfasf (1x Rp 3,000,000) | fasfasf (1x Rp 5,000,000)', 2, 8000000.00, 8000000.00, 0.00, '2026-02-20', '', '', 4000000.00),
(2, 'BL-20260221-002', 'Pak Maidi', 'Jasa Koloni dengan FB Dorper (3x Rp 400,000)', 3, 1200000.00, 0.00, 1200000.00, '2026-02-21', '081232683691', '', 400000.00);

-- --------------------------------------------------------

--
-- Table structure for table `penjualan`
--

CREATE TABLE `penjualan` (
  `id` int(11) NOT NULL,
  `no_jual` varchar(50) DEFAULT NULL,
  `pembeli` varchar(100) DEFAULT NULL,
  `jenis_domba` varchar(100) DEFAULT NULL,
  `keterangan` text DEFAULT NULL,
  `jumlah` int(11) DEFAULT NULL,
  `total_harga` decimal(15,2) DEFAULT NULL,
  `terbayar` decimal(15,2) DEFAULT NULL,
  `sisa_tagihan` decimal(15,2) DEFAULT NULL,
  `tanggal` date DEFAULT NULL,
  `catatan_admin` text DEFAULT NULL,
  `no_struk` varchar(50) DEFAULT NULL,
  `no_hp` varchar(20) DEFAULT NULL,
  `catatan` text DEFAULT NULL,
  `harga_per_ekor` decimal(15,2) DEFAULT NULL,
  `keterangan_domba` text DEFAULT NULL,
  `nama_pembeli` varchar(100) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Dumping data for table `penjualan`
--

INSERT INTO `penjualan` (`id`, `no_jual`, `pembeli`, `jenis_domba`, `keterangan`, `jumlah`, `total_harga`, `terbayar`, `sisa_tagihan`, `tanggal`, `catatan_admin`, `no_struk`, `no_hp`, `catatan`, `harga_per_ekor`, `keterangan_domba`, `nama_pembeli`) VALUES
(5, NULL, NULL, NULL, NULL, 2, 3920000.00, 3920000.00, 0.00, '2026-02-19', NULL, 'JL-20260219-001', '', '', 1960000.00, 'Domba 1 ekor jantan bobot 27 kg (1x Rp 2,160,000) | Domba 1 ekor betina bobot 22 kg (1x Rp 1,760,000)', 'Pak Maidi'),
(7, NULL, NULL, NULL, NULL, 2, 3920000.00, 3920000.00, 0.00, '2026-02-20', NULL, 'JL-20260220-001', '', '', 1960000.00, 'Domba jantan 27kg (1x Rp 2,160,000) | Domba betina 22kg (1x Rp 1,760,000)', 'Pak maidi');

-- --------------------------------------------------------

--
-- Table structure for table `referensi_medis`
--

CREATE TABLE `referensi_medis` (
  `id` int(11) NOT NULL,
  `gejala` text DEFAULT NULL,
  `diagnosa_prediksi` varchar(100) DEFAULT NULL,
  `kategori_obat` varchar(100) DEFAULT NULL,
  `nama_obat_rekomendasi` varchar(100) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Dumping data for table `referensi_medis`
--

INSERT INTO `referensi_medis` (`id`, `gejala`, `diagnosa_prediksi`, `kategori_obat`, `nama_obat_rekomendasi`) VALUES
(1, 'Lemas, kurang tenaga, lesu setelah melahirkan', 'Pemulihan Energi', 'ATP', 'BIO ENERGY'),
(2, 'Luka terbuka, infeksi bakteri, radang', 'Infeksi', 'ANTIBIOTIK', 'NOVA TETRA'),
(3, 'Perut kiri membesar, dipukul bunyi dung, sesak napas', 'Bloat (Kembung)', 'OBAT KEMBUNG', 'PLANTACID'),
(4, 'Kaki pincang, terkilir, salah urat, bengkak ringan', 'Cedera Otot', 'KECEKLUK', 'SALON PAS'),
(5, 'Daya tahan tubuh rendah, pucat, kurang vitamin', 'Defisiensi Vitamin', 'AD3E', 'MULTIVITAMINS'),
(6, 'Gangguan syaraf, pertumbuhan terhambat, kaku', 'Nutrisi Saraf', 'B KOMPLEK', 'B PLEX'),
(7, 'Kulit gatal, bulu rontok/gudig, cacingan, kurus', 'Parasit', 'OBAT CACING', 'INVERMECTIN'),
(8, 'Mencret, kotoran cair, infeksi usus', 'Diare / Scours', 'PENCERNAAN', 'COLIBACT'),
(9, 'Mata merah, berair, bengkak, katarak ringan', 'Infeksi Mata', 'OBAT MATA', 'ERLAMECTIN'),
(10, 'Pencernaan tidak stabil setelah pergantian pakan', 'Optimasi Lambung', 'PREBIOTIK', 'PREBIOTIK');

-- --------------------------------------------------------

--
-- Table structure for table `rekam_medis`
--

CREATE TABLE `rekam_medis` (
  `id_medis` int(11) NOT NULL,
  `id_domba` int(11) DEFAULT NULL,
  `tanggal_periksa` date DEFAULT NULL,
  `diagnosa` text DEFAULT NULL,
  `obat` varchar(255) DEFAULT NULL,
  `catatan` text DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Dumping data for table `rekam_medis`
--

INSERT INTO `rekam_medis` (`id_medis`, `id_domba`, `tanggal_periksa`, `diagnosa`, `obat`, `catatan`) VALUES
(3, 5, '2026-02-15', 'kurang nafsu makan', 'b-compleks', 'lemas'),
(4, 5, '2026-02-16', 'kembung', 'gusanex', 'kebanyakan minum'),
(5, 5, '2026-02-20', 'dasd', 'dasdas', '');

-- --------------------------------------------------------

--
-- Table structure for table `sop`
--

CREATE TABLE `sop` (
  `id` int(11) NOT NULL,
  `kegiatan` varchar(100) NOT NULL,
  `waktu` varchar(50) DEFAULT NULL,
  `takaran` varchar(255) NOT NULL,
  `instruksi` text DEFAULT NULL,
  `updated_at` timestamp NOT NULL DEFAULT current_timestamp() ON UPDATE current_timestamp(),
  `penanggung_jawab` varchar(50) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Dumping data for table `sop`
--

INSERT INTO `sop` (`id`, `kegiatan`, `waktu`, `takaran`, `instruksi`, `updated_at`, `penanggung_jawab`) VALUES
(28, '06.30: Kasih Pakan', NULL, '-', 'Memberi pakan pagi dan pindah pejantan.', '2026-02-15 12:38:29', 'Andik'),
(29, '07.30: Kebersihan & Niple', NULL, '-', 'Sapu kandang, bersihkan niple, observasi domba kurang nafsu makan.', '2026-02-15 12:38:29', 'Andik'),
(30, '08.30: Persiapan Ngraduk', NULL, '-', 'Persiapan pencampuran pakan rutin.', '2026-02-15 12:38:29', 'Andik'),
(31, '09.00: Ngraduk / Mandi', NULL, '-', 'Proses mixing pakan (Minggu: Mandikan domba masuk sendiri).', '2026-02-15 12:38:29', 'Andik'),
(32, '13.00: Perawatan Teknis', NULL, '-', 'Ear tag, suntik, atau perawatan lainnya (jika tidak ada jadwal cukur).', '2026-02-15 12:38:29', 'Andik'),
(33, '15.00: Makan Sore', NULL, '-', 'Memberi makan sore dan cek kondisi domba saat makan.', '2026-02-15 12:38:29', 'Andik'),
(34, '06.30: Memberi Pakan', NULL, '-', 'Memberi pakan pagi dan pindah pejantan.', '2026-02-15 12:38:29', 'Fajar'),
(35, '07.30: Cek Kondisi & Niple', NULL, '-', 'Sapu kandang, cek niple, observasi kesehatan domba.', '2026-02-15 12:38:29', 'Fajar'),
(36, '09.00: Nyerok Srintil', NULL, '-', 'Pembersihan kotoran di bawah Kandang B dan C.', '2026-02-15 12:38:29', 'Fajar'),
(37, '10.00: Ngraduk Pakan', NULL, '-', 'Membantu ngraduk (Jumat: Memandikan domba).', '2026-02-15 12:38:29', 'Fajar'),
(38, '14.30: Distribusi Pakan', NULL, '-', 'Menyiapkan pakan di koridor Kandang B dan C.', '2026-02-15 12:38:29', 'Fajar'),
(39, '15.00: Makan Sore', NULL, '-', 'Pemberian pakan sore dan observasi akhir.', '2026-02-15 12:38:29', 'Fajar'),
(40, 'Kesehatan Mingguan', NULL, '2 Botol Nucleus', 'Campurkan probiotik Nucleus ke tandon setiap pengisian.', '2026-02-15 12:38:29', 'Semua'),
(41, 'pakan sore', NULL, '14.30 WIB/ 2 KARUNG', 'AMAN DAH', '2026-02-16 13:36:48', 'Andik');

-- --------------------------------------------------------

--
-- Table structure for table `stok_pakan`
--

CREATE TABLE `stok_pakan` (
  `id` int(11) NOT NULL,
  `nama_bahan` varchar(100) DEFAULT NULL,
  `jenis_mutasi` enum('Masuk','Keluar') DEFAULT NULL,
  `jumlah` decimal(10,2) DEFAULT NULL,
  `satuan` varchar(20) DEFAULT 'Kg',
  `tanggal` date DEFAULT NULL,
  `keterangan` text DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- --------------------------------------------------------

--
-- Table structure for table `users`
--

CREATE TABLE `users` (
  `id` int(11) NOT NULL,
  `username` varchar(50) NOT NULL,
  `password` varchar(255) NOT NULL,
  `role` enum('admin','user') DEFAULT 'user'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Dumping data for table `users`
--

INSERT INTO `users` (`id`, `username`, `password`, `role`) VALUES
(1, 'admin', 'scrypt:32768:8:1$GcUpBiwey6wbN5v2$53114467a3c3aae939f258e09dc460a75130893e09399aded09807be82a51138f7f34aafe1e877e46ed900b42137980367c8ef655988c709b518ea8a83e52144', 'admin'),
(2, 'ucok', 'scrypt:32768:8:1$d0xQla9FpyKh1Piy$7ea1a6005f17eedc17bd667c03ff3f2ab5864d5354e6e5e2b9ad9e8152c7a6fc4c036ccda1d2872eb2bcbf5f747524495c4d4fc928176e14062af38d425af8ff', 'user'),
(3, 'dzul', 'scrypt:32768:8:1$31cVx9kBBVPQY1tD$ea7c2c22a7e6b386c5872fed2bbec28474598c330d5d9e41a15e0de8f64c30ee28b46985aae8961ff49a1019e10c9bae489b6b4d9e83fc22b9b72e7bba5da98d', 'user'),
(4, 'jamil', 'scrypt:32768:8:1$7s8evxH8MckZjzwa$18934049cd7663af01c448be3160403b298860f2e70a7d35adf57e1b08f2740aab53a0359e4ae463fa8999d4d6a279bc6eeb0e31c3f88c5935d34fb8586654a0', 'user'),
(6, 'ADM', 'scrypt:32768:8:1$caLBgYvJFgaxmeJh$f85af17c44d96bc37b696b39585f42ccf0f047f46b0211c35b63751b85c61be023c05839b832d9aa84efaef67dca6294ff6d42909321dcecdde4eeff74bfeb37', '');

--
-- Indexes for dumped tables
--

--
-- Indexes for table `domba`
--
ALTER TABLE `domba`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `ear_tag_id` (`ear_tag_id`);

--
-- Indexes for table `keuangan`
--
ALTER TABLE `keuangan`
  ADD PRIMARY KEY (`id_transaksi`),
  ADD UNIQUE KEY `no_invoice` (`no_invoice`);

--
-- Indexes for table `keuangan_invoice`
--
ALTER TABLE `keuangan_invoice`
  ADD PRIMARY KEY (`id`);

--
-- Indexes for table `keuangan_kas`
--
ALTER TABLE `keuangan_kas`
  ADD PRIMARY KEY (`id`);

--
-- Indexes for table `laporan_harian`
--
ALTER TABLE `laporan_harian`
  ADD PRIMARY KEY (`id`),
  ADD KEY `sop_id` (`sop_id`);

--
-- Indexes for table `laporan_tugas`
--
ALTER TABLE `laporan_tugas`
  ADD PRIMARY KEY (`id`),
  ADD KEY `id_karyawan` (`id_karyawan`);

--
-- Indexes for table `log_kematian`
--
ALTER TABLE `log_kematian`
  ADD PRIMARY KEY (`id`);

--
-- Indexes for table `log_kerja`
--
ALTER TABLE `log_kerja`
  ADD PRIMARY KEY (`id`),
  ADD KEY `user_id` (`user_id`);

--
-- Indexes for table `log_populasi`
--
ALTER TABLE `log_populasi`
  ADD PRIMARY KEY (`id`);

--
-- Indexes for table `log_populasi_masuk`
--
ALTER TABLE `log_populasi_masuk`
  ADD PRIMARY KEY (`id`);

--
-- Indexes for table `obat`
--
ALTER TABLE `obat`
  ADD PRIMARY KEY (`id`);

--
-- Indexes for table `pembelian`
--
ALTER TABLE `pembelian`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `no_nota` (`no_nota`);

--
-- Indexes for table `penjualan`
--
ALTER TABLE `penjualan`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `no_jual` (`no_jual`),
  ADD UNIQUE KEY `no_struk` (`no_struk`);

--
-- Indexes for table `referensi_medis`
--
ALTER TABLE `referensi_medis`
  ADD PRIMARY KEY (`id`);

--
-- Indexes for table `rekam_medis`
--
ALTER TABLE `rekam_medis`
  ADD PRIMARY KEY (`id_medis`),
  ADD KEY `id_domba` (`id_domba`);

--
-- Indexes for table `sop`
--
ALTER TABLE `sop`
  ADD PRIMARY KEY (`id`);

--
-- Indexes for table `stok_pakan`
--
ALTER TABLE `stok_pakan`
  ADD PRIMARY KEY (`id`);

--
-- Indexes for table `users`
--
ALTER TABLE `users`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `username` (`username`);

--
-- AUTO_INCREMENT for dumped tables
--

--
-- AUTO_INCREMENT for table `domba`
--
ALTER TABLE `domba`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=12;

--
-- AUTO_INCREMENT for table `keuangan`
--
ALTER TABLE `keuangan`
  MODIFY `id_transaksi` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=14;

--
-- AUTO_INCREMENT for table `keuangan_invoice`
--
ALTER TABLE `keuangan_invoice`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT for table `keuangan_kas`
--
ALTER TABLE `keuangan_kas`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=4;

--
-- AUTO_INCREMENT for table `laporan_harian`
--
ALTER TABLE `laporan_harian`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT for table `laporan_tugas`
--
ALTER TABLE `laporan_tugas`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT for table `log_kematian`
--
ALTER TABLE `log_kematian`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT for table `log_kerja`
--
ALTER TABLE `log_kerja`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=13;

--
-- AUTO_INCREMENT for table `log_populasi`
--
ALTER TABLE `log_populasi`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=5;

--
-- AUTO_INCREMENT for table `log_populasi_masuk`
--
ALTER TABLE `log_populasi_masuk`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT for table `obat`
--
ALTER TABLE `obat`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT for table `pembelian`
--
ALTER TABLE `pembelian`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=3;

--
-- AUTO_INCREMENT for table `penjualan`
--
ALTER TABLE `penjualan`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=8;

--
-- AUTO_INCREMENT for table `referensi_medis`
--
ALTER TABLE `referensi_medis`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=11;

--
-- AUTO_INCREMENT for table `rekam_medis`
--
ALTER TABLE `rekam_medis`
  MODIFY `id_medis` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=6;

--
-- AUTO_INCREMENT for table `sop`
--
ALTER TABLE `sop`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=42;

--
-- AUTO_INCREMENT for table `stok_pakan`
--
ALTER TABLE `stok_pakan`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT for table `users`
--
ALTER TABLE `users`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=7;

--
-- Constraints for dumped tables
--

--
-- Constraints for table `laporan_harian`
--
ALTER TABLE `laporan_harian`
  ADD CONSTRAINT `laporan_harian_ibfk_1` FOREIGN KEY (`sop_id`) REFERENCES `sop` (`id`);

--
-- Constraints for table `laporan_tugas`
--
ALTER TABLE `laporan_tugas`
  ADD CONSTRAINT `laporan_tugas_ibfk_1` FOREIGN KEY (`id_karyawan`) REFERENCES `users` (`id`);

--
-- Constraints for table `log_kerja`
--
ALTER TABLE `log_kerja`
  ADD CONSTRAINT `log_kerja_ibfk_1` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`);

--
-- Constraints for table `rekam_medis`
--
ALTER TABLE `rekam_medis`
  ADD CONSTRAINT `rekam_medis_ibfk_1` FOREIGN KEY (`id_domba`) REFERENCES `domba` (`id`) ON DELETE CASCADE;
COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
