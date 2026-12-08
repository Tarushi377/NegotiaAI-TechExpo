CREATE DATABASE IF NOT EXISTS negotia_ai;
USE negotia_ai;

DROP TABLE IF EXISTS quotations;
DROP TABLE IF EXISTS requirements;
DROP TABLE IF EXISTS vendors;

CREATE TABLE vendors (
  id INT AUTO_INCREMENT PRIMARY KEY,
  vendor_name VARCHAR(120) NOT NULL,
  contact_person VARCHAR(100),
  email VARCHAR(120),
  phone VARCHAR(25),
  rating DECIMAL(2,1) NOT NULL DEFAULT 3.0,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE requirements (
  id INT AUTO_INCREMENT PRIMARY KEY,
  item_name VARCHAR(150) NOT NULL,
  quantity INT NOT NULL,
  budget DECIMAL(12,2) NOT NULL,
  max_delivery_days INT NOT NULL,
  description TEXT,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE quotations (
  id INT AUTO_INCREMENT PRIMARY KEY,
  vendor_id INT NOT NULL,
  requirement_id INT NOT NULL,
  quoted_price DECIMAL(12,2) NOT NULL,
  delivery_days INT NOT NULL,
  warranty_months INT NOT NULL DEFAULT 0,
  notes TEXT,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_quotation_vendor FOREIGN KEY (vendor_id) REFERENCES vendors(id) ON DELETE CASCADE,
  CONSTRAINT fk_quotation_requirement FOREIGN KEY (requirement_id) REFERENCES requirements(id) ON DELETE CASCADE
);

INSERT INTO vendors (vendor_name, contact_person, email, phone, rating) VALUES
('TechSource Solutions', 'Rohit Mehta', 'rohit@techsource.com', '9876543210', 4.6),
('Smart Supply Pvt Ltd', 'Priya Singh', 'priya@smartsupply.com', '9876543211', 4.2),
('FastTrack Traders', 'Aman Verma', 'aman@fasttrack.com', '9876543212', 4.0),
('Nexus Enterprise', 'Kavya Shah', 'kavya@nexusenterprise.com', '9876543213', 4.8);

INSERT INTO requirements (item_name, quantity, budget, max_delivery_days, description) VALUES
('Business Laptop', 50, 2500000, 10, '16 GB RAM, 512 GB SSD, business-grade laptop for office employees'),
('Laser Printer', 12, 420000, 14, 'Network-enabled monochrome laser printer with one-year warranty');

INSERT INTO quotations (vendor_id, requirement_id, quoted_price, delivery_days, warranty_months, notes) VALUES
(1, 1, 2450000, 8, 24, 'Includes standard accessories and onsite installation'),
(2, 1, 2380000, 12, 12, 'Lowest price, but delivery exceeds preferred timeline'),
(3, 1, 2520000, 6, 36, 'Fastest delivery and extended warranty'),
(4, 1, 2475000, 9, 24, 'Within budget, good rating, and implementation support'),
(1, 2, 398000, 12, 12, 'Installation included'),
(2, 2, 382000, 16, 12, 'Lower price but delayed delivery'),
(4, 2, 410000, 10, 24, 'Fast delivery and two-year warranty');
