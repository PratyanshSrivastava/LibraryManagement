-- phpMyAdmin SQL Dump
-- version 5.2.2
-- https://www.phpmyadmin.net/
--
-- Host: 127.0.0.1:3306
-- Generation Time: Jan 21, 2026 at 09:06 AM
-- Server version: 11.8.3-MariaDB-log
-- PHP Version: 7.2.34

SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
START TRANSACTION;
SET time_zone = "+00:00";


/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;

--
-- Database: `u316262154_vbbmvs_portal`
--

-- --------------------------------------------------------

--
-- Table structure for table `academic_calendar`
--


INSERT INTO `configuration` (`id`, `key`, `value`, `type`, `description`, `created_at`, `updated_at`) VALUES
(1, 'fine_per_day', '5', 'int', 'Fine charged per overdue day in currency units', '2025-12-27 15:00:58', '2026-01-12 09:04:48'),
(2, 'default_loan_days', '14', 'int', 'Default days for book loan', '2025-12-27 15:00:58', '2026-01-12 09:04:48'),
(3, 'email_enabled', '1', 'bool', 'Enable sending emails (0 or 1)', '2025-12-27 15:00:58', '2026-01-12 09:04:48'),
(4, 'email_to', 'pratyanshsrivastava@outlook.com', 'string', 'Notification recipient', '2025-12-27 15:00:58', '2026-01-12 09:04:48'),
(5, 'smtp_host', 'smtp.hostinger.com', 'string', 'SMTP server hostname', '2025-12-27 15:00:58', '2026-01-12 09:04:48'),
(6, 'smtp_port', '587', 'int', 'SMTP server port', '2025-12-27 15:00:58', '2026-01-12 09:04:49'),
(7, 'smtp_user', 'mail@thepolar.in', 'string', 'SMTP username', '2025-12-27 15:00:58', '2026-01-12 09:04:49'),
(8, 'smtp_password', 'Little@9999791415', 'string', 'SMTP password - store securely', '2025-12-27 15:00:58', '2026-01-12 09:04:49'),
(9, 'admin_username', 'admin', 'string', NULL, '2026-01-12 09:07:05', '2026-01-12 09:07:05'),
(10, 'admin_password', 'password123', 'string', NULL, '2026-01-12 09:07:05', '2026-01-12 09:13:52');

-- --------------------------------------------------------

--
-- Table structure for table `issued_books`
--

CREATE TABLE `issued_books` (
  `id` int(11) NOT NULL,
  `addm_no` varchar(50) DEFAULT NULL,
  `isbn_no` varchar(100) DEFAULT NULL,
  `status` varchar(255) DEFAULT NULL,
  `book_title` varchar(255) DEFAULT NULL,
  `book_author` varchar(255) DEFAULT NULL,
  `book_publisher` varchar(255) DEFAULT NULL,
  `issue_date` datetime DEFAULT NULL,
  `due_date` datetime DEFAULT NULL,
  `return_date` datetime DEFAULT NULL,
  `extended_date` datetime DEFAULT NULL,
  `fine_rs` varchar(50) DEFAULT NULL,
  `return_confirmed_date` datetime DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- --------------------------------------------------------

--
-- Table structure for table `students`
--

CREATE TABLE `students` (
  `id` int(11) NOT NULL,
  `fullname` varchar(100) DEFAULT NULL,
  `addm_no` varchar(50) DEFAULT NULL,
  `class` varchar(20) DEFAULT NULL,
  `section` varchar(10) DEFAULT NULL,
  `fathername` varchar(100) DEFAULT NULL,
  `fatheroccupation` varchar(100) DEFAULT NULL,
  `mothername` varchar(100) DEFAULT NULL,
  `motheroccupation` varchar(100) DEFAULT NULL,
  `gender` enum('Male','Female','Other') DEFAULT NULL,
  `dob` date DEFAULT NULL,
  `phoneno` varchar(15) DEFAULT NULL,
  `address` text DEFAULT NULL,
  `nationality` varchar(50) DEFAULT NULL,
  `religion` varchar(50) DEFAULT NULL,
  `caste` varchar(50) DEFAULT NULL,
  `castecategory` varchar(50) DEFAULT NULL,
  `password` varchar(500) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Dumping data for table `students`
--

INSERT INTO `students` (`id`, `fullname`, `addm_no`, `class`, `section`, `fathername`, `fatheroccupation`, `mothername`, `motheroccupation`, `gender`, `dob`, `phoneno`, `address`, `nationality`, `religion`, `caste`, `castecategory`, `password`) VALUES
(2, 'Pratyansh Srivastava', '11700', '9', 'A', 'Prasoon Ji', 'DevOPS Team Lead', 'Rajani Srivastava', 'HouseWife', 'Male', '2011-08-02', '9999791415', '29A', 'Indian', NULL, 'Kayastha', 'General', 'pbkdf2:sha256:600000$PPl2jBA9bvyrGZCL$5f8d13ba207b6afaba965b8b9479dded398f1411c24b1674d608daca5153651d');

-- --------------------------------------------------------

--
-- Indexes for table `extension_history`
--
ALTER TABLE `extension_history`
  ADD PRIMARY KEY (`id`),
  ADD KEY `idx_issued_book_id` (`issued_book_id`),
  ADD KEY `idx_extension_date` (`extension_date`);

--
-- Indexes for table `issued_books`
--
ALTER TABLE `issued_books`
  ADD PRIMARY KEY (`id`),
  ADD KEY `idx_addm_no` (`addm_no`),
  ADD KEY `idx_issue_date` (`issue_date`);

--
-- Indexes for table `students`
--
ALTER TABLE `students`
  ADD PRIMARY KEY (`id`);

ALTER TABLE `configuration`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=11;

ALTER TABLE `extension_history`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=2;

--
-- AUTO_INCREMENT for table `students`
--
ALTER TABLE `students`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=3;

--
-- Constraints for dumped tables
--

--
-- Constraints for table `extension_history`
--
ALTER TABLE `extension_history`
  ADD CONSTRAINT `extension_history_ibfk_1` FOREIGN KEY (`issued_book_id`) REFERENCES `issued_books` (`id`) ON DELETE CASCADE;


