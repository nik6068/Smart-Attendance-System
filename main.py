import csv
import os
import secrets
from datetime import datetime
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

import cv2
import mysql.connector
import qrcode
from PIL import Image, ImageTk, ImageDraw, ImageFont

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "smile",
    "database": "attendance_db",
    "port": 3306,
}

APP_TITLE = "Smart Attendance System"
COLLEGE_NAME = "ScanMark Attendance"
LOGO_PATH = r"C:\Users\nikuc\Pictures\Saved Pictures\ScanMark Attendance logo design.png"

QR_DIR = "generated_qr"
PHOTO_DIR = "student_photos"
ID_CARD_DIR = "id_cards"


def get_connection():
    try:
        return mysql.connector.connect(**DB_CONFIG)
    except mysql.connector.Error as e:
        messagebox.showerror("Database Error", f"MySQL connection failed:\n{e}")
        return None


def ensure_dirs():
    os.makedirs(QR_DIR, exist_ok=True)
    os.makedirs(PHOTO_DIR, exist_ok=True)
    os.makedirs(ID_CARD_DIR, exist_ok=True)


def generate_qr(student_id, qr_token):
    ensure_dirs()
    payload = f"ATTENDANCE::{student_id}::{qr_token}"
    filename = f"{student_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}.png"
    path = os.path.join(QR_DIR, filename)
    qrcode.make(payload).save(path)
    return path, payload


def _id_card_font(size: int, bold: bool = False):
    candidates = []
    if os.name == "nt":
        font_dir = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
        if bold:
            candidates.extend(
                [
                    os.path.join(font_dir, "segoeuib.ttf"),
                    os.path.join(font_dir, "segoeuiz.ttf"),
                    os.path.join(font_dir, "arialbd.ttf"),
                ]
            )
        else:
            candidates.extend(
                [
                    os.path.join(font_dir, "segoeui.ttf"),
                    os.path.join(font_dir, "segoeuisl.ttf"),
                    os.path.join(font_dir, "arial.ttf"),
                ]
            )
    else:
        candidates.extend(
            [
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            ]
        )
    for path in candidates:
        if os.path.isfile(path):
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    return ImageFont.load_default()


def _line_bottom(draw, xy, text, font):
    if not text:
        return xy[1]
    _, _, _, bottom = draw.textbbox(xy, text, font=font)
    return bottom


def _draw_text_length(draw, text, font):
    if hasattr(draw, "textlength"):
        return draw.textlength(text, font=font)
    if hasattr(font, "getlength"):
        return font.getlength(text)
    if hasattr(font, "getbbox"):
        l, _, r, _ = font.getbbox(text)
        return r - l
    w, _ = font.getsize(text)
    return w


def generate_id_card(student_name, student_id, department, year_of_study, photo_path, qr_path):
    ensure_dirs()

    title_font = _id_card_font(26, bold=True)
    subtitle_font = _id_card_font(15)
    section_font = _id_card_font(13, bold=True)
    body_font = _id_card_font(17)
    label_font = _id_card_font(15, bold=True)
    footer_font = _id_card_font(13)
    placeholder_font = _id_card_font(18)

    card = Image.new("RGB", (760, 460), "#f4f8fc")
    draw = ImageDraw.Draw(card)

    draw.rounded_rectangle((12, 12, 748, 448), radius=24, fill="#ffffff", outline="#1c4d7a", width=4)
    draw.rounded_rectangle((28, 28, 732, 118), radius=18, fill="#16324f")

    if os.path.exists(LOGO_PATH):
        logo = Image.open(LOGO_PATH).convert("RGBA").resize((66, 66))
        card.paste(logo, (44, 36), logo)

    draw.text((128, 42), COLLEGE_NAME, fill="white", font=title_font)
    draw.text((128, 82), "Smart QR Identity Card", fill="#d8e7f5", font=subtitle_font)

    draw.rounded_rectangle((42, 136, 230, 364), radius=18, fill="#eef4fa", outline="#d5e2ef", width=2)
    if photo_path and os.path.exists(photo_path):
        photo = Image.open(photo_path).convert("RGB").resize((164, 196))
        card.paste(photo, (54, 152))
    else:
        ph = "No Photo"
        pw = _draw_text_length(draw, ph, placeholder_font)
        draw.text((137 - pw / 2, 236), ph, fill="#6a7f95", font=placeholder_font)

    x_left = 258
    y = 148
    draw.text((x_left, y), "STUDENT DETAILS", fill="#1c4d7a", font=section_font)
    y = _line_bottom(draw, (x_left, y), "STUDENT DETAILS", section_font) + 6
    draw.line((x_left, y, x_left + 172, y), fill="#c9a227", width=3)
    y += 10

    fields = [
        ("Name", student_name),
        ("Student ID", student_id),
        ("Department", department),
        ("Year", year_of_study),
    ]
    line_gap = 8
    for label, value in fields:
        label_text = f"{label}:"
        draw.text((x_left, y), label_text, fill="#1c4d7a", font=label_font)
        lw = _draw_text_length(draw, label_text, label_font)
        draw.text((x_left + lw + 6, y), str(value), fill="#1a1a1a", font=body_font)
        row_bottom = max(
            _line_bottom(draw, (x_left, y), label_text, label_font),
            _line_bottom(draw, (x_left + lw + 6, y), str(value), body_font),
        )
        y = row_bottom + line_gap

    draw.rounded_rectangle((540, 148, 706, 318), radius=16, fill="#f7fafc", outline="#d5e2ef", width=2)
    if qr_path and os.path.exists(qr_path):
        qr = Image.open(qr_path).convert("RGB").resize((148, 148))
        card.paste(qr, (549, 161))

    draw.line((42, 394, 718, 394), fill="#d6e0ea", width=2)
    foot = "Authorized Digital Attendance Identity"
    fw = _draw_text_length(draw, foot, footer_font)
    draw.text((380 - fw / 2, 408), foot, fill="#4b647c", font=footer_font)

    output_path = os.path.join(ID_CARD_DIR, f"{student_id}_id_card.png")
    card.save(output_path)
    return output_path


def scan_qr_from_webcam():
    detector = cv2.QRCodeDetector()
    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        raise RuntimeError("Unable to access webcam.")

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                continue

            data, _, _ = detector.detectAndDecode(frame)
            cv2.imshow("Scan QR Code - Press Q to cancel", frame)

            if data:
                return data

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()

    return None


class AttendanceApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title(APP_TITLE)
        self.root.geometry("1420x860")
        self.root.configure(bg="#eef3f8")
        self.root.minsize(1200, 760)

        self.style = ttk.Style()
        self.style.theme_use("clam")
        self.style.configure("Header.TLabel", font=("Georgia", 24, "bold"), foreground="#17324d", background="#eef3f8")
        self.style.configure("SubHeader.TLabel", font=("Segoe UI", 11), foreground="#52667a", background="#eef3f8")
        self.style.configure("Card.TFrame", background="#ffffff")
        self.style.configure("CardTitle.TLabel", font=("Georgia", 15, "bold"), foreground="#17324d", background="#ffffff")
        self.style.configure("Portal.TButton", font=("Segoe UI Semibold", 10), padding=8)
        self.style.configure("Treeview", rowheight=28, font=("Segoe UI", 10))
        self.style.configure("Treeview.Heading", font=("Segoe UI Semibold", 10))

        self.login_username = tk.StringVar()
        self.login_password = tk.StringVar()

        self.student_id = tk.StringVar()
        self.full_name = tk.StringVar()
        self.department = tk.StringVar()
        self.year_of_study = tk.StringVar()
        self.email = tk.StringVar()
        self.photo_path_var = tk.StringVar()

        self.course_code = tk.StringVar()
        self.course_name = tk.StringVar()
        self.faculty_name = tk.StringVar()
        self.session_label = tk.StringVar()

        self.course_choice = tk.StringVar()
        self.manual_qr_payload = tk.StringVar()

        self.search_student = tk.StringVar()
        self.search_course = tk.StringVar()
        self.search_date = tk.StringVar()

        self.course_map = {}
        self.selected_student_db_id = None
        self.selected_course_db_id = None
        self.qr_preview_image = None
        self.logo_image = None
        self.top_logo_image = None
        self.sidebar_logo_image = None
        self.last_qr_path = None
        self.last_id_card_path = None

        self.build_login()

    def load_logo(self, size=(80, 80)):
        if os.path.exists(LOGO_PATH):
            return ImageTk.PhotoImage(Image.open(LOGO_PATH).convert("RGBA").resize(size))
        return None

    def execute(self, query, params=None, fetch=False):
        con = None
        cur = None
        try:
            con = get_connection()
            if con is None:
                raise RuntimeError("Database connection is not available.")
            cur = con.cursor(dictionary=True)
            cur.execute(query, params)
            if fetch:
                return cur.fetchall()
            con.commit()
            return cur.lastrowid
        finally:
            if cur is not None:
                cur.close()
            if con is not None and con.is_connected():
                con.close()

    def clear_root(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    def make_entry(self, parent, label, variable, row, show=None):
        tk.Label(parent, text=label, font=("Segoe UI Semibold", 10), fg="#17324d", bg="white").grid(row=row, column=0, sticky="w", pady=(8, 4))
        tk.Entry(parent, textvariable=variable, width=38, font=("Segoe UI", 11), relief="solid", bd=1, show=show).grid(row=row + 1, column=0, columnspan=2, sticky="ew", ipady=8)

    def build_login(self):
        self.clear_root()

        wrap = tk.Frame(self.root, bg="#eef3f8")
        wrap.pack(fill="both", expand=True, padx=30, pady=30)

        left = tk.Frame(wrap, bg="#16324f", width=430)
        left.pack(side="left", fill="y")
        left.pack_propagate(False)

        right = tk.Frame(wrap, bg="white")
        right.pack(side="left", fill="both", expand=True)

        self.logo_image = self.load_logo((140, 140))
        if self.logo_image:
            tk.Label(left, image=self.logo_image, bg="#16324f").pack(anchor="nw", padx=35, pady=(35, 10))

        tk.Label(left, text=COLLEGE_NAME, font=("Georgia", 24, "bold"), fg="white", bg="#16324f", wraplength=320, justify="left").pack(anchor="nw", padx=35, pady=(10, 20))
        tk.Label(left, text="Smart QR attendance portal with student photo and ID card.", font=("Segoe UI", 12), fg="#d9e8f5", bg="#16324f", wraplength=320, justify="left").pack(anchor="nw", padx=35)

        form = tk.Frame(right, bg="white")
        form.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(form, text="Admin Login", font=("Georgia", 28, "bold"), fg="#17324d", bg="white").grid(row=0, column=0, columnspan=2, pady=(0, 10))
        tk.Label(form, text="Login to continue", font=("Segoe UI", 11), fg="#5c7186", bg="white").grid(row=1, column=0, columnspan=2, pady=(0, 20))

        self.make_entry(form, "Username", self.login_username, 2)
        self.make_entry(form, "Password", self.login_password, 4, show="*")
        ttk.Button(form, text="Login", style="Portal.TButton", command=self.login).grid(row=6, column=0, columnspan=2, sticky="ew", pady=(15, 0))

    def login(self):
        rows = self.execute(
            "SELECT * FROM admins WHERE username=%s AND password=%s",
            (self.login_username.get().strip(), self.login_password.get().strip()),
            fetch=True,
        )
        if rows:
            self.build_dashboard()
        else:
            messagebox.showerror("Login Failed", "Invalid username or password.")

    def build_dashboard(self):
        self.clear_root()

        topbar = tk.Frame(self.root, bg="#16324f", height=60)
        topbar.pack(fill="x")

        self.top_logo_image = self.load_logo((42, 42))
        if self.top_logo_image:
            tk.Label(topbar, image=self.top_logo_image, bg="#16324f").pack(side="left", padx=(20, 8), pady=10)

        tk.Label(topbar, text=COLLEGE_NAME, font=("Georgia", 19, "bold"), fg="white", bg="#16324f").pack(side="left", pady=14)
        tk.Button(topbar, text="Logout", bg="white", fg="#16324f", relief="flat", command=self.build_login).pack(side="right", padx=20, pady=14)

        body = tk.Frame(self.root, bg="#eef3f8")
        body.pack(fill="both", expand=True)

        sidebar = tk.Frame(body, bg="#10273d", width=230)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        self.sidebar_logo_image = self.load_logo((110, 110))
        if self.sidebar_logo_image:
            tk.Label(sidebar, image=self.sidebar_logo_image, bg="#10273d").pack(pady=(25, 10))

        tk.Label(sidebar, text=COLLEGE_NAME, font=("Segoe UI", 14, "bold"), fg="white", bg="#10273d", wraplength=180, justify="center").pack(pady=(0, 20))

        content_wrap = tk.Frame(body, bg="#eef3f8")
        content_wrap.pack(side="left", fill="both", expand=True)

        for text, cmd in [
            ("Dashboard", self.show_home),
            ("Students", self.show_students_page),
            ("Courses", self.show_courses_page),
            ("Attendance", self.show_attendance_page),
            ("Reports", self.show_reports_page),
        ]:
            tk.Button(sidebar, text=text, command=cmd, font=("Segoe UI", 11), bg="#17324d", fg="white", relief="flat", width=20, pady=10).pack(padx=18, pady=8)

        self.content_canvas = tk.Canvas(content_wrap, bg="#eef3f8", highlightthickness=0)
        self.content_scroll = ttk.Scrollbar(content_wrap, orient="vertical", command=self.content_canvas.yview)
        self.content_canvas.configure(yscrollcommand=self.content_scroll.set)
        self.content_scroll.pack(side="right", fill="y")
        self.content_canvas.pack(side="left", fill="both", expand=True)

        self.current_content = tk.Frame(self.content_canvas, bg="#eef3f8")
        self.content_window = self.content_canvas.create_window((0, 0), window=self.current_content, anchor="nw")

        self.current_content.bind("<Configure>", lambda e: self.content_canvas.configure(scrollregion=self.content_canvas.bbox("all")))
        self.content_canvas.bind("<Configure>", lambda e: self.content_canvas.itemconfig(self.content_window, width=e.width))
        self.content_canvas.bind_all("<MouseWheel>", lambda e: self.content_canvas.yview_scroll(int(-1 * (e.delta / 120)), "units"))

        self.show_home()

    def clear_content(self):
        for widget in self.current_content.winfo_children():
            widget.destroy()

    def create_card(self, parent, title):
        card = ttk.Frame(parent, style="Card.TFrame", padding=16)
        card.pack(fill="x", pady=(0, 14))
        ttk.Label(card, text=title, style="CardTitle.TLabel").pack(anchor="w", pady=(0, 10))
        return card

    def form_entry(self, parent, label, variable, row):
        tk.Label(parent, text=label, font=("Segoe UI Semibold", 10), fg="#17324d", bg="white").grid(row=row * 2, column=0, sticky="w", pady=(0, 4))
        tk.Entry(parent, textvariable=variable, width=45, font=("Segoe UI", 10), relief="solid", bd=1).grid(row=row * 2 + 1, column=0, sticky="ew", pady=(0, 10), ipady=6)

    def filter_entry(self, parent, label, variable, row, column):
        box = tk.Frame(parent, bg="white")
        box.grid(row=row, column=column, padx=8, pady=6, sticky="ew")
        tk.Label(box, text=label, bg="white", fg="#17324d", font=("Segoe UI Semibold", 10)).pack(anchor="w")
        tk.Entry(box, textvariable=variable, width=28, font=("Segoe UI", 10), relief="solid", bd=1).pack(anchor="w", ipady=6)

    def make_stat_card(self, parent, title, value, color):
        box = tk.Frame(parent, bg=color, padx=18, pady=18)
        box.pack(side="left", fill="both", expand=True, padx=8)
        tk.Label(box, text=title, font=("Segoe UI", 11, "bold"), fg="white", bg=color).pack(anchor="w")
        tk.Label(box, text=str(value), font=("Georgia", 26, "bold"), fg="white", bg=color).pack(anchor="w", pady=(8, 0))

    def get_stats(self):
        students = self.execute("SELECT COUNT(*) AS total FROM students", fetch=True)[0]["total"]
        courses = self.execute("SELECT COUNT(*) AS total FROM courses", fetch=True)[0]["total"]
        today = self.execute("SELECT COUNT(*) AS total FROM attendance WHERE attendance_date = CURDATE()", fetch=True)[0]["total"]
        return students, courses, today

    def browse_photo(self):
        path = filedialog.askopenfilename(title="Select Student Photo", filetypes=[("Image Files", "*.png;*.jpg;*.jpeg")])
        if path:
            self.photo_path_var.set(path)

    def copy_photo_to_project(self, student_id):
        source = self.photo_path_var.get().strip()
        if not source or not os.path.exists(source):
            return None
        ensure_dirs()
        ext = os.path.splitext(source)[1]
        target = os.path.join(PHOTO_DIR, f"{student_id}{ext}")
        with open(source, "rb") as src, open(target, "wb") as dst:
            dst.write(src.read())
        return target

    def build_student_form(self, parent):
        card = self.create_card(parent, "Student Form")
        form = tk.Frame(card, bg="white")
        form.pack(fill="x")

        self.form_entry(form, "Student ID", self.student_id, 0)
        self.form_entry(form, "Full Name", self.full_name, 1)
        self.form_entry(form, "Department", self.department, 2)
        self.form_entry(form, "Year / Semester", self.year_of_study, 3)
        self.form_entry(form, "Email", self.email, 4)

        tk.Label(form, text="Photo", font=("Segoe UI Semibold", 10), fg="#17324d", bg="white").grid(row=10, column=0, sticky="w", pady=(0, 4))
        photo_row = tk.Frame(form, bg="white")
        photo_row.grid(row=11, column=0, sticky="w", pady=(0, 10))
        tk.Entry(photo_row, textvariable=self.photo_path_var, width=36, font=("Segoe UI", 10), relief="solid", bd=1).pack(side="left", ipady=6)
        ttk.Button(photo_row, text="Browse Photo", style="Portal.TButton", command=self.browse_photo).pack(side="left", padx=(8, 0))

        btns = tk.Frame(card, bg="white")
        btns.pack(anchor="w", pady=(10, 10))
        ttk.Button(btns, text="Add Student", style="Portal.TButton", command=self.register_student).pack(side="left", padx=(0, 10))
        ttk.Button(btns, text="Update Student", style="Portal.TButton", command=self.update_student).pack(side="left", padx=(0, 10))
        ttk.Button(btns, text="Clear Form", style="Portal.TButton", command=self.clear_student_form).pack(side="left", padx=(0, 10))
        ttk.Button(btns, text="Show Last QR", style="Portal.TButton", command=self.show_last_qr).pack(side="left", padx=(0, 10))
        ttk.Button(btns, text="Show Last ID Card", style="Portal.TButton", command=self.show_last_id_card).pack(side="left", padx=(0, 10))
        ttk.Button(btns, text="Open QR Folder", style="Portal.TButton", command=self.open_qr_folder).pack(side="left")

        self.qr_preview_label = tk.Label(card, text="QR preview will appear here.", bg="white", fg="#5c7186", font=("Segoe UI", 10))
        self.qr_preview_label.pack(anchor="w", pady=(8, 0))

    def build_course_form(self, parent):
        card = self.create_card(parent, "Course Form")
        form = tk.Frame(card, bg="white")
        form.pack(fill="x")

        self.form_entry(form, "Course Code", self.course_code, 0)
        self.form_entry(form, "Course Name", self.course_name, 1)
        self.form_entry(form, "Faculty Name", self.faculty_name, 2)
        self.form_entry(form, "Session Label", self.session_label, 3)

        btns = tk.Frame(card, bg="white")
        btns.pack(anchor="w", pady=(10, 0))
        ttk.Button(btns, text="Add Course", style="Portal.TButton", command=self.add_course).pack(side="left", padx=(0, 10))
        ttk.Button(btns, text="Update Course", style="Portal.TButton", command=self.update_course).pack(side="left", padx=(0, 10))
        ttk.Button(btns, text="Clear Form", style="Portal.TButton", command=self.clear_course_form).pack(side="left")

    def build_attendance_card(self, parent):
        card = self.create_card(parent, "Mark Attendance")
        tk.Label(card, text="Select Course", font=("Segoe UI Semibold", 10), fg="#17324d", bg="white").pack(anchor="w")
        self.course_combo = ttk.Combobox(card, textvariable=self.course_choice, state="readonly", width=52)
        self.course_combo.pack(anchor="w", pady=(4, 12), ipady=5)

        tk.Label(card, text="QR Payload", font=("Segoe UI Semibold", 10), fg="#17324d", bg="white").pack(anchor="w")
        tk.Entry(card, textvariable=self.manual_qr_payload, width=60, font=("Segoe UI", 10), relief="solid", bd=1).pack(anchor="w", pady=(4, 12), ipady=7)

        row = tk.Frame(card, bg="white")
        row.pack(anchor="w")
        ttk.Button(row, text="Mark From Payload", style="Portal.TButton", command=self.mark_attendance_manual).pack(side="left", padx=(0, 10))
        ttk.Button(row, text="Scan From Webcam", style="Portal.TButton", command=self.mark_attendance_webcam).pack(side="left")

    def build_report_card(self, parent):
        card = self.create_card(parent, "Attendance Report")
        columns = ("student_id", "full_name", "course_code", "course_name", "attendance_date", "attendance_time", "status")

        frame = tk.Frame(card, bg="white")
        frame.pack(fill="both", expand=True)

        y = ttk.Scrollbar(frame, orient="vertical")
        x = ttk.Scrollbar(frame, orient="horizontal")

        self.report_tree = ttk.Treeview(frame, columns=columns, show="headings", height=15, yscrollcommand=y.set, xscrollcommand=x.set)
        y.config(command=self.report_tree.yview)
        x.config(command=self.report_tree.xview)

        y.pack(side="right", fill="y")
        x.pack(side="bottom", fill="x")
        self.report_tree.pack(side="left", fill="both", expand=True)

        widths = {
            "student_id": 120,
            "full_name": 220,
            "course_code": 120,
            "course_name": 220,
            "attendance_date": 130,
            "attendance_time": 120,
            "status": 120,
        }
        for col, width in widths.items():
            self.report_tree.heading(col, text=col.replace("_", " ").title())
            self.report_tree.column(col, width=width, anchor="center")

    def show_home(self):
        self.clear_content()
        wrap = tk.Frame(self.current_content, bg="#eef3f8")
        wrap.pack(fill="both", expand=True, padx=18, pady=18)

        ttk.Label(wrap, text="Campus Dashboard", style="Header.TLabel").pack(anchor="w")
        ttk.Label(wrap, text="Overview of students, courses, and today's attendance.", style="SubHeader.TLabel").pack(anchor="w", pady=(0, 15))

        row = tk.Frame(wrap, bg="#eef3f8")
        row.pack(fill="x", pady=(0, 18))
        s, c, t = self.get_stats()
        self.make_stat_card(row, "Total Students", s, "#0d5ea8")
        self.make_stat_card(row, "Total Courses", c, "#1e7c5a")
        self.make_stat_card(row, "Today's Attendance", t, "#9a4d00")

        self.show_students_table(wrap, limit=5)

    def show_students_page(self):
        self.clear_content()
        wrap = tk.Frame(self.current_content, bg="#eef3f8")
        wrap.pack(fill="both", expand=True, padx=18, pady=18)
        ttk.Label(wrap, text="Student Management", style="Header.TLabel").pack(anchor="w")
        ttk.Label(wrap, text="Add, edit, delete, review students, and generate ID cards.", style="SubHeader.TLabel").pack(anchor="w", pady=(0, 15))
        self.build_student_form(wrap)
        self.show_students_table(wrap)

    def show_courses_page(self):
        self.clear_content()
        wrap = tk.Frame(self.current_content, bg="#eef3f8")
        wrap.pack(fill="both", expand=True, padx=18, pady=18)
        ttk.Label(wrap, text="Course Management", style="Header.TLabel").pack(anchor="w")
        ttk.Label(wrap, text="Add, edit, delete, and review courses.", style="SubHeader.TLabel").pack(anchor="w", pady=(0, 15))
        self.build_course_form(wrap)
        self.show_courses_table(wrap)

    def show_attendance_page(self):
        self.clear_content()
        wrap = tk.Frame(self.current_content, bg="#eef3f8")
        wrap.pack(fill="both", expand=True, padx=18, pady=18)
        ttk.Label(wrap, text="Attendance Desk", style="Header.TLabel").pack(anchor="w")
        ttk.Label(wrap, text="Mark attendance using QR payload or webcam.", style="SubHeader.TLabel").pack(anchor="w", pady=(0, 15))
        self.build_attendance_card(wrap)
        self.refresh_courses()

    def show_reports_page(self):
        self.clear_content()
        wrap = tk.Frame(self.current_content, bg="#eef3f8")
        wrap.pack(fill="both", expand=True, padx=18, pady=18)

        ttk.Label(wrap, text="Attendance Reports", style="Header.TLabel").pack(anchor="w")
        ttk.Label(wrap, text="Filter attendance records and export CSV.", style="SubHeader.TLabel").pack(anchor="w", pady=(0, 15))

        card = self.create_card(wrap, "Filters")
        top = tk.Frame(card, bg="white")
        top.pack(fill="x")

        self.filter_entry(top, "Student ID / Name", self.search_student, 0, 0)
        self.filter_entry(top, "Course Code / Name", self.search_course, 0, 1)
        self.filter_entry(top, "Date (YYYY-MM-DD)", self.search_date, 0, 2)

        row = tk.Frame(card, bg="white")
        row.pack(fill="x", pady=(10, 0))
        ttk.Button(row, text="Apply", style="Portal.TButton", command=self.refresh_report).pack(side="left", padx=(0, 10))
        ttk.Button(row, text="Clear", style="Portal.TButton", command=self.clear_filters).pack(side="left", padx=(0, 10))
        ttk.Button(row, text="Export CSV", style="Portal.TButton", command=self.export_report_csv).pack(side="left")

        self.build_report_card(wrap)
        self.refresh_report()

    def register_student(self):
        vals = [
            self.student_id.get().strip(),
            self.full_name.get().strip(),
            self.department.get().strip(),
            self.year_of_study.get().strip(),
            self.email.get().strip(),
        ]
        if not all(vals):
            messagebox.showwarning("Missing Data", "Please fill all student fields.")
            return

        qr_token = secrets.token_hex(16)
        saved_photo = self.copy_photo_to_project(vals[0])

        self.execute(
            """
            INSERT INTO students (student_id, full_name, department, year_of_study, email, qr_token, photo_path)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (*vals, qr_token, saved_photo),
        )

        qr_path, payload = generate_qr(vals[0], qr_token)
        id_card_path = generate_id_card(vals[1], vals[0], vals[2], vals[3], saved_photo, qr_path)

        self.last_qr_path = qr_path
        self.last_id_card_path = id_card_path
        self.manual_qr_payload.set(payload)
        self.show_qr_preview(qr_path)

        messagebox.showinfo("Success", f"Student added successfully.\n\nQR saved at:\n{qr_path}\n\nID Card saved at:\n{id_card_path}")
        self.clear_student_form()
        self.show_students_page()

    def update_student(self):
        if not self.selected_student_db_id:
            messagebox.showwarning("Select Student", "Please select a student row first.")
            return

        vals = [
            self.student_id.get().strip(),
            self.full_name.get().strip(),
            self.department.get().strip(),
            self.year_of_study.get().strip(),
            self.email.get().strip(),
        ]
        if not all(vals):
            messagebox.showwarning("Missing Data", "Please fill all student fields.")
            return

        photo = self.copy_photo_to_project(vals[0]) if self.photo_path_var.get().strip() else None
        if photo:
            self.execute(
                "UPDATE students SET student_id=%s, full_name=%s, department=%s, year_of_study=%s, email=%s, photo_path=%s WHERE id=%s",
                (*vals, photo, self.selected_student_db_id),
            )
        else:
            self.execute(
                "UPDATE students SET student_id=%s, full_name=%s, department=%s, year_of_study=%s, email=%s WHERE id=%s",
                (*vals, self.selected_student_db_id),
            )

        messagebox.showinfo("Success", "Student updated successfully.")
        self.clear_student_form()
        self.show_students_page()

    def delete_student(self):
        selected_items = self.student_tree.selection()
        if not selected_items:
            messagebox.showwarning("Select Student", "Please select a student row first.")
            return

        values = self.student_tree.item(selected_items[0])["values"]
        if not messagebox.askyesno("Confirm Delete", "Delete selected student?"):
            return

        self.execute("DELETE FROM students WHERE id=%s", (values[0],))
        messagebox.showinfo("Success", "Student deleted successfully.")
        self.clear_student_form()
        self.show_students_page()

    def clear_student_form(self):
        self.selected_student_db_id = None
        self.student_id.set("")
        self.full_name.set("")
        self.department.set("")
        self.year_of_study.set("")
        self.email.set("")
        self.photo_path_var.set("")
        if hasattr(self, "qr_preview_label"):
            self.qr_preview_label.configure(image="", text="QR preview will appear here.")

    def add_course(self):
        vals = [self.course_code.get().strip(), self.course_name.get().strip(), self.faculty_name.get().strip(), self.session_label.get().strip()]
        if not all(vals):
            messagebox.showwarning("Missing Data", "Please fill all course fields.")
            return

        self.execute("INSERT INTO courses (course_code, course_name, faculty_name, session_label) VALUES (%s, %s, %s, %s)", tuple(vals))
        messagebox.showinfo("Success", "Course added successfully.")
        self.clear_course_form()
        self.show_courses_page()

    def update_course(self):
        if not self.selected_course_db_id:
            messagebox.showwarning("Select Course", "Please select a course row first.")
            return

        vals = [self.course_code.get().strip(), self.course_name.get().strip(), self.faculty_name.get().strip(), self.session_label.get().strip()]
        if not all(vals):
            messagebox.showwarning("Missing Data", "Please fill all course fields.")
            return

        self.execute(
            "UPDATE courses SET course_code=%s, course_name=%s, faculty_name=%s, session_label=%s WHERE id=%s",
            (*vals, self.selected_course_db_id),
        )
        messagebox.showinfo("Success", "Course updated successfully.")
        self.clear_course_form()
        self.show_courses_page()

    def delete_course(self):
        selected_items = self.course_tree.selection()
        if not selected_items:
            messagebox.showwarning("Select Course", "Please select a course row first.")
            return

        values = self.course_tree.item(selected_items[0])["values"]
        if not messagebox.askyesno("Confirm Delete", "Delete selected course?"):
            return

        self.execute("DELETE FROM courses WHERE id=%s", (values[0],))
        messagebox.showinfo("Success", "Course deleted successfully.")
        self.clear_course_form()
        self.show_courses_page()

    def clear_course_form(self):
        self.selected_course_db_id = None
        self.course_code.set("")
        self.course_name.set("")
        self.faculty_name.set("")
        self.session_label.set("")

    def refresh_courses(self):
        rows = self.execute("SELECT id, course_code, course_name, session_label FROM courses ORDER BY id DESC", fetch=True)
        self.course_map = {}
        labels = []
        for row in rows:
            text = f"{row['course_code']} - {row['course_name']} ({row['session_label']})"
            self.course_map[text] = row["id"]
            labels.append(text)
        if hasattr(self, "course_combo"):
            self.course_combo["values"] = labels
            if labels:
                self.course_choice.set(labels[0])

    def get_selected_course_id(self):
        selected = self.course_choice.get().strip()
        if not selected or selected not in self.course_map:
            raise ValueError("Please select a course.")
        return self.course_map[selected]

    def mark_attendance(self, payload, source_name):
        parts = payload.split("::")
        if len(parts) != 3 or parts[0] != "ATTENDANCE":
            raise ValueError("Invalid QR payload.")

        _, student_code, qr_token = parts
        rows = self.execute("SELECT id, full_name FROM students WHERE student_id=%s AND qr_token=%s", (student_code, qr_token), fetch=True)
        if not rows:
            raise ValueError("Student not found for this QR code.")

        student = rows[0]
        course_id = self.get_selected_course_id()
        now = datetime.now()

        self.execute(
            """
            INSERT INTO attendance (student_id, course_id, attendance_date, attendance_time, status, source)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                attendance_time=VALUES(attendance_time),
                status=VALUES(status),
                source=VALUES(source)
            """,
            (student["id"], course_id, now.date(), now.strftime("%H:%M:%S"), "Present", source_name),
        )
        return student["full_name"]

    def mark_attendance_manual(self):
        payload = self.manual_qr_payload.get().strip()
        if not payload:
            messagebox.showwarning("Missing Data", "Please enter QR payload.")
            return
        try:
            name = self.mark_attendance(payload, "Manual QR")
        except ValueError as e:
            messagebox.showerror("Attendance Error", str(e))
            return
        messagebox.showinfo("Success", f"Attendance marked for {name}.")

    def mark_attendance_webcam(self):
        try:
            payload = scan_qr_from_webcam()
        except RuntimeError as e:
            messagebox.showerror("Webcam Error", str(e))
            return
        if not payload:
            return
        self.manual_qr_payload.set(payload)
        try:
            name = self.mark_attendance(payload, "Webcam QR")
        except ValueError as e:
            messagebox.showerror("Attendance Error", str(e))
            return
        messagebox.showinfo("Success", f"Attendance marked for {name}.")

    def show_students_table(self, parent, limit=None):
        card = self.create_card(parent, "Student List")
        frame = tk.Frame(card, bg="white")
        frame.pack(fill="both", expand=True)

        cols = ("id", "student_id", "full_name", "department", "year_of_study", "email", "photo_path")
        self.student_tree = ttk.Treeview(frame, columns=cols, show="headings", height=8)
        self.student_tree.pack(fill="x", expand=True)

        for col in cols:
            self.student_tree.heading(col, text=col.replace("_", " ").title())
            self.student_tree.column(col, width=130 if col == "id" else 160, anchor="center")

        query = "SELECT id, student_id, full_name, department, year_of_study, email, photo_path FROM students ORDER BY id DESC"
        if limit:
            query += f" LIMIT {limit}"

        rows = self.execute(query, fetch=True)
        for row in rows:
            self.student_tree.insert("", "end", values=(row["id"], row["student_id"], row["full_name"], row["department"], row["year_of_study"], row["email"], row["photo_path"]))

        self.student_tree.bind("<Double-1>", lambda event: self.load_selected_student())

        if not limit:
            btns = tk.Frame(card, bg="white")
            btns.pack(anchor="w", pady=(10, 0))
            ttk.Button(btns, text="Load Selected", style="Portal.TButton", command=self.load_selected_student).pack(side="left", padx=(0, 10))
            ttk.Button(btns, text="Delete Selected", style="Portal.TButton", command=self.delete_student).pack(side="left")

    def load_selected_student(self):
        selected_items = self.student_tree.selection()
        if not selected_items:
            messagebox.showwarning("Select Student", "Please select a student row first.")
            return

        values = self.student_tree.item(selected_items[0])["values"]
        self.selected_student_db_id = values[0]
        self.student_id.set(values[1])
        self.full_name.set(values[2])
        self.department.set(values[3])
        self.year_of_study.set(values[4])
        self.email.set(values[5])
        self.photo_path_var.set(values[6] if len(values) > 6 else "")

    def show_courses_table(self, parent):
        card = self.create_card(parent, "Course List")
        self.course_tree = ttk.Treeview(card, columns=("id", "course_code", "course_name", "faculty_name", "session_label"), show="headings", height=8)
        self.course_tree.pack(fill="x", expand=True)

        for col in ("id", "course_code", "course_name", "faculty_name", "session_label"):
            self.course_tree.heading(col, text=col.replace("_", " ").title())
            self.course_tree.column(col, width=180, anchor="center")

        rows = self.execute("SELECT id, course_code, course_name, faculty_name, session_label FROM courses ORDER BY id DESC", fetch=True)
        for row in rows:
            self.course_tree.insert("", "end", values=(row["id"], row["course_code"], row["course_name"], row["faculty_name"], row["session_label"]))

        self.course_tree.bind("<Double-1>", lambda event: self.load_selected_course())

        btns = tk.Frame(card, bg="white")
        btns.pack(anchor="w", pady=(10, 0))
        ttk.Button(btns, text="Load Selected", style="Portal.TButton", command=self.load_selected_course).pack(side="left", padx=(0, 10))
        ttk.Button(btns, text="Delete Selected", style="Portal.TButton", command=self.delete_course).pack(side="left")

    def load_selected_course(self):
        selected_items = self.course_tree.selection()
        if not selected_items:
            messagebox.showwarning("Select Course", "Please select a course row first.")
            return

        values = self.course_tree.item(selected_items[0])["values"]
        self.selected_course_db_id = values[0]
        self.course_code.set(values[1])
        self.course_name.set(values[2])
        self.faculty_name.set(values[3])
        self.session_label.set(values[4])

    def clear_filters(self):
        self.search_student.set("")
        self.search_course.set("")
        self.search_date.set("")
        self.refresh_report()

    def refresh_report(self):
        if not hasattr(self, "report_tree"):
            return

        for item in self.report_tree.get_children():
            self.report_tree.delete(item)

        query = """
            SELECT s.student_id, s.full_name, c.course_code, c.course_name,
                   a.attendance_date, a.attendance_time, a.status
            FROM attendance a
            JOIN students s ON a.student_id = s.id
            JOIN courses c ON a.course_id = c.id
            WHERE 1=1
        """
        params = []

        if self.search_student.get().strip():
            key = f"%{self.search_student.get().strip()}%"
            query += " AND (s.student_id LIKE %s OR s.full_name LIKE %s)"
            params.extend([key, key])

        if self.search_course.get().strip():
            key = f"%{self.search_course.get().strip()}%"
            query += " AND (c.course_code LIKE %s OR c.course_name LIKE %s)"
            params.extend([key, key])

        if self.search_date.get().strip():
            query += " AND a.attendance_date = %s"
            params.append(self.search_date.get().strip())

        query += " ORDER BY a.attendance_date DESC, a.attendance_time DESC"

        rows = self.execute(query, tuple(params) if params else None, fetch=True)
        for row in rows:
            self.report_tree.insert("", "end", values=(row["student_id"], row["full_name"], row["course_code"], row["course_name"], row["attendance_date"], row["attendance_time"], row["status"]))

    def export_report_csv(self):
        rows = self.execute(
            """
            SELECT s.student_id, s.full_name, c.course_code, c.course_name,
                   a.attendance_date, a.attendance_time, a.status
            FROM attendance a
            JOIN students s ON a.student_id = s.id
            JOIN courses c ON a.course_id = c.id
            ORDER BY a.attendance_date DESC, a.attendance_time DESC
            """,
            fetch=True,
        )

        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV File", "*.csv")], initialfile="attendance_report.csv")
        if not path:
            return

        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["Student ID", "Student Name", "Course Code", "Course Name", "Date", "Time", "Status"])
            for row in rows:
                writer.writerow([row["student_id"], row["full_name"], row["course_code"], row["course_name"], row["attendance_date"], row["attendance_time"], row["status"]])

        messagebox.showinfo("Export Success", f"Report exported to:\n{path}")

    def show_qr_preview(self, path):
        if not os.path.exists(path):
            return
        img = Image.open(path).resize((220, 220))
        self.qr_preview_image = ImageTk.PhotoImage(img)
        self.qr_preview_label.configure(image=self.qr_preview_image, text="")

    def show_last_qr(self):
        if not self.last_qr_path or not os.path.exists(self.last_qr_path):
            messagebox.showwarning("QR Not Found", "No QR has been generated yet.")
            return
        os.startfile(os.path.abspath(self.last_qr_path))

    def show_last_id_card(self):
        if not self.last_id_card_path or not os.path.exists(self.last_id_card_path):
            messagebox.showwarning("ID Card Not Found", "No ID card has been generated yet.")
            return
        os.startfile(os.path.abspath(self.last_id_card_path))

    def open_qr_folder(self):
        ensure_dirs()
        os.startfile(os.path.abspath(QR_DIR))

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    AttendanceApp().run()
