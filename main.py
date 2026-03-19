import os
import shutil
from fastapi import FastAPI, UploadFile, File, Form, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from openpyxl import Workbook, load_workbook
from parser import get_ocr_lines, parse_business_card
from datetime import datetime
from fastapi.responses import RedirectResponse
from fastapi.responses import FileResponse

app = FastAPI()
templates = Jinja2Templates(directory="templates")

UPLOAD_FOLDER = "uploads"
EXCEL_FILE = "cards.xlsx"

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# ==========================================
# 🔹 SAVE TO EXCEL
# ==========================================

# def save_to_excel(data):

#     if os.path.exists(EXCEL_FILE):
#         wb = load_workbook(EXCEL_FILE)
#         ws = wb.active
#     else:
#         wb = Workbook()
#         ws = wb.active
#         ws.append([
#             "Name",
#             "Designation",
#             "Organization",
#             "Phones",
#             "Emails",
#             "Websites",
#             "Address"
#         ])

#     ws.append([
#         data.get("Name", ""),
#         data.get("Designation", ""),
#         data.get("Organization", ""),
#         ", ".join(data.get("Phones", [])),
#         ", ".join(data.get("Emails", [])),
#         ", ".join(data.get("Websites", [])),
#         data.get("Address", "")
#     ])

#     wb.save(EXCEL_FILE)

def save_to_excel(data):
    
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    if os.path.exists(EXCEL_FILE):
        wb = load_workbook(EXCEL_FILE)
        ws = wb.active
    else:
        wb = Workbook()
        ws = wb.active
        ws.append([
            "DateTime",
            "Name",
            "Designation",
            "Organization",
            "Phones",
            "Emails",
            "Websites",
            "Address"
        ])

    ws.append([
        now,
        data.get("Name", ""),
        data.get("Designation", ""),
        data.get("Organization", ""),
        ", ".join(data.get("Phones", [])),
        ", ".join(data.get("Emails", [])),
        ", ".join(data.get("Websites", [])),
        data.get("Address", "")
    ])

    wb.save(EXCEL_FILE)

# ==========================================
# 🔹 HOME PAGE
# ==========================================

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


# ==========================================
# 🔹 UPLOAD & EXTRACT
# ==========================================

@app.post("/upload", response_class=HTMLResponse)
async def upload_card(request: Request, file: UploadFile = File(...)):

    file_path = os.path.join(UPLOAD_FOLDER, file.filename)

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # OCR
    lines = get_ocr_lines(file_path)

    # Parse
    result = parse_business_card(lines)

    return templates.TemplateResponse("result.html", {
        "request": request,
        "data": result
    })


# ==========================================
# 🔹 CONFIRM & SAVE
# ==========================================

@app.post("/confirm", response_class=HTMLResponse)
async def confirm_data(
    request: Request,
    name: str = Form(""),
    designation: str = Form(""),
    organization: str = Form(""),
    phones: str = Form(""),
    emails: str = Form(""),
    websites: str = Form(""),
    address: str = Form("")
):

    data = {
        "Name": name,
        "Designation": designation,
        "Organization": organization,
        "Phones": [p.strip() for p in phones.split(",") if p.strip()],
        "Emails": [e.strip() for e in emails.split(",") if e.strip()],
        "Websites": [w.strip() for w in websites.split(",") if w.strip()],
        "Address": address
    }

    save_to_excel(data)

    return templates.TemplateResponse("index.html", {
        "request": request,
        "message": "✅ Card saved successfully!"
    })

# ==========================================
# 🔹 history
# ==========================================
from fastapi import Query
from datetime import datetime

@app.get("/history", response_class=HTMLResponse)
async def view_history(
    request: Request,
    search: str = Query(None),
    start_date: str = Query(None),
    end_date: str = Query(None),
    page: int = 1
):

    records = []
    per_page = 10

    if os.path.exists(EXCEL_FILE):
        wb = load_workbook(EXCEL_FILE)
        ws = wb.active

        headers = [cell.value for cell in ws[1]]

        for index, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            row_dict = dict(zip(headers, row))
            row_dict["row_index"] = index  # Needed for delete
            records.append(row_dict)

    # --- SEARCH FILTER ---
    if search:
        search = search.lower()
        records = [
            r for r in records
            if any(search in str(value).lower() for value in r.values())
        ]

    # --- DATE FILTER ---
    if start_date:
        records = [
            r for r in records
            if r.get("DateTime") and r["DateTime"] >= start_date
        ]

    if end_date:
        records = [
            r for r in records
            if r.get("DateTime") and r["DateTime"] <= end_date + " 23:59:59"
        ]

    # Sort newest first
    records = sorted(records, key=lambda x: x.get("DateTime", ""), reverse=True)

    # --- PAGINATION ---
    total = len(records)
    start = (page - 1) * per_page
    end = start + per_page
    paginated = records[start:end]

    return templates.TemplateResponse(
        "history.html",
        {
            "request": request,
            "records": paginated,
            "page": page,
            "total_pages": (total // per_page) + (1 if total % per_page else 0),
            "search": search,
            "start_date": start_date,
            "end_date": end_date
        }
    )

# ==========================================
# 🔹 delete 
# ==========================================
@app.get("/delete/{row_index}")
async def delete_record(row_index: int):

    if os.path.exists(EXCEL_FILE):
        wb = load_workbook(EXCEL_FILE)
        ws = wb.active

        ws.delete_rows(row_index)
        wb.save(EXCEL_FILE)

    return RedirectResponse(url="/history", status_code=303)

# ==========================================
# 🔹 download
# ==========================================
from fastapi import Query

@app.get("/download-filtered")
async def download_filtered(
    search: str = None,
    start_date: str = None,
    end_date: str = None
):

    if not os.path.exists(EXCEL_FILE):
        return {"error": "No data found"}

    wb = load_workbook(EXCEL_FILE)
    ws = wb.active

    headers = [cell.value for cell in ws[1]]
    rows = []

    # Read all rows
    for row in ws.iter_rows(min_row=2, values_only=True):
        row_dict = dict(zip(headers, row))
        rows.append(row_dict)

    # --- CLEAN SEARCH CHECK ---
    if search and search.strip() != "":
        search_lower = search.lower()
        rows = [
            r for r in rows
            if any(search_lower in str(v).lower() for v in r.values())
        ]

    # --- CLEAN DATE FILTER ---
    if start_date and start_date.strip() != "":
        rows = [
            r for r in rows
            if r.get("DateTime") and r["DateTime"] >= start_date
        ]

    if end_date and end_date.strip() != "":
        rows = [
            r for r in rows
            if r.get("DateTime") and r["DateTime"] <= end_date + " 23:59:59"
        ]

    # If no filter applied, export all rows
    if not rows:
        rows = [
            dict(zip(headers, row))
            for row in ws.iter_rows(min_row=2, values_only=True)
        ]

    # Create new workbook
    new_wb = Workbook()
    new_ws = new_wb.active
    new_ws.append(headers)

    for r in rows:
        new_ws.append([r.get(h, "") for h in headers])

    os.makedirs("downloads", exist_ok=True)
    filepath = "downloads/filtered_cards.xlsx"
    new_wb.save(filepath)

    return FileResponse(
        filepath,
        filename="filtered_cards.xlsx",
        media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )

# ==========================================
# 🔹 RUN SERVER
# ==========================================
# Run using:
# uvicorn main:app --reload