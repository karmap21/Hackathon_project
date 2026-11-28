"""English / Thai text for the whole UI.

`t("English text", **fields)` returns the Thai version when the app language
is Thai, else the English. Missing keys fall back to English, so nothing ever
breaks. Thai wording is a first pass and needs a native speaker's check.
"""
from __future__ import annotations

import re
from datetime import date

import streamlit as st

TH: dict[str, str] = {
    "Business sales in your statements": "ยอดขายธุรกิจในรายการเดินบัญชี",
    "Business receipts": "รายการรับเงินจากลูกค้า", "Excluded inflows": "เงินเข้าที่ไม่นับ", "Verified bills": "บิลที่ยืนยันแล้ว",
    "How payments were classified": "เหตุผลในการจำแนกเงินเข้า", "Counted as sales": "นับเป็นยอดขาย",
    "Excluded from sales": "ไม่นับเป็นยอดขาย", "Customer payment": "เงินจากลูกค้า", "Personal transfer": "เงินโอนส่วนตัว",
    "Own-account transfer": "โอนระหว่างบัญชีตนเอง", "Loan disbursement": "เงินกู้ที่ได้รับ", "Wages": "ค่าจ้าง",
    "Unconfirmed wages": "ค่าจ้างที่ยังไม่ยืนยัน", "Unclassified payment": "เงินรับที่ยังจำแนกไม่ได้",
    "Source": "ที่มา", "Source documents": "เอกสารต้นฉบับ", "All transaction decisions": "ผลการจำแนกรายการทั้งหมด",
    "No incoming payments to show. Upload a statement to see how its payments are classified.":
        "ยังไม่มีรายการเงินเข้า อัปโหลดรายการเดินบัญชีเพื่อดูผลการจำแนก",
    "Date": "วันที่", "Amount (THB)": "จำนวนเงิน (บาท)", "Direction": "เงินเข้า/ออก",
    "Classification": "ประเภท", "Reason": "เหตุผล", "Duplicate": "ซ้ำ", "Rejected": "ไม่ผ่าน", "Failed": "ไม่ผ่าน",
    "Occasional small payments, like a customer": "ยอดรับเงินจำนวนเล็กน้อยเป็นครั้งคราว คล้ายการชำระเงินของลูกค้า",
    "Marked as a family or personal payment": "รายการระบุว่าเป็นเงินจากครอบครัวหรือเงินส่วนตัว",
    "Declared family or friend": "ผู้รับระบุว่าเป็นเงินจากครอบครัวหรือเพื่อน",
    "Transfer between the person's own accounts": "เงินโอนระหว่างบัญชีของเจ้าของคนเดียวกัน",
    "The statement identifies a loan transaction": "รายการเดินบัญชีระบุว่าเป็นธุรกรรมเงินกู้",
    "Loan money, not income": "เป็นเงินกู้ซึ่งไม่นับเป็นรายได้", "Regular pay from a verified employer": "ค่าจ้างประจำจากนายจ้างที่ยืนยันแล้ว",
    "Repeat or large personal payments, not customer sales": "เป็นเงินโอนส่วนตัวที่เกิดซ้ำหรือมียอดสูง",
    "Regular pay from a declared employer, waiting for employer confirmation": "ค่าจ้างประจำที่รอนายจ้างยืนยัน",
    "Declared employer, but the payments do not follow a regular pay pattern": "รูปแบบการจ่ายเงินไม่สอดคล้องกับค่าจ้างประจำ",
    "Marked as wages, without a verified employer declaration": "รายการระบุว่าเป็นค่าจ้างและยังไม่มีหลักฐานยืนยันนายจ้าง",
    "Money was received and sent back to the same payer": "มีเงินเข้าและโอนกลับไปยังผู้จ่ายรายเดิม",
    "The payment pattern resembles wages.": "รูปแบบการชำระเงินคล้ายค่าจ้าง",
    "Declared supplier": "ระบุว่าเป็นผู้จัดหาสินค้า", "Declared staff member": "ระบุว่าเป็นพนักงาน",
    # Tabs and shell
    "Home": "หน้าหลัก", "Evidence": "หลักฐาน", "Report": "รายงาน", "Profile": "โปรไฟล์", "Settings": "ตั้งค่า",
    "Sample data": "ข้อมูลตัวอย่าง", "Sample": "ตัวอย่าง", "Sample report": "รายงานตัวอย่าง",
    # Home
    "Good morning": "สวัสดีตอนเช้า",
    "Welcome to VendorCredit": "ยินดีต้อนรับสู่ VendorCredit",
    "Let’s build your first credit score": "มาสร้างคะแนนเครดิตแรกของคุณกัน",
    "Your VendorCredit score": "คะแนน VendorCredit ของคุณ",
    "Credit score": "คะแนนเครดิต", "out of 850": "จาก 850", "of 850": "จาก 850",
    "Add {n} more piece(s) of evidence to get your first score": "เพิ่มหลักฐานอีก {n} รายการเพื่อรับคะแนนแรกของคุณ",
    "Bills, rent or mortgage payments and things you own all count.": "ค่าบิล ค่าเช่าหรือค่าผ่อนบ้าน และทรัพย์สินของคุณนับรวมทั้งหมด",
    "+{n} just now": "+{n} เมื่อสักครู่",
    "Built from {n} verified piece(s) of sample evidence": "คำนวณจากหลักฐานตัวอย่างที่ยืนยันแล้ว {n} รายการ",
    "Your credit score": "คะแนนเครดิตของคุณ", "Your credit score is": "คะแนนเครดิตของคุณคือ",
    "Add {n} more to get one": "เพิ่มอีก {n} รายการเพื่อรับคะแนน",
    "Add evidence": "เพิ่มหลักฐาน",
    "What’s building your score": "ที่มาของคะแนน",
    "Needs attention": "ต้องแก้ไข",
    "Raise your score next": "เพิ่มคะแนนของคุณ",
    "Could add up to +{pts} · {detail}": "เพิ่มได้สูงสุด +{pts} · {detail}",
    # Evidence
    "Tap a document to add a sample. In a real app you’d photograph it or connect your account.":
        "แตะเอกสารเพื่อเพิ่มตัวอย่าง ในแอปจริงคุณจะถ่ายรูปเอกสารหรือเชื่อมต่อบัญชี",
    "Your evidence": "หลักฐานของคุณ", "{n} added": "เพิ่มแล้ว {n}",
    "Nothing added yet. Start with a bill you pay every month, such as electricity or your phone.":
        "ยังไม่มีหลักฐาน เริ่มจากบิลที่จ่ายทุกเดือน เช่น ค่าไฟหรือค่าโทรศัพท์",
    "Added · {detail}": "เพิ่มแล้ว · {detail}", "Added · checking": "เพิ่มแล้ว · กำลังตรวจสอบ",
    "Not counted · personal transfers are left out": "ไม่นับรวม · ไม่นับเงินโอนส่วนตัว",
    "Bills": "ค่าบิล", "Housing": "ที่อยู่อาศัย", "Income": "รายได้", "Collateral": "หลักประกัน",
    "Verified": "ยืนยันแล้ว", "Checking": "กำลังตรวจสอบ", "Not counted": "ไม่นับรวม",
    "On time": "ตรงเวลา", "Late": "ล่าช้า", "Counted": "นับรวม", "Excluded": "ไม่นับรวม", "Sent": "ส่งแล้ว",
    # Toasts
    "{title}: not counted. Your score stays at {score}.": "{title}: ไม่นับรวม คะแนนของคุณยังเป็น {score}",
    "{title}: not counted. It doesn’t count toward a score.": "{title}: ไม่นับรวมในคะแนน",
    "{title} added. We’re checking it.": "เพิ่ม{title}แล้ว กำลังตรวจสอบ",
    "Your first score: {score}": "คะแนนแรกของคุณ: {score}",
    "{title} added. {n} more to go.": "เพิ่ม{title}แล้ว อีก {n} รายการ",
    # Bands
    "Excellent": "ดีเยี่ยม", "Good": "ดี", "Fair": "พอใช้", "Building": "กำลังสร้าง",
    # Personas
    "Somchai": "สมชาย", "Nok": "นก", "New user": "ผู้ใช้ใหม่", "New applicant": "ผู้สมัครใหม่",
    "Noodle stall owner · Bang Rak": "เจ้าของร้านก๋วยเตี๋ยว · บางรัก",
    "Delivery rider · Lat Phrao": "ไรเดอร์ส่งอาหาร · ลาดพร้าว",
    "New to VendorCredit": "ผู้ใช้ใหม่ของ VendorCredit",
    # Catalogue details, reasons and notes
    "MEA · 12 of 12 months paid on time": "กฟน. · จ่ายตรงเวลา 12 จาก 12 เดือน",
    "MWA · 12 of 12 months paid on time": "กปน. · จ่ายตรงเวลา 12 จาก 12 เดือน",
    "Postpaid plan · 18 months on time": "แบบรายเดือน · ตรงเวลา 18 เดือน",
    "Shophouse rent · 24 months, 1 late": "ค่าเช่าตึกแถว · 24 เดือน ล่าช้า 1 ครั้ง",
    "Condo loan · 36 months on time": "สินเชื่อคอนโด · ตรงเวลา 36 เดือน",
    "6 months · 182 business sales qualified · about ฿26,100 a month":
        "6 เดือน · ยอดขายผ่านเกณฑ์ 182 รายการ · ประมาณ ฿26,100 ต่อเดือน",
    "PromptPay transfer · ฿5,000 from family": "โอนพร้อมเพย์ · ฿5,000 จากครอบครัว",
    "125cc scooter · in your name, no loan on it": "สกูตเตอร์ 125cc · เป็นชื่อคุณ ไม่มีภาระผ่อน",
    "Gold shop receipt · 2 baht weight": "ใบเสร็จร้านทอง · น้ำหนัก 2 บาท",
    "Chanote · ownership being checked": "โฉนด · กำลังตรวจสอบกรรมสิทธิ์",
    "Name on the bill does not match yours": "ชื่อในบิลไม่ตรงกับชื่อคุณ",
    "12 months of on-time electricity payments": "จ่ายค่าไฟตรงเวลา 12 เดือน",
    "12 months of on-time water payments": "จ่ายค่าน้ำตรงเวลา 12 เดือน",
    "18 months of on-time phone payments": "จ่ายค่าโทรศัพท์ตรงเวลา 18 เดือน",
    "24 months of rent, only 1 late": "จ่ายค่าเช่า 24 เดือน ล่าช้าเพียง 1 ครั้ง",
    "36 months of on-time mortgage payments": "ผ่อนบ้านตรงเวลา 36 เดือน",
    "6 months of steady business sales": "ยอดขายสม่ำเสมอ 6 เดือน",
    "A motorbike you own outright": "มีรถจักรยานยนต์เป็นของตัวเอง",
    "Gold savings you can show": "มีทองคำเก็บออม",
    "We’re checking ownership. It will count once confirmed.": "กำลังตรวจสอบกรรมสิทธิ์ จะนับเมื่อยืนยันแล้ว",
    "Not counted. Ask your landlord for a signed letter, or add your rent receipts instead.":
        "ไม่นับรวม ขอหนังสือยืนยันที่ลงนามจากเจ้าของบ้าน หรือเพิ่มใบเสร็จค่าเช่าแทน",
    "A personal transfer, not a business sale, so it’s left out and your score stays the same.":
        "เป็นเงินโอนส่วนตัว ไม่ใช่ยอดขาย จึงไม่นับรวม และคะแนนของคุณไม่เปลี่ยน",
    # Profile
    "Your score report": "รายงานคะแนนเครดิต",
    "Share it with any bank or lender you choose.": "แชร์ให้ธนาคารหรือผู้ให้กู้ที่คุณเลือก",
    "to go": "รายการ", "Not yet scored": "ยังไม่มีคะแนน", "Issued": "ออกเมื่อ", "Not yet": "ยังไม่ออก",
    "VendorCredit score report": "รายงานคะแนน VendorCredit",
    "Download score report": "ดาวน์โหลดรายงานคะแนน",
    "Add {n} more verified piece(s) of evidence to unlock your report.": "เพิ่มหลักฐานที่ยืนยันแล้วอีก {n} รายการเพื่อเปิดรายงาน",
    "{n} verified": "ยืนยันแล้ว {n}", " · {n} not counted": " · ไม่นับรวม {n}", "Nothing added yet": "ยังไม่ได้เพิ่ม",
    "What your report includes": "สิ่งที่อยู่ในรายงาน", "Left out of your score": "ไม่นับรวมในคะแนน",
    "Only summaries are shared.": "แชร์เฉพาะข้อมูลสรุปเท่านั้น",
    "Account numbers, names of the people who pay you, and photos of your documents stay on your phone.":
        "เลขบัญชี ชื่อผู้ที่จ่ายเงินให้คุณ และรูปเอกสาร จะอยู่ในโทรศัพท์ของคุณเท่านั้น",
    "Demo person": "ผู้ใช้ตัวอย่าง",
    "Switch the sample person for the demo. This resets their evidence.": "สลับผู้ใช้ตัวอย่างสำหรับการสาธิต หลักฐานจะถูกรีเซ็ต",
    # Report
    "Your statement": "รายการชำระเงิน",
    "Every bill, payment and sale behind your score, as a PDF.": "ทุกบิล การชำระเงิน และยอดขายที่อยู่เบื้องหลังคะแนนของคุณ เป็นไฟล์ PDF",
    "Payment statement": "ใบแสดงรายการชำระเงิน", "No payments yet": "ยังไม่มีรายการ",
    "Bills on time": "บิลตรงเวลา", "Housing on time": "ที่อยู่อาศัยตรงเวลา", "Business sales": "ยอดขาย",
    "{a} of {b}": "{a} จาก {b}", "Download PDF statement": "ดาวน์โหลด PDF",
    "Add a bill, rent or mortgage payment, or your business sales, and they will be listed here.":
        "เพิ่มบิล ค่าเช่าหรือค่าผ่อนบ้าน หรือยอดขาย แล้วรายการจะแสดงที่นี่",
    "{n} listed": "{n} รายการ", "+ {n} more in the PDF": "+ อีก {n} รายการใน PDF",
    "Things you own": "ทรัพย์สิน",
    "Send to a bank": "ส่งให้ธนาคาร", "Partner banks are illustrative for this demo": "ธนาคารพันธมิตรเป็นเพียงตัวอย่างในการสาธิต",
    "Choose a bank": "เลือกธนาคาร",
    "{bank} will receive this statement and your score summary. ": "{bank} จะได้รับรายการนี้และสรุปคะแนนของคุณ ",
    "Pick a bank to see what it will receive. ": "เลือกธนาคารเพื่อดูว่าจะได้รับข้อมูลอะไร ",
    "No account numbers, customer names or document photos are shared. Demo: nothing is actually sent.":
        "ไม่มีการแชร์เลขบัญชี ชื่อลูกค้า หรือรูปเอกสาร (สาธิต: ไม่มีการส่งจริง)",
    "Send statement": "ส่งรายการ", "Sent to": "ส่งให้แล้ว", "Sent {t} · ref {ref}": "ส่งเมื่อ {t} · อ้างอิง {ref}",
    "Statement sent to {bank} · ref {ref}": "ส่งรายการให้ {bank} แล้ว · อ้างอิง {ref}",
    # Ledger rows and payees
    "Electricity": "ค่าไฟฟ้า", "Water": "ค่าน้ำประปา", "Phone (postpaid)": "ค่าโทรศัพท์ (รายเดือน)",
    "Rent": "ค่าเช่า", "Mortgage": "ค่าผ่อนบ้าน", "Water bill": "ค่าน้ำประปา",
    "MEA": "กฟน.", "MWA": "กปน.", "Mobile operator": "ผู้ให้บริการมือถือ", "Landlord (shophouse)": "เจ้าของตึกแถว",
    "Bank (condo loan)": "ธนาคาร (สินเชื่อคอนโด)", "PromptPay QR": "พร้อมเพย์ QR", "PromptPay transfer": "โอนพร้อมเพย์",
    "Document": "เอกสาร", "Motorbike registration book": "เล่มทะเบียนรถ", "Gold savings receipt": "ใบเสร็จทองคำ",
    "Land title deed (Chanote)": "โฉนดที่ดิน", "Transfer from a relative": "เงินโอนจากญาติ",
    # Settings
    "Language": "ภาษา", "Choose the app language.": "เลือกภาษาของแอป",
    "PromptPay": "พร้อมเพย์", "Link your PromptPay so sales can be read automatically.":
        "เชื่อมพร้อมเพย์เพื่อให้อ่านยอดขายได้อัตโนมัติ",
    "Mobile number linked to PromptPay": "เบอร์มือถือที่ผูกพร้อมเพย์",
    "Link PromptPay": "เชื่อมพร้อมเพย์", "Unlink": "ยกเลิกการเชื่อม", "Linked": "เชื่อมแล้ว",
    "Enter a 10-digit mobile number starting with 0.": "กรอกเบอร์มือถือ 10 หลักที่ขึ้นต้นด้วย 0",
    "PromptPay linked": "เชื่อมพร้อมเพย์แล้ว", "PromptPay unlinked": "ยกเลิกการเชื่อมพร้อมเพย์แล้ว",
    "Demo: no real account is connected.": "สาธิต: ไม่มีการเชื่อมบัญชีจริง",
    "Banks with access": "ธนาคารที่เข้าถึงข้อมูล",
    "You haven’t shared your statement with a bank yet.": "คุณยังไม่ได้แชร์รายการกับธนาคารใด",
    "Revoke": "ยกเลิกสิทธิ์", "Access revoked for {bank}": "ยกเลิกสิทธิ์ของ {bank} แล้ว",
    "Notifications": "การแจ้งเตือน", "Bill reminders": "เตือนก่อนครบกำหนดบิล", "Score changes": "เมื่อคะแนนเปลี่ยน",
    "A nudge 3 days before a bill is due.": "แจ้งเตือนล่วงหน้า 3 วันก่อนครบกำหนด",
    "When new evidence moves your score.": "เมื่อหลักฐานใหม่ทำให้คะแนนเปลี่ยน",
    "Your data": "ข้อมูลของคุณ", "Download my data": "ดาวน์โหลดข้อมูลของฉัน", "Delete my data": "ลบข้อมูลของฉัน",
    "This removes all your evidence and shares. It can’t be undone.": "ลบหลักฐานและการแชร์ทั้งหมด ไม่สามารถกู้คืนได้",
    "Yes, delete everything": "ยืนยัน ลบทั้งหมด", "Cancel": "ยกเลิก", "Your data was deleted": "ลบข้อมูลแล้ว",
    "Under Thailand’s PDPA you can see, download and delete what we hold about you.":
        "ตาม พ.ร.บ.คุ้มครองข้อมูลส่วนบุคคล คุณสามารถดู ดาวน์โหลด และลบข้อมูลของคุณได้",
    "Help & about": "ช่วยเหลือและเกี่ยวกับ",
    "VendorCredit 0.9 · hackathon demo with sample data only.": "VendorCredit 0.9 · เดโมสำหรับแฮกกาธอน ใช้ข้อมูลตัวอย่างเท่านั้น",
    "Built by The Claudians of the Galaxy for the TSIN × OpenAI Codex Hackathon.":
        "สร้างโดยทีม The Claudians of the Galaxy สำหรับ TSIN × OpenAI Codex Hackathon",
    "Sign out": "ออกจากระบบ", "You’re signed out": "คุณออกจากระบบแล้ว",
    "Your evidence stays on this phone until you sign in again.": "หลักฐานของคุณจะอยู่ในโทรศัพท์นี้จนกว่าคุณจะเข้าสู่ระบบอีกครั้ง",
    "Sign in again": "เข้าสู่ระบบอีกครั้ง", "Demo: no password is needed.": "สาธิต: ไม่ต้องใช้รหัสผ่าน",
    # Proof uploads
    "Upload a PDF or link your bank. Only documents that pass the checks count toward your score.":
        "อัปโหลด PDF หรือเชื่อมแอปธนาคาร เฉพาะเอกสารที่ผ่านการตรวจสอบเท่านั้นที่นับเป็นคะแนน",
    "Upload a document": "อัปโหลดเอกสาร",
    "PDF of a bill, statement, receipt or ownership document": "PDF ของบิล รายการเดินบัญชี ใบเสร็จ หรือเอกสารกรรมสิทธิ์",
    "{title} verified · +{pts}": "{title} ยืนยันแล้ว · +{pts}",
    "{title} received · we’re checking it": "ได้รับ{title}แล้ว · กำลังตรวจสอบ",
    "Not counted. Fix the item marked ✗ and upload again.": "ไม่นับรวม แก้ไขรายการที่มีเครื่องหมาย ✗ แล้วอัปโหลดใหม่",
    "Checks run on this phone: document type, your name, who issued it, and the months it covers. Demo checks, not bank-grade verification.":
        "ตรวจสอบบนโทรศัพท์นี้: ประเภทเอกสาร ชื่อของคุณ ผู้ออกเอกสาร และจำนวนเดือน (การตรวจสอบสาธิต ไม่ใช่ระดับธนาคาร)",
    "Link a bank app": "เชื่อมแอปธนาคาร", "{bank} will share, read-only:": "{bank} จะแชร์ข้อมูล (อ่านอย่างเดียว):",
    "6 months of account statements": "รายการเดินบัญชี 6 เดือน",
    "Incoming and outgoing payments, with dates": "รายการเงินเข้าและออก พร้อมวันที่",
    "VendorCredit can’t move money or see your password. You can revoke this in Settings.":
        "VendorCredit ไม่สามารถโอนเงินหรือเห็นรหัสผ่านของคุณ คุณยกเลิกได้ในหน้าตั้งค่า",
    "Allow read-only access": "อนุญาตการอ่านอย่างเดียว", "Linked: {banks}. ": "เชื่อมแล้ว: {banks} ",
    "Demo: no real bank connection.": "สาธิต: ไม่มีการเชื่อมต่อธนาคารจริง",
    "Proof: {file}": "หลักฐาน: {file}", "Needs proof: {hint}": "ต้องมีหลักฐาน: {hint}",
    "Your uploads": "เอกสารที่อัปโหลด", "{n} checked": "ตรวจแล้ว {n}",
    "Nothing uploaded yet. Start with a bill you pay every month, such as electricity or your phone.":
        "ยังไม่มีการอัปโหลด เริ่มจากบิลที่จ่ายทุกเดือน เช่น ค่าไฟหรือค่าโทรศัพท์",
    "Unrecognised document": "เอกสารที่ไม่รู้จัก", "Linked: {bank}": "เชื่อม: {bank}", "On file": "มีในระบบ", "Uploaded": "อัปโหลดแล้ว",
    "Not counted: {why}": "ไม่นับรวม: {why}", "checks failed": "ไม่ผ่านการตรวจสอบ",
    "Already on file: {title}": "มีในระบบแล้ว: {title}", "Upload proof to add up to +{pts}": "อัปโหลดหลักฐานเพื่อเพิ่มได้สูงสุด +{pts}",
    "Bank app linked · read-only": "เชื่อมแอปธนาคารแล้ว · อ่านอย่างเดียว",
    "Readable PDF": "อ่าน PDF ได้", "Document type": "ประเภทเอกสาร", "Issuer": "ผู้ออกเอกสาร",
    "Name matches account holder": "ชื่อตรงกับเจ้าของบัญชี", "At least 3 months": "อย่างน้อย 3 เดือน", "Dated": "มีวันที่",
    "This file couldn’t be opened as a PDF.": "ไม่สามารถเปิดไฟล์นี้เป็น PDF ได้",
    "No text found. Upload the PDF from your bank or biller, not a scan or photo.": "ไม่พบข้อความ กรุณาอัปโหลด PDF จากธนาคารหรือผู้ออกบิล ไม่ใช่ภาพสแกนหรือรูปถ่าย",
    "Not a bill, statement, receipt or ownership document we recognise.": "ไม่ใช่บิล รายการเดินบัญชี ใบเสร็จ หรือเอกสารกรรมสิทธิ์ที่ระบบรู้จัก",
    "No recognised biller, bank or authority on the document.": "ไม่พบผู้ออกบิล ธนาคาร หรือหน่วยงานที่รู้จักในเอกสาร",
    "Imported directly from the bank app": "นำเข้าจากแอปธนาคารโดยตรง",
    "Electricity bill PDF from MEA or PEA, 3+ months": "PDF บิลค่าไฟจาก กฟน. หรือ กฟภ. 3 เดือนขึ้นไป",
    "Water bill PDF from MWA or PWA, 3+ months": "PDF บิลค่าน้ำจาก กปน. หรือ กปภ. 3 เดือนขึ้นไป",
    "Postpaid phone bill PDF, 3+ months": "PDF บิลโทรศัพท์รายเดือน 3 เดือนขึ้นไป",
    "Rent receipts from your landlord, 3+ months": "ใบเสร็จค่าเช่าจากเจ้าของ 3 เดือนขึ้นไป",
    "Mortgage or home-loan statement, 3+ months": "รายการผ่อนบ้านหรือสินเชื่อบ้าน 3 เดือนขึ้นไป",
    "Bank statement PDF, or link your bank app": "PDF รายการเดินบัญชี หรือเชื่อมแอปธนาคาร",
    "Found automatically on bank statements": "ตรวจพบอัตโนมัติจากรายการเดินบัญชี",
    "Vehicle registration book (PDF)": "เล่มทะเบียนรถ (PDF)", "Gold shop receipt (PDF)": "ใบเสร็จร้านทอง (PDF)",
    "Land title deed (Chanote) PDF": "PDF โฉนดที่ดิน",
    "Due and paid dates": "วันครบกำหนดและวันที่ชำระ",
    "PromptPay history": "ประวัติพร้อมเพย์",
    "In your bank or PromptPay app, export your transaction history as a PDF (the last 3–6 months), then add it below. You can use the same file in both.":
        "ในแอปธนาคารหรือพร้อมเพย์ ให้ส่งออกประวัติรายการเป็น PDF (3–6 เดือนล่าสุด) แล้วเพิ่มด้านล่าง ใช้ไฟล์เดียวกันได้ทั้งสองช่อง",
    "Money in · from customers": "เงินเข้า · จากลูกค้า", "Money out · to businesses": "เงินออก · ให้ร้านค้า",
    "Counts as business sales": "นับเป็นยอดขาย", "Stock, supplies and other shops you pay": "ค่าสินค้า วัตถุดิบ และร้านค้าที่คุณจ่าย",
    "{n} payments from customers · {amt} over {m} months": "รับเงินจากลูกค้า {n} รายการ · {amt} ใน {m} เดือน",
    "{n} payments to businesses · {amt} over {m} months": "จ่ายให้ร้านค้า {n} รายการ · {amt} ใน {m} เดือน",
    "{n} other payments set aside (family, own accounts, wages, bills, shopping)": "แยกรายการอื่นออก {n} รายการ (ครอบครัว บัญชีตัวเอง ค่าจ้าง บิล ช้อปปิ้ง)",
    "Upload PromptPay history": "อัปโหลดประวัติพร้อมเพย์", "Payments to suppliers": "จ่ายเงินให้ซัพพลายเออร์",
    "PromptPay history · regular payments to businesses": "ประวัติพร้อมเพย์ · จ่ายร้านค้าสม่ำเสมอ",
    "Regular payments to suppliers show an active business": "การจ่ายซัพพลายเออร์สม่ำเสมอแสดงว่าธุรกิจดำเนินอยู่",
    "PromptPay history (money in), a bank statement, or link your bank app": "ประวัติพร้อมเพย์ (เงินเข้า) รายการเดินบัญชี หรือเชื่อมแอปธนาคาร",
    "PromptPay history (money out to businesses)": "ประวัติพร้อมเพย์ (เงินออกให้ร้านค้า)",
    "Transaction history": "ประวัติรายการ", "Payments from customers": "รับเงินจากลูกค้า", "Payments to businesses": "จ่ายให้ร้านค้า",
    "{title} checked: it’s real, but {why}, so it earns no points yet": "ตรวจ{title}แล้ว: เอกสารถูกต้อง แต่{why} จึงยังไม่ได้คะแนน",
    "unpaid": "ยังไม่ชำระ", "paid late": "ชำระล่าช้า",
    "Who pays you?": "ใครจ่ายเงินให้คุณ", "We couldn’t fully trust this statement": "รายการเดินบัญชีนี้ยังเชื่อถือได้ไม่เต็มที่",
    "{label} · about {amt} a month since {since}. Is this your employer?": "{label} · ประมาณ {amt} ต่อเดือน ตั้งแต่ {since} นี่คือนายจ้างของคุณหรือไม่",
    "Salary": "เงินเดือน", "{n} payments": "{n} รายการ",
    "Yes, my employer": "ใช่ นายจ้างของฉัน", "No, family or friend": "ไม่ใช่ ครอบครัวหรือเพื่อน", "Not sure": "ไม่แน่ใจ",
    "Upload a letter from your employer (PDF)": "อัปโหลดหนังสือรับรองจากนายจ้าง (PDF)",
    "Employer confirmed. This pay now counts.": "ยืนยันนายจ้างแล้ว ค่าจ้างนี้นับเป็นรายได้",
    "Not confirmed yet. It won’t count until the letter passes.": "ยังไม่ยืนยัน จะไม่นับจนกว่าหนังสือจะผ่านการตรวจ",
    "Demo check: the letter must be a readable PDF with your name and words like employer, salary or wage.":
        "การตรวจสาธิต: หนังสือต้องเป็น PDF ที่อ่านได้ มีชื่อคุณ และคำว่า นายจ้าง เงินเดือน หรือค่าจ้าง",
    "Marked as family or a friend. This money won’t count as income.": "ระบุเป็นครอบครัวหรือเพื่อน เงินนี้จะไม่นับเป็นรายได้",
    "No answer saved. This pay stays held back.": "ไม่ได้บันทึกคำตอบ ค่าจ้างนี้ยังไม่นับ",
    "{amt} of wages now count as income": "ค่าจ้าง {amt} นับเป็นรายได้แล้ว",
    "Regular pay only counts once you confirm the employer. This stops friends sending money and calling it salary.":
        "ค่าจ้างประจำจะนับเมื่อคุณยืนยันนายจ้าง เพื่อป้องกันการให้เพื่อนโอนเงินแล้วอ้างว่าเป็นเงินเดือน",
    "Says it’s about your job": "ระบุว่าเกี่ยวกับงานของคุณ",
    "Verified wages": "ค่าจ้างที่ยืนยันแล้ว", "Regular pay from an employer you confirmed": "ค่าจ้างประจำจากนายจ้างที่ยืนยันแล้ว",
    "Regular pay from an employer you confirmed with a letter": "ค่าจ้างประจำจากนายจ้างที่ยืนยันด้วยหนังสือรับรอง",
    "Mali": "มะลิ", "Niran": "นิรันดร์", "Pim": "พิมพ์",
    "Food stall and kitchen work": "ร้านอาหารและงานครัว", "Repair shop and contract shifts": "ร้านซ่อมและงานกะ",
    "Sewing and alterations": "งานเย็บและแก้เสื้อผ้า", "{a} of {b} paid on time": "ชำระตรงเวลา {a} จาก {b}",
    "No due and paid dates found on the payment lines.": "ไม่พบวันครบกำหนดและวันที่ชำระในรายการ",
}

TH_MONTHS = ["", "ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.", "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."]
_EN_MONTHS = {d.strftime("%b"): i for i, d in enumerate([date(2000, m, 1) for m in range(1, 13)], start=1)}


def lang() -> str:
    return st.session_state.get("lang", "en")


def thai() -> bool:
    return lang() == "th"


def t(s: str, **kw) -> str:
    out = TH.get(s, s) if thai() else s
    return out.format(**kw) if kw else out


def plural(s: str, n: int) -> str:
    """'piece(s)' → 'piece' / 'pieces' in English; Thai has no plural."""
    return s.replace("(s)", "" if n == 1 else "s")


def tp(s: str, n: int, **kw) -> str:
    return t(s, n=n, **kw) if thai() else plural(s, n).format(n=n, **kw)


def fdate(d: date, with_year: bool = True) -> str:
    if thai():
        return f"{d.day} {TH_MONTHS[d.month]}" + (f" {d.year + 543}" if with_year else "")
    return f"{d.day} {d.strftime('%b')}" + (f" {d.year}" if with_year else "")


def tr_label(s: str) -> str:
    """Translate generated labels like 'Electricity · Oct 2026' or '31 business sales · Oct 2026'."""
    if not thai():
        return s
    m = re.match(r"^(.*) · ([A-Z][a-z]{2}) (\d{4})$", s)
    if not m:
        return t(s)
    head, mon, year = m.groups()
    sales = re.match(r"^(\d+) business sales$", head)
    head = f"ขายได้ {sales.group(1)} รายการ" if sales else t(head)
    return f"{head} · {TH_MONTHS[_EN_MONTHS[mon]]} {int(year) + 543}"
