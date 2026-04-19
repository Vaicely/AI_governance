import streamlit as st
import cv2
import numpy as np
import easyocr
import re
import sqlite3
from datetime import datetime



def init_db():
    conn = sqlite3.connect('gov_audit.db')
    conn.execute('''CREATE TABLE IF NOT EXISTS audits 
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                  ref_no TEXT, doc_date TEXT, timestamp TEXT)''')
    conn.commit()
    conn.close()


@st.cache_resource
def load_ocr():
   
    return easyocr.Reader(['ar', 'en'], gpu=False)


def get_metadata(img, reader):
    h, w = img.shape[:2]
   
    roi = img[0:int(h * 0.3), 0:int(w * 0.45)]

  
    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    processed = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2)

   
    results = reader.readtext(processed, detail=0)
    full_text = " ".join(results)

  
    clean_text = re.sub(r'\s+', '', full_text)

   
    date_pattern = r'(\d{4}[/|1-]\d{1,2}[/|1-]\d{1,2})'
   
    ref_pattern = r'(\d{7,10}|000\d{4,8})'

    date_match = re.search(date_pattern, clean_text)
    ref_match = re.search(ref_pattern, clean_text)

    date_found = date_match.group(0).replace('|', '/').replace('-', '/') if date_match else "NOT_FOUND"
    ref_found = ref_match.group(0) if ref_match else "NOT_FOUND"

    return ref_found, date_found



def main():
    st.set_page_config(page_title="CMC Final Auditor")
    init_db()
    reader = load_ocr()

    st.title("🏛️ Gov.ai.reader")
    uploaded_file = st.file_uploader("Upload Document", type=["jpg", "png", "jpeg"])

    if uploaded_file:
        file_bytes = np.asarray(bytearray(uploaded_file.read()), dtype=np.uint8)
        img = cv2.imdecode(file_bytes, 1)

       
        st.image(uploaded_file, caption="Source Document", use_container_width=True)

        with st.spinner("Decoding official stamps..."):
            ref, date = get_metadata(img, reader)

           
            conn = sqlite3.connect('gov_audit.db')
            conn.execute("INSERT INTO audits (ref_no, doc_date, timestamp) VALUES (?, ?, ?)",
                         (ref, date, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
            conn.commit()
            conn.close()

           
            st.divider()
            c1, c2 = st.columns(2)
            c1.metric("REF NO (العدد)", ref)
            c2.metric("DATE (التاريخ)", date)

            if date == "NOT_FOUND":
                st.error("❌ Date recognition failed. Try a higher resolution scan of the top-left corner.")
            else:
                st.success("✅ Metadata Archived to Database")


if __name__ == "__main__":
    main()
