"""Extract embedded text without executing macros or opening document links."""
from io import BytesIO
from zipfile import ZipFile
from defusedxml.ElementTree import fromstring
from pypdf import PdfReader

def extract(data,extension):
    if extension=='docx':
        ns='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
        with ZipFile(BytesIO(data)) as file:
            member=file.getinfo('word/document.xml')
            if member.file_size>8_000_000:raise ValueError('Document too large')
            root=fromstring(file.read(member))
        text='\n'.join(''.join(n.text or '' for n in para.iter(ns+'t'))
                       for para in root.iter(ns+'p'))
    elif extension=='pdf':
        pdf=PdfReader(BytesIO(data))
        if pdf.is_encrypted or len(pdf.pages)>100:raise ValueError('Unsupported PDF')
        text='\n'.join(p.extract_text() or '' for p in pdf.pages)
    else:raise ValueError('Unsupported type')
    if not text.strip() or len(text)>100000:raise ValueError('Review source document')
    return text
