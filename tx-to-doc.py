import os
from docx import Document
# pip install python-docx
INPUT_DIR = "transcripts"
OUTPUT_DIR = "video-transcripts_docx"

os.makedirs(OUTPUT_DIR, exist_ok=True)

for filename in os.listdir(INPUT_DIR):
    if not filename.endswith(".txt"):
        continue

    txt_path = os.path.join(INPUT_DIR, filename)
    docx_path = os.path.join(
        OUTPUT_DIR,
        filename.replace(".txt", ".docx")
    )

    with open(txt_path, "r", encoding="utf-8") as f:
        text = f.read()

    # 🔹 REMOVE MARKDOWN **
    text = text.replace("**", "")

    doc = Document()

    # Optional title
    doc.add_heading(filename.replace(".txt", ""), level=1)

    for line in text.split("\n"):
        doc.add_paragraph(line)

    doc.save(docx_path)

    print(f"✔ Converted & cleaned: {filename}")
