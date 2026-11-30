"""Ponto de entrada: python main.py"""
import tkinter as tk
from tkinter import messagebox, simpledialog

import config
from database import DatabaseManager, DatabaseError
from gui import TelaInicial
from logger import log


def main():
    raiz = tk.Tk()
    raiz.withdraw()
    db = DatabaseManager()
    while True:
        try:
            db.initialize()
            break
        except DatabaseError as e:
            senha = simpledialog.askstring(
                "Conexão com o MySQL",
                f"{e}\n\nSe o problema for a senha, digite a senha do usuário "
                f"'{config.DB_CONFIG['user']}' para tentar de novo.\n(Cancelar para sair)",
                show="*", parent=raiz)
            if senha is None:
                raiz.destroy()
                return
            config.DB_CONFIG["password"] = senha
        except Exception as e:
            log.error("Falha inesperada na inicialização", exc=e)
            messagebox.showerror("Erro", f"Falha inesperada: {e}")
            raiz.destroy()
            return
    raiz.destroy()
    app = TelaInicial(db)
    app.mainloop()
    db.fechar()


if __name__ == "__main__":
    main()
