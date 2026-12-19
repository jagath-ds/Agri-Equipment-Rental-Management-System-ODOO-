class BookingNotReady(Exception):
    pass


def book_first_free_slot(conn, farmer_id, field_id, machine_type_id, day):
    raise BookingNotReady


def cancel_booking(conn, booking_id, user_id):
    raise BookingNotReady
