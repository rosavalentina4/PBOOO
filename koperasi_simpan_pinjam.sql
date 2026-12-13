-- phpMyAdmin / Laragon SQL Dump
-- Database: `koperasi_simpan_pinjam`
-- Kompatibel dengan MySQL (5.7 / 8.0) & MariaDB (10.4+) di Laragon

SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
SET FOREIGN_KEY_CHECKS = 0;
START TRANSACTION;
SET time_zone = "+00:00";

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 COLLATE utf8mb4_general_ci */;

CREATE DATABASE IF NOT EXISTS `koperasi_simpan_pinjam`
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_general_ci;
USE `koperasi_simpan_pinjam`;

-- --------------------------------------------------------
-- Hapus view & tabel lama jika ada (aman untuk re-import)
-- --------------------------------------------------------
DROP VIEW IF EXISTS `v_riwayat_transaksi`;
DROP VIEW IF EXISTS `v_saldo_anggota`;
DROP VIEW IF EXISTS `v_status_pinjaman`;

DROP TABLE IF EXISTS `angsuran`;
DROP TABLE IF EXISTS `pinjaman`;
DROP TABLE IF EXISTS `pengajuan_pinjaman`;
DROP TABLE IF EXISTS `transaksi_simpanan`;
DROP TABLE IF EXISTS `parameter_simpanan`;
DROP TABLE IF EXISTS `anggota`;
DROP TABLE IF EXISTS `parameter_pinjaman`;
DROP TABLE IF EXISTS `users`;

-- --------------------------------------------------------
-- Table structure for table `users`
-- --------------------------------------------------------
CREATE TABLE `users` (
  `id_user` int(10) UNSIGNED NOT NULL AUTO_INCREMENT,
  `nama_lengkap` varchar(100) NOT NULL,
  `username` varchar(50) NOT NULL,
  `password` varchar(255) NOT NULL,
  `role` enum('admin','petugas','anggota') NOT NULL,
  `status` enum('aktif','nonaktif') NOT NULL DEFAULT 'aktif',
  `created_at` timestamp NOT NULL DEFAULT current_timestamp(),
  `updated_at` timestamp NOT NULL DEFAULT current_timestamp() ON UPDATE current_timestamp(),
  PRIMARY KEY (`id_user`),
  UNIQUE KEY `uq_users_username` (`username`),
  KEY `idx_users_role` (`role`,`status`)
) ENGINE=InnoDB AUTO_INCREMENT=8 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

INSERT INTO `users` (`id_user`, `nama_lengkap`, `username`, `password`, `role`, `status`, `created_at`, `updated_at`) VALUES
(1, 'Administrator', 'admin', '240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9', 'admin', 'aktif', '2026-12-03 08:49:10', '2026-12-03 08:49:10'),
(2, 'Petugas Koperasi', 'petugas1', '2dad904f71aa0dcf6ea1addaa084a5865ffe448e4d3f900668e1cc7e7b6153d7', 'petugas', 'aktif', '2026-12-03 08:49:10', '2026-12-03 08:49:10'),
(3, 'Budi Santoso', 'budi', '59a3b2e9de40b220ea27817ac85b2ac62c26473df75f7029611077b21bcf3ef9', 'anggota', 'aktif', '2026-12-03 08:49:10', '2026-12-03 08:49:10'),
(4, 'Siti Aminah', 'siti', '59a3b2e9de40b220ea27817ac85b2ac62c26473df75f7029611077b21bcf3ef9', 'anggota', 'aktif', '2026-12-03 08:49:10', '2026-12-03 08:49:10'),
(5, 'asep', 'cecep', '4e1950feb1938baf264c8e4bb8b349ebdd20eb3a14780934dea96abb785f33a7', 'admin', 'nonaktif', '2026-12-03 10:49:59', '2026-12-03 10:50:24'),
(6, 'asep', 'cecep55', '03ac674216f3e15c761ee1a5e255f067953623c8b388b4459e13f978d7c846f4', 'anggota', 'aktif', '2026-12-03 11:02:09', '2026-12-03 11:07:03'),
(7, 'uji', 'coba', '9af15b336e6a9619928537df30b2e6a2376569fcf9d7e773eccede65606529a0', 'anggota', 'aktif', '2026-12-03 13:07:25', '2026-12-03 13:08:42');

-- --------------------------------------------------------
-- Table structure for table `parameter_pinjaman`
-- --------------------------------------------------------
CREATE TABLE `parameter_pinjaman` (
  `id_parameter` int(10) UNSIGNED NOT NULL AUTO_INCREMENT,
  `nama_parameter` varchar(100) NOT NULL,
  `suku_bunga` decimal(5,2) NOT NULL,
  `tarif_denda` decimal(5,2) NOT NULL,
  `tenor_maks` tinyint(3) UNSIGNED NOT NULL,
  `status` enum('aktif','nonaktif') NOT NULL DEFAULT 'aktif',
  `keterangan` text DEFAULT NULL,
  PRIMARY KEY (`id_parameter`),
  UNIQUE KEY `uq_parameter_nama` (`nama_parameter`)
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

INSERT INTO `parameter_pinjaman` (`id_parameter`, `nama_parameter`, `suku_bunga`, `tarif_denda`, `tenor_maks`, `status`, `keterangan`) VALUES
(1, 'Pinjaman Reguler', 1.50, 0.50, 24, 'aktif', 'Pinjaman umum anggota'),
(2, 'Pinjaman Mikro / Usaha', 1.00, 0.50, 12, 'aktif', 'Modal usaha kecil'),
(3, 'Pinjaman Darurat', 2.00, 1.00, 6, 'aktif', 'Kebutuhan mendesak, tenor singkat');

-- --------------------------------------------------------
-- Table structure for table `anggota`
-- --------------------------------------------------------
CREATE TABLE `anggota` (
  `id_anggota` int(10) UNSIGNED NOT NULL AUTO_INCREMENT,
  `kode_anggota` varchar(12) NOT NULL DEFAULT '',
  `id_user` int(10) UNSIGNED NOT NULL,
  `nik` char(16) NOT NULL,
  `no_hp` varchar(20) NOT NULL,
  `alamat` text DEFAULT NULL,
  `tgl_bergabung` date NOT NULL,
  `status` enum('aktif','nonaktif') NOT NULL DEFAULT 'aktif',
  `created_at` timestamp NOT NULL DEFAULT current_timestamp(),
  `updated_at` timestamp NOT NULL DEFAULT current_timestamp() ON UPDATE current_timestamp(),
  PRIMARY KEY (`id_anggota`),
  UNIQUE KEY `uq_anggota_user` (`id_user`),
  UNIQUE KEY `uq_anggota_nik` (`nik`),
  KEY `idx_anggota_status` (`status`),
  CONSTRAINT `fk_anggota_user` FOREIGN KEY (`id_user`) REFERENCES `users` (`id_user`) ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

INSERT INTO `anggota` (`id_anggota`, `kode_anggota`, `id_user`, `nik`, `no_hp`, `alamat`, `tgl_bergabung`, `status`, `created_at`, `updated_at`) VALUES
(1, 'AGT-001', 3, '3201010101900001', '081234567890', 'Jl. Melati No. 5, Bogor', '2026-01-10', 'aktif', '2026-12-03 08:49:10', '2026-12-03 08:49:10'),
(2, 'AGT-002', 4, '3201010202920002', '081298765432', 'Jl. Mawar No. 12, Bogor', '2026-02-03', 'aktif', '2026-12-03 08:49:10', '2026-12-03 08:49:10'),
(3, 'AGT-003', 6, '1234567891089078', '08080808', 'semen', '2026-12-03', 'aktif', '2026-12-03 11:02:09', '2026-12-03 11:02:24'),
(4, 'AGT-004', 7, '0987654321234567', '0856791273', 'rahasia', '2026-12-03', 'aktif', '2026-12-03 13:07:25', '2026-12-03 13:07:47');

-- --------------------------------------------------------
-- Table structure for table `pengajuan_pinjaman`
-- --------------------------------------------------------
CREATE TABLE `pengajuan_pinjaman` (
  `id_pengajuan` int(10) UNSIGNED NOT NULL AUTO_INCREMENT,
  `kode_pengajuan` varchar(12) NOT NULL DEFAULT '',
  `id_anggota` int(10) UNSIGNED NOT NULL,
  `id_parameter` int(10) UNSIGNED NOT NULL,
  `tanggal_pengajuan` date NOT NULL,
  `jumlah` decimal(15,2) NOT NULL,
  `tenor` tinyint(3) UNSIGNED NOT NULL,
  `suku_bunga` decimal(5,2) NOT NULL,
  `est_angsuran` decimal(15,2) NOT NULL,
  `est_total_kembali` decimal(15,2) NOT NULL,
  `keperluan` text NOT NULL,
  `status` enum('menunggu','disetujui','ditolak','dibatalkan') NOT NULL DEFAULT 'menunggu',
  `id_petugas` int(10) UNSIGNED DEFAULT NULL,
  `tanggal_verifikasi` date DEFAULT NULL,
  `tanggal_mulai_angsuran` date DEFAULT NULL,
  `catatan_petugas` text DEFAULT NULL,
  `alasan_batal` text DEFAULT NULL,
  `created_at` timestamp NOT NULL DEFAULT current_timestamp(),
  `updated_at` timestamp NOT NULL DEFAULT current_timestamp() ON UPDATE current_timestamp(),
  PRIMARY KEY (`id_pengajuan`),
  KEY `idx_pgj_anggota` (`id_anggota`,`status`),
  KEY `idx_pgj_status_tgl` (`status`,`tanggal_pengajuan`),
  KEY `fk_pgj_parameter` (`id_parameter`),
  KEY `fk_pgj_petugas` (`id_petugas`),
  CONSTRAINT `fk_pgj_anggota` FOREIGN KEY (`id_anggota`) REFERENCES `anggota` (`id_anggota`) ON UPDATE CASCADE,
  CONSTRAINT `fk_pgj_parameter` FOREIGN KEY (`id_parameter`) REFERENCES `parameter_pinjaman` (`id_parameter`) ON UPDATE CASCADE,
  CONSTRAINT `fk_pgj_petugas` FOREIGN KEY (`id_petugas`) REFERENCES `users` (`id_user`) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=3 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

INSERT INTO `pengajuan_pinjaman` (`id_pengajuan`, `kode_pengajuan`, `id_anggota`, `id_parameter`, `tanggal_pengajuan`, `jumlah`, `tenor`, `suku_bunga`, `est_angsuran`, `est_total_kembali`, `keperluan`, `status`, `id_petugas`, `tanggal_verifikasi`, `tanggal_mulai_angsuran`, `catatan_petugas`, `alasan_batal`, `created_at`, `updated_at`) VALUES
(1, 'PGJ-0001', 3, 2, '2026-12-03', 5000000.00, 12, 1.00, 466666.67, 5600000.00, 'top up', 'ditolak', 2, '2026-12-03', NULL, 'ogah men', NULL, '2026-12-03 11:09:31', '2026-12-03 11:11:07'),
(2, 'PGJ-0002', 3, 1, '2026-12-03', 5000000.00, 12, 1.50, 491666.67, 5900000.00, 'untuk usaha', 'disetujui', 2, '2026-12-03', '2027-01-03', 'oke', NULL, '2026-12-03 11:30:24', '2026-12-03 11:33:12');

-- --------------------------------------------------------
-- Table structure for table `pinjaman`
-- --------------------------------------------------------
CREATE TABLE `pinjaman` (
  `id_pinjaman` int(10) UNSIGNED NOT NULL AUTO_INCREMENT,
  `kode_pinjaman` varchar(12) NOT NULL DEFAULT '',
  `id_pengajuan` int(10) UNSIGNED NOT NULL,
  `id_anggota` int(10) UNSIGNED NOT NULL,
  `jumlah_pinjaman` decimal(15,2) NOT NULL,
  `tenor` tinyint(3) UNSIGNED NOT NULL,
  `suku_bunga` decimal(5,2) NOT NULL,
  `tarif_denda` decimal(5,2) NOT NULL,
  `angsuran_per_bulan` decimal(15,2) NOT NULL,
  `total_kewajiban` decimal(15,2) NOT NULL,
  `tanggal_cair` date NOT NULL,
  `tanggal_mulai_angsuran` date NOT NULL,
  `status` enum('aktif','lunas') NOT NULL DEFAULT 'aktif',
  `created_at` timestamp NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id_pinjaman`),
  UNIQUE KEY `uq_pinjaman_pengajuan` (`id_pengajuan`),
  KEY `idx_pinjaman_anggota` (`id_anggota`,`status`),
  CONSTRAINT `fk_pinjaman_anggota` FOREIGN KEY (`id_anggota`) REFERENCES `anggota` (`id_anggota`) ON UPDATE CASCADE,
  CONSTRAINT `fk_pinjaman_pengajuan` FOREIGN KEY (`id_pengajuan`) REFERENCES `pengajuan_pinjaman` (`id_pengajuan`) ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

INSERT INTO `pinjaman` (`id_pinjaman`, `kode_pinjaman`, `id_pengajuan`, `id_anggota`, `jumlah_pinjaman`, `tenor`, `suku_bunga`, `tarif_denda`, `angsuran_per_bulan`, `total_kewajiban`, `tanggal_cair`, `tanggal_mulai_angsuran`, `status`, `created_at`) VALUES
(1, 'PNJ-0001', 2, 3, 5000000.00, 12, 1.50, 0.50, 491666.67, 5900000.00, '2026-12-03', '2027-01-03', 'aktif', '2026-12-03 11:33:12');

-- --------------------------------------------------------
-- Table structure for table `angsuran`
-- --------------------------------------------------------
CREATE TABLE `angsuran` (
  `id_angsuran` int(10) UNSIGNED NOT NULL AUTO_INCREMENT,
  `kode_angsuran` varchar(12) NOT NULL DEFAULT '',
  `id_pinjaman` int(10) UNSIGNED NOT NULL,
  `angsuran_ke` tinyint(3) UNSIGNED NOT NULL,
  `tgl_jatuh_tempo` date NOT NULL,
  `nominal_pokok` decimal(15,2) NOT NULL,
  `nominal_bunga` decimal(15,2) NOT NULL,
  `hari_terlambat` smallint(5) UNSIGNED NOT NULL DEFAULT 0,
  `nominal_denda` decimal(15,2) NOT NULL DEFAULT 0.00,
  `denda_dibayar` tinyint(1) NOT NULL DEFAULT 0,
  `total_bayar` decimal(15,2) DEFAULT NULL,
  `tanggal_bayar` date DEFAULT NULL,
  `status` enum('belum_lunas','lunas','terlambat') NOT NULL DEFAULT 'belum_lunas',
  `id_petugas` int(10) UNSIGNED DEFAULT NULL,
  `created_at` timestamp NOT NULL DEFAULT current_timestamp(),
  `updated_at` timestamp NOT NULL DEFAULT current_timestamp() ON UPDATE current_timestamp(),
  PRIMARY KEY (`id_angsuran`),
  UNIQUE KEY `uq_angsuran_pinjaman_ke` (`id_pinjaman`,`angsuran_ke`),
  KEY `idx_angsuran_tempo` (`status`,`tgl_jatuh_tempo`),
  KEY `fk_angsuran_petugas` (`id_petugas`),
  CONSTRAINT `fk_angsuran_petugas` FOREIGN KEY (`id_petugas`) REFERENCES `users` (`id_user`) ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT `fk_angsuran_pinjaman` FOREIGN KEY (`id_pinjaman`) REFERENCES `pinjaman` (`id_pinjaman`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=13 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

INSERT INTO `angsuran` (`id_angsuran`, `kode_angsuran`, `id_pinjaman`, `angsuran_ke`, `tgl_jatuh_tempo`, `nominal_pokok`, `nominal_bunga`, `hari_terlambat`, `nominal_denda`, `denda_dibayar`, `total_bayar`, `tanggal_bayar`, `status`, `id_petugas`, `created_at`, `updated_at`) VALUES
(1, 'ANG-00001', 1, 1, '2027-01-03', 416666.67, 75000.00, 3, 7375.00, 1, 499042.00, '2026-12-10', 'lunas', 2, '2026-12-03 11:33:12', '2026-12-03 11:35:25'),
(3, 'ANG-00003', 1, 3, '2027-03-03', 416666.67, 75000.00, 0, 0.00, 0, NULL, NULL, 'belum_lunas', NULL, '2026-12-03 11:33:12', '2026-12-03 11:33:12'),
(4, 'ANG-00004', 1, 4, '2027-04-03', 416666.67, 75000.00, 0, 0.00, 0, NULL, NULL, 'belum_lunas', NULL, '2026-12-03 11:33:12', '2026-12-03 11:33:12'),
(5, 'ANG-00005', 1, 5, '2027-05-03', 416666.67, 75000.00, 0, 0.00, 0, NULL, NULL, 'belum_lunas', NULL, '2026-12-03 11:33:12', '2026-12-03 11:33:12'),
(6, 'ANG-00006', 1, 6, '2027-06-03', 416666.67, 75000.00, 0, 0.00, 0, NULL, NULL, 'belum_lunas', NULL, '2026-12-03 11:33:12', '2026-12-03 11:33:12'),
(7, 'ANG-00007', 1, 7, '2027-07-03', 416666.67, 75000.00, 0, 0.00, 0, NULL, NULL, 'belum_lunas', NULL, '2026-12-03 11:33:12', '2026-12-03 11:33:12'),
(8, 'ANG-00008', 1, 8, '2027-08-03', 416666.67, 75000.00, 0, 0.00, 0, NULL, NULL, 'belum_lunas', NULL, '2026-12-03 11:33:12', '2026-12-03 11:33:12'),
(9, 'ANG-00009', 1, 9, '2027-09-03', 416666.67, 75000.00, 0, 0.00, 0, NULL, NULL, 'belum_lunas', NULL, '2026-12-03 11:33:12', '2026-12-03 11:33:12'),
(11, 'ANG-00011', 1, 11, '2027-11-03', 416666.67, 75000.00, 0, 0.00, 0, NULL, NULL, 'belum_lunas', NULL, '2026-12-03 11:33:12', '2026-12-03 11:33:12'),
(12, 'ANG-00012', 1, 12, '2027-12-03', 416666.63, 75000.00, 0, 0.00, 0, NULL, NULL, 'belum_lunas', NULL, '2026-12-03 11:33:12', '2026-12-03 11:33:12');

-- --------------------------------------------------------
-- Table structure for table `parameter_simpanan`
-- --------------------------------------------------------
CREATE TABLE `parameter_simpanan` (
  `id_parameter` int(10) UNSIGNED NOT NULL AUTO_INCREMENT,
  `nama_parameter` varchar(100) NOT NULL,
  `kode_kategori` varchar(50) NOT NULL,
  `tipe_nominal` enum('bebas','tetap') NOT NULL DEFAULT 'bebas',
  `nominal_minimal` decimal(15,2) NOT NULL DEFAULT 0.00,
  `punya_tempo` tinyint(1) NOT NULL DEFAULT 0,
  `nominal_denda` decimal(15,2) NOT NULL DEFAULT 0.00,
  `status` enum('aktif','nonaktif') NOT NULL DEFAULT 'aktif',
  `keterangan` text DEFAULT NULL,
  PRIMARY KEY (`id_parameter`),
  UNIQUE KEY `uq_param_simpanan_nama` (`nama_parameter`),
  UNIQUE KEY `uq_param_simpanan_kode` (`kode_kategori`)
) ENGINE=InnoDB AUTO_INCREMENT=4 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

INSERT INTO `parameter_simpanan` (`id_parameter`, `nama_parameter`, `kode_kategori`, `tipe_nominal`, `nominal_minimal`, `punya_tempo`, `nominal_denda`, `status`, `keterangan`) VALUES
(1, 'Simpanan Pokok', 'pokok', 'tetap', 50000.00, 0, 0.00, 'aktif', 'Simpanan pokok awal saat pendaftaran anggota'),
(2, 'Simpanan Wajib', 'wajib', 'tetap', 50000.00, 1, 5000.00, 'aktif', 'Simpanan wajib bulanan (tempo akhir bulan berjalan)'),
(3, 'Simpanan Sukarela', 'sukarela', 'bebas', 0.00, 0, 0.00, 'aktif', 'Simpanan sukarela anggota tanpa tempo dan denda');

-- --------------------------------------------------------
-- Table structure for table `transaksi_simpanan`
-- --------------------------------------------------------
CREATE TABLE `transaksi_simpanan` (
  `id_transaksi` int(10) UNSIGNED NOT NULL AUTO_INCREMENT,
  `kode_transaksi` varchar(12) NOT NULL DEFAULT '',
  `id_anggota` int(10) UNSIGNED NOT NULL,
  `id_petugas` int(10) UNSIGNED NOT NULL,
  `tanggal` date NOT NULL,
  `jenis` enum('setoran','penarikan') NOT NULL,
  `kategori` varchar(50) NOT NULL,
  `nominal` decimal(15,2) NOT NULL,
  `denda` decimal(15,2) NOT NULL DEFAULT 0.00,
  `saldo_sebelum` decimal(15,2) NOT NULL,
  `saldo_sesudah` decimal(15,2) NOT NULL,
  `keterangan` varchar(255) DEFAULT NULL,
  `created_at` timestamp NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id_transaksi`),
  KEY `idx_trx_anggota_tgl` (`id_anggota`,`tanggal`),
  KEY `idx_trx_tanggal` (`tanggal`),
  KEY `fk_trx_petugas` (`id_petugas`),
  CONSTRAINT `fk_trx_anggota` FOREIGN KEY (`id_anggota`) REFERENCES `anggota` (`id_anggota`) ON UPDATE CASCADE,
  CONSTRAINT `fk_trx_petugas` FOREIGN KEY (`id_petugas`) REFERENCES `users` (`id_user`) ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=8 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

INSERT INTO `transaksi_simpanan` (`id_transaksi`, `kode_transaksi`, `id_anggota`, `id_petugas`, `tanggal`, `jenis`, `kategori`, `nominal`, `saldo_sebelum`, `saldo_sesudah`, `keterangan`, `created_at`) VALUES
(1, 'TRX-00001', 1, 2, '2026-01-10', 'setoran', 'pokok', 100000.00, 0.00, 100000.00, 'Simpanan pokok awal', '2026-12-03 08:49:10'),
(2, 'TRX-00002', 1, 2, '2026-02-10', 'setoran', 'wajib', 50000.00, 100000.00, 150000.00, 'Simpanan wajib Februari', '2026-12-03 08:49:10'),
(3, 'TRX-00003', 1, 2, '2026-03-05', 'setoran', 'sukarela', 200000.00, 150000.00, 350000.00, NULL, '2026-12-03 08:49:10'),
(4, 'TRX-00004', 2, 2, '2026-02-03', 'setoran', 'pokok', 100000.00, 0.00, 100000.00, 'Simpanan pokok awal', '2026-12-03 08:49:10'),
(5, 'TRX-00005', 3, 2, '2026-12-03', 'setoran', 'pokok', 50000000.00, 0.00, 50000000.00, 'Simpanan pokok awal', '2026-12-03 11:02:09'),
(6, 'TRX-00006', 3, 2, '2026-12-03', 'setoran', 'wajib', 1000.00, 50000000.00, 50001000.00, NULL, '2026-12-03 11:05:24'),
(7, 'TRX-00007', 4, 2, '2026-12-03', 'setoran', 'pokok', 50000.00, 0.00, 50000.00, 'Simpanan pokok awal', '2026-12-03 13:07:25');

-- --------------------------------------------------------
-- View: `v_riwayat_transaksi`
-- --------------------------------------------------------
CREATE OR REPLACE SQL SECURITY INVOKER VIEW `v_riwayat_transaksi` AS
SELECT
  `t`.`id_anggota` AS `id_anggota`,
  `t`.`tanggal` AS `tanggal`,
  `t`.`kode_transaksi` AS `kode`,
  CASE
    WHEN `t`.`jenis` = 'penarikan' THEN 'Penarikan Simpanan'
    WHEN `t`.`kategori` = 'pokok' THEN 'Simpanan Pokok'
    WHEN `t`.`kategori` = 'wajib' THEN 'Simpanan Wajib'
    WHEN `t`.`kategori` = 'sukarela' THEN 'Simpanan Sukarela'
    ELSE COALESCE(`ps`.`nama_parameter`, CONCAT('Simpanan ', `t`.`kategori`))
  END AS `jenis_transaksi`,
  `t`.`nominal` AS `nominal`,
  `t`.`saldo_sebelum` AS `saldo_sebelum`,
  `t`.`saldo_sesudah` AS `saldo_sesudah`,
  `t`.`keterangan` AS `keterangan`
FROM `transaksi_simpanan` `t`
LEFT JOIN `parameter_simpanan` `ps` ON `ps`.`kode_kategori` = `t`.`kategori`
UNION ALL
SELECT
  `p`.`id_anggota` AS `id_anggota`,
  `p`.`tanggal_cair` AS `tanggal`,
  `p`.`kode_pinjaman` AS `kode`,
  'Pencairan Pinjaman' AS `jenis_transaksi`,
  `p`.`jumlah_pinjaman` AS `nominal`,
  NULL AS `saldo_sebelum`,
  NULL AS `saldo_sesudah`,
  CONCAT('Pencairan pinjaman ', `p`.`kode_pinjaman`) AS `keterangan`
FROM `pinjaman` `p`
UNION ALL
SELECT
  `p`.`id_anggota` AS `id_anggota`,
  `g`.`tanggal_bayar` AS `tanggal`,
  `g`.`kode_angsuran` AS `kode`,
  'Pembayaran Angsuran' AS `jenis_transaksi`,
  (`g`.`nominal_pokok` + `g`.`nominal_bunga`) AS `nominal`,
  NULL AS `saldo_sebelum`,
  NULL AS `saldo_sesudah`,
  CONCAT('Angsuran ke-', `g`.`angsuran_ke`, ' ', `p`.`kode_pinjaman`) AS `keterangan`
FROM `angsuran` `g`
JOIN `pinjaman` `p` ON `p`.`id_pinjaman` = `g`.`id_pinjaman`
WHERE `g`.`tanggal_bayar` IS NOT NULL
UNION ALL
SELECT
  `p`.`id_anggota` AS `id_anggota`,
  `g`.`tanggal_bayar` AS `tanggal`,
  `g`.`kode_angsuran` AS `kode`,
  'Pembayaran Denda' AS `jenis_transaksi`,
  `g`.`nominal_denda` AS `nominal`,
  NULL AS `saldo_sebelum`,
  NULL AS `saldo_sesudah`,
  CONCAT('Denda angsuran ke-', `g`.`angsuran_ke`, ' ', `p`.`kode_pinjaman`) AS `keterangan`
FROM `angsuran` `g`
JOIN `pinjaman` `p` ON `p`.`id_pinjaman` = `g`.`id_pinjaman`
WHERE `g`.`tanggal_bayar` IS NOT NULL
  AND `g`.`denda_dibayar` = 1
  AND `g`.`nominal_denda` > 0;

-- --------------------------------------------------------
-- View: `v_saldo_anggota`
-- --------------------------------------------------------
CREATE OR REPLACE SQL SECURITY INVOKER VIEW `v_saldo_anggota` AS
SELECT
  `a`.`id_anggota` AS `id_anggota`,
  `a`.`kode_anggota` AS `kode_anggota`,
  `u`.`nama_lengkap` AS `nama_lengkap`,
  COALESCE(SUM(CASE WHEN `t`.`kategori` = 'pokok' THEN IF(`t`.`jenis` = 'setoran', (`t`.`nominal` - COALESCE(`t`.`denda`, 0)), -`t`.`nominal`) END), 0) AS `saldo_pokok`,
  COALESCE(SUM(CASE WHEN `t`.`kategori` = 'wajib' THEN IF(`t`.`jenis` = 'setoran', (`t`.`nominal` - COALESCE(`t`.`denda`, 0)), -`t`.`nominal`) END), 0) AS `saldo_wajib`,
  COALESCE(SUM(CASE WHEN `t`.`kategori` = 'sukarela' THEN IF(`t`.`jenis` = 'setoran', (`t`.`nominal` - COALESCE(`t`.`denda`, 0)), -`t`.`nominal`) END), 0) AS `saldo_sukarela`,
  COALESCE(SUM(IF(`t`.`jenis` = 'setoran', (`t`.`nominal` - COALESCE(`t`.`denda`, 0)), -`t`.`nominal`)), 0) AS `saldo_total`
FROM `anggota` `a`
JOIN `users` `u` ON `u`.`id_user` = `a`.`id_user`
LEFT JOIN `transaksi_simpanan` `t` ON `t`.`id_anggota` = `a`.`id_anggota`
GROUP BY `a`.`id_anggota`, `a`.`kode_anggota`, `u`.`nama_lengkap`;

-- --------------------------------------------------------
-- View: `v_status_pinjaman`
-- --------------------------------------------------------
CREATE OR REPLACE SQL SECURITY INVOKER VIEW `v_status_pinjaman` AS
SELECT
  `p`.`id_pinjaman` AS `id_pinjaman`,
  `p`.`kode_pinjaman` AS `kode_pinjaman`,
  `p`.`id_anggota` AS `id_anggota`,
  `p`.`status` AS `status`,
  `p`.`total_kewajiban` AS `total_kewajiban`,
  COALESCE(SUM(CASE WHEN `g`.`status` = 'lunas' THEN (`g`.`nominal_pokok` + `g`.`nominal_bunga`) END), 0) AS `sudah_dibayar`,
  (`p`.`total_kewajiban` - COALESCE(SUM(CASE WHEN `g`.`status` = 'lunas' THEN (`g`.`nominal_pokok` + `g`.`nominal_bunga`) END), 0)) AS `sisa_angsuran`,
  COALESCE(SUM(CASE WHEN `g`.`status` <> 'lunas' THEN `g`.`nominal_denda` END), 0) AS `denda_berjalan`
FROM `pinjaman` `p`
LEFT JOIN `angsuran` `g` ON `g`.`id_pinjaman` = `p`.`id_pinjaman`
GROUP BY `p`.`id_pinjaman`, `p`.`kode_pinjaman`, `p`.`id_anggota`, `p`.`status`, `p`.`total_kewajiban`;

SET FOREIGN_KEY_CHECKS = 1;
COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
