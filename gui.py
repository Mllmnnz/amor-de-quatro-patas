"""Interface Tkinter: TelaInicial, TelaLogin, TelaTutor, TelaAdmin e PetForm."""
import functools
import os
import re
import shutil
import time
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageTk
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from config import BASE_DIR, IMAGES_DIR
from database import DatabaseError
from logger import log

PRIMARY = "#4f6cff"
TEXTO = "#111111"
GRAD_A, GRAD_B = (208, 255, 214), (148, 185, 255)


# ---------------------------------------------------------------- utilidades
def tratar_erros(func):
    """Decorator: mostra erros ao usuário e registra os inesperados no error.log."""
    @functools.wraps(func)
    def wrapper(self, *a, **k):
        try:
            return func(self, *a, **k)
        except DatabaseError as e:
            messagebox.showerror("Erro no banco de dados", str(e), parent=self)
        except Exception as e:
            log.error(f"Erro em {func.__qualname__}", exc=e)
            messagebox.showerror("Erro inesperado", "Ocorreu um erro. Detalhes em error.log.", parent=self)
    return wrapper


def fmt_data(d):
    return d.strftime("%d/%m/%Y %H:%M") if d else ""


def limpar(tree):
    tree.delete(*tree.get_children())


class ImageLoader:
    """Carrega fotos (com cantos arredondados); gera imagem provisória se faltar o arquivo."""
    _cache = {}

    @classmethod
    def load(cls, caminho, tamanho, inicial="?"):
        chave = (caminho, tamanho)
        if chave in cls._cache:
            return cls._cache[chave]
        img = None
        try:
            if caminho:
                full = caminho if os.path.isabs(caminho) else os.path.join(BASE_DIR, caminho)
                if os.path.exists(full):
                    img = ImageOps.fit(Image.open(full).convert("RGB"), tamanho)
        except Exception as e:
            log.error(f"Falha ao carregar imagem {caminho}", exc=e)
        if img is None:
            img = Image.new("RGB", tamanho, "#c7d2fe")
            d = ImageDraw.Draw(img)
            try:
                fonte = ImageFont.load_default(size=tamanho[0] // 2)
            except TypeError:
                fonte = ImageFont.load_default()
            d.text((tamanho[0] / 2, tamanho[1] / 2), inicial[:1].upper(), fill="#4f6cff", font=fonte, anchor="mm")
        img = img.convert("RGBA")
        mask = Image.new("L", tamanho, 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, tamanho[0] - 1, tamanho[1] - 1), radius=18, fill=255)
        img.putalpha(mask)
        foto = ImageTk.PhotoImage(img)
        cls._cache[chave] = foto
        return foto


def gradiente(w, h):
    base = Image.new("RGB", (256, 1))
    for x in range(256):
        t = x / 255
        base.putpixel((x, 0), tuple(int(GRAD_A[i] + (GRAD_B[i] - GRAD_A[i]) * t) for i in range(3)))
    return ImageTk.PhotoImage(base.resize((max(w, 1), max(h, 1))))


def botao(master, texto, comando, **kw):
    return tk.Button(master, text=texto, command=comando, bg=PRIMARY, fg="white", activebackground="#3a54d6",
                     activeforeground="white", relief="flat", padx=14, pady=6, cursor="hand2", **kw)


PAINEL_BG = "#f3f7ff"


def retangulo_arredondado(canvas, x1, y1, x2, y2, r, **kw):
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2, x2 - r, y2,
           x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return canvas.create_polygon(pts, smooth=True, **kw)


def aplicar_estilo(root):
    """Tema visual (azul #4f6cff, serifa) aplicado a todos os widgets ttk."""
    s = ttk.Style(root)
    try:
        s.theme_use("clam")
    except tk.TclError:
        pass
    s.configure(".", background=PAINEL_BG, font=("Helvetica", 11))
    s.configure("TFrame", background=PAINEL_BG)
    s.configure("TLabel", background=PAINEL_BG, foreground=TEXTO)
    s.configure("TNotebook", background=PAINEL_BG, borderwidth=0)
    s.configure("TNotebook.Tab", padding=(20, 9), font=("Georgia", 12), background="#c9d6ff",
                foreground=TEXTO, borderwidth=0)
    s.map("TNotebook.Tab", background=[("selected", PRIMARY)], foreground=[("selected", "white")])
    s.configure("Treeview", background="white", fieldbackground="white", foreground=TEXTO,
                rowheight=32, font=("Helvetica", 11), borderwidth=0)
    s.configure("Treeview.Heading", background=PRIMARY, foreground="white", font=("Georgia", 11, "bold"),
                relief="flat", padding=6)
    s.map("Treeview.Heading", background=[("active", "#3a54d6")])
    s.map("Treeview", background=[("selected", PRIMARY)], foreground=[("selected", "white")])
    s.configure("TButton", background=PRIMARY, foreground="white", padding=(14, 7),
                font=("Helvetica", 10, "bold"), borderwidth=0, relief="flat")
    s.map("TButton", background=[("active", "#3a54d6"), ("disabled", "#aab6e8")])
    s.configure("TEntry", padding=5)
    s.configure("TCombobox", padding=5)


class CartaoNumero(tk.Canvas):
    """Cartão azul arredondado com um número em destaque (resumo do admin)."""
    W, H = 210, 84

    def __init__(self, master, titulo, bg):
        super().__init__(master, width=self.W, height=self.H, bg=bg, highlightthickness=0)
        retangulo_arredondado(self, 2, 2, self.W - 2, self.H - 2, 22, fill=PRIMARY, outline=PRIMARY)
        self.numero = self.create_text(self.W // 2, 34, text="0", fill="white", font=("Georgia", 28, "bold"))
        self.create_text(self.W // 2, 66, text=titulo, fill="#d7e0ff", font=("Helvetica", 11))

    def definir(self, valor):
        self.itemconfigure(self.numero, text=str(valor))


# ---------------------------------------------------------------- tela inicial
class TelaInicial(tk.Tk):
    CARD_W, CARD_H, GAP = 210, 300, 30

    def __init__(self, db):
        super().__init__()
        aplicar_estilo(self)
        self.db = db
        self.user = None
        self.janela_aberta = None
        self.title("Amor de quatro patas")
        self.geometry("1280x760")
        self.minsize(760, 560)
        self.report_callback_exception = self._erro_tk

        self.canvas = tk.Canvas(self, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.bg = self.canvas.create_image(0, 0, anchor="nw")
        self.titulo = self.canvas.create_text(60, 45, anchor="nw", text="Amor de quatro patas",
                                              font=("Georgia", 36, "bold"), fill=TEXTO)
        self.desc = self.canvas.create_text(60, 130, anchor="nw", font=("Georgia", 16), fill=TEXTO, text=(
            "Acreditamos que todo animal merece cuidado, segurança e uma segunda chance. Somos uma ONG "
            "dedicada ao resgate e acolhimento de animais que precisam de ajuda.\n\nConheça nossos "
            "resgatados e suas histórias."))
        self.sub = self.canvas.create_text(40, 280, anchor="nw", text="Conheça nossos resgatados:",
                                           font=("Georgia", 24, "bold"), fill=TEXTO)
        self.btn_entrar = botao(self, "ENTRAR", self.abrir_login, font=("Georgia", 16))
        self.win_entrar = self.canvas.create_window(0, 30, anchor="ne", window=self.btn_entrar)
        self.cards = []
        self._bg_img = None
        self.canvas.bind("<Configure>", lambda e: self.organizar())
        self.bind_all("<MouseWheel>", self._scroll)
        self.bind_all("<Button-4>", self._scroll)
        self.bind_all("<Button-5>", self._scroll)
        self.carregar_pets()

    def _erro_tk(self, exc, val, tb):
        log.error("Exceção não tratada na interface", exc=(exc, val, tb))
        messagebox.showerror("Erro inesperado", "Ocorreu um erro. Detalhes em error.log.")

    def _scroll(self, e):
        if e.widget.winfo_toplevel() is not self:
            return
        delta = -1 if (e.num == 4 or getattr(e, "delta", 0) > 0) else 1
        self.canvas.yview_scroll(delta * 3, "units")

    @tratar_erros
    def carregar_pets(self):
        for item, _ in self.cards:
            self.canvas.delete(item)
        self.cards = []
        for pet in self.db.listar_pets("disponivel"):
            f = tk.Frame(self.canvas, bg=PRIMARY, cursor="hand2", padx=22, pady=22)
            foto = ImageLoader.load(pet["foto_path"], (170, 170), pet["nome"])
            lbl = tk.Label(f, image=foto, bg=PRIMARY)
            lbl.image = foto
            lbl.pack()
            tk.Label(f, text=f"Nome: {pet['nome']}", bg=PRIMARY, fg="white", font=("Helvetica", 12)).pack(pady=(10, 0))
            tk.Label(f, text=f"Idade: {pet['idade']}", bg=PRIMARY, fg="white", font=("Helvetica", 12)).pack()
            for w in [f] + list(f.winfo_children()):
                w.bind("<Button-1>", lambda e, p=pet: self.clicou_pet(p))
            item = self.canvas.create_window(0, 0, anchor="nw", window=f, width=self.CARD_W, height=self.CARD_H)
            self.cards.append((item, f))
        self.organizar()

    def organizar(self):
        w = max(self.canvas.winfo_width(), 400)
        h = max(self.canvas.winfo_height(), 300)
        self.canvas.coords(self.win_entrar, w - 40, 35)
        self.canvas.itemconfigure(self.desc, width=max(w - 160, 300))
        cols = max(1, (w - 80 + self.GAP) // (self.CARD_W + self.GAP))
        x0, y0 = 40, 340
        for i, (item, _) in enumerate(self.cards):
            r, c = divmod(i, cols)
            self.canvas.coords(item, x0 + c * (self.CARD_W + self.GAP), y0 + r * (self.CARD_H + self.GAP))
        linhas = (len(self.cards) + cols - 1) // cols
        total = max(h, y0 + linhas * (self.CARD_H + self.GAP) + 20)
        self._bg_img = gradiente(w, total)
        self.canvas.itemconfigure(self.bg, image=self._bg_img)
        self.canvas.tag_lower(self.bg)
        self.canvas.configure(scrollregion=(0, 0, w, total))

    def clicou_pet(self, pet):
        if messagebox.askyesno("Faça login", f"Para ver a história completa de {pet['nome']} é preciso "
                               "entrar na sua conta.\n\nDeseja entrar agora?", parent=self):
            self.abrir_login()

    def abrir_login(self):
        if self.janela_aberta and self.janela_aberta.winfo_exists():
            return
        TelaLogin(self, self.db, self.pos_login)

    def pos_login(self, user):
        self.user = user
        self.withdraw()
        cls = TelaAdmin if user["tipo"] == "admin" else TelaTutor
        self.janela_aberta = cls(self, self.db, user)

    def voltar(self):
        self.user = None
        self.janela_aberta = None
        self.deiconify()
        self.carregar_pets()


# ---------------------------------------------------------------- login
class TelaLogin(tk.Toplevel):
    EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

    def __init__(self, home, db, on_success):
        super().__init__(home)
        self.db, self.on_success = db, on_success
        self.title("Entrar - Amor de quatro patas")
        self.geometry("380x400")
        self.resizable(False, False)
        self.transient(home)
        self.grab_set()
        self.configure(bg=PAINEL_BG)
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=12, pady=12)

        t1 = ttk.Frame(nb, padding=20)
        nb.add(t1, text="Entrar")
        self.l_email = self._campo(t1, "E-mail")
        self.l_senha = self._campo(t1, "Senha", show="*")
        ttk.Button(t1, text="Entrar", command=self.entrar).pack(pady=20, fill="x")
        self.l_senha.bind("<Return>", lambda e: self.entrar())

        t2 = ttk.Frame(nb, padding=20)
        nb.add(t2, text="Criar conta")
        self.c_nome = self._campo(t2, "Nome completo")
        self.c_email = self._campo(t2, "E-mail")
        self.c_senha = self._campo(t2, "Senha (mín. 6 caracteres)", show="*")
        ttk.Button(t2, text="Cadastrar", command=self.cadastrar).pack(pady=14, fill="x")
        self.l_email.focus()

    def _campo(self, pai, rotulo, **kw):
        ttk.Label(pai, text=rotulo).pack(anchor="w", pady=(8, 0))
        e = ttk.Entry(pai, **kw)
        e.pack(fill="x")
        return e

    @tratar_erros
    def entrar(self):
        email, senha = self.l_email.get().strip(), self.l_senha.get()
        if not email or not senha:
            return messagebox.showwarning("Atenção", "Informe e-mail e senha.", parent=self)
        user = self.db.autenticar(email, senha)
        if not user:
            return messagebox.showerror("Erro", "E-mail ou senha incorretos.", parent=self)
        self.destroy()
        self.on_success(user)

    @tratar_erros
    def cadastrar(self):
        nome, email, senha = self.c_nome.get().strip(), self.c_email.get().strip(), self.c_senha.get()
        if not nome or not self.EMAIL_RE.match(email):
            return messagebox.showwarning("Atenção", "Informe nome e um e-mail válido.", parent=self)
        if len(senha) < 6:
            return messagebox.showwarning("Atenção", "A senha deve ter ao menos 6 caracteres.", parent=self)
        self.db.criar_usuario(nome, email, senha)
        messagebox.showinfo("Pronto", "Conta criada! Agora é só entrar.", parent=self)
        self.l_email.delete(0, "end")
        self.l_email.insert(0, email)
        self.l_senha.focus()


# ---------------------------------------------------------------- base das janelas logadas
class JanelaLogada(tk.Toplevel):
    """Janela com fundo em degradê, título da ONG e um painel claro arredondado (self.corpo)."""

    def __init__(self, home, db, user, titulo, geometria, subtitulo):
        super().__init__(home)
        self.home, self.db, self.user = home, db, user
        self.title(titulo)
        self.geometry(geometria)
        self.minsize(960, 620)
        self.protocol("WM_DELETE_WINDOW", self.sair)
        self.cv = tk.Canvas(self, highlightthickness=0)
        self.cv.pack(fill="both", expand=True)
        self._bg = self.cv.create_image(0, 0, anchor="nw")
        self.cv.create_text(40, 22, anchor="nw", text="Amor de quatro patas", font=("Georgia", 30, "bold"), fill=TEXTO)
        self.cv.create_text(42, 72, anchor="nw", text=f"{subtitulo}  |  Olá, {user['nome']}",
                            font=("Georgia", 14), fill=TEXTO)
        self._painel = None
        self._bg_img = None
        self._job = None
        self.corpo = tk.Frame(self.cv, bg=PAINEL_BG)
        self._win_corpo = self.cv.create_window(0, 0, anchor="nw", window=self.corpo)
        self._win_sair = self.cv.create_window(0, 0, anchor="ne",
                                               window=botao(self.cv, "SAIR", self.sair, font=("Georgia", 14)))
        self.cv.bind("<Configure>", self._agendar)

    def _agendar(self, _e=None):
        if self._job:
            self.after_cancel(self._job)
        self._job = self.after(30, self._desenhar)

    def _desenhar(self):
        self._job = None
        w, h = max(self.cv.winfo_width(), 600), max(self.cv.winfo_height(), 400)
        self._bg_img = gradiente(w, h)
        self.cv.itemconfigure(self._bg, image=self._bg_img)
        if self._painel:
            self.cv.delete(self._painel)
        self._painel = retangulo_arredondado(self.cv, 24, 110, w - 24, h - 24, 28, fill=PAINEL_BG, outline=PAINEL_BG)
        self.cv.tag_lower(self._painel)
        self.cv.tag_lower(self._bg)
        self.cv.coords(self._win_corpo, 46, 130)
        self.cv.itemconfigure(self._win_corpo, width=w - 92, height=h - 24 - 130 - 18)
        self.cv.coords(self._win_sair, w - 40, 32)

    def sair(self):
        self.destroy()
        self.home.voltar()


# ---------------------------------------------------------------- tutor
class CartaoPet(tk.Canvas):
    """Cartão azul arredondado de um pet (foto, nome e idade), igual ao da tela inicial."""
    W, H = 170, 222

    def __init__(self, master, pet, ao_clicar, bg):
        super().__init__(master, width=self.W, height=self.H, bg=bg, highlightthickness=0, cursor="hand2")
        self.fundo = retangulo_arredondado(self, 3, 3, self.W - 3, self.H - 3, 24, fill=PRIMARY,
                                           outline=PRIMARY, width=3)
        self.foto = ImageLoader.load(pet["foto_path"], (124, 124), pet["nome"])
        self.create_image(self.W // 2, 18, anchor="n", image=self.foto)
        self.create_text(self.W // 2, 160, text=f"Nome: {pet['nome']}", fill="white", font=("Helvetica", 12))
        self.create_text(self.W // 2, 180, text=f"Idade: {pet['idade']}", fill="white", font=("Helvetica", 12))
        self.aviso = self.create_text(self.W // 2, 204, text="", fill="#d7e0ff", font=("Helvetica", 9, "bold"))
        self.bind("<Button-1>", lambda e: ao_clicar(pet["id"]))

    def marcar(self, na_lista):
        self.itemconfigure(self.aviso, text="NA LISTA DE ESPERA" if na_lista else "")

    def selecionar(self, sim):
        self.itemconfigure(self.fundo, outline="#1b2a8a" if sim else PRIMARY)


class TelaTutor(JanelaLogada):
    COLS = 3

    def __init__(self, home, db, user):
        super().__init__(home, db, user, "Amor de quatro patas - Área do tutor", "1240x780", "Área do tutor")
        self.pet_atual = None
        self.cartoes = {}
        self.interesses = {}
        nb = ttk.Notebook(self.corpo)
        nb.pack(fill="both", expand=True)

        # aba pets
        aba = ttk.Frame(nb, padding=12)
        nb.add(aba, text="Pets para adoção")
        esq = tk.Frame(aba, bg=PAINEL_BG)
        esq.pack(side="left", fill="y")
        largura = self.COLS * (CartaoPet.W + 14) + 8
        self.cv_cards = tk.Canvas(esq, width=largura, bg=PAINEL_BG, highlightthickness=0)
        sb = ttk.Scrollbar(esq, command=self.cv_cards.yview)
        self.cv_cards.configure(yscrollcommand=sb.set)
        self.cv_cards.pack(side="left", fill="y")
        sb.pack(side="left", fill="y")
        dir_ = tk.Frame(aba, bg=PAINEL_BG, padx=20)
        dir_.pack(side="left", fill="both", expand=True)
        self.foto = tk.Label(dir_, bg=PAINEL_BG)
        self.foto.pack(anchor="w")
        self.lbl_nome = tk.Label(dir_, bg=PAINEL_BG, fg=TEXTO, font=("Georgia", 22, "bold"), anchor="w")
        self.lbl_nome.pack(fill="x", pady=(8, 4))
        self.detalhes = tk.Text(dir_, wrap="word", relief="flat", bg="white", font=("Georgia", 12),
                                state="disabled", padx=12, pady=10, height=10)
        self.detalhes.tag_configure("b", font=("Georgia", 12, "bold"), foreground=PRIMARY)
        self.detalhes.pack(fill="both", expand=True, pady=8)
        self.btn_lista = botao(dir_, "Entrar na lista de espera", self.alternar_interesse, font=("Georgia", 13))
        self.btn_lista.pack(anchor="w")

        # aba interesses
        aba2 = ttk.Frame(nb, padding=12)
        nb.add(aba2, text="Meus interesses")
        self.tree_int = ttk.Treeview(aba2, columns=("pet", "data", "status"), show="headings")
        for c, t in (("pet", "Pet"), ("data", "Data"), ("status", "Situação")):
            self.tree_int.heading(c, text=t)
        self.tree_int.pack(fill="both", expand=True)
        ttk.Button(aba2, text="Remover da lista de espera", command=self.remover_interesse).pack(pady=10, anchor="e")

        self.bind("<MouseWheel>", self._rolar)
        self.bind("<Button-4>", self._rolar)
        self.bind("<Button-5>", self._rolar)
        self.atualizar()

    def _rolar(self, e):
        if not str(e.widget).startswith(str(self.cv_cards)):
            return
        d = -1 if (e.num == 4 or getattr(e, "delta", 0) > 0) else 1
        self.cv_cards.yview_scroll(d * 2, "units")

    @tratar_erros
    def atualizar(self):
        pets = self.db.listar_pets("disponivel")
        self.interesses = {i["pet_id"]: i for i in self.db.interesses_do_usuario(self.user["id"])}
        for c in self.cartoes.values():
            c.destroy()
        self.cartoes = {}
        self.cv_cards.delete("all")
        for n, p in enumerate(pets):
            c = CartaoPet(self.cv_cards, p, self.selecionar, PAINEL_BG)
            lin, col = divmod(n, self.COLS)
            self.cv_cards.create_window(8 + col * (CartaoPet.W + 14), 8 + lin * (CartaoPet.H + 14),
                                        anchor="nw", window=c)
            c.marcar(p["id"] in self.interesses)
            self.cartoes[p["id"]] = c
        linhas = (len(pets) + self.COLS - 1) // self.COLS
        self.cv_cards.configure(scrollregion=(0, 0, self.COLS * (CartaoPet.W + 14) + 8,
                                              8 + linhas * (CartaoPet.H + 14)))
        limpar(self.tree_int)
        for i in self.interesses.values():
            self.tree_int.insert("", "end", iid=str(i["id"]), values=(
                i["pet_nome"], fmt_data(i["data_interesse"]), i["status"].capitalize()))
        if self.pet_atual not in self.cartoes:
            self.pet_atual = None
        self.selecionar(self.pet_atual)

    def selecionar(self, pid=None):
        self.pet_atual = pid
        for i, c in self.cartoes.items():
            c.selecionar(i == pid)
        self.mostrar_pet()

    @tratar_erros
    def mostrar_pet(self):
        self.detalhes.configure(state="normal")
        self.detalhes.delete("1.0", "end")
        if not self.pet_atual:
            self.lbl_nome.configure(text="Escolha um pet")
            self.detalhes.insert("end", "Clique em um dos cartões para ver a história, a saúde e a "
                                        "personalidade do pet.")
            self.detalhes.configure(state="disabled")
            self.foto.configure(image="")
            self.btn_lista.configure(state="disabled", text="Entrar na lista de espera")
            return
        pet = self.db.obter_pet(self.pet_atual)
        img = ImageLoader.load(pet["foto_path"], (220, 220), pet["nome"])
        self.foto.configure(image=img)
        self.foto.image = img
        self.lbl_nome.configure(text=f"{pet['nome']} - {pet['especie']}, {pet['idade']} ano(s)")
        for rot, chave in (("Estado de saúde", "saude"), ("Origem", "origem"),
                           ("Personalidade", "personalidade"), ("História", "historia")):
            self.detalhes.insert("end", rot + "\n", "b")
            self.detalhes.insert("end", (pet[chave] or "Não informado") + "\n\n")
        self.detalhes.configure(state="disabled")
        self.btn_lista.configure(state="normal",
                                 text="Sair da lista de espera" if pet["id"] in self.interesses
                                 else "Entrar na lista de espera")

    @tratar_erros
    def alternar_interesse(self):
        if not self.pet_atual:
            return
        if self.pet_atual in self.interesses:
            self.db.remover_interesse(self.interesses[self.pet_atual]["id"])
        else:
            self.db.adicionar_interesse(self.user["id"], self.pet_atual)
            messagebox.showinfo("Lista de espera", "Interesse registrado! A ONG entrará em contato.", parent=self)
        self.atualizar()

    @tratar_erros
    def remover_interesse(self):
        sel = self.tree_int.selection()
        if sel:
            self.db.remover_interesse(int(sel[0]))
            self.atualizar()


# ---------------------------------------------------------------- formulário de pet
class PetForm(tk.Toplevel):
    def __init__(self, master, db, pet=None, on_save=None):
        super().__init__(master)
        self.db, self.pet, self.on_save = db, pet, on_save
        self.foto_origem = None
        self.title("Editar pet" if pet else "Novo pet")
        self.transient(master)
        self.grab_set()
        self.configure(bg=PAINEL_BG)
        f = ttk.Frame(self, padding=16)
        f.pack(fill="both", expand=True)
        self.v = {k: tk.StringVar(value=str(pet[k]) if pet and pet[k] is not None else d)
                  for k, d in (("nome", ""), ("especie", "Cachorro"), ("idade", "0"),
                               ("foto_path", ""), ("status", "disponivel"))}
        r = 0
        ttk.Label(f, text="Nome").grid(row=r, column=0, sticky="w")
        ttk.Entry(f, textvariable=self.v["nome"], width=40).grid(row=r, column=1, columnspan=2, sticky="ew", pady=3)
        r += 1
        ttk.Label(f, text="Espécie").grid(row=r, column=0, sticky="w")
        ttk.Combobox(f, textvariable=self.v["especie"], values=["Cachorro", "Gato", "Outro"]).grid(row=r, column=1, sticky="ew", pady=3)
        r += 1
        ttk.Label(f, text="Idade (anos)").grid(row=r, column=0, sticky="w")
        ttk.Spinbox(f, from_=0, to=40, textvariable=self.v["idade"]).grid(row=r, column=1, sticky="ew", pady=3)
        r += 1
        ttk.Label(f, text="Status").grid(row=r, column=0, sticky="w")
        ttk.Combobox(f, textvariable=self.v["status"], values=["disponivel", "adotado"], state="readonly").grid(row=r, column=1, sticky="ew", pady=3)
        r += 1
        ttk.Label(f, text="Foto").grid(row=r, column=0, sticky="w")
        ttk.Entry(f, textvariable=self.v["foto_path"]).grid(row=r, column=1, sticky="ew", pady=3)
        ttk.Button(f, text="Escolher...", command=self.escolher_foto).grid(row=r, column=2, padx=4)
        self.textos = {}
        for rot, chave in (("Estado de saúde", "saude"), ("Origem", "origem"),
                           ("Personalidade", "personalidade"), ("História", "historia")):
            r += 1
            ttk.Label(f, text=rot).grid(row=r, column=0, sticky="nw", pady=3)
            t = tk.Text(f, width=40, height=3, wrap="word")
            t.grid(row=r, column=1, columnspan=2, sticky="ew", pady=3)
            if pet and pet[chave]:
                t.insert("1.0", pet[chave])
            self.textos[chave] = t
        r += 1
        ttk.Button(f, text="Salvar", command=self.salvar).grid(row=r, column=1, pady=12, sticky="e")
        ttk.Button(f, text="Cancelar", command=self.destroy).grid(row=r, column=2, pady=12)
        f.columnconfigure(1, weight=1)

    def escolher_foto(self):
        p = filedialog.askopenfilename(parent=self, filetypes=[("Imagens", "*.jpg *.jpeg *.png *.webp")])
        if p:
            self.foto_origem = p
            self.v["foto_path"].set(p)

    @tratar_erros
    def salvar(self):
        nome = self.v["nome"].get().strip()
        try:
            idade = int(self.v["idade"].get())
            if idade < 0:
                raise ValueError
        except ValueError:
            return messagebox.showwarning("Atenção", "Idade deve ser um número inteiro positivo.", parent=self)
        if not nome:
            return messagebox.showwarning("Atenção", "Informe o nome do pet.", parent=self)
        foto = self.v["foto_path"].get().strip()
        if self.foto_origem:  # copia a foto escolhida para a pasta images/
            os.makedirs(IMAGES_DIR, exist_ok=True)
            ext = os.path.splitext(self.foto_origem)[1].lower()
            destino = f"{re.sub(r'[^a-z0-9]', '', nome.lower()) or 'pet'}_{int(time.time())}{ext}"
            shutil.copy(self.foto_origem, os.path.join(IMAGES_DIR, destino))
            foto = f"images/{destino}"
        dados = {"nome": nome, "especie": self.v["especie"].get() or "Outro", "idade": idade, "foto_path": foto,
                 "status": self.v["status"].get(),
                 **{k: t.get("1.0", "end").strip() for k, t in self.textos.items()}}
        if self.pet:
            self.db.atualizar_pet(self.pet["id"], dados)
        else:
            self.db.criar_pet(dados)
        self.destroy()
        if self.on_save:
            self.on_save()


# ---------------------------------------------------------------- admin
class TelaAdmin(JanelaLogada):
    def __init__(self, home, db, user):
        super().__init__(home, db, user, "Amor de quatro patas - Painel administrativo", "1280x800",
                         "Painel administrativo")
        resumo = tk.Frame(self.corpo, bg=PAINEL_BG)
        resumo.pack(fill="x", pady=(0, 12))
        self.stats = {}
        for chave, tit in (("disp", "Pets disponíveis"), ("adot", "Pets adotados"),
                           ("tut", "Tutores cadastrados"), ("esp", "Aguardando adoção")):
            c = CartaoNumero(resumo, tit, PAINEL_BG)
            c.pack(side="left", padx=(0, 14))
            self.stats[chave] = c
        nb = ttk.Notebook(self.corpo)
        nb.pack(fill="both", expand=True)
        self._aba_pets(nb)
        self._aba_tutores(nb)
        self._aba_espera(nb)
        self._aba_graficos(nb)
        nb.bind("<<NotebookTabChanged>>", lambda e: self.atualizar())
        self.atualizar()

    def _tabela(self, pai, colunas, lado="top"):
        fr = ttk.Frame(pai)
        fr.pack(fill="both", expand=True, side=lado)
        tree = ttk.Treeview(fr, columns=[c[0] for c in colunas], show="headings")
        for c, t, w in colunas:
            tree.heading(c, text=t)
            tree.column(c, width=w)
        sb = ttk.Scrollbar(fr, command=tree.yview)
        tree.configure(yscrollcommand=sb.set)
        tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        return tree

    def _selecionado(self, tree, msg="Selecione um item na tabela."):
        sel = tree.selection()
        if not sel:
            messagebox.showinfo("Atenção", msg, parent=self)
            return None
        return int(sel[0])

    # --- pets
    def _aba_pets(self, nb):
        aba = ttk.Frame(nb, padding=10)
        nb.add(aba, text="Pets")
        barra = ttk.Frame(aba)
        barra.pack(fill="x", pady=(0, 8))
        for t, c in (("Adicionar", self.novo_pet), ("Editar", self.editar_pet), ("Excluir", self.excluir_pet)):
            ttk.Button(barra, text=t, command=c).pack(side="left", padx=(0, 8))
        meio = ttk.Frame(aba)
        meio.pack(fill="both", expand=True)
        lado = tk.Frame(meio, bg=PAINEL_BG, padx=16)
        lado.pack(side="right", fill="y")
        self.prev_foto = tk.Label(lado, bg=PAINEL_BG)
        self.prev_foto.pack(pady=(0, 8))
        self.prev_nome = tk.Label(lado, bg=PAINEL_BG, fg=TEXTO, font=("Georgia", 16, "bold"),
                                  text="Selecione um pet", wraplength=230)
        self.prev_nome.pack()
        self.prev_info = tk.Label(lado, bg=PAINEL_BG, fg=TEXTO, font=("Georgia", 11), justify="left",
                                  wraplength=230)
        self.prev_info.pack(pady=8)
        self.t_pets = self._tabela(meio, [("nome", "Nome", 130), ("especie", "Espécie", 90), ("idade", "Idade", 60),
                                          ("status", "Status", 90), ("saude", "Saúde", 300)], "left")
        self.t_pets.bind("<Double-1>", lambda e: self.editar_pet())
        self.t_pets.bind("<<TreeviewSelect>>", lambda e: self.mostrar_preview())

    @tratar_erros
    def mostrar_preview(self):
        sel = self.t_pets.selection()
        if not sel:
            self.prev_foto.configure(image="")
            self.prev_nome.configure(text="Selecione um pet")
            self.prev_info.configure(text="")
            return
        p = self.db.obter_pet(int(sel[0]))
        if not p:
            return
        img = ImageLoader.load(p["foto_path"], (200, 200), p["nome"])
        self.prev_foto.configure(image=img)
        self.prev_foto.image = img
        self.prev_nome.configure(text=f"{p['nome']}, {p['idade']} ano(s)")
        self.prev_info.configure(text=f"Origem: {p['origem'] or '-'}\n\nPersonalidade: {p['personalidade'] or '-'}")

    @tratar_erros
    def novo_pet(self):
        PetForm(self, self.db, None, self.atualizar)

    @tratar_erros
    def editar_pet(self):
        pid = self._selecionado(self.t_pets)
        if pid:
            PetForm(self, self.db, self.db.obter_pet(pid), self.atualizar)

    @tratar_erros
    def excluir_pet(self):
        pid = self._selecionado(self.t_pets)
        if pid and messagebox.askyesno("Confirmar", "Excluir este pet e sua lista de espera?", parent=self):
            self.db.excluir_pet(pid)
            self.atualizar()

    # --- tutores
    def _aba_tutores(self, nb):
        aba = ttk.Frame(nb, padding=8)
        nb.add(aba, text="Tutores")
        barra = ttk.Frame(aba)
        barra.pack(fill="x", pady=(0, 8))
        for t, c in (("Ver interesses", self.ver_interesses), ("Alternar admin/tutor", self.alternar_tipo),
                     ("Excluir", self.excluir_tutor)):
            ttk.Button(barra, text=t, command=c).pack(side="left", padx=(0, 6))
        self.t_tutores = self._tabela(aba, [("nome", "Nome", 200), ("email", "E-mail", 240), ("tipo", "Tipo", 80),
                                            ("criado", "Cadastro", 140), ("int", "Interesses", 80)])

    @tratar_erros
    def ver_interesses(self):
        uid = self._selecionado(self.t_tutores)
        if uid:
            ints = self.db.interesses_do_usuario(uid)
            txt = "\n".join(f"- {i['pet_nome']} ({i['status']})" for i in ints) or "Nenhum interesse registrado."
            messagebox.showinfo("Interesses do tutor", txt, parent=self)

    @tratar_erros
    def alternar_tipo(self):
        uid = self._selecionado(self.t_tutores)
        if not uid:
            return
        if uid == self.user["id"]:
            return messagebox.showwarning("Atenção", "Você não pode alterar o próprio tipo.", parent=self)
        atual = self.t_tutores.set(str(uid), "tipo")
        self.db.alterar_tipo_usuario(uid, "tutor" if atual == "admin" else "admin")
        self.atualizar()

    @tratar_erros
    def excluir_tutor(self):
        uid = self._selecionado(self.t_tutores)
        if not uid:
            return
        if uid == self.user["id"]:
            return messagebox.showwarning("Atenção", "Você não pode excluir a si mesmo.", parent=self)
        if messagebox.askyesno("Confirmar", "Excluir este usuário?", parent=self):
            self.db.excluir_usuario(uid)
            self.atualizar()

    # --- lista de espera
    def _aba_espera(self, nb):
        aba = ttk.Frame(nb, padding=8)
        nb.add(aba, text="Lista de espera")
        barra = ttk.Frame(aba)
        barra.pack(fill="x", pady=(0, 8))
        ttk.Label(barra, text="Pet:").pack(side="left")
        self.filtro = ttk.Combobox(barra, state="readonly", width=20)
        self.filtro.pack(side="left", padx=6)
        self.filtro.bind("<<ComboboxSelected>>", lambda e: self.atualizar_espera())
        for t, c in (("Concluir adoção", self.concluir), ("Recusar", self.recusar), ("Remover", self.remover_espera)):
            ttk.Button(barra, text=t, command=c).pack(side="left", padx=(6, 0))
        self.t_espera = self._tabela(aba, [("pet", "Pet", 130), ("tutor", "Tutor", 180), ("email", "E-mail", 220),
                                           ("data", "Data", 130), ("status", "Situação", 100)])
        self.mapa_pets = {}

    @tratar_erros
    def atualizar_espera(self):
        pets = self.db.listar_pets()
        self.mapa_pets = {p["nome"]: p["id"] for p in pets}
        self.filtro["values"] = ["Todos"] + list(self.mapa_pets)
        if not self.filtro.get():
            self.filtro.set("Todos")
        pid = self.mapa_pets.get(self.filtro.get())
        limpar(self.t_espera)
        for i in self.db.listar_lista_espera(pid):
            self.t_espera.insert("", "end", iid=str(i["id"]), values=(
                i["pet_nome"], i["tutor_nome"], i["tutor_email"], fmt_data(i["data_interesse"]), i["status"].capitalize()))

    @tratar_erros
    def concluir(self):
        iid = self._selecionado(self.t_espera)
        if iid and messagebox.askyesno("Confirmar", "Aprovar este tutor e marcar o pet como adotado?\n"
                                       "Os demais interessados serão recusados.", parent=self):
            self.db.concluir_adocao(iid)
            self.atualizar()

    @tratar_erros
    def recusar(self):
        iid = self._selecionado(self.t_espera)
        if iid:
            self.db.atualizar_status_interesse(iid, "recusado")
            self.atualizar()

    @tratar_erros
    def remover_espera(self):
        iid = self._selecionado(self.t_espera)
        if iid:
            self.db.remover_interesse(iid)
            self.atualizar()

    # --- gráficos
    def _aba_graficos(self, nb):
        aba = ttk.Frame(nb, padding=8)
        nb.add(aba, text="Gráficos")
        barra = ttk.Frame(aba)
        barra.pack(fill="x")
        self.cb_graf = ttk.Combobox(barra, state="readonly", width=30,
                                    values=["Pets por espécie", "Interessados por pet", "Pets por status"])
        self.cb_graf.set("Interessados por pet")
        self.cb_graf.pack(side="left")
        self.cb_graf.bind("<<ComboboxSelected>>", lambda e: self.desenhar())
        self.fig = Figure(figsize=(7, 4.5), dpi=100)
        self.canvas_fig = FigureCanvasTkAgg(self.fig, master=aba)
        self.canvas_fig.get_tk_widget().pack(fill="both", expand=True, pady=8)

    @tratar_erros
    def desenhar(self):
        tipo = self.cb_graf.get()
        fonte = {"Pets por espécie": self.db.stats_por_especie, "Pets por status": self.db.stats_por_status,
                 "Interessados por pet": self.db.stats_interessados_por_pet}[tipo]
        dados = fonte()
        self.fig.clear()
        ax = self.fig.add_subplot(111)
        if not dados or not any(d["total"] for d in dados):
            ax.text(0.5, 0.5, "Sem dados para exibir", ha="center", va="center")
            ax.axis("off")
        elif tipo == "Pets por espécie":
            ax.pie([d["total"] for d in dados], labels=[d["rotulo"] for d in dados], autopct="%1.0f%%", startangle=90)
        else:
            ax.bar([str(d["rotulo"]) for d in dados], [d["total"] for d in dados], color=PRIMARY)
            ax.set_ylabel("Quantidade")
            ax.yaxis.set_major_locator(MaxNLocator(integer=True))
            ax.tick_params(axis="x", rotation=30)
        ax.set_title(tipo)
        self.fig.tight_layout()
        self.canvas_fig.draw()

    # --- atualização geral
    @tratar_erros
    def atualizar(self):
        sel_pet = self.t_pets.selection()
        limpar(self.t_pets)
        pets = self.db.listar_pets()
        for p in pets:
            self.t_pets.insert("", "end", iid=str(p["id"]), values=(
                p["nome"], p["especie"], p["idade"], p["status"], (p["saude"] or "")[:80]))
        if sel_pet and self.t_pets.exists(sel_pet[0]):
            self.t_pets.selection_set(sel_pet[0])
        self.mostrar_preview()
        limpar(self.t_tutores)
        usuarios = self.db.listar_usuarios()
        for u in usuarios:
            self.t_tutores.insert("", "end", iid=str(u["id"]), values=(
                u["nome"], u["email"], u["tipo"], fmt_data(u["criado_em"]), u["interesses"]))
        self.atualizar_espera()
        self.desenhar()
        self.stats["disp"].definir(sum(1 for p in pets if p["status"] == "disponivel"))
        self.stats["adot"].definir(sum(1 for p in pets if p["status"] == "adotado"))
        self.stats["tut"].definir(sum(1 for u in usuarios if u["tipo"] == "tutor"))
        self.stats["esp"].definir(sum(1 for i in self.db.listar_lista_espera() if i["status"] == "aguardando"))
