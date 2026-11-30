"""Configurações centrais. Ajuste as credenciais do MySQL aqui
ou defina as variáveis de ambiente DB_HOST, DB_USER, DB_PASSWORD, DB_NAME, DB_PORT."""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
IMAGES_DIR = os.path.join(BASE_DIR, "images")
LOG_FILE = os.path.join(BASE_DIR, "error.log")

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", ""),
}
DB_NAME = os.getenv("DB_NAME", "amor_de_quatro_patas")

# Administrador criado automaticamente na primeira execução
ADMIN_PADRAO = {"nome": "Administrador", "email": "admin@ong.com", "senha": "admin123"}
