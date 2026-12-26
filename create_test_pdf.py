
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

pdf_path = "knowledge_base/pdfs/agriadvisor_new_document_test.pdf"

c = canvas.Canvas(pdf_path, pagesize=A4)

text = c.beginText(50, 800)
text.setFont("Helvetica", 11)

content = [
    "AGRIADVISOR NEW DOCUMENT TEST",
    "",
    "1. Introduction",
    "This document is created to test automatic PDF ingestion in AgriAdvisor AI.",
    "",
    "2. Test Crop Information",
    "The fictional crop variety used in this test is AG-TEST-2026.",
    "Its recommended irrigation interval in this test document is 7 days.",
    "The test soil type is red loamy soil.",
    "",
    "3. Test Fertilizer Information",
    "The fictional fertilizer code is FERT-TEST-501.",
    "The test application quantity is 25 kilograms per acre.",
    "This value is synthetic and is only for testing the document retrieval system.",
    "",
    "4. Conclusion",
    "This document verifies whether a newly added PDF can be processed,",
    "converted into chunks, embedded, stored, and retrieved by AgriAdvisor AI."
]

for line in content:
    text.textLine(line)

c.drawText(text)
c.save()

print("Test PDF created:", pdf_path)
