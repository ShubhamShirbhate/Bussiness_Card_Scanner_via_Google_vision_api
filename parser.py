import io
import re
from typing import List, Dict
from google.cloud import vision
from google.oauth2 import service_account


# ==========================================
# 🔐 CONFIG (Change Path)
# ==========================================

#SERVICE_ACCOUNT_FILE = r"C:\FULL\PATH\TO\your-key.json"


# ==========================================
# 🔹 GOOGLE OCR
# ==========================================

def get_ocr_lines(image_path: str) -> List[str]:

    credentials = service_account.Credentials.from_service_account_file(
        SERVICE_ACCOUNT_FILE
    )

    client = vision.ImageAnnotatorClient(credentials=credentials)

    with io.open(image_path, "rb") as image_file:
        content = image_file.read()

    image = vision.Image(content=content)
    response = client.document_text_detection(image=image)

    if response.error.message:
        raise Exception(response.error.message)

    text = response.full_text_annotation.text

    lines = [line.strip() for line in text.split("\n") if line.strip()]

    return lines


# ==========================================
# 🔹 REGEX PATTERNS
# ==========================================

EMAIL_REGEX = re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')
PHONE_REGEX = re.compile(r'\+?\d[\d\s\-\.\(\)]{7,}\d')
WEBSITE_REGEX = re.compile(r'(www\.[A-Za-z0-9.-]+\.[A-Za-z]{2,}|https?://[^\s]+)')
PINCODE_REGEX = re.compile(r'\b\d{5,6}\b')


def clean_phone(phone: str) -> str:
    return re.sub(r'[^\d+]', '', phone)


# ==========================================
# 🔹 MULTI-LINE ADDRESS DETECTION
# ==========================================

def extract_address(lines: List[str]) -> str:

    address_keywords = [
        "road", "street", "nagar", "estate",
        "city", "lane", "sector", "block",
        "area"
    ]

    address_lines = []

    for i, line in enumerate(lines):

        line_lower = line.lower()

        # Skip phone-like lines
        if PHONE_REGEX.search(line):
            continue

        if (
            any(k in line_lower for k in address_keywords)
            or PINCODE_REGEX.search(line)
        ):
            address_lines.append(line)

            # Check next line for continuation
            if i + 1 < len(lines):
                next_line = lines[i + 1]
                if (
                    not PHONE_REGEX.search(next_line)
                    and (
                        any(k in next_line.lower() for k in address_keywords)
                        or PINCODE_REGEX.search(next_line)
                    )
                ):
                    address_lines.append(next_line)

    # Remove duplicates
    address_lines = list(dict.fromkeys(address_lines))

    if address_lines:
        return ", ".join(address_lines)

    return None


# ==========================================
# 🔹 MAIN PARSER
# ==========================================

def parse_business_card(lines: List[str]) -> Dict:

    full_text = " ".join(lines)

    # Emails
    emails = list(set(EMAIL_REGEX.findall(full_text)))

    # Phones
    phones = []
    for p in PHONE_REGEX.findall(full_text):
        phones.append(clean_phone(p))
    phones = list(set(phones))

    # Websites
    websites = list(set(WEBSITE_REGEX.findall(full_text)))

    # Designation
    designation = None
    designation_keywords = [
        "manager", "director", "engineer",
        "designer", "consultant", "owner",
        "ceo", "chef", "developer", "analyst"
    ]

    for l in lines:
        if any(k in l.lower() for k in designation_keywords):
            designation = l
            break

    # Name detection
    name = None
    for l in lines:
        words = l.split()
        if 2 <= len(words) <= 3:
            if not any(char.isdigit() for char in l):
                if not any(k in l.lower() for k in designation_keywords):
                    name = l
                    break

    # Organization detection
    organization = None
    org_keywords = [
        "ltd", "pvt", "inc", "solutions",
        "technologies", "restaurant",
        "hotel", "clinic", "group", "company"
    ]

    for l in lines:
        if any(k in l.lower() for k in org_keywords):
            organization = l
            break

    address = extract_address(lines)

    return {
        "Name": name or "",
        "Designation": designation or "",
        "Organization": organization or "",
        "Phones": phones,
        "Emails": emails,
        "Websites": websites,
        "Address": address or ""
    }