/*M!999999\- enable the sandbox mode */ 
-- MariaDB dump 10.19  Distrib 10.11.14-MariaDB, for debian-linux-gnu (x86_64)
--
-- Host: localhost    Database: dombastis
-- ------------------------------------------------------
-- Server version	10.11.14-MariaDB-0+deb12u2

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

--
-- Table structure for table `domba`
--

DROP TABLE IF EXISTS `domba`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `domba` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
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
  `kandang` varchar(50) DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `ear_tag_id` (`ear_tag_id`)
) ENGINE=InnoDB AUTO_INCREMENT=12 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `domba`
--

LOCK TABLES `domba` WRITE;
/*!40000 ALTER TABLE `domba` DISABLE KEYS */;
/*!40000 ALTER TABLE `domba` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `keuangan`
--

DROP TABLE IF EXISTS `keuangan`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `keuangan` (
  `id_transaksi` int(11) NOT NULL AUTO_INCREMENT,
  `no_invoice` varchar(50) DEFAULT NULL,
  `pelanggan` varchar(100) DEFAULT NULL,
  `produk` text DEFAULT NULL,
  `jumlah` int(11) DEFAULT NULL,
  `total_harga` decimal(15,2) DEFAULT NULL,
  `terbayar` decimal(15,2) DEFAULT NULL,
  `sisa_tagihan` decimal(15,2) DEFAULT NULL,
  `tanggal` date DEFAULT NULL,
  `keterangan` text DEFAULT NULL,
  `items_json` longtext DEFAULT NULL,
  PRIMARY KEY (`id_transaksi`),
  UNIQUE KEY `no_invoice` (`no_invoice`)
) ENGINE=InnoDB AUTO_INCREMENT=14 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `keuangan`
--

LOCK TABLES `keuangan` WRITE;
/*!40000 ALTER TABLE `keuangan` DISABLE KEYS */;
/*!40000 ALTER TABLE `keuangan` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `keuangan_invoice`
--

DROP TABLE IF EXISTS `keuangan_invoice`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `keuangan_invoice` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `tanggal` date NOT NULL,
  `nama` varchar(150) NOT NULL,
  `keterangan` text DEFAULT NULL,
  `total` decimal(15,2) NOT NULL DEFAULT 0.00,
  `status` enum('Belum Dibayar','Sudah Dibayar') NOT NULL DEFAULT 'Belum Dibayar',
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `keuangan_invoice`
--

LOCK TABLES `keuangan_invoice` WRITE;
/*!40000 ALTER TABLE `keuangan_invoice` DISABLE KEYS */;
/*!40000 ALTER TABLE `keuangan_invoice` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `keuangan_kas`
--

DROP TABLE IF EXISTS `keuangan_kas`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `keuangan_kas` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `deskripsi` varchar(255) DEFAULT NULL,
  `tipe` enum('Masuk','Keluar') DEFAULT NULL,
  `kategori` varchar(100) DEFAULT NULL,
  `tanggal` date DEFAULT NULL,
  `nominal` decimal(15,2) DEFAULT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=4 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `keuangan_kas`
--

LOCK TABLES `keuangan_kas` WRITE;
/*!40000 ALTER TABLE `keuangan_kas` DISABLE KEYS */;
/*!40000 ALTER TABLE `keuangan_kas` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `laporan_harian`
--

DROP TABLE IF EXISTS `laporan_harian`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `laporan_harian` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `sop_id` int(11) DEFAULT NULL,
  `nama_karyawan` varchar(50) DEFAULT NULL,
  `tanggal` date DEFAULT NULL,
  `jam_selesai` time DEFAULT NULL,
  `status` enum('Selesai','Pending') DEFAULT 'Selesai',
  PRIMARY KEY (`id`),
  KEY `sop_id` (`sop_id`),
  CONSTRAINT `laporan_harian_ibfk_1` FOREIGN KEY (`sop_id`) REFERENCES `sop` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `laporan_harian`
--

LOCK TABLES `laporan_harian` WRITE;
/*!40000 ALTER TABLE `laporan_harian` DISABLE KEYS */;
/*!40000 ALTER TABLE `laporan_harian` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `laporan_tugas`
--

DROP TABLE IF EXISTS `laporan_tugas`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `laporan_tugas` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `id_karyawan` int(11) DEFAULT NULL,
  `nama_tugas` varchar(255) DEFAULT NULL,
  `status` varchar(50) DEFAULT NULL,
  `tanggal` datetime DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  KEY `id_karyawan` (`id_karyawan`),
  CONSTRAINT `laporan_tugas_ibfk_1` FOREIGN KEY (`id_karyawan`) REFERENCES `users` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `laporan_tugas`
--

LOCK TABLES `laporan_tugas` WRITE;
/*!40000 ALTER TABLE `laporan_tugas` DISABLE KEYS */;
/*!40000 ALTER TABLE `laporan_tugas` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `log_kematian`
--

DROP TABLE IF EXISTS `log_kematian`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `log_kematian` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `user_id` int(11) DEFAULT NULL,
  `tanggal` date DEFAULT NULL,
  `nama_domba` varchar(100) DEFAULT NULL,
  `penyebab` varchar(100) DEFAULT NULL,
  `keterangan` text DEFAULT NULL,
  `foto` varchar(255) DEFAULT NULL,
  `created_at` timestamp NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `log_kematian`
--

LOCK TABLES `log_kematian` WRITE;
/*!40000 ALTER TABLE `log_kematian` DISABLE KEYS */;
/*!40000 ALTER TABLE `log_kematian` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `log_kerja`
--

DROP TABLE IF EXISTS `log_kerja`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `log_kerja` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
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
  `catatan` text DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `user_id` (`user_id`),
  CONSTRAINT `log_kerja_ibfk_1` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=14 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `log_kerja`
--

LOCK TABLES `log_kerja` WRITE;
/*!40000 ALTER TABLE `log_kerja` DISABLE KEYS */;
/*!40000 ALTER TABLE `log_kerja` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `log_populasi`
--

DROP TABLE IF EXISTS `log_populasi`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `log_populasi` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `id_domba` int(11) DEFAULT NULL,
  `tipe_mutasi` enum('Masuk','Keluar') DEFAULT NULL,
  `alasan` enum('Pembelian','Kelahiran','Penjualan','Kematian','Lainnya') DEFAULT NULL,
  `tanggal` date DEFAULT NULL,
  `keterangan` text DEFAULT NULL,
  `foto_bukti` varchar(255) DEFAULT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `log_populasi`
--

LOCK TABLES `log_populasi` WRITE;
/*!40000 ALTER TABLE `log_populasi` DISABLE KEYS */;
/*!40000 ALTER TABLE `log_populasi` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `log_populasi_masuk`
--

DROP TABLE IF EXISTS `log_populasi_masuk`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `log_populasi_masuk` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `user_id` int(11) DEFAULT NULL,
  `tanggal` date DEFAULT NULL,
  `jenis` varchar(100) DEFAULT NULL,
  `jumlah` int(11) DEFAULT 1,
  `asal` varchar(255) DEFAULT NULL,
  `keterangan` text DEFAULT NULL,
  `created_at` timestamp NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `log_populasi_masuk`
--

LOCK TABLES `log_populasi_masuk` WRITE;
/*!40000 ALTER TABLE `log_populasi_masuk` DISABLE KEYS */;
/*!40000 ALTER TABLE `log_populasi_masuk` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `obat`
--

DROP TABLE IF EXISTS `obat`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `obat` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `nama_obat` varchar(100) DEFAULT NULL,
  `brand` varchar(100) DEFAULT NULL,
  `fungsi` text DEFAULT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `obat`
--

LOCK TABLES `obat` WRITE;
/*!40000 ALTER TABLE `obat` DISABLE KEYS */;
/*!40000 ALTER TABLE `obat` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `pembelian`
--

DROP TABLE IF EXISTS `pembelian`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `pembelian` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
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
  `harga_per_ekor` decimal(15,2) DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `no_nota` (`no_nota`)
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `pembelian`
--

LOCK TABLES `pembelian` WRITE;
/*!40000 ALTER TABLE `pembelian` DISABLE KEYS */;
INSERT INTO `pembelian` VALUES
(3,'BL-20260223-001','Pak Maidi','Domba jantan 27 kg  (panenan) (1x Rp 2,160,000) | Domba Betina 22 kg (panenan) (1x Rp 1,760,000)',2,3920000.00,3920000.00,0.00,'2026-02-19','+62 812-3268-3691','',1960000.00),
(4,'BL-20260223-002','Bumdes Desa Pengkol Ngawi','Domba jantan 19,2 kg  (panenan) (1x Rp 1,248,000) | Domba jantan 15,4 kg  (panenan) (1x Rp 1,001,000) | Domba jantan 16,2 kg  (panenan) (1x Rp 1,053,000) | Domba jantan 14,2 kg  (panenan) (1x Rp 923,000) | Domba jantan 15,8 kg  (panenan) (1x Rp 1,027,000)',5,5252000.00,5252000.00,0.00,'2026-02-22','','',1050400.00);
/*!40000 ALTER TABLE `pembelian` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `penjualan`
--

DROP TABLE IF EXISTS `penjualan`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `penjualan` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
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
  `nama_pembeli` varchar(100) DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `no_jual` (`no_jual`),
  UNIQUE KEY `no_struk` (`no_struk`)
) ENGINE=InnoDB AUTO_INCREMENT=10 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `penjualan`
--

LOCK TABLES `penjualan` WRITE;
/*!40000 ALTER TABLE `penjualan` DISABLE KEYS */;
INSERT INTO `penjualan` VALUES
(8,NULL,NULL,NULL,NULL,36,4275000.00,0.00,4275000.00,'2026-02-22',NULL,'JL-20260223-001','','',118750.00,'Pakan complete (35x Rp 105,000) | Pengiriman (1x Rp 600,000)','Bumdes Pengkol'),
(9,NULL,NULL,NULL,NULL,1,2000000.00,2000000.00,0.00,'2026-03-02',NULL,'JL-20260302-001','','',2000000.00,'Sewa Pejantan (1x Rp 2,000,000)','Bumdes Pengkol');
/*!40000 ALTER TABLE `penjualan` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `referensi_medis`
--

DROP TABLE IF EXISTS `referensi_medis`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `referensi_medis` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `gejala` text DEFAULT NULL,
  `diagnosa_prediksi` varchar(100) DEFAULT NULL,
  `kategori_obat` varchar(100) DEFAULT NULL,
  `nama_obat_rekomendasi` varchar(100) DEFAULT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=11 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `referensi_medis`
--

LOCK TABLES `referensi_medis` WRITE;
/*!40000 ALTER TABLE `referensi_medis` DISABLE KEYS */;
INSERT INTO `referensi_medis` VALUES
(1,'Lemas, kurang tenaga, lesu setelah melahirkan','Pemulihan Energi','ATP','BIO ENERGY'),
(2,'Luka terbuka, infeksi bakteri, radang','Infeksi','ANTIBIOTIK','NOVA TETRA'),
(3,'Perut kiri membesar, dipukul bunyi dung, sesak napas','Bloat (Kembung)','OBAT KEMBUNG','PLANTACID'),
(4,'Kaki pincang, terkilir, salah urat, bengkak ringan','Cedera Otot','KECEKLUK','SALON PAS'),
(5,'Daya tahan tubuh rendah, pucat, kurang vitamin','Defisiensi Vitamin','AD3E','MULTIVITAMINS'),
(6,'Gangguan syaraf, pertumbuhan terhambat, kaku','Nutrisi Saraf','B KOMPLEK','B PLEX'),
(7,'Kulit gatal, bulu rontok/gudig, cacingan, kurus','Parasit','OBAT CACING','INVERMECTIN'),
(8,'Mencret, kotoran cair, infeksi usus','Diare / Scours','PENCERNAAN','COLIBACT'),
(9,'Mata merah, berair, bengkak, katarak ringan','Infeksi Mata','OBAT MATA','ERLAMECTIN'),
(10,'Pencernaan tidak stabil setelah pergantian pakan','Optimasi Lambung','PREBIOTIK','PREBIOTIK');
/*!40000 ALTER TABLE `referensi_medis` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `rekam_medis`
--

DROP TABLE IF EXISTS `rekam_medis`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `rekam_medis` (
  `id_medis` int(11) NOT NULL AUTO_INCREMENT,
  `id_domba` int(11) DEFAULT NULL,
  `tanggal_periksa` date DEFAULT NULL,
  `diagnosa` text DEFAULT NULL,
  `obat` varchar(255) DEFAULT NULL,
  `catatan` text DEFAULT NULL,
  PRIMARY KEY (`id_medis`),
  KEY `id_domba` (`id_domba`),
  CONSTRAINT `rekam_medis_ibfk_1` FOREIGN KEY (`id_domba`) REFERENCES `domba` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=6 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `rekam_medis`
--

LOCK TABLES `rekam_medis` WRITE;
/*!40000 ALTER TABLE `rekam_medis` DISABLE KEYS */;
/*!40000 ALTER TABLE `rekam_medis` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `sop`
--

DROP TABLE IF EXISTS `sop`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `sop` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `kegiatan` varchar(100) NOT NULL,
  `waktu` varchar(50) DEFAULT NULL,
  `takaran` varchar(255) NOT NULL,
  `instruksi` text DEFAULT NULL,
  `updated_at` timestamp NOT NULL DEFAULT current_timestamp() ON UPDATE current_timestamp(),
  `penanggung_jawab` varchar(50) DEFAULT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=42 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `sop`
--

LOCK TABLES `sop` WRITE;
/*!40000 ALTER TABLE `sop` DISABLE KEYS */;
INSERT INTO `sop` VALUES
(28,'06.30: Kasih Pakan',NULL,'-','Memberi pakan pagi dan pindah pejantan.','2026-02-15 12:38:29','Andik'),
(29,'07.30: Kebersihan & Niple',NULL,'-','Sapu kandang, bersihkan niple, observasi domba kurang nafsu makan.','2026-02-15 12:38:29','Andik'),
(30,'08.30: Persiapan Ngraduk',NULL,'-','Persiapan pencampuran pakan rutin.','2026-02-15 12:38:29','Andik'),
(31,'09.00: Ngraduk / Mandi',NULL,'-','Proses mixing pakan (Minggu: Mandikan domba masuk sendiri).','2026-02-15 12:38:29','Andik'),
(32,'13.00: Perawatan Teknis',NULL,'-','Ear tag, suntik, atau perawatan lainnya (jika tidak ada jadwal cukur).','2026-02-15 12:38:29','Andik'),
(33,'15.00: Makan Sore',NULL,'-','Memberi makan sore dan cek kondisi domba saat makan.','2026-02-15 12:38:29','Andik'),
(34,'06.30: Memberi Pakan',NULL,'-','Memberi pakan pagi dan pindah pejantan.','2026-02-15 12:38:29','Fajar'),
(35,'07.30: Cek Kondisi & Niple',NULL,'-','Sapu kandang, cek niple, observasi kesehatan domba.','2026-02-15 12:38:29','Fajar'),
(36,'09.00: Nyerok Srintil',NULL,'-','Pembersihan kotoran di bawah Kandang B dan C.','2026-02-15 12:38:29','Fajar'),
(37,'10.00: Ngraduk Pakan',NULL,'-','Membantu ngraduk (Jumat: Memandikan domba).','2026-02-15 12:38:29','Fajar'),
(38,'14.30: Distribusi Pakan',NULL,'-','Menyiapkan pakan di koridor Kandang B dan C.','2026-02-15 12:38:29','Fajar'),
(39,'15.00: Makan Sore',NULL,'-','Pemberian pakan sore dan observasi akhir.','2026-02-15 12:38:29','Fajar'),
(40,'Kesehatan Mingguan',NULL,'2 Botol Nucleus','Campurkan probiotik Nucleus ke tandon setiap pengisian.','2026-02-15 12:38:29','Semua'),
(41,'pakan sore',NULL,'14.30 WIB/ 2 KARUNG','AMAN DAH','2026-02-16 13:36:48','Andik');
/*!40000 ALTER TABLE `sop` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `stok_pakan`
--

DROP TABLE IF EXISTS `stok_pakan`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `stok_pakan` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `nama_bahan` varchar(100) DEFAULT NULL,
  `jenis_mutasi` enum('Masuk','Keluar') DEFAULT NULL,
  `jumlah` decimal(10,2) DEFAULT NULL,
  `satuan` varchar(20) DEFAULT 'Kg',
  `tanggal` date DEFAULT NULL,
  `keterangan` text DEFAULT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `stok_pakan`
--

LOCK TABLES `stok_pakan` WRITE;
/*!40000 ALTER TABLE `stok_pakan` DISABLE KEYS */;
/*!40000 ALTER TABLE `stok_pakan` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `users`
--

DROP TABLE IF EXISTS `users`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `users` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `username` varchar(50) NOT NULL,
  `password` varchar(255) NOT NULL,
  `role` enum('admin','user') DEFAULT 'user',
  PRIMARY KEY (`id`),
  UNIQUE KEY `username` (`username`)
) ENGINE=InnoDB AUTO_INCREMENT=8 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `users`
--

LOCK TABLES `users` WRITE;
/*!40000 ALTER TABLE `users` DISABLE KEYS */;
INSERT INTO `users` VALUES
(1,'admin','scrypt:32768:8:1$GcUpBiwey6wbN5v2$53114467a3c3aae939f258e09dc460a75130893e09399aded09807be82a51138f7f34aafe1e877e46ed900b42137980367c8ef655988c709b518ea8a83e52144','admin'),
(2,'ucok','scrypt:32768:8:1$d0xQla9FpyKh1Piy$7ea1a6005f17eedc17bd667c03ff3f2ab5864d5354e6e5e2b9ad9e8152c7a6fc4c036ccda1d2872eb2bcbf5f747524495c4d4fc928176e14062af38d425af8ff','user'),
(4,'jamil','scrypt:32768:8:1$7s8evxH8MckZjzwa$18934049cd7663af01c448be3160403b298860f2e70a7d35adf57e1b08f2740aab53a0359e4ae463fa8999d4d6a279bc6eeb0e31c3f88c5935d34fb8586654a0','user');
/*!40000 ALTER TABLE `users` ENABLE KEYS */;
UNLOCK TABLES;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2026-03-19  0:50:17
