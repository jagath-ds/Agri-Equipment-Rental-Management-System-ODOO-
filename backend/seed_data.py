PASSWORD = "password"

ROLES = ("admin", "owner", "staff", "operator", "farmer")

OWNER_CAN_EDIT = ("finances", "repairs")

PERMISSIONS = {
    "staff": {
        "bookings": ("crud", "all"),
        "fields": ("cru", "all"),
        "farmers": ("cru", "all"),
        "callbacks": ("crud", "all"),
        "tools": ("cru", "all"),
        "diesel": ("cru", "all"),
        "repairs": ("cru", "all"),
        "payments": ("cru", "all"),
        "notifications": ("cru", "all"),
        "machines": ("ru", "all"),
        "bills": ("ru", "all"),
        "jobs": ("r", "all"),
    },
    "operator": {
        "machines": ("r", "all"),
        "bookings": ("r", "own"),
        "jobs": ("cru", "own"),
        "diesel": ("cr", "own"),
        "repairs": ("cr", "own"),
        "notifications": ("ru", "own"),
    },
    "farmer": {
        "bookings": ("cru", "own"),
        "fields": ("cru", "own"),
        "bills": ("r", "own"),
        "payments": ("r", "own"),
        "notifications": ("ru", "own"),
    },
}

VILLAGES = [
    ("Depalpur", "Indore", "0.625"), ("Sanwer", "Indore", "0.625"),
    ("Mhow", "Indore", "0.6"), ("Betma", "Indore", "0.625"),
    ("Hatod", "Indore", "0.625"), ("Gautampura", "Indore", "0.61"),
    ("Rau", "Indore", "0.6"), ("Manpur", "Indore", "0.58"),
    ("Simrol", "Indore", "0.56"), ("Kampel", "Indore", "0.55"),
    ("Khudel", "Indore", "0.55"), ("Dakachya", "Indore", "0.62"),
    ("Tillor", "Indore", "0.57"), ("Harsola", "Indore", "0.6"),
    ("Machal", "Indore", "0.6"), ("Chandrawatiganj", "Indore", "0.63"),
    ("Dewas", "Dewas", "0.5"), ("Sonkatch", "Dewas", "0.5"),
    ("Bagli", "Dewas", "0.45"), ("Tonk Khurd", "Dewas", "0.5"),
    ("Hatpipliya", "Dewas", "0.48"), ("Khategaon", "Dewas", "0.42"),
    ("Kannod", "Dewas", "0.42"), ("Barotha", "Dewas", "0.52"),
    ("Kshipra", "Dewas", "0.55"), ("Bhaurasa", "Dewas", "0.5"),
    ("Nevri", "Dewas", "0.48"), ("Siroliya", "Dewas", "0.52"),
    ("Pithampur", "Dhar", "0.6"), ("Badnawar", "Dhar", "0.58"),
    ("Sardarpur", "Dhar", "0.5"), ("Dharampuri", "Dhar", "0.46"),
    ("Nalchha", "Dhar", "0.45"), ("Tirla", "Dhar", "0.48"),
    ("Sagore", "Dhar", "0.6"), ("Ghatabillod", "Dhar", "0.6"),
    ("Lebad", "Dhar", "0.58"), ("Kesur", "Dhar", "0.56"),
    ("Digthan", "Dhar", "0.58"), ("Bagdi", "Dhar", "0.4"),
]

OFFICE = [
    ("admin", "Rajesh Tiwari", "राजेश तिवारी", "9826000001", "Depalpur"),
    ("owner", "Virendra Chouhan", "वीरेंद्र चौहान", "9826000002", "Rau"),
    ("staff", "Pooja Verma", "पूजा वर्मा", "9826000003", "Hatod"),
    ("staff", "Neha Joshi", "नेहा जोशी", "9826000005", "Mhow"),
]

OPERATORS = [
    ("Rameshwar Patidar", "रामेश्वर पाटीदार", "9826000004", "Gautampura", 180),
    ("Vikram Solanki", "विक्रम सोलंकी", "9826000006", "Sanwer", 200),
    ("Harish Meena", "हरीश मीना", "9826000007", "Depalpur", 160),
    ("Santosh Parmar", "संतोष परमार", "9826000008", "Betma", 170),
    ("Mukesh Malviya", "मुकेश मालवीय", "9826000009", "Kshipra", 250),
    ("Dinesh Panwar", "दिनेश पंवार", "9826000010", "Hatod", 175),
    ("Ramesh Dangi", "रमेश डांगी", "9826000011", "Mhow", 190),
    ("Gopal Nagar", "गोपाल नागर", "9826000012", "Sagore", 185),
    ("Jitendra Rathore", "जितेंद्र राठौर", "9826000013", "Dewas", 165),
    ("Bharat Kushwah", "भरत कुशवाह", "9826000014", "Tillor", 150),
]
ON_LEAVE = "Harish"

FARMERS = [
    ("Devendra Patidar", "देवेंद्र पाटीदार", "9826011001", "Depalpur", 0,
     [("River field", "3"), ("Road field", "1.5")]),
    ("Sunita Bai", "सुनीता बाई", "9826011002", "Sanwer", 10, [("Home field", "2.5")]),
    ("Mahesh Yadav", "महेश यादव", "9826011003", "Betma", 0,
     [("Well field", "4"), ("Temple field", "2")]),
    ("Kailash Sharma", "कैलाश शर्मा", "9826011004", "Mhow", 10, [("Hill field", "3")]),
    ("Radha Bai", "राधा बाई", "9826011005", "Hatod", 0, [("Home field", "2")]),
    ("Govind Mandloi", "गोविंद मंडलोई", "9826011006", "Gautampura", 0,
     [("Canal field", "3"), ("Back field", "1")]),
    ("Lakshmi Choudhary", "लक्ष्मी चौधरी", "9826011007", "Depalpur", 0, [("Big field", "2.5")]),
    ("Suresh Carpenter", "सुरेश कारपेंटर", "9826011008", "Pithampur", 0, [("Highway field", "3.5")]),
    ("Prakash Jat", "प्रकाश जाट", "9826011009", "Kshipra", 0,
     [("River field", "4"), ("Mango field", "1.5")]),
    ("Kamla Devi", "कमला देवी", "9826011010", "Sanwer", 0, [("Home field", "2")]),
    ("Arjun Dodiya", "अर्जुन डोडिया", "9826011011", "Badnawar", 0, [("Long field", "5")]),
    ("Bhagwan Singh", "भगवान सिंह", "9826011012", "Sonkatch", 0,
     [("Pond field", "4"), ("Road field", "2")]),
    ("Geeta Bai", "गीता बाई", "9826011013", "Betma", 0, [("Home field", "3")]),
    ("Nandkishore Rao", "नंदकिशोर राव", "9826011014", "Simrol", 0, [("Stone field", "2.5")]),
    ("Omprakash Nayak", "ओमप्रकाश नायक", "9826011015", "Ghatabillod", 0, [("Old field", "3.5")]),
]

MACHINE_TYPES = [
    ("Tractor + Rotavator", "hour", 1000, False, 250, False),
    ("Seed Drill", "acre", 900, True, 200, False),
    ("Combine Harvester", "acre", 2000, False, 200, False),
    ("Straw Reaper", "acre", 800, True, 200, False),
    ("Sprayer", "day", 300, False, None, True),
    ("Water Pump", "day", 300, False, None, True),
]

FLEET = [
    ("TR-01", "Tractor + Rotavator", "405", "500"),
    ("TR-02", "Tractor + Rotavator", "290", "547.5"),
    ("TR-03", "Tractor + Rotavator", "350", "500"),
    ("TR-04", "Tractor + Rotavator", "485", "500"),
    ("TR-05", "Tractor + Rotavator", "185", "250"),
    ("TR-06", "Tractor + Rotavator", "220", "450"),
    ("TR-07", "Tractor + Rotavator", "610", "750"),
    ("TR-08", "Tractor + Rotavator", "95", "250"),
    ("SD-01", "Seed Drill", "120", "200"),
    ("SD-02", "Seed Drill", "145", "200"),
    ("SD-03", "Seed Drill", "88", "200"),
    ("SD-04", "Seed Drill", "60", "200"),
    ("SD-05", "Seed Drill", "40", "200"),
    ("CH-01", "Combine Harvester", "596", "600"),
    ("CH-02", "Combine Harvester", "110", "200"),
    ("SR-01", "Straw Reaper", "92", "200"),
    ("SR-02", "Straw Reaper", "60", "200"),
]
SMALL_TOOLS = [(f"SP-{n:02d}", "Sprayer") for n in range(1, 7)] + [
    (f"PM-{n:02d}", "Water Pump") for n in range(1, 5)
]
IN_REPAIR = "TR-07"

JOBS = [
    (29, 8, "Devendra", "TR-01", None, "Rameshwar", "Soybean", 276, 60, [(1, "1", "cash")]),
    (28, 9, "Sunita", "SD-01", "TR-02", "Vikram", "Wheat", 240, 0, [(0, "1", "upi")]),
    (27, 8, "Mahesh", "TR-03", None, "Santosh", "Gram", 180, 0,
     [(2, "0.5", "cash"), (9, "0.5", "upi")]),
    (25, 10, "Kailash", "CH-02", None, "Mukesh", "Soybean", 210, 0, [(3, "0.5", "cash")]),
    (24, 8, "Radha", "TR-04", None, "Dinesh", "Garlic", 240, 30, [(0, "1", "cash")]),
    (22, 9, "Govind", "SD-02", "TR-06", "Ramesh", "Wheat", 270, 0, []),
    (21, 8, "Lakshmi", "TR-01", None, "Rameshwar", "Potato", 180, 0, [(1, "1", "upi")]),
    (20, 8, "Suresh", "SR-02", "TR-03", "Gopal", "Wheat", 240, 0, [(4, "0.4", "cash")]),
    (18, 9, "Prakash", "TR-02", None, "Vikram", "Onion", 210, 0, [(0, "1", "cash")]),
    (17, 8, "Kamla", "SD-03", "TR-08", "Jitendra", "Gram", 180, 0, [(2, "1", "upi")]),
    (15, 8, "Arjun", "TR-06", None, "Ramesh", "Wheat", 300, 60, []),
    (14, 9, "Bhagwan", "CH-02", None, "Mukesh", "Soybean", 270, 30, [(5, "0.6", "upi")]),
    (12, 8, "Geeta", "TR-08", None, "Bharat", "Wheat", 240, 0, [(1, "1", "cash")]),
    (11, 8, "Nandkishore", "SD-01", "TR-01", "Rameshwar", "Wheat", 210, 0, []),
    (9, 9, "Omprakash", "TR-07", None, "Santosh", "Gram", 240, 60, [(1, "0.5", "cash")]),
    (7, 8, "Devendra", "SD-02", "TR-03", "Gopal", "Wheat", 240, 0, [(2, "1", "upi")]),
    (6, 8, "Sunita", "TR-02", None, "Vikram", "Potato", 180, 0, []),
    (5, 9, "Kailash", "CH-01", None, "Mukesh", "Soybean", 270, 0, [(1, "0.5", "upi")]),
    (3, 8, "Govind", "TR-04", None, "Dinesh", "Garlic", 120, 0, [(1, "1", "cash")]),
    (2, 8, "Mahesh", "SR-02", "TR-06", "Ramesh", "Wheat", 180, 0, []),
]

REPAIRS = [
    (10, "TR-02", "service", "250-hour service: engine oil and filters", 6500, "done", "Pooja"),
    (3, "TR-07", "breakdown", "Hydraulic pump leaking", 0, "open", "Santosh"),
]

LOANS = [
    ("TR-01", "SBI tractor loan EMI", 18500, 7200, 7),
    ("TR-04", "HDFC tractor loan EMI", 16200, 5400, 20),
]
SUBSIDY = ("CH-02", "40% subsidy claim on harvester CH-02 (cost Rs 16,00,000)", 640000, 45)

TODAYS_JOB = (8, "Devendra", "SD-02", "TR-01", "Rameshwar", "Wheat", "4821")

LATE_TOOL = ("SP-05", "Mahesh", 2, "Working, clean nozzle")
