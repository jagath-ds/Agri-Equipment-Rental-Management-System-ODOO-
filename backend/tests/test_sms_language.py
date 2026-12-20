import pytest

from services.sms import receive_sms
from tests.conftest import DAY, FARMER, OTHER, STAFF


def saved_lang(demo, phone):
    return demo.rows("SELECT preferred_lang FROM users WHERE phone = %s", phone)[0]["preferred_lang"]


def last_sms(demo):
    return demo.outgoing_sms()[-1]["text"]


def test_the_choice_made_while_booking_is_saved_and_used(demo):
    booking = demo.book(FARMER, "Tractor + Rotavator", preferred_lang="en").json()
    assert saved_lang(demo, FARMER) == "en"
    assert last_sms(demo).startswith(f"Booking confirmed! Queue #{booking['queue_no']}")
    log = demo.rows("SELECT * FROM audit_logs WHERE module = 'users' ORDER BY id DESC LIMIT 1")[0]
    assert log["details"] == {"preferred_lang": {"from": "hi", "to": "en"}}

    path = f"/bookings/{booking['id']}"
    times = {"start_at": f"{DAY}T15:00:00", "end_at": f"{DAY}T17:00:00"}
    demo.call(FARMER, "PATCH", f"{path}/reschedule", times)
    assert "rescheduled" in last_sms(demo)
    demo.call(FARMER, "PATCH", f"{path}/cancel")
    assert last_sms(demo).endswith("has been cancelled.")


def test_no_choice_keeps_the_saved_language(demo):
    demo.book(FARMER, "Tractor + Rotavator", preferred_lang="en")
    demo.book(FARMER, "Tractor + Rotavator", hour=12)
    assert saved_lang(demo, FARMER) == "en"
    assert last_sms(demo).isascii()
    demo.book(FARMER, "Tractor + Rotavator", hour=15, preferred_lang="hi")
    assert "बुकिंग पक्की" in last_sms(demo)


def test_staff_choose_for_the_farmer_and_not_for_themselves(demo):
    assert demo.book(STAFF, "Tractor + Rotavator", farmer=FARMER, preferred_lang="hi").status_code == 201
    assert (saved_lang(demo, STAFF), saved_lang(demo, FARMER)) == ("en", "hi")
    demo.book(STAFF, "Tractor + Rotavator", hour=12, farmer=FARMER, preferred_lang="en")
    assert saved_lang(demo, FARMER) == "en"
    assert saved_lang(demo, OTHER) == "hi"


def test_a_refused_booking_does_not_change_the_language(demo):
    demo.book(OTHER, "Combine Harvester")
    assert demo.book(FARMER, "Combine Harvester", preferred_lang="en").status_code == 409
    assert saved_lang(demo, FARMER) == "hi"


def test_an_unknown_language_is_refused(demo):
    assert demo.book(FARMER, "Tractor + Rotavator", preferred_lang="fr").status_code == 422


@pytest.fixture
def english_booking(demo):
    return demo.book(FARMER, "Tractor + Rotavator", preferred_lang="en").json()


def test_one_rain_alert_goes_out_in_both_languages(demo, english_booking):
    village = demo.rows("SELECT id FROM villages WHERE name = 'Depalpur'")[0]["id"]
    other_village = demo.rows("SELECT id FROM villages WHERE name = 'Sanwer'")[0]["id"]
    demo.book(OTHER, "Tractor + Rotavator")
    rain = {"village_ids": [village, other_village], "date": str(DAY)}
    assert demo.call(STAFF, "POST", "/alerts/rain", rain).json() == {"notified_count": 2}
    texts = {sms["phone"]: sms["text"] for sms in demo.outgoing_sms()[-2:]}
    assert texts[FARMER] == f"Rain alert ({DAY:%d-%m}). Reply KEEP, NEW (new date) or CANCEL."
    assert "बारिश" in texts[OTHER]

    receive_sms("lang-1", FARMER, "new")
    assert last_sms(demo) == "OK, we will call you to set a new date."


def test_repair_alert_and_reminder_in_english(demo, english_booking):
    broken = {"machine_id": english_booking["machine_id"], "issue": "Broken belt"}
    assert demo.call(STAFF, "POST", "/repairs", {**broken, "type": "breakdown"}).status_code == 201
    assert last_sms(demo).endswith("is in repair. Reply KEEP, NEW (new date) or CANCEL.")
    receive_sms("lang-2", FARMER, "cancel")
    assert last_sms(demo).endswith("has been cancelled.")


def test_english_sms_never_contain_the_rupee_sign(demo):
    demo.conn.execute("UPDATE users SET preferred_lang = 'en' WHERE phone = %s", (OTHER,))
    demo.call(STAFF, "POST", "/messages/send", {
        "target_type": "farmer", "farmer_id": demo.people[OTHER], "type": "custom",
        "text_hi": "₹500 बकाया", "text_en": "You owe ₹500",
    })
    assert last_sms(demo) == "You owe Rs 500"


def test_staff_set_the_language_of_a_new_farmer(demo):
    village = demo.rows("SELECT id FROM villages LIMIT 1")[0]["id"]
    new = {"name": "New Farmer", "phone": "9999900005", "village_id": village}
    assert demo.call(STAFF, "POST", "/farmers", new).json()["preferred_lang"] == "hi"
    english = {**new, "phone": "9999900006", "preferred_lang": "en"}
    assert demo.call(STAFF, "POST", "/farmers", english).json()["preferred_lang"] == "en"
    listed = demo.call(STAFF, "GET", "/farmers").json()
    assert {row["phone"]: row["preferred_lang"] for row in listed}["9999900006"] == "en"
