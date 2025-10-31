-- Crear base de datos para el chatbot
CREATE DATABASE IF NOT EXISTS chatbot_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE chatbot_db;

-- Tabla de clientes
CREATE TABLE IF NOT EXISTS clients (
    id VARCHAR(50) PRIMARY KEY,
    first_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_activity TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    status ENUM('active', 'inactive') DEFAULT 'active'
);

-- Tabla de mensajes
CREATE TABLE IF NOT EXISTS messages (
    id INT AUTO_INCREMENT PRIMARY KEY,
    client_id VARCHAR(50) NOT NULL,
    message TEXT NOT NULL,
    sender ENUM('client', 'admin') NOT NULL,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_read BOOLEAN DEFAULT FALSE,
    INDEX idx_client_id (client_id),
    INDEX idx_timestamp (timestamp),
    FOREIGN KEY (client_id) REFERENCES clients(id) ON DELETE CASCADE
);

-- Insertar algunos datos de ejemplo (opcional)
-- INSERT INTO clients (id) VALUES ('client-demo1'), ('client-demo2');
-- INSERT INTO messages (client_id, message, sender) VALUES 
--     ('client-demo1', 'Hola, necesito ayuda', 'client'),
--     ('client-demo1', '¿En qué puedo ayudarte?', 'admin'),
--     ('client-demo2', 'Tengo una consulta técnica', 'client');