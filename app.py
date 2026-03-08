from flask import Flask, render_template, request, redirect, send_file
import psycopg2
import psycopg2.extras
import io
from reportlab.pdfgen import canvas

app = Flask(__name__)

# PostgreSQL connection
DB_HOST = "localhost"
DB_NAME = "vendor_db"   # replace with your PostgreSQL DB
DB_USER = "postgres"
DB_PASSWORD = "anushka28"

def get_conn():
    return psycopg2.connect(
        host=DB_HOST,
        database=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD
    )

# Calculate total price
def calculate_total(v):
    price = float(v['price'])
    gst = price * float(v['gst_percent']) / 100
    charges = float(v['additional_charges'])
    return price + gst + charges

# --- Landing page ---
@app.route("/")
def index():
    return render_template("index.html")

# --- Show all vendors ---
@app.route("/vendors")
def vendors():
    conn = get_conn()
    cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
    cur.execute("SELECT * FROM vendor_details")
    rows = cur.fetchall()
    conn.close()

    vendors_list = []
    for r in rows:
        vendor = {
            "id": r['id'],
            "vendor_name": r['vendor_name'],
            "item": r['item'],
            "specifications": r['specifications'],
            "price": float(r['price']),
            "gst_percent": float(r['gst_percent']),
            "additional_charges": float(r['additional_charges']),
            "contact": r['contact'],
            "category": r['category'],
        }
        vendor['total'] = calculate_total(vendor)
        vendors_list.append(vendor)

    # Highlight cheapest vendor
    best_vendor = min(vendors_list, key=lambda x: x['total']) if vendors_list else None

    return render_template("vendors.html", vendors=vendors_list, best=best_vendor)

# --- Vendor detail page ---
@app.route("/vendor/<int:vendor_id>")
def vendor_detail(vendor_id):
    conn = get_conn()
    cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
    cur.execute("SELECT * FROM vendor_details WHERE id = %s", (vendor_id,))
    r = cur.fetchone()
    conn.close()

    if not r:
        return "Vendor not found"

    vendor = {
        "id": r['id'],
        "vendor_name": r['vendor_name'],
        "item": r['item'],
        "specifications": r['specifications'],
        "price": float(r['price']),
        "gst_percent": float(r['gst_percent']),
        "additional_charges": float(r['additional_charges']),
        "contact": r['contact'],
        "category": r['category'],
    }
    vendor['total'] = calculate_total(vendor)

    return render_template("vendor_detail.html", vendor=vendor)

# --- Download PDF report ---
@app.route("/download/<int:vendor_id>")
def download(vendor_id):
    conn = get_conn()
    cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
    cur.execute("SELECT * FROM vendor_details WHERE id = %s", (vendor_id,))
    r = cur.fetchone()
    conn.close()

    if not r:
        return "Vendor not found"

    vendor = {
        "vendor_name": r['vendor_name'],
        "item": r['item'],
        "specifications": r['specifications'],
        "price": float(r['price']),
        "gst_percent": float(r['gst_percent']),
        "additional_charges": float(r['additional_charges']),
        "contact": r['contact'],
        "category": r['category'],
    }
    total = calculate_total(vendor)

    buffer = io.BytesIO()
    p = canvas.Canvas(buffer)
    p.drawString(200,780,"Vendor Purchase Report")
    p.drawString(100,740,f"Vendor: {vendor['vendor_name']}")
    p.drawString(100,720,f"Item: {vendor['item']}")
    p.drawString(100,700,f"Specifications: {vendor['specifications']}")
    p.drawString(100,680,f"Category: {vendor['category']}")
    p.drawString(100,660,f"Price: {vendor['price']}")
    p.drawString(100,640,f"GST: {vendor['gst_percent']}%")
    p.drawString(100,620,f"Charges: {vendor['additional_charges']}")
    p.drawString(100,600,f"Total: {total}")
    p.drawString(100,580,f"Contact: {vendor['contact']}")
    p.save()
    buffer.seek(0)

    return send_file(buffer, as_attachment=True, download_name="vendor_report.pdf", mimetype="application/pdf")

# --- Optional: Add vendor form ---
@app.route("/add_vendor", methods=["GET", "POST"])
def add_vendor():
    if request.method == "POST":
        vendor_name = request.form['vendor_name']
        item = request.form['item']
        specifications = request.form['specifications']
        price = float(request.form['price'])
        gst_percent = float(request.form['gst_percent'])
        additional_charges = float(request.form['additional_charges'])
        contact = request.form['contact']
        category = request.form['category']

        conn = get_conn()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO vendor_details
            (vendor_name, item, specifications, price, gst_percent, additional_charges, contact, category)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
        """, (vendor_name, item, specifications, price, gst_percent, additional_charges, contact, category))
        conn.commit()
        conn.close()

        return redirect("/vendors")

    return render_template("add_vendor.html")

if __name__ == "__main__":
    app.run(debug=True)
