import PyPDF2

# PDF source: https://odphp.health.gov/sites/default/files/2019-09/Physical_Activity_Guidelines_2nd_edition.pdf
with open("Physical_Activity_Guidelines_2nd_edition.pdf", "rb") as f:
    reader = PyPDF2.PdfReader(f)
    text = ""
    for page in reader.pages:
        text += page.extract_text()

with open("corpus/hhs_guidelines.txt", "w", encoding="utf-8") as f:
    f.write(text)

print(f"extracted {len(text)} characters")