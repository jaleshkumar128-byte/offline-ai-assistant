
import subprocess
import tempfile
from pathlib import Path
from pypdf import PdfReader

TESSERACT_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"


def extract_text_from_pdf(pdf_file):

    # First try normal text extraction
    reader = PdfReader(pdf_file)
    extracted_text = ""

    for page in reader.pages:
        text = page.extract_text()
        if text:
            extracted_text += text + "\n"

    # If text exists, return it
    if extracted_text.strip():
        return extracted_text

    # Otherwise, use OCR for scanned PDFs
    print("Scanned PDF detected. Starting OCR...")

    pdf_file.seek(0)

    with tempfile.TemporaryDirectory() as temp_dir:

        pdf_path = Path(temp_dir) / "document.pdf"

        with open(pdf_path, "wb") as output:
            output.write(pdf_file.read())

        # Convert PDF pages into images using Poppler
        subprocess.run(
            [
                "pdftoppm",
                "-jpeg",
                "-r", "200",
                str(pdf_path),
                str(Path(temp_dir) / "page")
            ],
            check=True,
            capture_output=True
        )

        ocr_text = ""

        image_files = sorted(Path(temp_dir).glob("page-*.jpg"))

        for image_file in image_files:

            result = subprocess.run(
                [
                    TESSERACT_PATH,
                    str(image_file),
                    "stdout",
                    "-l", "eng"
                ],
                capture_output=True,
                text=True,
                check=True
            )

            ocr_text += result.stdout + "\n"

        return ocr_text
