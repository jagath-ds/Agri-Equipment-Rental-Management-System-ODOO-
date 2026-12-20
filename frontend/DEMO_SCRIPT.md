# Dharti Agri Rentals — 5-Minute Demo Script

**Password for all seeded accounts:** `password`  
**URL:** `http://localhost:5173/` (or the `Network` address from Vite, on a phone on the same Wi-Fi)

---

## 1. Live DB RBAC Proof (Admin → Staff) — 45 sec
1. Click **Rajesh Tiwari** (`admin`, `9826000001`).
2. Open **Roles & Permissions** (`/admin/permissions`).
3. Select the **`staff`** tab.
4. Untick **`bookings` → Update**, click **Save Permissions**.
5. Sign out and click **Pooja Verma** (`staff`, `9826000003`).
6. Open **Bookings** (`/bookings`) — the **Reschedule/Edit** buttons are gone immediately!
7. *(Optional)* Switch back to Admin and re-tick `bookings.update` so the rest of the demo works normally.

---

## 2. Farmer Flow + Bigha Conversion + 409 Conflict — 60 sec
1. Click **Devendra Patidar** (`farmer`, `9826011001`) — opens in **Hindi** automatically.
2. Open **मेरे खेत** (`/fields`) → click **खेत जोड़ें** → enter `4` **बीघा** → save. Show that the server converts & saves it in **acres**.
3. Open **नई बुकिंग करें** (`/bookings/new`) → pick **Seed Drill** and tomorrow's date → type any time between 6:00 am and 7:30 pm, for example 7:10 to 12:45 → tap **बुकिंग पक्की करें**. The message shows **Queue `#`** and the **4-digit Job Code**.
   - **SMS language:** above the button, the farmer picks **हिन्दी** or **English**. From then on every SMS (booking, bill, rain alert, reply to `DUE`) comes in that language. The app also opens in it at the next login, so pick **हिन्दी** again if later steps should stay in Hindi. Show the result in **Audit & SMS Logs**.
   - **Same slot twice:** log in as **Sunita Bai** in a private window. In both windows pick **Combine Harvester**, the same date and the same time. Confirm in one. Within a few seconds the other says the time is taken and offers the next free one.
4. **Isolation proof:** manually open `/bookings/2` (belongs to Sunita Bai) → renders **`404 Record not found`**.

---

## 3. Staff Call Desk, Rain Alert & Messaging — 60 sec
1. Click **Pooja Verma** (`staff`, `9826000003`).
2. **Callbacks** (`/callbacks`): log a missed call → click **Not Reachable** (tries increments) → click **Book Now** (pre-fills farmer & auto-closes callback on save).
3. **Schedule Board** (`/schedule`): show machine rows with paired tractors (`SD-02 + TR-01`), fair queue order, and click **Send Rain Alert** for `Depalpur`.
4. **Send Messages** (`/send-messages`): preview a targeted Hindi + English message and click **Send Notification + SMS**.
5. Switch back to **Devendra Patidar** → open **सूचनाएँ** (`/notifications`) → tap **रखें / समय बदलें / रद्द करें** and show the **Straw Reaper** post-harvest prompt.

---

## 4. Operator Phone Screen → Auto-Bill (GST ₹0) — 60 sec
1. Click **Rameshwar Patidar** (`operator`, `9826000004`) — Hindi-first, large 48px–56px touch buttons, **no prices visible**.
2. Open **Job #1** (`SD-02 + TR-01`, code **`4821`**).
3. Tap **काम शुरू करें** (the meter is filled in) → type the meter reading and tap **रोकें (फंस गया)** → type the reading again and tap **फिर शुरू करें**.
   - **Breakdown:** tap **रोकें (खराबी)**, choose the machine and say what happened. The job stays blocked until staff mark the repair done (**Repairs**). Staff move later bookings with **Find another machine** (**Bookings**).
4. Enter the end meter, take a photo of the field, enter the farmer's code **`4821`**, tap **काम पूरा करें और बिल बनाएँ**.
5. Switch to **Devendra Patidar** → open **मेरे बिल व खाता** (`/bills`) → show the automatic bill with **GST ₹0**. Open the booking to see the photo. Bill #1 shows stuck time taken off.
6. **Operator isolation proof:** open `/jobs/2` (Vikram Solanki's job) → **`404 Record not found`**.

---

## 5. Tools Counter Late/Damage Settlement — 30 sec
1. As **Pooja Verma** (`staff`), open **Tools Counter** (`/tools`).
2. Click **Check-in** on **SP-05** (3 days late) → condition: `Cracked nozzle`, damage: `500` → submit.
3. Show the **API Settlement** banner: Rent `₹600`, Late `₹900`, Damage `₹500`, Deposit `₹1,000` kept, **Refund `₹0`**, **Extra to Khata `₹1,000`** (added as a bill automatically).

---

## 6. Owner Dashboard, Logs & SMS Viewer — 45 sec
1. Click **Virendra Chouhan** (`owner`, `9826000002`).
2. **Dashboard** (`/dashboard`): switch `Today` / `This Week` / `This Season`, show the **Recharts** bar chart, **idle machines** highlighted (`TR-05`, `SR-01`), **Who Owes Money**, **Operator Pay**, and click **Export CSV**.
3. **Loans & Subsidy** (`/finances`): show upcoming EMI and **40% Combine Harvester Subsidy Claim**.
4. Sign in as **Rajesh Tiwari** (`admin`) → open **Audit & SMS Logs** (`/admin/logs`) → show **System Status**, **SMS Log** (messages show as failed until the SMS phone is set up), **In-App Notifications** modal, and **Audit Logs** recording our earlier RBAC toggle!

---

## Pre-Demo Checklist
- [ ] `npm run build` passes with 0 errors
- [ ] Laptop & phone on same Wi-Fi/hotspot (`npm run dev -- --host`)
- [ ] Backend running, with fresh demo data from `python seed.py`
- [ ] `frontend/.env` copied from `.env.example`, so the one-click demo accounts show on the login page
