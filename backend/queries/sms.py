def save_incoming(conn, message_id, phone, text, user_id):
    return conn.execute(
        """
        INSERT INTO sms_messages (direction, phone, user_id, text, status, gateway_message_id)
        VALUES ('in', %s, %s, %s, 'received', %s)
        ON CONFLICT (gateway_message_id) DO NOTHING
        RETURNING id
        """,
        (phone, user_id, text, message_id),
    ).fetchone()


def find_farmer_by_phone(conn, phone):
    return conn.execute(
        """
        SELECT users.id, users.name
        FROM users
        JOIN roles ON roles.id = users.role_id
        WHERE users.phone = %s AND users.is_active AND roles.name = 'farmer'
        """,
        (phone,),
    ).fetchone()


def find_recent_field(conn, farmer_id):
    return conn.execute(
        """
        SELECT fields.id
        FROM fields
        LEFT JOIN bookings ON bookings.field_id = fields.id
        WHERE fields.farmer_id = %s
        GROUP BY fields.id
        ORDER BY MAX(bookings.created_at) DESC NULLS LAST, fields.id
        LIMIT 1
        """,
        (farmer_id,),
    ).fetchone()


def find_next_booking(conn, farmer_id):
    return conn.execute(
        """
        SELECT bookings.start_at, machines.code AS machine
        FROM bookings
        JOIN machines ON machines.id = bookings.machine_id
        WHERE bookings.farmer_id = %s
          AND bookings.status IN ('booked', 'in_progress')
          AND bookings.end_at > now()
        ORDER BY bookings.start_at
        LIMIT 1
        """,
        (farmer_id,),
    ).fetchone()


def find_amount_due(conn, farmer_id):
    return conn.execute(
        """
        SELECT COALESCE(SUM(amount - paid_amount), 0) AS due
        FROM bills
        WHERE farmer_id = %s AND amount > paid_amount
        """,
        (farmer_id,),
    ).fetchone()["due"]


def find_open_alert(conn, farmer_id):
    return conn.execute(
        """
        SELECT notifications.id, notifications.booking_id
        FROM notifications
        JOIN bookings ON bookings.id = notifications.booking_id
        WHERE notifications.user_id = %s
          AND notifications.type IN ('rain', 'repair')
          AND notifications.response IS NULL
          AND bookings.status = 'booked'
        ORDER BY notifications.id DESC
        LIMIT 1
        """,
        (farmer_id,),
    ).fetchone()
