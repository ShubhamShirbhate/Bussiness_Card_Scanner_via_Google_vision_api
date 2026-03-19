# 📇 Business/Visiting Card Text Extraction System using google vision api

AI-powered web application to extract structured information from business card images using OCR with the help of google vision api.

---

## 🚀 Features

- 📷 Capture or upload business card images
- 🧠 AI-based text extraction (Google Vision API)
- ✏️ Editable validation screen
- 📊 History dashboard with search & filters
- 📥 Export data to Excel
- 🖼 Image compression & storage
- 📱 Mobile-friendly UI
- 🌙 Dark mode support
- 📋 Copy-to-clipboard
- 📷 Retake image option

---

## 🛠 Tech Stack

- **Backend:** FastAPI (Python)
- **OCR:** Google Cloud Vision API
- **Frontend:** HTML, CSS, JavaScript
- **Storage:** Excel (OpenPyXL)
- **Image Processing:** Pillow

---

## 📁 Project Structure

Card-Scanner/
│
├── main.py
├── parser.py
├── requirements.txt
├── README.md
├── .gitignore
│
├── templates/
│   ├── index.html
│   ├── result.html
│   └── history.html
│
├── uploads/          # compressed images
├── downloads/        # exported excel
│
├── data/
│   └── cards.xlsx



---

## ⚙️ Installation

### Clone Repository

```bash
git clone https://github.com/your-username/Card_Scanner.git
cd Card_Scanner

### Create Virtual Environment
python -m venv venv
venv\Scripts\activate   # Windows
source venv/bin/activate   # Mac/Linux


### Setup Google Vision API

Create project in Google Cloud
Enable Vision API
Download JSON credentials
set GOOGLE_APPLICATION_CREDENTIALS=your-key.json

### Run Application
uvicorn main:app --reload

### Open in Browser
http://127.0.0.1:8000
