import sys
import os
import subprocess
import platform
import requests
from bs4 import BeautifulSoup
from io import BytesIO
import base64

# ── PIL is optional; only needed for photo download ──────────────────────────
try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

# =========================
# Platform detection
# =========================
def detect_platform():
    """Return 'termux', 'ish', or 'other'."""
    if os.path.isdir("/data/data/com.termux"):
        return "termux"
    if platform.system() == "Linux" and os.path.exists("/etc/ish-release"):
        return "ish"
    # iSH doesn't always have /etc/ish-release; fallback heuristic
    if platform.machine() == "i686" and platform.system() == "Linux":
        return "ish"
    return "other"

PLATFORM = detect_platform()


def open_image_file(filepath):
    """Try to open/display an image in a platform-aware way."""
    abs_path = os.path.abspath(filepath)
    if PLATFORM == "termux":
        # termux-open works if Termux:API app is installed
        try:
            subprocess.run(["termux-open", abs_path], check=True)
            return
        except (FileNotFoundError, subprocess.CalledProcessError):
            pass
        # Fallback: termux-share
        try:
            subprocess.run(["termux-share", abs_path])
            return
        except FileNotFoundError:
            pass
    # iSH / other: no GUI; just tell the user where the file is
    print(f"[Photo saved] → {abs_path}")
    print("(No image viewer available — open the file manually.)")


# =========================
# 1. Student History Check
# =========================
def history_student(identity_school_number):
    url = "https://mis.e-spsm.online/ns/history_student.php"
    data = {"identitySchoolNumber": identity_school_number}
    session = requests.Session()

    try:
        response = session.post(url, data=data)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")
        table = soup.find("table", {"id": "visitTable"})
        if not table:
            print("No history found")
            return

        rows = table.find("tbody").find_all("tr")
        print("\n=== Student History ===\n")

        for row in rows:
            cols = row.find_all("td")
            number    = cols[0].get_text(strip=True)
            student_id = cols[1].get_text(strip=True)
            name      = cols[2].get_text(strip=True)
            check_in  = cols[3].get_text(strip=True)
            check_out = cols[4].get_text(strip=True)
            symptom   = cols[5].get_text(strip=True)
            treatment = cols[6].get_text(strip=True)
            note      = cols[7].get_text(" ", strip=True)

            print(f"#{number}")
            print(f"รหัสนักเรียน : {student_id}")
            print(f"ชื่อ         : {name}")
            print(f"เวลาเข้า     : {check_in}")
            print(f"เวลาออก      : {check_out}")
            print(f"อาการ        : {symptom}")
            print(f"รักษา        : {treatment}")
            print(f"หมายเหตุ      : {note}")
            print("-" * 50)

    except Exception as e:
        print("History Error:", e)


# =========================
# 2. Thai ID Checker
# =========================
def thai_id_checker():
    student_id = input("Enter student ID: ")
    url = f"https://mis.e-spsm.online/nurs_his/index.php?a={student_id}"

    try:
        response = requests.get(url)

        if response.status_code == 200:
            soup = BeautifulSoup(response.text, "html.parser")
            labels = soup.find_all("span", class_="input-group-text")

            print("\n===== STUDENT INFORMATION =====\n")
            for label in labels:
                field_name = label.text.strip()
                parent = label.parent
                input_tag = parent.find("input")
                if input_tag:
                    value = input_tag.get("value", "").strip()
                    if value:
                        print(f"{field_name} : {value}")
            print("\n===============================\n")
        else:
            print(f"Failed. Status code: {response.status_code}")

    except Exception as e:
        print("Error:", e)


# =========================
# 3. Student Photo Downloader
# =========================
def display_student_photo(student_number):
    url = f"https://espsm.e-spsm.online/files/student/photo/{student_number}.jpg"

    try:
        # Just check the file exists — no need to download
        response = requests.head(url)

        if response.status_code == 200:
            if PLATFORM == "termux":
                print(f"Opening photo for student {student_number}...")
                subprocess.run(["termux-open-url", url])
            elif PLATFORM == "ish":
                print(f"Opening photo in browser for student {student_number}...")
                subprocess.run(["open", url])  # iOS handles this → Safari
            else:
                # Generic fallback: download and save
                r = requests.get(url)
                filename = f"photo_{student_number}.jpg"
                filepath = os.path.join(os.getcwd(), filename)
                if PIL_AVAILABLE:
                    img = Image.open(BytesIO(r.content))
                    img.save(filepath)
                else:
                    with open(filepath, "wb") as f:
                        f.write(r.content)
                open_image_file(filepath)
        else:
            print(f"Photo not found (Error: {response.status_code})")

    except Exception as e:
        print("Photo Error:", e)


# =========================
# 4. Grade Checker
# =========================
def grade_checker():
    student_id  = input("Enter student ID: ")
    student_num = input("Enter student number: ")

    url = (
        f"https://register.e-spsm.online/json_data/"
        f"check_login.php?a={student_id}&b={student_num}"
    )

    try:
        response = requests.get(url)

        if response.status_code != 200:
            print("Failed")
            return

        soup = BeautifulSoup(response.text, "html.parser")
        h5_tags = soup.find_all("h5")

        name      = h5_tags[0].get_text(strip=True) if len(h5_tags) > 0 else "Unknown"
        classroom = h5_tags[1].get_text(strip=True) if len(h5_tags) > 1 else "Unknown"

        print("\n==============================")
        print(name)
        print(classroom)
        print("==============================\n")

        table = soup.find("table")
        rows  = table.find("tbody").find_all("tr")

        for row in rows:
            cols = row.find_all(["td", "th"])
            subject_code = cols[1].get_text(strip=True)
            subject_name = cols[2].get_text(strip=True)
            credit       = cols[3].get_text(strip=True)
            full_score   = cols[-2].get_text(strip=True)
            score        = cols[-1].get_text(strip=True)

            print(f"วิชา     : {subject_name}")
            print(f"รหัส     : {subject_code}")
            print(f"หน่วยกิต : {credit}")
            print(f"คะแนน    : {score}/{full_score}")
            print("-" * 40)

    except Exception as e:
        print("Error:", e)


# =========================
# Helper: Triple Base64 encode
# =========================
def triple_b64(student_number):
    step1 = base64.b64encode(student_number.encode("utf-8")).decode("utf-8")
    step2 = base64.b64encode(step1.encode("utf-8")).decode("utf-8")
    step3 = base64.b64encode(step2.encode("utf-8")).decode("utf-8")
    return step3


# =========================
# 5. Class Attendance Report
# =========================
def class_attendance_report():
    student_number = input("Enter student number: ")
    step3   = triple_b64(student_number)
    session = requests.Session()

    try:
        session.get(
            f"https://mis.e-spsm.online/devst/route_student.php?idcard={step3}&priority=1"
        )

        r = session.get(
            "https://mis.e-spsm.online/devst/check_list_classroom/report/index.php"
        )
        r.encoding = "utf-8"
        soup = BeautifulSoup(r.text, "utf-8-sig")

        card = soup.find("div", class_="card")

        print()
        print("=" * 50)
        print("       รายงานการเข้าชั้นเรียน")
        print("=" * 50)

        if card:
            rows = card.find_all("div", class_="row")
            for row in rows:
                cols = row.find_all("div")
                for col in cols:
                    text = col.get_text(separator=" ", strip=True)
                    if text:
                        print(f"  {text}")
        else:
            body = soup.find("body")
            if body:
                skip = {
                    "เมนูหลัก", "รายงานการเข้าชั้นเรียน", "รายงานคุณลักษณะ",
                    "© 2026 ระบบคุณลักษณะ", "ระบบรายงานการเข้าชั้นเรียน", "ย้อนกลับ",
                }
                lines = [l.strip() for l in body.get_text(separator="\n").splitlines() if l.strip()]
                for line in lines:
                    if line not in skip:
                        print(f"  {line}")

        r2 = session.get(
            "https://mis.e-spsm.online/devst/check_list_classroom/report/index_bh.php"
        )
        r2.encoding = "utf-8"
        soup2 = BeautifulSoup(r2.text, "utf-8-sig")

        print()
        print("-" * 50)
        print("       รายงานผลคุณลักษณะ")
        print("-" * 50)

        body2 = soup2.find("body")
        if body2:
            skip2 = {
                "เมนูหลัก", "รายงานการเข้าชั้นเรียน", "รายงานคุณลักษณะ",
                "© 2026 ระบบคุณลักษณะ", "ระบบรายงานผลคุณลักษณะ", "ย้อนกลับ",
                "ดูรายละเอียดทั้งหมด", "|",
            }
            lines2 = [l.strip() for l in body2.get_text(separator="\n").splitlines() if l.strip()]
            for line in lines2:
                if line not in skip2:
                    print(f"  {line}")

        print("=" * 50)
        print()

    except Exception as e:
        print("Attendance Report Error:", e)


# =========================
# 6. Behavior Report
# =========================
def behavior_report():
    student_number = input("Enter student number: ")
    step3   = triple_b64(student_number)
    session = requests.Session()

    try:
        session.get(
            f"https://mis.e-spsm.online/devst/route_student.php?idcard={step3}&priority=2"
        )

        # ── 1. Behavior (discipline deductions) ──────────────────────
        r1 = session.get(
            "https://mis.e-spsm.online/devst/student/report_std/index.php"
        )
        r1.encoding = "utf-8"
        s1 = BeautifulSoup(r1.text, "utf-8-sig")

        page_text    = s1.get_text(separator="\n", strip=True).splitlines()
        student_line = next((l for l in page_text if student_number in l), "")

        print()
        print("=" * 55)
        print("          รายงานพฤติกรรมและวินัยนักเรียน")
        print("=" * 55)
        if student_line:
            print(f"  นักเรียน : {student_line.strip()}")
        print()

        tables1        = s1.find_all("table")
        section_titles = ["ความผิดทั่วไป", "ความผิดร้ายแรง"]
        for idx, table in enumerate(tables1):
            title     = section_titles[idx] if idx < len(section_titles) else f"ส่วนที่ {idx+1}"
            rows      = table.find_all("tr")
            data_rows = [r for r in rows if r.find("td")]
            count_str = "มีรายการ " + str(len(data_rows)) + " รายการ" if data_rows else "ไม่ถูกหักคะแนน"
            print(f"  ┌── {title} ({count_str}) ──")
            if data_rows:
                print(f"  {'วันที่':<14} {'คะแนน':>6}  รายละเอียด")
                print(f"  {'─'*14} {'─'*6}  {'─'*28}")
                total = 0
                for row in data_rows:
                    cols = [td.get_text(strip=True) for td in row.find_all("td")]
                    if len(cols) >= 3:
                        date, detail, score = cols[0], cols[1], cols[2]
                        print(f"  {date:<14} {score:>6}  {detail}")
                        try:
                            total += int(score)
                        except ValueError:
                            pass
                print(f"  {'─'*14} {'─'*6}")
                print(f"  {'รวม':<14} {total:>6} /100")
            else:
                print(f"  {'─'*35}")
            print()

        # ── 2. Leave records ─────────────────────────────────────────
        r2 = session.get(
            "https://mis.e-spsm.online/devst/student/report_std/report_leave.php"
        )
        r2.encoding = "utf-8"
        s2      = BeautifulSoup(r2.text, "utf-8-sig")
        tables2 = s2.find_all("table")

        leave_titles = ["ลาหยุดเรียน", "ลาเกิน 3 วัน", "ขออนุญาตออกนอกบริเวณโรงเรียน"]
        print("-" * 55)
        print("  รายงานการลา")
        print("-" * 55)
        for idx, table in enumerate(tables2):
            title     = leave_titles[idx] if idx < len(leave_titles) else f"ประเภทที่ {idx+1}"
            rows      = table.find_all("tr")
            data_rows = [r for r in rows if r.find("td")]
            print(f"\n  ┌── {title} ({len(data_rows)} ครั้ง) ──")
            if data_rows:
                print(f"  {'จากวันที่':<13} {'ถึงวันที่':<13} รายละเอียด")
                print(f"  {'─'*13} {'─'*13} {'─'*25}")
                for row in data_rows:
                    cols = [td.get_text(strip=True) for td in row.find_all("td")]
                    if len(cols) >= 3:
                        print(f"  {cols[0]:<13} {cols[1]:<13} {cols[2]}")
            else:
                print("  ไม่มีข้อมูล")
        print()

        # ── 3. Assembly (เข้าแถว) ────────────────────────────────────
        r3 = session.get(
            "https://mis.e-spsm.online/devst/student/report_std/report_student_stand.php"
        )
        r3.encoding = "utf-8"
        s3      = BeautifulSoup(r3.text, "utf-8-sig")
        tables3 = s3.find_all("table")

        assembly_titles = ["เข้าแถวสาย", "ขาดแถว", "อื่น ๆ"]
        print("-" * 55)
        print("  รายงานการมาเข้าแถว")
        print("-" * 55)
        for idx, table in enumerate(tables3):
            title     = assembly_titles[idx] if idx < len(assembly_titles) else f"ประเภทที่ {idx+1}"
            rows      = table.find_all("tr")
            data_rows = [r for r in rows if r.find("td")]
            print(f"\n  ┌── {title} ({len(data_rows)} ครั้ง) ──")
            if data_rows:
                print(f"  {'#':<4} {'วันที่':<15}")
                print(f"  {'─'*4} {'─'*15}")
                for row in data_rows:
                    cols = [td.get_text(strip=True) for td in row.find_all("td")]
                    if len(cols) >= 2:
                        print(f"  {cols[0]:<4} {cols[1]:<15}")
            else:
                print("  ไม่มีข้อมูล")

        print()
        print("=" * 55)
        print()

    except Exception as e:
        print("Behavior Report Error:", e)


# =========================
# Main Menu
# =========================
def main():
    print(f"[Platform: {PLATFORM}]")
    if not PIL_AVAILABLE:
        print("[Warning] Pillow not installed — photos will be saved as raw JPG]")

    while True:
        print("""
======== MENU ========
1. Nursing History
2. Parents Information
3. Student Photo
4. Grade Checker
5. Class Attendance
6. Behavior Report
7. Exit
======================
""")
        choice = input("Select option: ").strip()

        if choice == "1":
            student_id = input("Enter student number: ")
            history_student(student_id)
        elif choice == "2":
            thai_id_checker()
        elif choice == "3":
            student_id = input("Enter student number: ")
            display_student_photo(student_id)
        elif choice == "4":
            grade_checker()
        elif choice == "5":
            class_attendance_report()
        elif choice == "6":
            behavior_report()
        elif choice == "7":
            break
        else:
            print("Invalid option")


if __name__ == "__main__":
    main()