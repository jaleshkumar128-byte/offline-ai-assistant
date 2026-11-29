
from pdf_reader import extract_text_from_pdf

pdf_path = input("Enter PDF path: ")

with open(pdf_path, "rb") as file:
    text = extract_text_from_pdf(file)

if text.strip():
    print("\nPDF extracted successfully!")
    print(text[:2000])
else:
    print("No readable text found in this PDF.")
