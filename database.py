"""DatabaseManager: conexão MySQL e todas as operações CRUD."""
import hashlib
import hmac
import os
import mysql.connector
from mysql.connector import Error

from config import DB_CONFIG, DB_NAME, BASE_DIR, ADMIN_PADRAO
from logger import log


class DatabaseError(Exception):
    """Erro de banco com mensagem amigável para exibir ao usuário."""


def hash_senha(senha, salt=None):
    salt = salt or os.urandom(16).hex()
    h = hashlib.pbkdf2_hmac("sha256", senha.encode(), bytes.fromhex(salt), 100_000).hex()
    return f"{salt}${h}"


def verificar_senha(senha, armazenado):
    salt, _ = armazenado.split("$", 1)
    return hmac.compare_digest(hash_senha(senha, salt), armazenado)


class DatabaseManager:
    def __init__(self):
        self.conn = None

    # ---------- infraestrutura ----------
    def initialize(self):
        """Cria o banco/tabelas se necessário, insere dados de exemplo e o admin padrão."""
        try:
            tmp = mysql.connector.connect(**DB_CONFIG)
            tmp.cursor().execute(f"CREATE DATABASE IF NOT EXISTS `{DB_NAME}` CHARACTER SET utf8mb4")
            tmp.close()
            self.conn = mysql.connector.connect(database=DB_NAME, **DB_CONFIG)
        except Error as e:
            log.error("Falha ao conectar/criar o banco de dados", exc=e)
            raise DatabaseError(f"Não foi possível conectar ao MySQL.\n\nDetalhe: {e}")
        self._executar_script("schema.sql")
        if self._run("SELECT COUNT(*) AS n FROM pets", fetch="one")["n"] == 0:
            self._executar_script("seed.sql")
        if not self._run("SELECT id FROM usuarios WHERE tipo='admin' LIMIT 1", fetch="one"):
            self.criar_usuario(ADMIN_PADRAO["nome"], ADMIN_PADRAO["email"], ADMIN_PADRAO["senha"], "admin")

    def _executar_script(self, nome):
        with open(os.path.join(BASE_DIR, nome), encoding="utf-8") as f:
            linhas = [l for l in f if not l.strip().startswith("--")]
        for stmt in "".join(linhas).split(";"):
            stmt = stmt.strip()
            if stmt and not stmt.upper().startswith(("CREATE DATABASE", "USE ")):
                self._run(stmt, commit=True)

    def _run(self, sql, params=(), fetch=None, commit=False):
        try:
            self.conn.ping(reconnect=True, attempts=2, delay=1)
            cur = self.conn.cursor(dictionary=True)
            cur.execute(sql, params)
            if fetch == "all":
                res = cur.fetchall()
            elif fetch == "one":
                res = cur.fetchone()
            else:
                res = cur.lastrowid
            if commit:
                self.conn.commit()
            cur.close()
            return res
        except Error as e:
            try:
                self.conn.rollback()
            except Error:
                pass
            log.error(f"Erro SQL: {sql} | params={params}", exc=e)
            if getattr(e, "errno", None) == 1062:
                raise DatabaseError("Registro duplicado (já existe).")
            raise DatabaseError("Erro ao acessar o banco de dados. Detalhes em error.log.")

    def fechar(self):
        if self.conn:
            self.conn.close()

    # ---------- usuários ----------
    def criar_usuario(self, nome, email, senha, tipo="tutor"):
        return self._run("INSERT INTO usuarios (nome,email,senha_hash,tipo) VALUES (%s,%s,%s,%s)",
                         (nome, email.lower(), hash_senha(senha), tipo), commit=True)

    def autenticar(self, email, senha):
        u = self._run("SELECT * FROM usuarios WHERE email=%s", (email.lower(),), fetch="one")
        if u and verificar_senha(senha, u["senha_hash"]):
            return u
        return None

    def listar_usuarios(self):
        return self._run("""SELECT u.*, (SELECT COUNT(*) FROM lista_espera l WHERE l.usuario_id=u.id) AS interesses
                            FROM usuarios u ORDER BY u.nome""", fetch="all")

    def alterar_tipo_usuario(self, uid, tipo):
        self._run("UPDATE usuarios SET tipo=%s WHERE id=%s", (tipo, uid), commit=True)

    def excluir_usuario(self, uid):
        self._run("DELETE FROM usuarios WHERE id=%s", (uid,), commit=True)

    # ---------- pets ----------
    def listar_pets(self, status=None):
        if status:
            return self._run("SELECT * FROM pets WHERE status=%s ORDER BY nome", (status,), fetch="all")
        return self._run("SELECT * FROM pets ORDER BY nome", fetch="all")

    def obter_pet(self, pid):
        return self._run("SELECT * FROM pets WHERE id=%s", (pid,), fetch="one")

    def criar_pet(self, d):
        return self._run("""INSERT INTO pets (nome,especie,idade,foto_path,saude,origem,personalidade,historia,status)
                            VALUES (%(nome)s,%(especie)s,%(idade)s,%(foto_path)s,%(saude)s,%(origem)s,
                                    %(personalidade)s,%(historia)s,%(status)s)""", d, commit=True)

    def atualizar_pet(self, pid, d):
        d = dict(d, id=pid)
        self._run("""UPDATE pets SET nome=%(nome)s,especie=%(especie)s,idade=%(idade)s,foto_path=%(foto_path)s,
                     saude=%(saude)s,origem=%(origem)s,personalidade=%(personalidade)s,historia=%(historia)s,
                     status=%(status)s WHERE id=%(id)s""", d, commit=True)

    def excluir_pet(self, pid):
        self._run("DELETE FROM pets WHERE id=%s", (pid,), commit=True)

    # ---------- lista de espera ----------
    def adicionar_interesse(self, uid, pid):
        return self._run("INSERT INTO lista_espera (usuario_id,pet_id) VALUES (%s,%s)", (uid, pid), commit=True)

    def remover_interesse(self, iid):
        self._run("DELETE FROM lista_espera WHERE id=%s", (iid,), commit=True)

    def atualizar_status_interesse(self, iid, status):
        self._run("UPDATE lista_espera SET status=%s WHERE id=%s", (status, iid), commit=True)

    def interesses_do_usuario(self, uid):
        return self._run("""SELECT l.*, p.nome AS pet_nome FROM lista_espera l
                            JOIN pets p ON p.id=l.pet_id WHERE l.usuario_id=%s ORDER BY l.data_interesse DESC""",
                         (uid,), fetch="all")

    def listar_lista_espera(self, pet_id=None):
        sql = """SELECT l.*, p.nome AS pet_nome, u.nome AS tutor_nome, u.email AS tutor_email
                 FROM lista_espera l JOIN pets p ON p.id=l.pet_id JOIN usuarios u ON u.id=l.usuario_id"""
        if pet_id:
            return self._run(sql + " WHERE l.pet_id=%s ORDER BY l.data_interesse", (pet_id,), fetch="all")
        return self._run(sql + " ORDER BY p.nome, l.data_interesse", fetch="all")

    def concluir_adocao(self, interesse_id):
        """Aprova um interessado, marca o pet como adotado e recusa os demais."""
        row = self._run("SELECT * FROM lista_espera WHERE id=%s", (interesse_id,), fetch="one")
        if not row:
            raise DatabaseError("Registro não encontrado.")
        self._run("UPDATE lista_espera SET status='recusado' WHERE pet_id=%s", (row["pet_id"],))
        self._run("UPDATE lista_espera SET status='aprovado' WHERE id=%s", (interesse_id,))
        self._run("UPDATE pets SET status='adotado' WHERE id=%s", (row["pet_id"],), commit=True)

    # ---------- estatísticas (gráficos) ----------
    def stats_por_especie(self):
        return self._run("SELECT especie AS rotulo, COUNT(*) AS total FROM pets GROUP BY especie", fetch="all")

    def stats_por_status(self):
        return self._run("SELECT status AS rotulo, COUNT(*) AS total FROM pets GROUP BY status", fetch="all")

    def stats_interessados_por_pet(self):
        return self._run("""SELECT p.nome AS rotulo, COUNT(l.id) AS total FROM pets p
                            LEFT JOIN lista_espera l ON l.pet_id=p.id GROUP BY p.id, p.nome
                            ORDER BY total DESC, p.nome""", fetch="all")
