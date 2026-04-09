import streamlit as st
import sqlite3
from db import create_tables
from invoice_generator import generate_invoice_html
from datetime import datetime

# ===================== SETUP =====================
st.set_page_config(page_title="Billing App", layout="wide")

create_tables()
conn = sqlite3.connect("database.db", check_same_thread=False)

# ===================== SIDEBAR =====================
st.sidebar.title("➕ Add Product")

new_name = st.sidebar.text_input("Product Name")
new_hsn = st.sidebar.text_input("HSN Code")
new_price = st.sidebar.number_input("Price", min_value=0.0, step=1.0)
new_stock = st.sidebar.number_input("Stock", min_value=0, step=1)

if "refresh" not in st.session_state:
    st.session_state.refresh = 0

if st.sidebar.button("Add Product"):
    if new_name.strip() == "":
        st.sidebar.error("❌ Product Name cannot be empty!")
    elif new_hsn.strip() == "":
        st.sidebar.error("❌ HSN Code cannot be empty!")
    else:
        try:
            conn.execute(
                "INSERT INTO products(name,hsn,price,stock) VALUES(?,?,?,?)",
                (new_name.strip(), new_hsn.strip(), new_price, new_stock)
            )
            conn.commit()
            st.sidebar.success(f"Product '{new_name}' added ✅")

            # 🔁 Refresh selectboxes safely
            st.session_state.refresh += 1
        except Exception as e:
            st.sidebar.error(f"Error: {e}")

# ===================== EDIT PRODUCTS =====================
st.sidebar.title("✏️ Edit Products")

# 🔑 Session key for refresh
if "refresh" not in st.session_state:
    st.session_state.refresh = 0

# Fetch all products from DB
products_all = conn.execute("SELECT * FROM products").fetchall()

if products_all:
    product_names = [p[1] for p in products_all]

    # ✅ Selectbox with dynamic key to refresh automatically
    selected_product = st.sidebar.selectbox(
        "Select Product",
        product_names,
        key=f"product_select_sidebar_{st.session_state.refresh}"
    )

    # Get selected product details
    product = [p for p in products_all if p[1] == selected_product][0]

    # Inputs to edit price and stock
    edit_price = st.sidebar.number_input("Edit Price", value=product[3])
    edit_stock = st.sidebar.number_input("Edit Stock", value=product[4])

    # Two buttons: Update & Delete
    col1, col2 = st.sidebar.columns(2)

    if col1.button("💾 Update"):
        conn.execute(
            "UPDATE products SET price=?, stock=? WHERE name=?",
            (edit_price, edit_stock, selected_product)
        )
        conn.commit()
        st.sidebar.success("Updated ✅")
        
        # 🔁 Increment refresh key to update selectbox automatically
        st.session_state.refresh += 1

    if col2.button("🗑 Delete"):
        conn.execute(
            "DELETE FROM products WHERE name=?",
            (selected_product,)
        )
        conn.commit()
        st.sidebar.success("Deleted ✅")
        
        # 🔁 Increment refresh key to update selectbox automatically
        st.session_state.refresh += 1

# ===================== INVOICE HISTORY =====================
st.sidebar.title("📜 Invoice History")

if st.sidebar.checkbox("Show Invoices"):
    invoices = conn.execute("SELECT * FROM invoices ORDER BY id DESC").fetchall()

    for inv in invoices:
        col1, col2, col3 = st.sidebar.columns([3,1,1])

        col1.write(f"🧾 {inv[1]} | ₹{inv[5]}")

        if col2.button("👁", key=f"view_{inv[0]}"):
            st.components.v1.html(inv[7], height=900)

        if col3.button("❌", key=f"del_{inv[0]}"):
            conn.execute("DELETE FROM invoices WHERE id=?", (inv[0],))
            conn.commit()
            st.rerun()

        # 🔁 Convert Estimate → Invoice
        bill_type = inv[8] if len(inv) > 8 else "Invoice"
        if bill_type == "Estimate":
            if st.sidebar.button("🔁 Convert", key=f"convert_{inv[0]}"):
                new_invoice_no = "INV-" + datetime.now().strftime("%Y%m%d%H%M%S")
                new_html = inv[7].replace("ESTIMATE", "INVOICE")

                conn.execute(
                    "INSERT INTO invoices(invoice_no, customer, phone, items, total, date, html, bill_type) VALUES (?,?,?,?,?,?,?,?)",
                    (
                        new_invoice_no,
                        inv[2],
                        inv[3],
                        inv[4],
                        inv[5],
                        datetime.now().strftime("%d-%m-%Y"),
                        new_html,
                        "Invoice"
                    )
                )
                conn.commit()
                st.sidebar.success("Converted ✅")
                st.rerun()

        st.sidebar.write("---")

# ===================== SESSION =====================
if "cart" not in st.session_state:
    st.session_state.cart = []

if "confirmed" not in st.session_state:
    st.session_state.confirmed = False

# ===================== TITLE =====================
st.title("🧾 Thanush Traders Billing")

# ===================== CUSTOMER =====================
customers = conn.execute("SELECT * FROM customers").fetchall()
names = [c[1] for c in customers]

selected_name = st.selectbox("Customer Name", ["New Customer"] + names)

if selected_name == "New Customer":
    customer_name = st.text_input("Enter Customer Name")
    customer_phone = st.text_input("Enter Phone Number")
else:
    customer = [c for c in customers if c[1] == selected_name][0]
    customer_name = customer[1]
    customer_phone = customer[2]
    st.text_input("Phone Number", value=customer_phone, disabled=True)

# ===================== PRODUCTS =====================
products = conn.execute("SELECT * FROM products").fetchall()

search = st.text_input("🔍 Search Product")
filtered = [p for p in products if search.lower() in p[1].lower()]

if filtered:
    names = [p[1] for p in filtered]
    selected = st.selectbox(
        "Select Product",
        names,
        key="product_select_main"
    )
    qty = st.number_input("Quantity", min_value=1)

    product = [p for p in filtered if p[1] == selected][0]

    if st.button("➕ Add to Cart"):
        st.session_state.cart.append({
            "name": selected,
            "hsn": product[2],
            "qty": qty,
            "rate": product[3],
            "amount": round(qty * product[3], 2)
        })
        st.rerun()

# ===================== CART =====================
if st.session_state.cart:
    st.subheader("🛒 Cart")

    for i, item in enumerate(st.session_state.cart):
        col1, col2, col3, col4, col5 = st.columns(5)

        col1.write(item["name"])

        if not st.session_state.confirmed:
            item["qty"] = col2.number_input("Qty", value=item["qty"], key=f"qty_{i}")
            item["rate"] = col3.number_input("Rate", value=item["rate"], key=f"rate_{i}")
        else:
            col2.write(item["qty"])
            col3.write(item["rate"])

        item["amount"] = round(item["qty"] * item["rate"], 2)
        col4.write(f"₹ {item['amount']}")

        if not st.session_state.confirmed:
            if col5.button("❌", key=f"remove_{i}"):
                st.session_state.cart.pop(i)
                st.rerun()

    total = round(sum(item["amount"] for item in st.session_state.cart), 2)
    taxable = round(total / 1.18, 2)
    cgst = round(taxable * 0.09, 2)
    sgst = round(taxable * 0.09, 2)

    st.write("Total:", total)

    paid = st.number_input("💳 Paid Amount", min_value=0.0)
    balance = round(total - paid, 2)

    st.write("Balance:", balance)

    bill_type = st.radio("Bill Type", ["Invoice", "Estimate"])

    if not st.session_state.confirmed:
        if st.button("✅ Confirm Items"):
            st.session_state.confirmed = True
            st.rerun()
    else:
        st.warning("Cart Locked 🔒")
        if st.button("✏️ Edit Again"):
            st.session_state.confirmed = False
            st.rerun()

    if st.session_state.confirmed and st.button("🧾 Generate Bill"):

        data = {
            "invoice_no": "INV-" + datetime.now().strftime("%Y%m%d%H%M%S"),
            "customer": customer_name,
            "phone": customer_phone,
            "date": datetime.now().strftime("%d-%m-%Y"),
            "gst": "33BIDPP3757K1ZZ",
            "items": st.session_state.cart,
            "taxable": taxable,
            "cgst": cgst,
            "sgst": sgst,
            "total": total,
            "paid": paid,
            "balance": balance,
            "bill_type": bill_type
        }

        html = generate_invoice_html(data)

        conn.execute(
            "INSERT INTO invoices(invoice_no, customer, phone, items, total, date, html, bill_type) VALUES (?,?,?,?,?,?,?,?)",
            (
                data["invoice_no"],
                data["customer"],
                data["phone"],
                str(data["items"]),
                data["total"],
                data["date"],
                html,
                data["bill_type"]
            )
        )

        # STOCK UPDATE
        for item in st.session_state.cart:
            conn.execute(
                "UPDATE products SET stock = stock - ? WHERE name=?",
                (item["qty"], item["name"])
            )

        conn.commit()

        st.success("Bill Generated ✅")
        st.components.v1.html(html, height=900)

        st.download_button(
            "📄 Download Bill",
            html,
            file_name="bill.html",
            mime="text/html"
        )

        st.session_state.cart = []
        st.session_state.confirmed = False