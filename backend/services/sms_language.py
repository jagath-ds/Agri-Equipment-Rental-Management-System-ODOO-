from queries import users as users_q


def choose_sms_text(conn, user_id, text_hi, text_en):
    if users_q.find_preferred_lang(conn, user_id) == "en":
        return text_en.replace("₹", "Rs ")
    return text_hi
