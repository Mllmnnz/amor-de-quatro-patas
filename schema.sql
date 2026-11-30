-- Amor de quatro patas - estrutura do banco
CREATE DATABASE IF NOT EXISTS amor_de_quatro_patas CHARACTER SET utf8mb4;
USE amor_de_quatro_patas;

CREATE TABLE IF NOT EXISTS usuarios (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nome VARCHAR(100) NOT NULL,
    email VARCHAR(120) NOT NULL UNIQUE,
    senha_hash VARCHAR(255) NOT NULL,
    tipo ENUM('admin','tutor') NOT NULL DEFAULT 'tutor',
    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS pets (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nome VARCHAR(80) NOT NULL,
    especie VARCHAR(30) NOT NULL,
    idade INT NOT NULL DEFAULT 0,
    foto_path VARCHAR(255),
    saude TEXT,
    origem TEXT,
    personalidade TEXT,
    historia TEXT,
    status ENUM('disponivel','adotado') NOT NULL DEFAULT 'disponivel'
);

CREATE TABLE IF NOT EXISTS lista_espera (
    id INT AUTO_INCREMENT PRIMARY KEY,
    usuario_id INT NOT NULL,
    pet_id INT NOT NULL,
    data_interesse TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status ENUM('aguardando','aprovado','recusado') NOT NULL DEFAULT 'aguardando',
    UNIQUE KEY uq_usuario_pet (usuario_id, pet_id),
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE,
    FOREIGN KEY (pet_id) REFERENCES pets(id) ON DELETE CASCADE
);
