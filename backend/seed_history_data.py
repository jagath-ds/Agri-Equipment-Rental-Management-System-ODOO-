RANDOM_SEED = 2026

NEW_FARMERS = 135
PAST_JOBS = 380
CANCELLED_JOBS = 12
TODAYS_EXTRA_JOBS = 2
UPCOMING_JOBS = 15
PAST_RENTALS = 60
PAST_REPAIRS = 28
DAYS_OF_HISTORY = 365
DAYS_OF_MESSAGES = 45
MOST_JOBS_A_DAY = 4
MOST_UPCOMING_A_DAY = 2

ENGLISH_SHARE = 0.25
GROUP_DISCOUNT_SHARE = 0.15

ROTAVATOR = "Tractor + Rotavator"
DRILL = "Seed Drill"
HARVESTER = "Combine Harvester"
REAPER = "Straw Reaper"

IDLE_MACHINES = ("TR-05", "SR-01")
HARVESTER_OPERATORS = ("Mukesh", "Vikram")
DEMO_FARMERS = ("Devendra", "Sunita")

MONTHS = {
    1: (18, {ROTAVATOR: 9, DRILL: 1}),
    2: (18, {ROTAVATOR: 8, HARVESTER: 2}),
    3: (45, {HARVESTER: 5, REAPER: 3, ROTAVATOR: 2}),
    4: (45, {HARVESTER: 4, REAPER: 3, ROTAVATOR: 3}),
    5: (28, {ROTAVATOR: 1}),
    6: (48, {ROTAVATOR: 1, DRILL: 1}),
    7: (26, {ROTAVATOR: 1, DRILL: 1}),
    8: (10, {ROTAVATOR: 1}),
    9: (34, {HARVESTER: 7, ROTAVATOR: 3}),
    10: (52, {HARVESTER: 9, ROTAVATOR: 7, DRILL: 4}),
    11: (50, {DRILL: 11, ROTAVATOR: 9}),
    12: (30, {DRILL: 4, ROTAVATOR: 6}),
}

CROPS = {
    ROTAVATOR: {
        1: ("Onion", "Garlic", "Potato"), 2: ("Onion", "Potato", "Maize"),
        3: ("Maize", "Onion"), 4: ("Maize", "Onion"), 5: ("Soybean", "Maize"),
        6: ("Soybean", "Maize"), 7: ("Soybean", "Maize"), 8: ("Onion", "Potato"),
        9: ("Garlic", "Potato"), 10: ("Garlic", "Potato", "Wheat"),
        11: ("Wheat", "Garlic", "Potato"), 12: ("Onion", "Wheat", "Garlic"),
    },
    DRILL: {
        1: ("Wheat",), 6: ("Soybean", "Maize"), 7: ("Soybean", "Maize"),
        10: ("Wheat", "Gram"), 11: ("Wheat", "Gram"), 12: ("Wheat",),
    },
    HARVESTER: {
        2: ("Gram",), 3: ("Wheat", "Gram"), 4: ("Wheat",), 9: ("Soybean",),
        10: ("Soybean", "Maize"),
    },
    REAPER: {3: ("Wheat", "Gram"), 4: ("Wheat",)},
}

HOURS_PER_ACRE = {ROTAVATOR: 0.8, DRILL: 0.7, HARVESTER: 0.45, REAPER: 0.6}

MEN = [
    ("Ramesh", "रमेश"), ("Suresh", "सुरेश"), ("Dinesh", "दिनेश"), ("Rajendra", "राजेंद्र"),
    ("Mohan", "मोहन"), ("Shyam", "श्याम"), ("Jagdish", "जगदीश"), ("Ashok", "अशोक"),
    ("Vinod", "विनोद"), ("Manoj", "मनोज"), ("Anil", "अनिल"), ("Sanjay", "संजय"),
    ("Balram", "बलराम"), ("Hariram", "हरिराम"), ("Kanhaiya", "कन्हैया"), ("Lakhan", "लखन"),
    ("Narayan", "नारायण"), ("Pawan", "पवन"), ("Rajesh", "राजेश"), ("Satish", "सतीश"),
    ("Tulsiram", "तुलसीराम"), ("Umesh", "उमेश"), ("Vijay", "विजय"), ("Yogesh", "योगेश"),
    ("Bherulal", "भेरूलाल"), ("Chhotelal", "छोटेलाल"), ("Deepak", "दीपक"),
    ("Ghanshyam", "घनश्याम"), ("Hemraj", "हेमराज"), ("Ishwar", "ईश्वर"), ("Kamal", "कमल"),
    ("Madan", "मदन"),
]
WOMEN = [
    ("Anita", "अनीता"), ("Savitri", "सावित्री"), ("Rekha", "रेखा"), ("Santoshi", "संतोषी"),
    ("Durga", "दुर्गा"), ("Parvati", "पार्वती"), ("Mamta", "ममता"), ("Sushila", "सुशीला"),
]
SURNAMES = [
    ("Patidar", "पाटीदार"), ("Verma", "वर्मा"), ("Yadav", "यादव"), ("Choudhary", "चौधरी"),
    ("Chouhan", "चौहान"), ("Rathore", "राठौर"), ("Solanki", "सोलंकी"), ("Parmar", "परमार"),
    ("Panwar", "पंवार"), ("Malviya", "मालवीय"), ("Jat", "जाट"), ("Dangi", "डांगी"),
    ("Kushwah", "कुशवाह"), ("Sharma", "शर्मा"), ("Mandloi", "मंडलोई"), ("Thakur", "ठाकुर"),
    ("Patel", "पटेल"), ("Gehlot", "गेहलोत"), ("Sisodiya", "सिसोदिया"), ("Nagar", "नागर"),
]
WOMEN_SURNAMES = [("Bai", "बाई"), ("Devi", "देवी"), ("Patidar", "पाटीदार"), ("Verma", "वर्मा")]

FIELD_NAMES = (
    "River field", "Road field", "Home field", "Well field", "Temple field", "Canal field",
    "Hill field", "Pond field", "Mango field", "Big field", "Long field", "Old field",
)

REPAIRS = {
    "TR": [
        ("service", "250-hour service: engine oil and filters", 6500),
        ("service", "Greasing, brake check and air filter", 2800),
        ("breakdown", "Clutch plate worn out", 8500),
        ("breakdown", "Radiator leaking", 3200),
        ("breakdown", "Rear tyre puncture", 900),
        ("breakdown", "Battery dead", 5800),
        ("breakdown", "Rotavator blades broken", 4200),
    ],
    "SD": [
        ("service", "Cleaning, greasing and chain tension", 1200),
        ("breakdown", "Seed tube blocked", 600),
        ("breakdown", "Drive chain broken", 1100),
    ],
    "CH": [
        ("service", "200-hour service: oil, filters and belts", 9500),
        ("breakdown", "Cutter bar knife broken", 5200),
        ("breakdown", "Main belt snapped", 7400),
    ],
    "SR": [
        ("service", "Blade sharpening and greasing", 1500),
        ("breakdown", "Blower belt slipping", 1300),
    ],
}
REPAIR_DONE = "Fixed and tested in the yard"

TOOL_CONDITIONS = ("Working, clean", "Working, small scratch", "Working, new washer fitted")
TOOL_DAMAGE = ("Nozzle cracked", "Hose torn", "Handle bent")

OPEN_CALLBACKS = [
    (0, 9, False, "Wants a rotavator this week, two fields", 0, "Pooja"),
    (1, 17, True, "Asked for the seed drill rate for 5 acres", 1, "Pooja"),
    (1, 11, True, "SMS: Kal tractor mil jayega kya?", 0, None),
    (2, 16, False, "Missed call, speaks Malvi", 2, "Neha"),
    (2, 10, True, "Wants to pay the balance by UPI", 1, "Neha"),
    (3, 14, False, "Wants a water pump for 3 days", 3, "Pooja"),
]
CALLBACK_NOTES = (
    "Missed call, wants a booking", "Wants a tractor next week", "Asked for the first free date",
    "Wants the same machine as last time", "Called twice in the morning",
)

TEXTS = {
    "confirm": (
        "बुकिंग पक्की! क्यू #{queue}, कोड {code} ({when})",
        "Booking confirmed! Queue #{queue}, Job Code {code} on {when}.",
    ),
    "bill": (
        "काम पूरा हुआ। आपका बिल ₹{amount:,.2f} है।",
        "Job done. Your bill is ₹{amount:,.2f}.",
    ),
    "straw_reaper": (
        "कटाई पूरी हुई। पराली जुर्माने से बचने के लिए स्ट्रॉ रीपर बुक करें।",
        "Harvest complete! Book a Straw Reaper now to avoid stubble-burning penalties.",
    ),
    "reminder": (
        "आपका कृषि किराया बिल बकाया है। कृपया भुगतान करें।",
        "Your agricultural rental bill is outstanding. Please make a payment.",
    ),
    "rain": (
        "बारिश की चेतावनी ({day}): जवाब दें KEEP / NEW / CANCEL",
        "Rain alert for {day}: please choose Keep, Reschedule, or Cancel for booking #{booking}.",
    ),
    "change": (
        "आपको नया काम मिला: {farmer_name}, {village}, {when}",
        "You have a new job: {farmer_name}, {village}, {when}",
    ),
}
RAIN_SMS_EN = "Rain alert ({day}). Reply KEEP, NEW (new date) or CANCEL."

OFFICE_NOTES = [
    (3, "breakdown", "मशीन TR-07 खराब: Hydraulic pump leaking",
     "Machine TR-07 broke down: Hydraulic pump leaking"),
    (5, "service", "मशीन CH-01 की सर्विस का समय हो गया। सर्विस तक यह बुक नहीं होगी।",
     "Machine CH-01 is due for service. It cannot work until it is serviced."),
]
