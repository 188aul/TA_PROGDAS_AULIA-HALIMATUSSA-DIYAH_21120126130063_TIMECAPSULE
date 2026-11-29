import json
import os
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from collections import deque


# =========================================================
# KONFIGURASI
# =========================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FILE_DATA = os.path.join(BASE_DIR, "timecapsule_data.json")

WARNA_LATAR = "#F3F1FA"
WARNA_UTAMA = "#302B50"
WARNA_AKSI = "#6557A5"
WARNA_HIJAU = "#39845E"
WARNA_MERAH = "#B83B4B"

DESAIN_SURAT = {
    "Klasik": {
        "background": "#F5E6C8",
        "foreground": "#59432E",
        "judul": "#7B4F28",
        "font": "Georgia",
    },
    "Pastel": {
        "background": "#FCE4EC",
        "foreground": "#70465C",
        "judul": "#C05B83",
        "font": "Arial",
    },
    "Malam": {
        "background": "#252B48",
        "foreground": "#F1E8D8",
        "judul": "#D9B86C",
        "font": "Georgia",
    },
    "Bunga": {
        "background": "#E8F3E8",
        "foreground": "#3F6048",
        "judul": "#668B65",
        "font": "Georgia",
    },
}


# =========================================================
# MODEL DATA
# =========================================================

class Kapsul:
    def __init__(
        self,
        kode,
        pembuat,
        judul,
        kategori,
        pesan,
        tanggal_dibuat,
        waktu_buka,
        desain,
        status="Terkunci",
        sudah_dinotifikasi=False,
    ):
        self.kode = kode
        self.pembuat = pembuat
        self.judul = judul
        self.kategori = kategori
        self.pesan = pesan
        self.tanggal_dibuat = tanggal_dibuat
        self.waktu_buka = waktu_buka
        self.desain = desain
        self.status = status
        self.sudah_dinotifikasi = sudah_dinotifikasi


# =========================================================
# APLIKASI UTAMA
# =========================================================

class TimeCapsule:
    def __init__(self, root):
        self.root = root
        self.root.title("TimeCapsule - Digital Letters")
        self.root.geometry("1150x760")
        self.root.minsize(900, 650)
        self.root.configure(bg=WARNA_LATAR)

        self.daftar_kapsul = []
        self.antrean = deque()
        self.undo_stack = []
        self.log_aktivitas = []
        self.nomor_kapsul = 1

        self.scroll_canvases = {}
        self._scroll_remainder = 0.0
        self._sedang_memeriksa = False

        self.muat_data()
        self.buat_tampilan()
        self.perbarui_data()

        self.root.protocol("WM_DELETE_WINDOW", self.tutup_aplikasi)
        self.root.after(1000, self.pemeriksaan_waktu)

    # -----------------------------------------------------
    # PENYIMPANAN DAN PEMUATAN DATA
    # -----------------------------------------------------

    def simpan_data(self):
        data = {
            "nomor_kapsul": self.nomor_kapsul,
            "surat": [
                {
                    "kode": k.kode,
                    "pembuat": k.pembuat,
                    "judul": k.judul,
                    "kategori": k.kategori,
                    "pesan": k.pesan,
                    "tanggal_dibuat": k.tanggal_dibuat.isoformat(),
                    "waktu_buka": k.waktu_buka.isoformat(),
                    "desain": k.desain,
                    "status": k.status,
                    "sudah_dinotifikasi": k.sudah_dinotifikasi,
                }
                for k in self.daftar_kapsul
            ],
            "riwayat": self.log_aktivitas,
        }

        file_sementara = FILE_DATA + ".tmp"
        try:
            with open(file_sementara, "w", encoding="utf-8") as file:
                json.dump(data, file, indent=4, ensure_ascii=False)
            os.replace(file_sementara, FILE_DATA)
            return True
        except OSError as error:
            try:
                if os.path.exists(file_sementara):
                    os.remove(file_sementara)
            except OSError:
                pass
            messagebox.showerror(
                "Kesalahan Penyimpanan",
                f"Data gagal disimpan:\n{error}",
                parent=self.root,
            )
            return False

    def muat_data(self):
        if not os.path.exists(FILE_DATA):
            return

        try:
            with open(FILE_DATA, "r", encoding="utf-8") as file:
                data = json.load(file)

            self.nomor_kapsul = max(1, int(data.get("nomor_kapsul", 1)))
            riwayat = data.get("riwayat", [])
            self.log_aktivitas = riwayat if isinstance(riwayat, list) else []

            for item in data.get("surat", []):
                desain = item.get("desain", "Klasik")
                if desain not in DESAIN_SURAT:
                    desain = "Klasik"

                status = item.get("status", "Terkunci")
                if status not in ("Terkunci", "Sudah Dibuka"):
                    status = "Terkunci"

                kapsul = Kapsul(
                    kode=str(item["kode"]),
                    pembuat=str(item["pembuat"]),
                    judul=str(item["judul"]),
                    kategori=str(item["kategori"]),
                    pesan=str(item["pesan"]),
                    tanggal_dibuat=datetime.fromisoformat(item["tanggal_dibuat"]),
                    waktu_buka=datetime.fromisoformat(item["waktu_buka"]),
                    desain=desain,
                    status=status,
                    sudah_dinotifikasi=bool(item.get("sudah_dinotifikasi", False)),
                )
                self.daftar_kapsul.append(kapsul)

            # Pastikan nomor berikutnya tidak menggunakan kode yang sudah ada.
            nomor_terbesar = 0
            for kapsul in self.daftar_kapsul:
                try:
                    nomor_terbesar = max(nomor_terbesar, int(kapsul.kode[2:]))
                except (ValueError, TypeError):
                    continue
            self.nomor_kapsul = max(self.nomor_kapsul, nomor_terbesar + 1)

        except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as error:
            messagebox.showerror(
                "Kesalahan Data",
                f"Data tidak dapat dimuat:\n{error}\n\n"
                "Periksa file timecapsule_data.json.",
                parent=self.root,
            )

    def tutup_aplikasi(self):
        self.simpan_data()
        self.root.destroy()

    # -----------------------------------------------------
    # PEMBUATAN TAMPILAN DAN AREA SCROLL
    # -----------------------------------------------------

    def buat_tampilan(self):
        header = tk.Frame(self.root, bg=WARNA_UTAMA, height=105)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(
            header,
            text="TIME CAPSULE",
            font=("Georgia", 25, "bold"),
            fg="white",
            bg=WARNA_UTAMA,
        ).pack(pady=(17, 2))

        tk.Label(
            header,
            text="Write Today, Open in the Future",
            font=("Arial", 11),
            fg="#D8D1F0",
            bg=WARNA_UTAMA,
        ).pack()

        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(
            "TNotebook.Tab",
            font=("Arial", 10, "bold"),
            padding=[18, 11],
        )
        style.configure("Treeview", rowheight=30, font=("Arial", 9))
        style.configure("Treeview.Heading", font=("Arial", 9, "bold"))

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=15, pady=15)

        self.tab_dashboard = tk.Frame(self.notebook, bg=WARNA_LATAR)
        self.tab_buat = tk.Frame(self.notebook, bg=WARNA_LATAR)
        self.tab_daftar = tk.Frame(self.notebook, bg=WARNA_LATAR)
        self.tab_riwayat = tk.Frame(self.notebook, bg=WARNA_LATAR)

        self.konten_dashboard = self.buat_area_scroll(self.tab_dashboard)
        self.konten_buat = self.buat_area_scroll(self.tab_buat)
        self.konten_daftar = self.buat_area_scroll(self.tab_daftar)
        self.konten_riwayat = self.buat_area_scroll(self.tab_riwayat)

        self.notebook.add(self.tab_dashboard, text="Dashboard")
        self.notebook.add(self.tab_buat, text="Buat Surat")
        self.notebook.add(self.tab_daftar, text="Daftar Surat")
        self.notebook.add(self.tab_riwayat, text="Riwayat")

        self.buat_dashboard()
        self.buat_form()
        self.buat_daftar()
        self.buat_riwayat()

        self.root.bind_all("<MouseWheel>", self.scroll_mouse)
        self.root.bind_all("<Button-4>", self.scroll_linux)
        self.root.bind_all("<Button-5>", self.scroll_linux)

    def buat_area_scroll(self, parent):
        wadah = tk.Frame(parent, bg=WARNA_LATAR)
        wadah.pack(fill="both", expand=True)

        canvas = tk.Canvas(wadah, bg=WARNA_LATAR, highlightthickness=0)
        scrollbar = ttk.Scrollbar(wadah, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        konten = tk.Frame(canvas, bg=WARNA_LATAR)
        window_id = canvas.create_window((0, 0), window=konten, anchor="nw")

        def perbarui_area(_event=None):
            canvas.configure(scrollregion=canvas.bbox("all"))

        def sesuaikan_lebar(event):
            canvas.itemconfigure(window_id, width=event.width)

        konten.bind("<Configure>", perbarui_area)
        canvas.bind("<Configure>", sesuaikan_lebar)
        self.scroll_canvases[parent] = canvas
        return konten

    def scroll_mouse(self, event):
        tab_id = self.notebook.select()
        if not tab_id:
            return "break"

        tab_aktif = self.notebook.nametowidget(tab_id)
        canvas = self.scroll_canvases.get(tab_aktif)
        if canvas is None or not event.delta:
            return "break"

        if abs(event.delta) >= 120:
            gerakan = -event.delta / 120.0
        else:
            gerakan = -event.delta / 10.0

        self._scroll_remainder += gerakan
        langkah = int(self._scroll_remainder)
        if langkah:
            canvas.yview_scroll(langkah, "units")
            self._scroll_remainder -= langkah
        return "break"

    def scroll_linux(self, event):
        tab_id = self.notebook.select()
        if not tab_id:
            return "break"
        tab_aktif = self.notebook.nametowidget(tab_id)
        canvas = self.scroll_canvases.get(tab_aktif)
        if canvas is not None:
            canvas.yview_scroll(-1 if event.num == 4 else 1, "units")
        return "break"

    # -----------------------------------------------------
    # KOMPONEN BANTUAN
    # -----------------------------------------------------

    def tombol(self, parent, teks, perintah, warna=WARNA_AKSI, lebar=18):
        return tk.Button(
            parent,
            text=teks,
            command=perintah,
            bg=warna,
            fg="white",
            activebackground="#514486",
            activeforeground="white",
            font=("Arial", 9, "bold"),
            width=lebar,
            pady=8,
            relief="flat",
            cursor="hand2",
        )

    def buat_kartu(self, parent, judul, nilai, kolom):
        frame = tk.Frame(
            parent,
            bg="white",
            width=215,
            height=110,
            highlightbackground="#DED9EF",
            highlightthickness=1,
        )
        frame.grid(row=0, column=kolom, padx=12, pady=5)
        frame.pack_propagate(False)

        tk.Label(
            frame,
            text=judul,
            font=("Arial", 9, "bold"),
            fg="#777777",
            bg="white",
        ).pack(pady=(17, 5))

        label = tk.Label(
            frame,
            text=nilai,
            font=("Arial", 24, "bold"),
            fg=WARNA_AKSI,
            bg="white",
        )
        label.pack()
        return label

    # -----------------------------------------------------
    # DASHBOARD
    # -----------------------------------------------------

    def buat_dashboard(self):
        tk.Label(
            self.konten_dashboard,
            text="Selamat Datang di TimeCapsule!",
            font=("Georgia", 21, "bold"),
            fg=WARNA_UTAMA,
            bg=WARNA_LATAR,
        ).pack(pady=(25, 5))

        tk.Label(
            self.konten_dashboard,
            text="Simpan surat dan kenangan untuk masa depan.",
            font=("Arial", 11),
            fg="#777777",
            bg=WARNA_LATAR,
        ).pack()

        kartu = tk.Frame(self.konten_dashboard, bg=WARNA_LATAR)
        kartu.pack(pady=30)

        self.label_total = self.buat_kartu(kartu, "TOTAL SURAT", "0", 0)
        self.label_terkunci = self.buat_kartu(kartu, "TERKUNCI", "0", 1)
        self.label_terbuka = self.buat_kartu(kartu, "SUDAH DIBUKA", "0", 2)

        tk.Label(
            self.konten_dashboard,
            text="Surat Berikutnya",
            font=("Arial", 15, "bold"),
            fg=WARNA_UTAMA,
            bg=WARNA_LATAR,
        ).pack(pady=(15, 10))

        self.label_antrean = tk.Label(
            self.konten_dashboard,
            text="Belum ada surat tersimpan.",
            font=("Arial", 11),
            fg="#555555",
            bg=WARNA_LATAR,
            justify="center",
        )
        self.label_antrean.pack(pady=10)

        self.tombol(
            self.konten_dashboard,
            "+ BUAT SURAT BARU",
            lambda: self.notebook.select(self.tab_buat),
            lebar=23,
        ).pack(pady=20)

    # -----------------------------------------------------
    # FORM SURAT
    # -----------------------------------------------------

    def buat_form(self):
        tk.Label(
            self.konten_buat,
            text="TULIS SURAT MASA DEPAN",
            font=("Georgia", 19, "bold"),
            fg=WARNA_UTAMA,
            bg=WARNA_LATAR,
        ).pack(pady=12)

        form = tk.Frame(self.konten_buat, bg="white", padx=25, pady=18)
        form.pack(padx=85, fill="x")

        self.input_pembuat = self.buat_input(form, "Nama Pengirim:", 0)
        self.input_judul = self.buat_input(form, "Judul Surat:", 1)

        tk.Label(form, text="Kategori:", bg="white").grid(
            row=2, column=0, sticky="w", pady=7
        )
        self.pilihan_kategori = ttk.Combobox(
            form,
            values=[
                "Kenangan", "Harapan", "Motivasi",
                "Pesan Masa Depan", "Persahabatan", "Lainnya",
            ],
            state="readonly",
            width=37,
        )
        self.pilihan_kategori.grid(row=2, column=1, sticky="w", pady=7)
        self.pilihan_kategori.current(0)

        tk.Label(form, text="Isi Surat:", bg="white").grid(
            row=3, column=0, sticky="nw", pady=7
        )
        self.input_pesan = tk.Text(
            form, width=42, height=6, font=("Arial", 10), wrap="word"
        )
        self.input_pesan.grid(row=3, column=1, pady=7, sticky="w")

        tk.Label(form, text="Tanggal Buka (DD-MM-YYYY):", bg="white").grid(
            row=4, column=0, sticky="w", pady=7
        )
        self.input_tanggal = tk.Entry(form, width=40)
        self.input_tanggal.grid(row=4, column=1, sticky="w", pady=7)

        tk.Label(form, text="Jam Buka (HH:MM):", bg="white").grid(
            row=5, column=0, sticky="w", pady=7
        )
        self.input_jam = tk.Entry(form, width=40)
        self.input_jam.grid(row=5, column=1, sticky="w", pady=7)

        tk.Label(form, text="Desain Surat:", bg="white").grid(
            row=6, column=0, sticky="w", pady=7
        )
        self.pilihan_desain = ttk.Combobox(
            form,
            values=list(DESAIN_SURAT.keys()),
            state="readonly",
            width=37,
        )
        self.pilihan_desain.grid(row=6, column=1, sticky="w", pady=7)
        self.pilihan_desain.current(0)

        tombol_frame = tk.Frame(self.konten_buat, bg=WARNA_LATAR)
        tombol_frame.pack(pady=15)

        self.tombol(
            tombol_frame, "LIHAT DESAIN SURAT", self.pratinjau_surat
        ).grid(row=0, column=0, padx=8)

        self.tombol(
            tombol_frame, "SIMPAN SURAT", self.tambah_surat, warna=WARNA_HIJAU
        ).grid(row=0, column=1, padx=8)

    def buat_input(self, parent, teks, baris):
        tk.Label(parent, text=teks, bg="white").grid(
            row=baris, column=0, sticky="w", pady=7
        )
        entry = tk.Entry(parent, width=40)
        entry.grid(row=baris, column=1, sticky="w", pady=7)
        return entry

    # -----------------------------------------------------
    # VALIDASI DAN PRATINJAU
    # -----------------------------------------------------

    def ambil_data_form(self):
        pembuat = self.input_pembuat.get().strip()
        judul = self.input_judul.get().strip()
        kategori = self.pilihan_kategori.get().strip()
        pesan = self.input_pesan.get("1.0", tk.END).strip()
        tanggal = self.input_tanggal.get().strip()
        jam = self.input_jam.get().strip()
        desain = self.pilihan_desain.get().strip()

        if not all((pembuat, judul, kategori, pesan, tanggal, jam, desain)):
            messagebox.showwarning(
                "Data Belum Lengkap",
                "Mohon lengkapi seluruh data surat.",
                parent=self.root,
            )
            return None

        if desain not in DESAIN_SURAT:
            messagebox.showerror(
                "Desain Tidak Valid", "Silakan pilih desain surat yang tersedia.",
                parent=self.root,
            )
            return None

        try:
            waktu_buka = datetime.strptime(
                tanggal + " " + jam, "%d-%m-%Y %H:%M"
            )
        except ValueError:
            messagebox.showerror(
                "Format Salah",
                "Gunakan format tanggal DD-MM-YYYY dan jam HH:MM.",
                parent=self.root,
            )
            return None

        if waktu_buka <= datetime.now():
            messagebox.showwarning(
                "Waktu Tidak Valid",
                "Waktu pembukaan harus lebih besar dari waktu sekarang.",
                parent=self.root,
            )
            return None

        return pembuat, judul, kategori, pesan, waktu_buka, desain

    def pratinjau_surat(self):
        data = self.ambil_data_form()
        if data is None:
            return
        self.tampilkan_surat(*data)

    def tampilkan_surat(self, pembuat, judul, kategori, pesan, waktu, desain):
        tema = DESAIN_SURAT.get(desain, DESAIN_SURAT["Klasik"])

        jendela = tk.Toplevel(self.root)
        jendela.title("Surat Digital")
        jendela.geometry("600x590")
        jendela.minsize(480, 480)
        jendela.configure(bg="#E9E5F1")
        jendela.transient(self.root)

        tk.Label(
            jendela,
            text="✉ DIGITAL LETTER",
            font=("Georgia", 15, "bold"),
            fg="#514878",
            bg="#E9E5F1",
        ).pack(pady=15)

        kertas = tk.Frame(
            jendela,
            bg=tema["background"],
            padx=30,
            pady=25,
            highlightbackground=tema["judul"],
            highlightthickness=2,
        )
        kertas.pack(padx=35, pady=5, fill="both", expand=True)

        tk.Label(
            kertas,
            text="Dear, Future Me",
            font=(tema["font"], 12, "italic"),
            fg=tema["foreground"],
            bg=tema["background"],
        ).pack(pady=10)

        tk.Label(
            kertas,
            text=judul,
            font=(tema["font"], 20, "bold"),
            fg=tema["judul"],
            bg=tema["background"],
            wraplength=440,
        ).pack(pady=8)

        tk.Label(
            kertas,
            text=f"Kategori: {kategori}",
            fg=tema["foreground"],
            bg=tema["background"],
        ).pack()

        tk.Label(
            kertas,
            text=f"Dari: {pembuat}",
            fg=tema["foreground"],
            bg=tema["background"],
        ).pack(pady=5)

        isi = tk.Text(
            kertas,
            width=48,
            height=11,
            font=(tema["font"], 11),
            bg=tema["background"],
            fg=tema["foreground"],
            relief="flat",
            wrap="word",
            padx=8,
            pady=8,
        )
        isi.pack(pady=10, fill="both", expand=True)
        isi.insert("1.0", pesan)
        isi.config(state="disabled")

        tk.Label(
            kertas,
            text="Dibuka pada: " + waktu.strftime("%d-%m-%Y %H:%M"),
            fg=tema["foreground"],
            bg=tema["background"],
        ).pack()

        tk.Label(
            kertas,
            text="With love, " + pembuat,
            font=(tema["font"], 11, "italic"),
            fg=tema["judul"],
            bg=tema["background"],
        ).pack(pady=10)

        self.tombol(jendela, "TUTUP", jendela.destroy, lebar=15).pack(pady=12)

    # -----------------------------------------------------
    # MENAMBAHKAN DAN MENGOSONGKAN SURAT
    # -----------------------------------------------------

    def tambah_surat(self):
        data = self.ambil_data_form()
        if data is None:
            return

        pembuat, judul, kategori, pesan, waktu, desain = data
        kode = f"TC{self.nomor_kapsul:03d}"

        kapsul = Kapsul(
            kode=kode,
            pembuat=pembuat,
            judul=judul,
            kategori=kategori,
            pesan=pesan,
            tanggal_dibuat=datetime.now(),
            waktu_buka=waktu,
            desain=desain,
        )

        self.daftar_kapsul.append(kapsul)
        self.nomor_kapsul += 1
        self.undo_stack.append(("tambah", kapsul))
        self.catat_aktivitas(f"Membuat surat {kode}: {judul}")

        if not self.simpan_data():
            self.daftar_kapsul.remove(kapsul)
            self.nomor_kapsul -= 1
            self.undo_stack.pop()
            return

        self.kosongkan_form()
        self.perbarui_data()

        messagebox.showinfo(
            "Berhasil",
            f"Surat berhasil disimpan!\n\n"
            f"Kode: {kode}\n"
            f"Desain: {desain}\n"
            f"Waktu buka: {waktu.strftime('%d-%m-%Y %H:%M')}",
            parent=self.root,
        )

    def kosongkan_form(self):
        self.input_pembuat.delete(0, tk.END)
        self.input_judul.delete(0, tk.END)
        self.input_pesan.delete("1.0", tk.END)
        self.input_tanggal.delete(0, tk.END)
        self.input_jam.delete(0, tk.END)
        self.pilihan_kategori.current(0)
        self.pilihan_desain.current(0)

    # -----------------------------------------------------
    # DAFTAR SURAT, PENCARIAN, DAN PEMILIHAN
    # -----------------------------------------------------

    def buat_daftar(self):
        tk.Label(
            self.konten_daftar,
            text="DAFTAR SURAT DIGITAL",
            font=("Georgia", 19, "bold"),
            fg=WARNA_UTAMA,
            bg=WARNA_LATAR,
        ).pack(pady=15)

        pencarian = tk.Frame(self.konten_daftar, bg=WARNA_LATAR)
        pencarian.pack(pady=5)

        tk.Label(pencarian, text="Cari surat:", bg=WARNA_LATAR).grid(
            row=0, column=0, padx=5
        )
        self.input_cari = tk.Entry(pencarian, width=30)
        self.input_cari.grid(row=0, column=1, padx=5)

        self.tombol(
            pencarian, "CARI", self.cari_surat, lebar=10
        ).grid(row=0, column=2, padx=5)

        self.tombol(
            pencarian, "RESET", self.perbarui_tabel,
            warna="#777777", lebar=10
        ).grid(row=0, column=3, padx=5)

        kolom = ("kode", "judul", "pembuat", "desain", "waktu", "status")
        self.tabel = ttk.Treeview(
            self.konten_daftar, columns=kolom, show="headings", height=13
        )

        nama_kolom = {
            "kode": "Kode",
            "judul": "Judul Surat",
            "pembuat": "Pengirim",
            "desain": "Desain",
            "waktu": "Waktu Buka",
            "status": "Status",
        }
        lebar_kolom = {
            "kode": 85, "judul": 210, "pembuat": 150,
            "desain": 100, "waktu": 155, "status": 120,
        }

        for key, nama in nama_kolom.items():
            self.tabel.heading(key, text=nama)
            self.tabel.column(key, width=lebar_kolom[key], anchor="center")

        self.tabel.pack(padx=20, pady=15, fill="x")
        self.tabel.bind("<Double-1>", lambda _event: self.buka_surat())

        tombol_frame = tk.Frame(self.konten_daftar, bg=WARNA_LATAR)
        tombol_frame.pack(pady=10)

        self.tombol(
            tombol_frame, "BUKA SURAT", self.buka_surat,
            warna=WARNA_HIJAU
        ).grid(row=0, column=0, padx=7)

        self.tombol(
            tombol_frame, "PRATINJAU", self.pratinjau_surat_tersimpan
        ).grid(row=0, column=1, padx=7)

        self.tombol(
            tombol_frame, "HAPUS SURAT", self.hapus_surat,
            warna=WARNA_MERAH
        ).grid(row=0, column=2, padx=7)

    def masukkan_ke_tabel(self, kapsul):
        self.tabel.insert(
            "",
            "end",
            iid=kapsul.kode,
            values=(
                kapsul.kode,
                kapsul.judul,
                kapsul.pembuat,
                kapsul.desain,
                kapsul.waktu_buka.strftime("%d-%m-%Y %H:%M"),
                kapsul.status,
            ),
        )

    def perbarui_tabel(self):
        for item in self.tabel.get_children():
            self.tabel.delete(item)
        for kapsul in self.daftar_kapsul:
            self.masukkan_ke_tabel(kapsul)

    def cari_surat(self):
        kata = self.input_cari.get().strip().casefold()

        for item in self.tabel.get_children():
            self.tabel.delete(item)

        hasil = [
            k for k in self.daftar_kapsul
            if kata in k.kode.casefold()
            or kata in k.judul.casefold()
            or kata in k.pembuat.casefold()
            or kata in k.kategori.casefold()
        ]

        for kapsul in hasil:
            self.masukkan_ke_tabel(kapsul)

        if not hasil:
            messagebox.showinfo(
                "Pencarian", "Surat tidak ditemukan.", parent=self.root
            )

    def surat_terpilih(self):
        pilihan = self.tabel.selection()
        if not pilihan:
            messagebox.showwarning(
                "Peringatan", "Pilih surat terlebih dahulu.", parent=self.root
            )
            return None
        return self.cari_berdasarkan_kode(pilihan[0])

    def cari_berdasarkan_kode(self, kode):
        for kapsul in self.daftar_kapsul:
            if kapsul.kode == kode:
                return kapsul
        return None

    def pratinjau_surat_tersimpan(self):
        kapsul = self.surat_terpilih()
        if kapsul is None:
            return
        self.tampilkan_surat(
            kapsul.pembuat,
            kapsul.judul,
            kapsul.kategori,
            kapsul.pesan,
            kapsul.waktu_buka,
            kapsul.desain,
        )

    # -----------------------------------------------------
    # MEMBUKA DAN MENGHAPUS SURAT
    # -----------------------------------------------------

    def buka_surat(self):
        kapsul = self.surat_terpilih()
        if kapsul is None:
            return

        if kapsul.status == "Sudah Dibuka":
            messagebox.showinfo(
                "Informasi", "Surat ini sudah pernah dibuka.", parent=self.root
            )
            return

        if datetime.now() < kapsul.waktu_buka:
            messagebox.showwarning(
                "Surat Terkunci",
                "Belum waktunya membuka surat ini.",
                parent=self.root,
            )
            return

        status_lama = kapsul.status
        notifikasi_lama = kapsul.sudah_dinotifikasi
        kapsul.status = "Sudah Dibuka"
        kapsul.sudah_dinotifikasi = True
        self.undo_stack.append(("buka", kapsul, status_lama, notifikasi_lama))
        self.catat_aktivitas(f"Membuka surat {kapsul.kode}: {kapsul.judul}")

        if not self.simpan_data():
            kapsul.status = status_lama
            kapsul.sudah_dinotifikasi = notifikasi_lama
            self.undo_stack.pop()
            return

        self.perbarui_data()
        self.tampilkan_surat(
            kapsul.pembuat,
            kapsul.judul,
            kapsul.kategori,
            kapsul.pesan,
            kapsul.waktu_buka,
            kapsul.desain,
        )

    def hapus_surat(self):
        kapsul = self.surat_terpilih()
        if kapsul is None:
            return

        if kapsul.status == "Sudah Dibuka":
            messagebox.showwarning(
                "Peringatan",
                "Surat yang sudah dibuka tidak dapat dihapus.",
                parent=self.root,
            )
            return

        yakin = messagebox.askyesno(
            "Konfirmasi",
            f"Hapus surat {kapsul.judul}?",
            parent=self.root,
        )
        if not yakin:
            return

        posisi = self.daftar_kapsul.index(kapsul)
        self.daftar_kapsul.remove(kapsul)
        self.undo_stack.append(("hapus", kapsul, posisi))
        self.catat_aktivitas(f"Menghapus surat {kapsul.kode}")

        if not self.simpan_data():
            self.daftar_kapsul.insert(posisi, kapsul)
            self.undo_stack.pop()
            return

        self.perbarui_data()

    # -----------------------------------------------------
    # PEMERIKSAAN WAKTU DAN NOTIFIKASI
    # -----------------------------------------------------

    def pemeriksaan_waktu(self):
        if self._sedang_memeriksa:
            return

        self._sedang_memeriksa = True
        try:
            sekarang = datetime.now()
            jatuh_tempo = [
                k for k in self.daftar_kapsul
                if k.status == "Terkunci"
                and sekarang >= k.waktu_buka
                and not k.sudah_dinotifikasi
            ]

            for kapsul in jatuh_tempo:
                kapsul.sudah_dinotifikasi = True
                self.catat_aktivitas(
                    f"Surat siap dibuka {kapsul.kode}: {kapsul.judul}"
                )
                self.simpan_data()
                try:
                    self.root.bell()
                except tk.TclError:
                    pass

                messagebox.showinfo(
                    "TIME CAPSULE - WAKTUNYA TIBA!",
                    f"Surat sudah bisa dibuka!\n\n"
                    f"Judul: {kapsul.judul}\n"
                    f"Pengirim: {kapsul.pembuat}\n"
                    f"Kode: {kapsul.kode}\n\n"
                    "Silakan buka menu Daftar Surat.",
                    parent=self.root,
                )
                self.notebook.select(self.tab_daftar)

            self.perbarui_data()
        finally:
            self._sedang_memeriksa = False

        self.root.after(1000, self.pemeriksaan_waktu)

    # -----------------------------------------------------
    # ANTREAN DAN PEMBARUAN DASHBOARD
    # -----------------------------------------------------

    def perbarui_antrean(self):
        daftar = [
            k for k in self.daftar_kapsul if k.status == "Terkunci"
        ]
        daftar.sort(key=lambda k: k.waktu_buka)
        self.antrean = deque(daftar)

    def perbarui_data(self):
        self.perbarui_antrean()

        if hasattr(self, "tabel"):
            self.perbarui_tabel()

        if hasattr(self, "label_total"):
            total = len(self.daftar_kapsul)
            terkunci = sum(
                1 for k in self.daftar_kapsul if k.status == "Terkunci"
            )
            terbuka = sum(
                1 for k in self.daftar_kapsul if k.status == "Sudah Dibuka"
            )

            self.label_total.config(text=str(total))
            self.label_terkunci.config(text=str(terkunci))
            self.label_terbuka.config(text=str(terbuka))
            self.update_countdown_label()

    def update_countdown_label(self):
        if not self.antrean:
            self.label_antrean.config(
                text="Belum ada surat yang menunggu dibuka."
            )
            return

        kapsul = self.antrean[0]
        sisa = kapsul.waktu_buka - datetime.now()
        total_detik = max(0, int(sisa.total_seconds()))

        hari, sisa_detik = divmod(total_detik, 86400)
        jam, sisa_detik = divmod(sisa_detik, 3600)
        menit, detik = divmod(sisa_detik, 60)

        if total_detik == 0:
            status = "SUDAH BISA DIBUKA!"
        else:
            status = (
                f"{hari} Hari | {jam} Jam | "
                f"{menit} Menit | {detik} Detik"
            )

        self.label_antrean.config(
            text=(
                f"{kapsul.judul}\n"
                f"Pengirim: {kapsul.pembuat}\n"
                f"Jadwal: {kapsul.waktu_buka.strftime('%d-%m-%Y %H:%M')}\n\n"
                f"{status}"
            )
        )

    # -----------------------------------------------------
    # RIWAYAT AKTIVITAS DAN UNDO
    # -----------------------------------------------------

    def buat_riwayat(self):
        tk.Label(
            self.konten_riwayat,
            text="RIWAYAT AKTIVITAS",
            font=("Georgia", 19, "bold"),
            fg=WARNA_UTAMA,
            bg=WARNA_LATAR,
        ).pack(pady=20)

        self.list_riwayat = tk.Listbox(
            self.konten_riwayat,
            width=125,
            height=19,
            font=("Arial", 9),
            bg="white",
            fg="#333333",
        )
        self.list_riwayat.pack(padx=20, pady=15, fill="x")

        self.perbarui_riwayat()

        self.tombol(
            self.konten_riwayat,
            "UNDO AKTIVITAS TERAKHIR",
            self.undo_aktivitas,
            warna=WARNA_MERAH,
            lebar=27,
        ).pack(pady=10)

    def perbarui_riwayat(self):
        if not hasattr(self, "list_riwayat"):
            return
        self.list_riwayat.delete(0, tk.END)
        for item in self.log_aktivitas:
            self.list_riwayat.insert(tk.END, item)

    def catat_aktivitas(self, teks):
        waktu = datetime.now().strftime("%d-%m-%Y %H:%M:%S")
        catatan = f"[{waktu}] {teks}"
        self.log_aktivitas.insert(0, catatan)

        # Batasi ukuran log agar file data tidak membesar tanpa batas.
        self.log_aktivitas = self.log_aktivitas[:500]
        self.perbarui_riwayat()

    def undo_aktivitas(self):
        if not self.undo_stack:
            messagebox.showwarning(
                "Peringatan",
                "Tidak ada aktivitas yang dapat dibatalkan pada sesi ini.",
                parent=self.root,
            )
            return

        yakin = messagebox.askyesno(
            "Konfirmasi",
            "Batalkan aktivitas terakhir?",
            parent=self.root,
        )
        if not yakin:
            return

        aksi = self.undo_stack.pop()
        jenis = aksi[0]
        kapsul = aksi[1]

        if jenis == "tambah":
            if kapsul in self.daftar_kapsul:
                self.daftar_kapsul.remove(kapsul)
            pesan = "Pembuatan surat dibatalkan."

        elif jenis == "buka":
            kapsul.status = aksi[2]
            kapsul.sudah_dinotifikasi = aksi[3]
            pesan = "Pembukaan surat dibatalkan."

        elif jenis == "hapus":
            posisi = aksi[2]
            if kapsul not in self.daftar_kapsul:
                posisi = max(0, min(posisi, len(self.daftar_kapsul)))
                self.daftar_kapsul.insert(posisi, kapsul)
            pesan = "Penghapusan surat dibatalkan."

        else:
            messagebox.showerror(
                "Undo Gagal", "Jenis aktivitas tidak dikenali.",
                parent=self.root,
            )
            return

        if self.log_aktivitas:
            self.log_aktivitas.pop(0)

        self.catat_aktivitas(f"Undo aktivitas: {jenis} - {kapsul.kode}")
        self.simpan_data()
        self.perbarui_data()

        messagebox.showinfo("Undo Berhasil", pesan, parent=self.root)


# =========================================================
# MENJALANKAN PROGRAM
# =========================================================

def main():
    root = tk.Tk()
    TimeCapsule(root)
    root.mainloop()


if __name__ == "__main__":
    main()
