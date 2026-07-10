import sqlite3
import random
from datetime import datetime, timedelta


def build_advanced_system():
    import os
    db_path = "biotech_lab_access.db"

    # This function drops and rebuilds everything with fresh random demo data.
    # If a real database (with real card-reader logs) already exists, running
    # this script again would permanently destroy that data — so we require
    # an explicit confirmation before dropping anything.
    if os.path.exists(db_path):
        try:
            check_conn = sqlite3.connect(db_path)
            check_cur = check_conn.cursor()
            check_cur.execute("SELECT COUNT(*) FROM access_logs")
            existing_logs = check_cur.fetchone()[0]
            check_conn.close()
        except Exception:
            existing_logs = 0

        if existing_logs > 0:
            print(f"⚠️  '{db_path}' already exists and contains {existing_logs:,} access log rows.")
            print("    Running this script will DROP and REBUILD it with fresh random demo data,")
            print("    permanently destroying any real employees/logs currently stored there.")
            answer = input("    Type EXACTLY 'YES, ERASE' to continue, anything else cancels: ")
            if answer.strip() != "YES, ERASE":
                print("Cancelled — existing database left untouched.")
                return

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("DROP TABLE IF EXISTS employees")
    cursor.execute("DROP TABLE IF EXISTS access_logs")

    # card_uid is now UNIQUE — previously it wasn't, so two employees could
    # theoretically share a card, and check_access() in main_server.py would
    # just use whichever row SQLite happened to return first.
    cursor.execute("""
    CREATE TABLE employees (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        national_id TEXT UNIQUE,
        personnel_code TEXT,
        full_name TEXT,
        role TEXT,
        card_uid TEXT UNIQUE,
        pin_code TEXT,
        is_active INTEGER
    )""")

    # personnel_code is also unique, except for empty strings — it's an
    # optional field and several employees may legitimately leave it blank
    cursor.execute("""
    CREATE UNIQUE INDEX IF NOT EXISTS idx_unique_personnel_code
    ON employees(personnel_code) WHERE personnel_code != ''
    """)

    cursor.execute("""
    CREATE TABLE access_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        card_uid TEXT,
        employee_name TEXT,
        timestamp TEXT,
        gate_name TEXT,
        status TEXT
    )""")

    cursor.execute("CREATE INDEX IF NOT EXISTS idx_timestamp ON access_logs(timestamp);")

    staff_list = [
        ('1112223334','980101','Khatere Salehi','Lab Manager','1','1234',1),
        ('2223334445','980102','Dr. Arvin Rad','Senior Geneticist','2','5566',1),
        ('3334445556','980103','Maryam Amiri','Cell Culture Tech','3','7788',1),
        ('4445556667','980104','Ali Davoudi','Intern','4','0000',0),
        ('5556667778','980105','Dr. Sara Mahdavi','Bioinformatician','5','1122',1),
        ('6667778889','980106','Reza Akbari','Bio-Safety Officer','6','3344',1),
        ('7778889990','980107','Elnaz Khosravi','QA Specialist','7','9900',1),
        ('8889990001','980108','Amir Karimi','Technical Support','8','8888',0),
        ('9990001111','980109','Dr. Sina Mozaffari','DNA Sequencing Expert','9','2233',1),
        ('9990001112','980110','Neda Farhadi','Microbiologist','10','4455',1),
        ('9990001113','980111','Arman Hashemi','Lab Assistant','11','6677',1),
        ('9990001114','980112','Dr. Elham Panahi','Plant Biotech Specialist','12','8899',1),
        ('9990001115','980113','Saeed Radan','Bioprocess Engineer','13','1020',1),
        ('9990001116','980114','Mahsa Alizadeh','Genetic Counselor','14','3040',1),
        ('9990001117','980115','Omid Safaei','Research Assistant','15','5060',0),
        ('9990001118','980116','Dr. Tara Karimi','Molecular Biologist','16','7080',1),
        ('9990001119','980117','Pouya Nematollahi','Data Analyst','17','9010',1),
        ('9990001120','980118','Yasaman Ghasemi','Lab Tech','18','2525',1),
        ('9990001121','980119','Dr. Javad Ghorbani','Virologist','19','3636',1),
        ('9990001122','980120','Sahar Dadkhah','Biochemist','20','4747',1),
        ('9990001123','980121','Kamran Hosseini','Lab Manager Assistant','21','5858',1),
        ('9990001124','980122','Dr. Leila Ahmadi','Pharmacologist','22','6969',1),
        ('9990001125','980123','Farzad Moradi','Biophysicist','23','7171',1),
        ('9990001126','980124','Shirin Nazari','Lab Tech','24','8282',1),
        ('9990001127','980125','Dr. Hassan Rezaei','Immunologist','25','9393',1),
        ('9990001128','980126','Mina Taheri','Research Coordinator','26','1313',1),
        ('9990001129','980127','Bahram Sadeghi','Equipment Specialist','27','2424',0),
        ('9990001130','980128','Dr. Roya Mousavi','Epidemiologist','28','3535',1),
        ('9990001131','980129','Navid Rostami','Safety Inspector','29','4646',1),
        ('9990001132','980130','Azadeh Kiani','Genetic Lab Tech','30','5757',1),
        ('9990001133','980131','Dr. Mehdi Jalali','Biochemistry Professor','31','6868',1),
        ('9990001134','980132','Parisa Rahimi','Lab Assistant','32','7979',0),
        ('9990001135','980133','Shahram Golshan','IT Specialist','33','8080',1),
        ('9990001136','980134','Dr. Nasrin Ebadi','Toxicologist','34','9191',1),
        ('9990001137','980135','Hossein Kargar','Maintenance Tech','35','1414',1),
        ('9990001138','980136','Tahereh Amini','Quality Controller','36','2323',1),
        ('9990001139','980137','Dr. Farshid Yousefi','Neurobiologist','37','3232',1),
        ('9990001140','980138','Monir Bagheri','Lab Coordinator','38','4141',1),
        ('9990001141','980139','Javad Askari','Intern','39','5151',0),
        ('9990001142','980140','Dr. Maryam Lotfi','Stem Cell Researcher','40','6161',1),
        ('9990001143','980141','Siamak Tehrani','Process Engineer','41','7272',1),
        ('9990001144','980142','Fatemeh Shirazi','Data Entry','42','8383',1),
        ('9990001145','980143','Dr. Alireza Fallah','Geneticist','43','9494',1),
        ('9990001146','980144','Noushin Rahmani','Lab Tech','44','1515',1),
        ('9990001147','980145','Majid Salari','Biotech Engineer','45','2626',1),
        ('9990001148','980146','Dr. Zahra Moosavi','Microbiologist','46','3737',0),
        ('9990001149','980147','Iraj Karimi','Equipment Manager','47','4848',1),
        ('9990001150','980148','Solmaz Rezaei','Research Assistant','48','5959',1),
        ('9990001151','980149','Dr. Parviz Nasiri','Cell Biologist','49','6060',1),
        ('9990001152','980150','Golnaz Hedayat','Lab Manager','50','7070',1),
        ('9990001153','980151','Ramin Farahani','Safety Officer','51','1616',1),
        ('9990001154','980152','Dr. Shohreh Irani','Biotechnology Expert','52','2727',1),
        ('9990001155','980153','Babak Mohammadi','IT Support','53','3838',1),
        ('9990001156','980154','Maryam Soltani','QA Engineer','54','4949',0),
        ('9990001157','980155','Dr. Karim Babaei','Genomics Expert','55','5050',1),
        ('9990001158','980156','Sepideh Hosseini','Lab Technician','56','6162',1),
        ('9990001159','980157','Masoud Gholami','Research Scientist','57','7273',1),
        ('9990001160','980158','Dr. Firoozeh Tahmasbi','Virologist','58','8384',1),
        ('9990001161','980159','Afshin Alizadeh','Process Technician','59','9495',1),
        ('9990001162','980160','Nazanin Karimi','Biochemist','60','1617',1),
        ('9990001163','980161','Dr. Shahram Rezaei','Lab Director','61','2728',1),
        ('9990001164','980162','Elnaz Moradi','Research Coordinator','62','3839',0),
        ('9990001165','980163','Milad Hosseini','Lab Assistant','63','4950',1),
        ('9990001166','980164','Dr. Nasim Ahmadi','Cell Biologist','64','5051',1),
        ('9990001167','980165','Shahin Sadeghi','Equipment Tech','65','6163',1),
        ('9990001168','980166','Roya Karimi','QC Specialist','66','7274',1),
        ('9990001169','980167','Dr. Omid Mousavi','Molecular Biologist','67','8385',1),
        ('9990001170','980168','Taraneh Akbari','Lab Tech','68','9496',0),
        ('9990001171','980169','Dariush Rahimi','Safety Inspector','69','1618',1),
        ('9990001172','980170','Dr. Parvin Naderi','Biochemistry Researcher','70','2729',1),
        ('9990001173','980171','Mehran Hosseini','Data Analyst','71','3840',1),
        ('9990001174','980172','Zahra Karimi','Lab Assistant','72','4951',1),
        ('9990001175','980173','Dr. Farhad Ahmadi','Bioinformatician','73','5052',1),
        ('9990001176','980174','Soodeh Rezaei','Process Engineer','74','6164',0),
        ('9990001177','980175','Hooman Sadeghi','Equipment Manager','75','7275',1),
        ('9990001178','980176','Dr. Marzieh Moradi','Immunologist','76','8386',1),
        ('9990001179','980177','Keyvan Ahmadi','Lab Tech','77','9497',1),
        ('9990001180','980178','Roxana Karimi','Research Assistant','78','1619',1),
        ('9990001181','980179','Dr. Cyrus Hosseini','Virologist','79','2730',1),
        ('9990001182','980180','Nasim Rezaei','QA Specialist','80','3841',0),
        ('9990001183','980181','Pedram Sadeghi','Biotech Engineer','81','4952',1),
        ('9990001184','980182','Dr. Leyla Moradi','Cell Researcher','82','5053',1),
        ('9990001185','980183','Fardad Ahmadi','Lab Assistant','83','6165',1),
        ('9990001186','980184','Shadan Karimi','Data Entry','84','7276',1),
        ('9990001187','980185','Dr. Nader Hosseini','Genomics Expert','85','8387',1),
        ('9990001188','980186','Bahareh Rezaei','Lab Tech','86','9498',1),
        ('9990001189','980187','Arash Sadeghi','Safety Officer','87','1620',0),
        ('9990001190','980188','Dr. Mitra Moradi','Microbiologist','88','2731',1),
        ('9990001191','980189','Soroush Ahmadi','Research Scientist','89','3842',1),
        ('9990001192','980190','Mahboubeh Karimi','Lab Coordinator','90','4953',1),
        ('9990001193','980191','Dr. Farzan Hosseini','Biochemist','91','5054',1),
        ('9990001194','980192','Niloofar Rezaei','Process Tech','92','6166',1),
        ('9990001195','980193','Kasra Sadeghi','Equipment Specialist','93','7277',0),
        ('9990001196','980194','Dr. Shabnam Moradi','Toxicologist','94','8388',1),
        ('9990001197','980195','Iman Ahmadi','Lab Assistant','95','9499',1),
        ('9990001198','980196','Pantea Karimi','QC Engineer','96','1621',1),
        ('9990001199','980197','Dr. Kamyar Hosseini','Lab Director','97','2732',1),
        ('9990001200','980198','Darya Rezaei','Research Coordinator','98','3843',1),
        ('9990001201','980199','Shervin Sadeghi','Data Analyst','99','4954',1),
        ('9990001202','980200','Dr. Azin Moradi','Senior Researcher','100','5055',1),
    ]

    # Speeds up the heatmap/timeline queries in the dashboard
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_timestamp ON access_logs(timestamp)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_status ON access_logs(status)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_card_uid ON access_logs(card_uid)")

    cursor.executemany(
        "INSERT INTO employees (national_id, personnel_code, full_name, role, card_uid, pin_code, is_active) VALUES (?,?,?,?,?,?,?)",
        staff_list
    )

    statuses = ['ALLOWED', 'INVALID_AUTH', 'BLOCKED_CARD', 'UNKNOWN_CARD']
    gate = "Biotech Lab Main Gate"

    # Generate logs for the last 30 days, up to today
    end_date = datetime.now()
    start_date = end_date - timedelta(days=30)
    days_to_generate = (end_date - start_date).days + 1

    print(f"Generating logs from {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')} ({days_to_generate} days)...")

    HOUR_COUNTS_WORKDAY = {
         6: (3,  7),   7: (10, 18),  8: (35, 45),  9: (20, 28), 10: (8,  14),
        11: (10, 16), 12: (30, 40), 13: (32, 42), 14: (10, 16), 15: (8,  14),
        16: (15, 22), 17: (35, 45), 18: (20, 28), 19: (5,  10), 20: (2,  5),
    }

    HOUR_COUNTS_WEEKEND = {
         7: (1, 3), 8: (3, 7), 9: (4, 8), 10: (3, 6), 11: (2, 4), 12: (2, 4), 13: (1, 3),
    }

    log_count = 0
    logs_batch = []

    for day_offset in range(days_to_generate):
        current_date = start_date + timedelta(days=day_offset)
        weekday = current_date.weekday()
        is_weekend = weekday in (3, 4)  # Thursday and Friday

        hour_map = HOUR_COUNTS_WEEKEND if is_weekend else HOUR_COUNTS_WORKDAY

        for hour, (lo, hi) in hour_map.items():
            count = random.randint(lo, hi)
            for _ in range(count):
                fake_status = random.choices(statuses, weights=[70, 15, 10, 5])[0]
                fake_card   = str(random.randint(1, 105))
                minute      = random.randint(0, 59)
                second      = random.randint(0, 59)
                fake_time   = current_date.replace(
                    hour=hour, minute=minute, second=second
                ).strftime("%Y-%m-%d %H:%M:%S")

                cursor.execute("SELECT full_name, is_active FROM employees WHERE card_uid=?", (fake_card,))
                emp = cursor.fetchone()

                if emp:
                    name = emp[0]
                    if emp[1] == 0 and fake_status == 'ALLOWED':
                        fake_status = 'BLOCKED_CARD'
                else:
                    name = "Unauthorized Unknown"
                    fake_status = "UNKNOWN_CARD"

                logs_batch.append((fake_card, name, fake_time, gate, fake_status))
                log_count += 1

        # Flush in batches to keep memory usage reasonable
        if len(logs_batch) >= 5000:
            cursor.executemany(
                "INSERT INTO access_logs (card_uid, employee_name, timestamp, gate_name, status) VALUES (?,?,?,?,?)",
                logs_batch
            )
            logs_batch = []

    if logs_batch:
        cursor.executemany(
            "INSERT INTO access_logs (card_uid, employee_name, timestamp, gate_name, status) VALUES (?,?,?,?,?)",
            logs_batch
        )

    conn.commit()
    conn.close()
    print(f"Database ready — 100 employees, {log_count:,} logs generated.")


if __name__ == "__main__":
    build_advanced_system()