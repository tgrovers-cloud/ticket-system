import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from datetime import datetime
import csv
import os
import sys
import subprocess
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

destination_prices = {
    "Cape Town": 200,
    "Johannesburg": 150,
    "Durban": 120,
    "Pretoria": 100,
    "Port Elizabeth (Gqeberha)": 140,
    "Bloemfontein": 130,
    "East London": 135,
    "Kimberley": 125,
    "Polokwane": 145,
    "Nelspruit (Mbombela)": 155,
    "Rustenburg": 115,
    "George": 160,
    "Pietermaritzburg": 110,
    "Upington": 175,
    "Stellenbosch": 90,
    "Franschhoek": 95,
    "Hermanus": 105,
    "Knysna": 165,
    "Mossel Bay": 150,
    "Soweto": 85
}

DB_FILE = "tickets.db"


def get_connection():
    return sqlite3.connect(DB_FILE)


def table_has_column(cursor, table_name, column_name):
    cursor.execute(f"PRAGMA table_info({table_name})")
    columns = [row[1] for row in cursor.fetchall()]
    return column_name in columns


def create_or_upgrade_table():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            booking_ref TEXT,
            name TEXT NOT NULL,
            age INTEGER NOT NULL,
            category TEXT NOT NULL,
            home_city TEXT NOT NULL,
            dest_city TEXT NOT NULL,
            full_price REAL NOT NULL,
            discount_rate REAL NOT NULL,
            final_price REAL NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    conn.commit()

    if not table_has_column(cursor, "bookings", "booking_ref"):
        cursor.execute("ALTER TABLE bookings ADD COLUMN booking_ref TEXT")
        conn.commit()

    conn.close()


def generate_booking_ref(booking_id):
    date_part = datetime.now().strftime("%Y%m%d")
    return f"BK-{date_part}-{booking_id:06d}"


def insert_booking(booking):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO bookings (
            booking_ref, name, age, category, home_city, dest_city,
            full_price, discount_rate, final_price, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        "",
        booking["name"],
        booking["age"],
        booking["category"],
        booking["home_city"],
        booking["dest_city"],
        booking["full_price"],
        booking["discount_rate"],
        booking["final_price"],
        booking["created_at"]
    ))

    booking_id = cursor.lastrowid
    booking_ref = generate_booking_ref(booking_id)

    cursor.execute("""
        UPDATE bookings
        SET booking_ref = ?
        WHERE id = ?
    """, (booking_ref, booking_id))

    conn.commit()
    conn.close()

    return booking_id


def update_booking_by_id(booking_id, booking):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE bookings
        SET name = ?, age = ?, category = ?, home_city = ?, dest_city = ?,
            full_price = ?, discount_rate = ?, final_price = ?
        WHERE id = ?
    """, (
        booking["name"],
        booking["age"],
        booking["category"],
        booking["home_city"],
        booking["dest_city"],
        booking["full_price"],
        booking["discount_rate"],
        booking["final_price"],
        booking_id
    ))

    conn.commit()
    conn.close()


def fetch_all_bookings():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, booking_ref, name, age, category, home_city, dest_city, final_price, created_at
        FROM bookings
        ORDER BY id DESC
    """)

    rows = cursor.fetchall()
    conn.close()
    return rows


def fetch_booking_full_by_id(booking_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, booking_ref, name, age, category, home_city, dest_city,
               full_price, discount_rate, final_price, created_at
        FROM bookings
        WHERE id = ?
    """, (booking_id,))

    row = cursor.fetchone()
    conn.close()
    return row


def search_bookings(search_term):
    term = f"%{search_term.strip()}%"

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, booking_ref, name, age, category, home_city, dest_city, final_price, created_at
        FROM bookings
        WHERE
            booking_ref LIKE ?
            OR name LIKE ?
            OR home_city LIKE ?
            OR dest_city LIKE ?
        ORDER BY id DESC
    """, (term, term, term, term))

    rows = cursor.fetchall()
    conn.close()
    return rows


def delete_booking_by_id(booking_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM bookings WHERE id = ?", (booking_id,))
    conn.commit()
    conn.close()


def delete_all_bookings():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM bookings")
    conn.commit()
    conn.close()


def get_category_and_base_price(age):
    if age < 13:
        return "child", 50, 0.05
    elif age < 18:
        return "teenager", 75, 0.0
    elif age < 65:
        return "adult", 100, 0.0
    else:
        return "senior", 80, 0.10


def clamp_int(text):
    try:
        return int(text)
    except ValueError:
        return None


def clear_table():
    for item in table.get_children():
        table.delete(item)


def add_booking_to_table(row):
    booking_id, booking_ref, name, age, category, home_city, dest_city, final_price, created_at = row
    table.insert(
        "",
        "end",
        values=(
            booking_id,
            booking_ref,
            name,
            age,
            category,
            home_city,
            dest_city,
            f"R{final_price:.2f}",
            created_at
        )
    )


def update_totals():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*), COALESCE(SUM(final_price), 0) FROM bookings")
    count, revenue = cursor.fetchone()
    conn.close()

    total_bookings_text.set(f"Bookings: {count}")
    total_revenue_text.set(f"Total Revenue: R{revenue:.2f}")


def clear_inputs():
    name_entry.delete(0, tk.END)
    age_entry.delete(0, tk.END)
    home_city_entry.delete(0, tk.END)
    dest_combo.set("")
    name_entry.focus()


def reset_form_state():
    selected_booking_id.set("")
    update_button.config(state="disabled")
    add_button.config(state="normal")
    form_title_text.set("Traveler Info")
    status_text.set("Ready.")
    clear_inputs()
    show_ticket_preview_from_full_row(None)


def show_ticket_preview_from_full_row(full_row):
    if not full_row:
        ticket_title_text.set("Ticket Preview")
        ticket_body_text.set("No ticket selected yet.")
        return

    booking_id, booking_ref, name, age, category, home_city, dest_city, full_price, discount_rate, final_price, created_at = full_row
    discount_percent = int(discount_rate * 100)

    ticket_title_text.set(f"Ticket Preview • {booking_ref}")
    ticket_body_text.set(
        f"Name: {name}\n"
        f"Age: {age}\n"
        f"Category: {category.title()}\n\n"
        f"Route:\n"
        f"{home_city}  →  {dest_city}\n\n"
        f"Pricing:\n"
        f"Full Price: R{full_price:.2f}\n"
        f"Discount: {discount_percent}%\n"
        f"Final Price: R{final_price:.2f}\n\n"
        f"Created: {created_at}\n"
        f"Record ID: {booking_id}"
    )


def get_booking_from_form():
    name = name_entry.get().strip()
    age_text = age_entry.get().strip()
    home_city = home_city_entry.get().strip()
    dest_city = dest_combo.get().strip()

    if not name:
        messagebox.showerror("Input Error", "Please enter a name.")
        return None
    if not home_city:
        messagebox.showerror("Input Error", "Please enter a home city.")
        return None
    if not dest_city:
        messagebox.showerror("Input Error", "Please select a destination.")
        return None

    age = clamp_int(age_text)
    if age is None:
        messagebox.showerror("Input Error", "Please enter a valid number for age.")
        return None
    if age < 0:
        messagebox.showerror("Input Error", "Age cannot be negative.")
        return None

    category, base_price, discount_rate = get_category_and_base_price(age)
    destination_price = destination_prices.get(dest_city, 180)

    full_price = base_price + destination_price
    final_price = full_price * (1 - discount_rate)

    equation_text.set(f"Equation: {full_price} × (1 - {discount_rate}) = {final_price:.2f}")

    return {
        "name": name,
        "age": age,
        "category": category,
        "home_city": home_city,
        "dest_city": dest_city,
        "full_price": full_price,
        "discount_rate": discount_rate,
        "final_price": final_price
    }


def refresh_table_keep_search():
    term = search_entry.get().strip()
    if term:
        rows = search_bookings(term)
    else:
        rows = fetch_all_bookings()

    clear_table()
    for row in rows:
        add_booking_to_table(row)


def add_booking():
    booking = get_booking_from_form()
    if not booking:
        return

    booking["created_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")

    new_id = insert_booking(booking)
    newest_full = fetch_booking_full_by_id(new_id)

    refresh_table_keep_search()
    update_totals()
    status_text.set(f"Booking saved for {booking['name']} ({newest_full[1]}).")
    show_ticket_preview_from_full_row(newest_full)
    clear_inputs()


def update_booking():
    booking_id_text = selected_booking_id.get().strip()
    if not booking_id_text:
        messagebox.showerror("Update Error", "No booking selected to update.")
        return

    booking_id = int(booking_id_text)

    booking = get_booking_from_form()
    if not booking:
        return

    update_booking_by_id(booking_id, booking)
    updated_full = fetch_booking_full_by_id(booking_id)

    refresh_table_keep_search()
    update_totals()
    status_text.set(f"Booking updated ({updated_full[1]}).")
    show_ticket_preview_from_full_row(updated_full)
    reset_form_state()


def delete_selected():
    selected = table.selection()
    if not selected:
        messagebox.showerror("Delete Error", "Please select a booking to delete.")
        return

    item_id = selected[0]
    row_values = table.item(item_id, "values")
    booking_id = int(row_values[0])
    booking_ref = row_values[1]

    if messagebox.askyesno("Confirm Delete", f"Delete booking {booking_ref}?"):
        delete_booking_by_id(booking_id)
        refresh_table_keep_search()
        update_totals()
        status_text.set(f"Deleted booking {booking_ref}.")
        reset_form_state()


def clear_all():
    if messagebox.askyesno("Confirm", "Clear ALL bookings from the app and the database?"):
        delete_all_bookings()
        clear_table()
        equation_text.set("")
        update_totals()
        status_text.set("All bookings cleared.")
        reset_form_state()


def run_search():
    refresh_table_keep_search()
    term = search_entry.get().strip()
    if term:
        status_text.set(f"Showing results for: {term}")
    else:
        status_text.set("Search cleared. Showing all bookings.")


def clear_search():
    search_entry.delete(0, tk.END)
    refresh_table_keep_search()
    status_text.set("Search cleared. Showing all bookings.")


def export_csv():
    rows = fetch_all_bookings()
    if not rows:
        messagebox.showinfo("Export CSV", "No bookings to export.")
        return

    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    filename = f"bookings_{timestamp}.csv"
    filepath = os.path.join(os.getcwd(), filename)

    headers = ["ID", "Booking Ref", "Name", "Age", "Category", "Home City", "Destination City", "Final Price", "Created At"]

    with open(filepath, mode="w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(headers)
        for row in rows:
            writer.writerow(row)

    status_text.set(f"Exported CSV: {filename}")
    messagebox.showinfo("Export CSV", f"Bookings exported successfully!\n\nSaved as:\n{filepath}")


def open_file(filepath):
    try:
        if sys.platform.startswith("win"):
            os.startfile(filepath)
        elif sys.platform.startswith("darwin"):
            subprocess.run(["open", filepath], check=False)
        else:
            subprocess.run(["xdg-open", filepath], check=False)
    except Exception:
        pass


def generate_receipt_pdf(full_row):
    booking_id, booking_ref, name, age, category, home_city, dest_city, full_price, discount_rate, final_price, created_at = full_row
    discount_percent = int(discount_rate * 100)

    filename = f"receipt_{booking_ref}.pdf"
    filepath = os.path.join(os.getcwd(), filename)

    c = canvas.Canvas(filepath, pagesize=A4)
    width, height = A4

    c.setFont("Helvetica-Bold", 20)
    c.drawString(60, height - 80, "Ticket Receipt")

    c.setFont("Helvetica", 12)
    c.drawString(60, height - 120, f"Booking Reference: {booking_ref}")
    c.drawString(60, height - 140, f"Created: {created_at}")
    c.drawString(60, height - 160, f"Record ID: {booking_id}")

    c.line(60, height - 175, width - 60, height - 175)

    c.setFont("Helvetica-Bold", 14)
    c.drawString(60, height - 210, "Traveler")
    c.setFont("Helvetica", 12)
    c.drawString(60, height - 235, f"Name: {name}")
    c.drawString(60, height - 255, f"Age: {age}")
    c.drawString(60, height - 275, f"Category: {category.title()}")

    c.setFont("Helvetica-Bold", 14)
    c.drawString(60, height - 315, "Route")
    c.setFont("Helvetica", 12)
    c.drawString(60, height - 340, f"{home_city}  →  {dest_city}")

    c.setFont("Helvetica-Bold", 14)
    c.drawString(60, height - 380, "Pricing")
    c.setFont("Helvetica", 12)
    c.drawString(60, height - 405, f"Full Price: R{full_price:.2f}")
    c.drawString(60, height - 425, f"Discount: {discount_percent}%")
    c.setFont("Helvetica-Bold", 12)
    c.drawString(60, height - 445, f"Final Price: R{final_price:.2f}")

    c.line(60, height - 470, width - 60, height - 470)

    c.setFont("Helvetica", 10)
    c.drawString(60, 60, "Generated by Ticket Booking App")

    c.showPage()
    c.save()

    return filepath


def print_receipt():
    booking_id_text = selected_booking_id.get().strip()
    if not booking_id_text:
        messagebox.showerror("Print Receipt", "Select a booking first (click a row in the table).")
        return

    booking_id = int(booking_id_text)

    full_row = fetch_booking_full_by_id(booking_id)
    if not full_row:
        messagebox.showerror("Print Receipt", "Could not load booking from database.")
        return

    filepath = generate_receipt_pdf(full_row)
    status_text.set(f"Receipt generated: {os.path.basename(filepath)}")
    open_file(filepath)


def on_table_select(event=None):
    selected = table.selection()
    if not selected:
        return

    item_id = selected[0]
    row_values = table.item(item_id, "values")
    booking_id = int(row_values[0])

    full_row = fetch_booking_full_by_id(booking_id)
    if not full_row:
        return

    selected_booking_id.set(str(full_row[0]))

    name_entry.delete(0, tk.END)
    name_entry.insert(0, full_row[2])

    age_entry.delete(0, tk.END)
    age_entry.insert(0, str(full_row[3]))

    home_city_entry.delete(0, tk.END)
    home_city_entry.insert(0, full_row[5])

    dest_combo.set(full_row[6])

    show_ticket_preview_from_full_row(full_row)

    update_button.config(state="normal")
    add_button.config(state="disabled")
    form_title_text.set("Traveler Info (Editing)")
    status_text.set(f"Editing {full_row[1]}.")


def on_enter_key(event=None):
    if selected_booking_id.get().strip():
        update_booking()
    else:
        add_booking()


root = tk.Tk()
root.title("Ticket Booking App (SQLite)")
root.geometry("1360x760")
root.resizable(False, False)

main_frame = ttk.Frame(root, padding=12)
main_frame.pack(fill="both", expand=True)

notebook = ttk.Notebook(main_frame)
notebook.pack(fill="both", expand=True)

tab_booking = ttk.Frame(notebook)
tab_manage = ttk.Frame(notebook)

notebook.add(tab_booking, text="New Booking")
notebook.add(tab_manage, text="Bookings")

top_area = ttk.Frame(tab_booking)
top_area.pack(fill="x", pady=8)

form_title_text = tk.StringVar(value="Traveler Info")
input_frame = ttk.LabelFrame(top_area, textvariable=form_title_text, padding=12)
input_frame.pack(side="left", fill="x", expand=True, padx=(0, 10))

preview_frame = ttk.LabelFrame(top_area, text="Ticket Preview", padding=12)
preview_frame.pack(side="right", fill="both", padx=(10, 0))

ttk.Label(input_frame, text="Name:").grid(row=0, column=0, sticky="w", padx=6, pady=6)
name_entry = ttk.Entry(input_frame, width=28)
name_entry.grid(row=0, column=1, sticky="w", padx=6, pady=6)

ttk.Label(input_frame, text="Age:").grid(row=0, column=2, sticky="w", padx=6, pady=6)
age_entry = ttk.Entry(input_frame, width=10)
age_entry.grid(row=0, column=3, sticky="w", padx=6, pady=6)

ttk.Label(input_frame, text="Home City:").grid(row=1, column=0, sticky="w", padx=6, pady=6)
home_city_entry = ttk.Entry(input_frame, width=28)
home_city_entry.grid(row=1, column=1, sticky="w", padx=6, pady=6)

ttk.Label(input_frame, text="Destination:").grid(row=1, column=2, sticky="w", padx=6, pady=6)
dest_combo = ttk.Combobox(input_frame, values=list(destination_prices.keys()), state="readonly", width=25)
dest_combo.grid(row=1, column=3, sticky="w", padx=6, pady=6)

equation_text = tk.StringVar(value="")
ttk.Label(tab_booking, textvariable=equation_text, foreground="blue").pack(anchor="w", pady=(10, 5))

ticket_title_text = tk.StringVar(value="Ticket Preview")
ticket_body_text = tk.StringVar(value="No ticket selected yet.")

ticket_title_label = ttk.Label(preview_frame, textvariable=ticket_title_text, font=("Segoe UI", 12, "bold"))
ticket_title_label.pack(anchor="w", pady=(0, 10))

ticket_body_label = ttk.Label(preview_frame, textvariable=ticket_body_text, justify="left")
ticket_body_label.pack(anchor="w")

button_frame = ttk.Frame(tab_booking)
button_frame.pack(fill="x", pady=10)

add_button = ttk.Button(button_frame, text="Add Booking", command=add_booking)
add_button.pack(side="left", padx=5)

update_button = ttk.Button(button_frame, text="Update Booking", command=update_booking, state="disabled")
update_button.pack(side="left", padx=5)

ttk.Button(button_frame, text="New Booking / Clear Form", command=reset_form_state).pack(side="left", padx=5)
ttk.Button(button_frame, text="Print Receipt (PDF)", command=print_receipt).pack(side="left", padx=5)

status_text = tk.StringVar(value="Ready. Bookings save automatically to tickets.db")
ttk.Label(tab_booking, textvariable=status_text).pack(anchor="w", pady=5)

search_frame = ttk.LabelFrame(tab_manage, text="Search Bookings", padding=10)
search_frame.pack(fill="x", pady=10)

ttk.Label(search_frame, text="Search (Name / Booking Ref / City):").pack(side="left", padx=6)

search_entry = ttk.Entry(search_frame, width=40)
search_entry.pack(side="left", padx=6)

ttk.Button(search_frame, text="Search", command=run_search).pack(side="left", padx=6)
ttk.Button(search_frame, text="Clear Search", command=clear_search).pack(side="left", padx=6)

table_frame = ttk.LabelFrame(tab_manage, text="Saved Bookings", padding=12)
table_frame.pack(fill="both", expand=True, pady=10)

columns = ("ID", "Booking Ref", "Name", "Age", "Category", "From", "To", "Final Price", "Created At")
table = ttk.Treeview(table_frame, columns=columns, show="headings", height=14)

for col in columns:
    table.heading(col, text=col)

table.column("ID", width=60)
table.column("Booking Ref", width=150)
table.column("Name", width=140)
table.column("Age", width=60)
table.column("Category", width=110)
table.column("From", width=140)
table.column("To", width=140)
table.column("Final Price", width=110)
table.column("Created At", width=140)

table.pack(fill="both", expand=True)
table.bind("<<TreeviewSelect>>", on_table_select)

manage_buttons = ttk.Frame(tab_manage)
manage_buttons.pack(fill="x", pady=10)

ttk.Button(manage_buttons, text="Delete Selected Booking", command=delete_selected).pack(side="left", padx=5)
ttk.Button(manage_buttons, text="Clear All Bookings", command=clear_all).pack(side="left", padx=5)
ttk.Button(manage_buttons, text="Export to CSV", command=export_csv).pack(side="left", padx=5)

total_bookings_text = tk.StringVar(value="Bookings: 0")
total_revenue_text = tk.StringVar(value="Total Revenue: R0.00")

ttk.Label(manage_buttons, textvariable=total_revenue_text).pack(side="right", padx=10)
ttk.Label(manage_buttons, textvariable=total_bookings_text).pack(side="right", padx=10)

selected_booking_id = tk.StringVar(value="")

root.bind("<Return>", on_enter_key)
search_entry.bind("<Return>", lambda event: run_search())

name_entry.focus()

create_or_upgrade_table()
refresh_table_keep_search()
update_totals()
show_ticket_preview_from_full_row(None)

root.mainloop()
