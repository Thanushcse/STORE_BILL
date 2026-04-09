import base64
import qrcode
from io import BytesIO

# ===================== NUMBER TO WORDS =====================
def number_to_words(n):
    ones = ["","One","Two","Three","Four","Five","Six","Seven","Eight","Nine"]
    tens = ["","","Twenty","Thirty","Forty","Fifty","Sixty","Seventy","Eighty","Ninety"]
    teens = ["Ten","Eleven","Twelve","Thirteen","Fourteen","Fifteen",
             "Sixteen","Seventeen","Eighteen","Nineteen"]

    if n == 0:
        return "Zero"
    elif n < 10:
        return ones[n]
    elif n < 20:
        return teens[n-10]
    elif n < 100:
        return tens[n//10] + " " + ones[n%10]
    elif n < 1000:
        return ones[n//100] + " Hundred " + number_to_words(n%100)
    elif n < 100000:
        return number_to_words(n//1000) + " Thousand " + number_to_words(n%1000)
    else:
        return str(n)

# ===================== IMAGE LOADER =====================
def get_base64(file):
    try:
        with open(file, "rb") as f:
            return base64.b64encode(f.read()).decode()
    except:
        return ""

# ===================== QR =====================
def generate_qr(amount):
    qr = qrcode.make(f"upi://pay?pa=7418749752@ptyes&pn=ThanushTraders&am={amount}&cu=INR")
    buffer = BytesIO()
    qr.save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode()

# ===================== MAIN HTML =====================
def generate_invoice_html(data):

    logo = get_base64("logo.png")
    paid = get_base64("paid.png")

    words = number_to_words(int(data["total"])) + " Rupees Only"

    # ✅ PAYMENT SECTION (FIXED)
    if data["balance"] > 0:
        qr = generate_qr(data["balance"])
        payment_section = f"""
        <div style='text-align:center; margin-top:20px;'>
            <b>Scan & Pay Balance</b><br><br>
            <img src='data:image/png;base64,{qr}' width='140'>
        </div>
        """
    else:
        payment_section = f"""
        <div style='text-align:center; margin-top:30px;'>
            <img src='data:image/png;base64,{paid}' width='160'
            style='opacity:0.25; transform:rotate(-15deg);'>
        </div>
        """

    # ROWS
    rows = ""
    for i, item in enumerate(data["items"], 1):
        rows += f"""
        <tr>
            <td>{i}</td>
            <td style='text-align:left;'>{item['name']}</td>
            <td>{item['hsn']}</td>
            <td>{item['qty']}</td>
            <td>{item['rate']:.2f}</td>
            <td>{item['amount']:.2f}</td>
        </tr>
        """

    return f"""
<html>
<head>
<style>

@page {{ size:A4; margin:10mm; }}

body {{
    font-family: Arial;
    font-size: 11px;
}}

.container {{ padding:10px; }}

.header {{
    display:flex;
    justify-content:space-between;
    border-bottom:2px solid black;
}}

.company {{ font-size:18px; font-weight:bold; }}

.invoice-box {{ text-align:right; }}

.bill {{
    margin-top:10px;
    padding:8px;
    background:#f5f5f5;
}}

table {{
    width:100%;
    border-collapse:collapse;
    margin-top:10px;
}}

th, td {{
    border:1px solid #ccc;
    padding:6px;
    text-align:center;
}}

th {{ background:black; color:white; }}

.summary {{
    width:300px;
    float:right;
    margin-top:10px;
}}

.total {{
    font-weight:bold;
    background:#f1f8f4;
}}

.words {{ margin-top:20px; }}

.payment {{
    margin-top:20px;
}}

.box {{
    border: none;      /* removes the box border */
    padding: 10px;     /* keeps inner spacing */
    margin-top: 10px;  /* spacing from previous element */
    display: inline-block;  /* box shrinks to fit content */
    box-sizing: border-box;  /* ensures padding stays inside the box */
}}
.half-box {{
    border: 1px solid #ccc;  /* visible border */
    padding: 10px;           /* inner spacing */
    width: 48%;              /* half of the container width */
    box-sizing: border-box;   /* ensures padding doesn’t break width */
    display: inline-block;    /* prevent full width stretch */
    vertical-align: top;      /* aligns top edges */
    background: #f9f9f9;      /* optional for visibility */
}}

.footer {{
    margin-top:50px;
    display:flex;
    justify-content:space-between;
}}
.no-print {{
    display:block;
}}
.a4-container {{
    width: 210mm;               /* A4 width */
    min-height: 297mm;          /* A4 height */
    margin: 0 auto;             /* center on page */
    padding: 15mm;              /* space inside border */
    border: 3px solid black;    /* bold border */
    box-sizing: border-box;     /* includes padding in width/height */
}}
.page-break {{
    page-break-after: always; /* ensures next container starts on a new page */
}}

@media print {{
    .no-print {{
        display:none;
    }}
}}

</style>
</head>

<body>

<button class="no-print" onclick="window.print()" 
style="position:fixed;top:10px;right:10px;">
🖨️ Print
</button>

<div class="a4-container">

<div class="header">
<div style="display:flex; gap:10px;">
{f"<img src='data:image/png;base64,{logo}' width='60'>" if logo else ""}
<div>
<div class="company">THANUSH TRADERS</div>
Phone: 9487276244<br>
Address: 6/1171,Kettuvalasai,Pudhumadam Road,Uchipuli.<br>
GSTIN: {data['gst']}
</div>
</div>

<div class="invoice-box">
<b>{data.get('bill_type','INVOICE').upper()}</b><br>
No: {data['invoice_no']}<br>
Date: {data['date']}
</div>
</div>

<div class="bill">
<b>Bill To:</b> {data['customer']} | {data['phone']}
</div>

<table>
<tr>
<th>#</th>
<th>Description</th>
<th>HSN</th>
<th>Qty</th>
<th>Rate</th>
<th>Amount</th>
</tr>
{rows}
</table>

<table class="summary">
<tr><td>Taxable</td><td>₹{data['taxable']:.2f}</td></tr>
<tr><td>CGST</td><td>₹{data['cgst']:.2f}</td></tr>
<tr><td>SGST</td><td>₹{data['sgst']:.2f}</td></tr>
<tr class="total"><td>Total</td><td>₹{data['total']:.2f}</td></tr>
<tr><td>Paid</td><td>₹{data['paid']:.2f}</td></tr>
<tr><td>Balance</td><td>₹{data['balance']:.2f}</td></tr>
</table>

<div class="words"><b>Amount in Words:</b> {words}</div>


<div class="payment">

<div style="display:inline-block; padding:10px; box-sizing:border-box; background:#f9f9f9;">
<b>Company Bank Details:</b><br>
1.Account Name: Thanush Traders<br>
2.A/C No: 27102000000129<br>
3.IFSC: SBIN0001234<br>
4.Bank Name: Indian Overseas Bank<br>
5.Email id: thanushtradersucp@gmail.com     
</div>


<div style="display:inline-block; padding:10px; box-sizing:border-box; background:#f9f9f9;">
<b>Terms & Conditions:</b><br>
1. Invoice Show The Current Market Rate.<br>
2. Goods once sold cannot be returned.<br>
3. All disputes subject to City jurisdiction.
</div>

</div>

{payment_section}

<div class="footer">
<div>Customer Signature</div>

<div>
For THANUSH TRADERS<br><br><br>
Authorized Signature
</div>
</div>

</div>

</body>
</html>
"""