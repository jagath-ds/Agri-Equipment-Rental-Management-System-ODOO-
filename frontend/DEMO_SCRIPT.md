# Dharti Agri Rentals — 5-Minute Demo Script (v4)

**Password for all seeded accounts:** `password`  
**URL:** `http://localhost:5173/` (or LAN IP on phone over the same Wi-Fi/hotspot)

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
3. Open **नई बुकिंग करें** (`/bookings/new`) → pick **Seed Drill** → select the middle **409 demo slot** → tap **बुकिंग पक्की करें**.
   - Shows the red **`409` conflict banner** + one-click **अगला खाली समय चुनें** button.
   - Tap that button and confirm → toast shows **Queue `#`** and **4-digit Job Code**.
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
3. Tap **काम शुरू करें** (start meter `120.0`) → **रोकें (फंस गया)** → **फिर शुरू करें**.
4. Enter end meter `124.6`, stuck minutes `60`, optionally attach a camera photo, enter farmer's code **`4821`**, tap **काम पूरा करें और बिल बनाएँ**.
5. Switch to **Devendra Patidar** → open **मेरे बिल व खाता** (`/bills`) → show the auto-generated bill with **GST ₹0** and stuck time deducted!
6. **Operator isolation proof:** open `/jobs/4` (Vikram Solanki's job) → **`404 Record not found`**.

---

## 5. Tools Counter Late/Damage Settlement — 30 sec
1. As **Pooja Verma** (`staff`), open **Tools Counter** (`/tools`).
2. Click **Check-in** on **SP-05** (3 days late) → condition: `Cracked nozzle`, damage: `500` → submit.
3. Show the **API Settlement** banner: Rent `₹600`, Late `₹900`, Damage `₹500`, Deposit `₹1,000` kept, **Refund `₹0`**, **Extra to Khata `₹400`** (added as a bill automatically).

---

## 6. Owner Dashboard, Logs & SMS Viewer — 45 sec
1. Click **Virendra Chouhan** (`owner`, `9826000002`).
2. **Dashboard** (`/dashboard`): switch `Today` / `This Week` / `This Season`, show the **Recharts** bar chart, **idle machines** highlighted (`TR-05`, `SR-01`), **Who Owes Money**, **Operator Pay**, and click **Export CSV**.
3. **Loans & Subsidy** (`/finances`): show upcoming EMI and **40% Combine Harvester Subsidy Claim**.
4. Sign in as **Rajesh Tiwari** (`admin`) → open **Audit & SMS Logs** (`/admin/logs`) → show **System Status**, **SMS Log** (including the failed SMS on `CH-01` & inbound farmer SMS), **In-App Notifications** modal, and **Audit Logs** recording our earlier RBAC toggle!

---

## Pre-Demo Checklist
- [ ] `npm run build` passes with 0 errors
- [ ] Laptop & phone on same Wi-Fi/hotspot (`npm run dev -- --host`)
- [ ] `VITE_USE_MOCK=true` (or `false` + `VITE_API_URL` once backend routers are live)
- [ ] Fresh browser refresh resets in-memory mock state cleanly
