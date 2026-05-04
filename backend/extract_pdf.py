import PyPDF2

pdf_path = r"c:\Users\RAMA KRISHNA\Downloads\Engineering_Assignment__Incident_Management_System (1).pdf"

with open(pdf_path, 'rb') as file:
    reader = PyPDF2.PdfReader(file)
    text = ""
    for page in reader.pages:
        text += page.extract_text()

with open('assignment_text.txt', 'w', encoding='utf-8') as f:
    f.write(text)

print("Text extracted to assignment_text.txt")