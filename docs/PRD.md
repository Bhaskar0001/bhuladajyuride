# BHULADAJYU RIDE: Build PRD

Put this file at `docs/PRD.md` in your project. It is the only planning file you need. Build one phase at a time and do not start the next until the "You test" list passes.

## 0. Before you start (you, not the agent)
1. Revoke the Stitch API key you shared. Create a new one in Stitch (Settings, then API Keys). Never put it in the project folder or in a chat.
2. Add Stitch to Antigravity in `~/.gemini/config/mcp_config.json`:
```json
{
  "mcpServers": {
    "stitch": {
      "serverUrl": "https://stitch.googleapis.com/mcp",
      "headers": { "X-Goog-Api-Key": "YOUR_NEW_KEY" }
    }
  }
}
```
The `claude mcp add` command is for Claude Code, not Antigravity.

3. Install the free tools: Node LTS, Python 3.12 or newer, Docker (Docker Engine, or Docker Desktop if your use qualifies for its free plan), Git and Android Studio. Build the Android apps on your own computer and test on real phones.
4. Create one free account: Firebase on the no-cost Spark plan (test-number login and push setup). Do not add a card. Maps use OpenFreeMap, which needs no account or key. The server, database and files run on your computer.
5. Keep two real Android phones for testing: one passenger, one driver.

## 1. Rules for the agent (copy into AGENTS.md)
Read `docs/PRD.md` before every task. Work only on the phase I name.

### TRUTH RULES
- No mock, sample, hard-coded or seeded business data in app or server code:
  no fake drivers, vehicles, fares, routes, times, ratings or bookings.
- Never show success unless the server saved the change and returned it.
- No fallback data in catch blocks. A failed request shows a failure and a retry.
- No optimistic "Booked" or "Paid". Show the status the server returns.
- No TODO buttons. If a feature is not built, hide its entry point.
- Test fixtures are allowed only inside `tests/` with a separate test database.
- If a key, rule or fact is missing, stop and ask me. Do not invent it.

### UI RULES
- Stitch screens are the source for layout, colours, type, spacing and wording.
  Read them through the Stitch MCP. Do not redesign.
- Use the same labels as Stitch: Ride Now, Schedule a Ride, Shared Seat, My Bookings.
- Never show users technical words: API, server, backend, database, sync,
  payload, token, null, error codes, AI.
- All text lives in translation files (English and Hindi).

### ENGINEERING RULES
- Server decides status, price and permission. The app only asks.
- Money is stored in paise as integers. Times stored in UTC, shown in IST.
- Every create or confirm request carries an `Idempotency-Key`.
- Secrets only in `.env` files that are git-ignored.
- Use free services only. Ask me before adding anything that needs a card or a paid plan.
- After each task: run tests, type check and lint, then show me the real output.
  Do not say "done" without it.

## 2. Product in one page

A passenger in a road-connected Kumaon village finds a real, checked driver and books a ride now, for later, or one seat.

First area: Deghat, Syalde, Bhikiyasain, Kotesarai, Ranikhet, Dwarahat, Almora.

| User | Uses | Main jobs |
|---|---|---|
| Passenger | Android app | Book, track, cancel, get help |
| Driver | Android app | Get verified, accept, drive, record earnings |
| Coordinator | Web | Book by phone for people without smartphones |
| Union | Web | Manage its drivers and schedules |
| Admin | Web | Verify documents, manage routes, solve problems |

Not in this build: voice booking, smart prediction, online payment at launch (cash or UPI paid directly to the driver), iOS release.

### Launch gates (must be true before the public pays for rides)
- A transport lawyer or licensed partner confirms how you may operate. Uttarakhand has on-demand contract carriage rules (2020, amended 2024).
- Shared Seat stays switched off until the lawyer confirms per-seat selling is allowed for your vehicle and permit type.
- Every driver's licence, RC, insurance, fitness and permit is checked by a person.
- A named person answers the support phone during service hours.

## 3. Technical setup

| Part | Choice |
|---|---|
| Passenger and driver apps | Expo, React Native, TypeScript (development build, not Expo Go) |
| Web (admin, coordinator, union) | Next.js, TypeScript |
| Server | FastAPI, SQLAlchemy, Alembic |
| Database | PostgreSQL with PostGIS |
| Login | Firebase phone login; server verifies the Firebase token |
| Push | Expo notifications |
| Maps | MapLibre with OpenFreeMap |
| Files | Private folder on the server, opened only through short-lived links |
| Jobs | A worker process reading a PostgreSQL jobs table. Add Redis only if needed |

One server, one database. No microservices.

```text
apps/passenger   apps/driver   apps/web
services/api     packages/shared (types, translations, theme)
design/          docs/PRD.md   AGENTS.md
```

### Free now, what changes later

| Service | Free now | Before public launch |
|---|---|---|
| Login OTP | Firebase test numbers, up to 10, fixed codes, no SMS. Known testers only | Real SMS (paid, Blaze plan) |
| Server, database, files | Your computer with Docker | Paid hosting with backups |
| Phone access away from your Wi-Fi | A temporary Cloudflare tunnel; computer stays on | Fixed web address |
| Maps | OpenFreeMap with "OpenStreetMap" credit shown; no uptime promise | Review reliability |
| Push | Expo notifications with Firebase Cloud Messaging | Same |
| Payment | Cash or UPI paid to the driver, who marks it received | Gateway only if needed |

Real login, bookings and database behaviour are used from day one. Free does not mean fake.

## 4. Data

| Table | Key fields |
|---|---|
| `users` | phone, name, language, home_place_id, status |
| `user_roles` | user_id, role (`passenger`, `driver`, `coordinator`, `union`, `admin`) |
| `emergency_contacts`, `family_members`, `saved_places` | user_id, name, phone or place |
| `consents` | user_id, policy_version, accepted_at |
| `places` | name_en, name_hi, type, point, district, verified |
| `routes`, `route_stops` | origin, destination, stop order, road note, active |
| `unions` | name, status |
| `drivers` | user_id, union_id, base_place_id, online, last_seen_at, verification |
| `vehicles` | driver_id, number, category, seats, permit_type |
| `documents` | owner, type, file_key, number, expires_on, status, reviewed_by, reason |
| `bookings` | type, passenger_id, booked_by, traveller, pickup, drop, when, window, passengers, luggage, driver_id, vehicle_id, fare_paise, status, version |
| `ride_offers` | booking_id, driver_id, status, quoted_fare_paise, expires_at |
| `trips` | driver_id, vehicle_id, route_id, departs_at, seats_total, seats_taken, seat_fare_paise, cutoff_at, status |
| `seat_bookings` | trip_id, booking_id, seats, boarding_stop |
| `booking_events` | booking_id, from, to, actor, reason, at |
| `payments` | booking_id, method, amount, received_confirmed_by |
| `ratings`, `complaints`, `incidents`, `notifications`, `audit_logs` | linked ids, text, status, at |

Safety locks in the database:
- One active booking per driver and per vehicle for any overlapping time (exclusion constraint).
- Seat booking locks the trip row, then checks `seats_taken + requested <= seats_total`.
- A unique key on `(user_id, idempotency_key)`.

## 5. Booking status

| From | To | Who | Screen words |
|---|---|---|---|
| new | `REQUESTED` | passenger, coordinator | Request sent |
| `REQUESTED` | `MATCHING` | system | Looking for a driver |
| `MATCHING` | `DRIVER_ACCEPTED` | driver (with fare) | Driver replied. Check the fare |
| `DRIVER_ACCEPTED` | `BOOKED` | passenger | Booking confirmed |
| `BOOKED` | `DRIVER_ARRIVING` | driver | Driver is coming |
| `DRIVER_ARRIVING` | `DRIVER_ARRIVED` | driver | Driver has arrived |
| `DRIVER_ARRIVED` | `TRIP_STARTED` | driver with passenger's code | Trip started |
| `TRIP_STARTED` | `COMPLETED` | driver | Trip completed |
| `MATCHING`, `DRIVER_ACCEPTED` | `EXPIRED` | system | No driver confirmed |
| before `TRIP_STARTED` | `CANCELLED` | passenger, driver, admin (reason required) | Cancelled |
| `DRIVER_ARRIVING` | `DRIVER_NO_SHOW` | passenger reports, admin confirms | Driver did not come |
| `DRIVER_ARRIVED` | `PASSENGER_NO_SHOW` | driver after wait time | Pickup missed |
| `COMPLETED` | `DISPUTED` | passenger, driver | Under review |

A driver saying no changes only that offer (`REJECTED`). The search continues. `PAYMENT_FAILED` is added only with online payment. Any other change is refused by the server. Each change writes a `booking_events` row and sends a notification.

Matching: only drivers who are verified, unexpired, online, seen in the last few minutes (Ride Now), big enough and free. Order by route fit, then distance. Offer in small groups; first accept wins under a row lock. Offer time and search time are admin settings.

## 6. Server endpoints (`/v1`)

| Area | Endpoints |
|---|---|
| Account | `POST /auth/session`, `GET/PATCH/DELETE /me`, `/me/emergency-contacts`, `/me/family`, `/me/places`, `POST /me/consents`, `/me/devices` |
| Places | `GET /places?q=`, `GET /places/nearby`, `GET /routes` |
| Driver | `POST /driver/apply`, `/driver/vehicles`, `/driver/documents`, `PUT /driver/availability`, `/driver/areas`, `POST /driver/location`, `GET /driver/offers` |
| Offers | `POST /offers/{id}/accept`, `/reject` |
| Bookings | `POST /bookings`, `GET /bookings`, `GET /bookings/{id}`, `POST /bookings/{id}/confirm`, `/cancel`, `/arriving`, `/arrived`, `/start`, `/complete`, `/no-show`, `/reschedule`, `/rating`, `/share`, `/payment-received` |
| Trips | `POST/GET/PATCH /trips`, `POST /trips/{id}/seats`, `GET /trips/{id}/passengers` |
| Help | `POST /complaints`, `POST /incidents` |
| Admin | `/admin/users`, `drivers`, `documents/{id}/approve|reject`, `places`, `routes`, `bookings`, `complaints`, `incidents`, `unions`, `coordinators`, `settings`, `reports`, `audit` |

Errors return a stable code. The app turns it into plain words:

| Situation | What the user reads |
|---|---|
| No internet | No network. Your request was not sent. Try again. |
| Sent, reply lost | Checking your booking… (then read it from the server) |
| No driver | No vehicle confirmed. Schedule for later or call us. |
| Seat just taken | Those seats were just booked. Choose again. |
| Anything else | This did not work. Try again or call support. |

Poor network: keep typed forms, show "Last updated 10:42", never queue a booking to send silently later.

## 7. Screen work

Every screen needs: real data, loading, empty, failed with retry, disabled button while sending, and large touch targets. Where a name here differs from Stitch, Stitch wins. Phase numbers are in Section 8.

### Passenger: sign in (Phase 2)
1 Splash: check saved login and go to Home or Welcome.
2 Welcome: Continue.
3 Language: save choice.
4 Phone: check 10 digits, request code.
5 OTP: verify, resend timer, wrong-code message.
6 Permissions: ask location and notifications; refusal still allows manual pickup.
7 Profile: name required.
8 Home village: search places.
9 Current location: phone position, editable.
10 Emergency contact: validate number.
11 Terms and privacy: save version accepted.
12 Done: open Home.

### Passenger: home and search (Phase 4)
13 Home: three booking choices, active booking card from server, recent and saved.
14 Pickup: place search or map.
15 Destination: search verified places in Hindi or English.
16 Map pin: pick point and add landmark.
17 Saved places: add, edit, delete.
18 Recent places.
19 Results.
20 No vehicles: offer schedule or call.
21 No network: retry.
22 Searching.

### Passenger: Ride Now (Phase 5)
23 Request: pickup and drop must differ.
24 Passengers: at least 1.
25 Vehicle type: from server list.
26 Luggage: none, small, large.
27 Fare: shows the accepting driver's fare; Confirm or Decline.
28 Looking for driver: live status, time left, Cancel.
29 Driver replied.
30 Confirmation: only when status is BOOKED.
31 Driver profile: real name, photo, vehicle number, rating count.
32 Driver coming: last known position with its time, Call.
33 Pickup code: passenger reads it to the driver.
34 Trip: status and Share.
35 Share: private expiring link for family.
36 Emergency: call 112 and emergency contact, record incident. Never claim help is coming.
37 Completed.
38 Rate: once per trip.
39 Receipt: fare, method, paid only if driver confirmed.
40 Cancelled: who and why.

### Passenger: Schedule a Ride (Phase 6)
41 Date: future only.
42 Time or window.
43 One way or round trip (return is a linked booking).
44 Vehicle.
45 Search.
46 Available departures: only real published trips.
47 Waiting for driver: clearly marked not confirmed.
48 Confirmed.
49 Details.
50 Reminder: push before departure, asks driver to reconfirm.
51 Reschedule: needs driver acceptance again.
52 Cancel: show policy, ask reason.

### Passenger: Shared Seat (Phase 8, switched off until approved)
53 Route search.
54 Date.
55 Departures with seats left.
56 Details: driver, vehicle, cutoff, cancel rule.
57 Stops.
58 Seat count within seats left.
59 Passenger names and phones.
60 Fare: seats × seat fare.
61 Pending.
62 Confirmed.
63 Boarding point.
64 Trip status.

### Passenger: account (Phase 7)
65 My Bookings.
66 Upcoming.
67 Past.
68 Cancelled.
69 Book for family.
70 Family details: traveller gets the call, you get updates.
71 Saved places.
72 Notifications.
73 Help: call button works offline.
74 Complaint: booking, type, text.
75 My ratings.
76 Payments.
77 Profile.
78 Edit.
79 Language.
80 Privacy.
81 Delete account: confirm with OTP; refuse while a booking is active.

### Driver: sign in and checks (Phases 2 and 3)
82 Welcome. 83 Login. 84 OTP. (Phase 2)
85 Details. 86 Licence. 87 Vehicle. 88 RC. 89 Insurance. 90 Permit and fitness. Each upload: photo or PDF, size limit, number, expiry date, upload progress.
91 Pending: cannot go online.
92 Rejected: reason and re-upload.
116 Expiry: warnings at 30, 7 and 1 days; expired means offline.
118 Profile. (Phase 3)

### Driver: work
93 Home: today's real jobs.
94 Online switch: blocked unless verified.
95 Service area.
96 Routes. (Phase 4)
97 Incoming request with countdown and sound.
98 Details.
99 Accept or reject.
100 Enter fare and confirm.
101 Active booking.
102 Pickup: call, Arrived.
103 Enter passenger's code: limited attempts.
104 Navigate: open the phone's map app.
105 Trip: location shared only during a trip.
106 Complete and mark money received. (Phase 5)
109 Publish journey: future time, seats within vehicle, fare, cutoff.
110 Manage journeys: cancelling notifies everyone. (Phase 6)
111 Seats. 112 Booking list. 113 Passenger list. (Phase 8)
107 Earnings: only completed, paid trips.
108 Settlements: hide until commission is charged.
114 History. 115 Ratings. 117 Support. 119 Settings. (Phase 7)

### Web (admin)
120 Login, admins only, with second factor (2).
121 Overview with real counts, 125 Drivers, 126 Verification: view file, approve or reject with reason, 127 Vehicles, 142 Audit log, 143 Roles (3).
128 Routes, 129 Villages and pickup points, both editable with "verified on ground" flag (4).
123 Live bookings, 132 Booking detail with full history (5).
130 Scheduled trips (6).
124 Users, 133 Cancellations, 134 Refunds and payments (record only), 135 Complaints, 136 Safety incidents (7).
131 Seats (8).
137 Unions, 138 Coordinators (9).
122 Booking analytics, 139 Fare limits, 140 Notifications, 141 Platform reports, 144 Settings (10).

### Union (Phase 9, only if a real union agrees to use it)
145 Login. 146 Overview. 147 Drivers. 148 Vehicles. 149 Check status. 150 Publish schedule. 151 Manage. 152 Seats. 153 Bookings. 154 Driver reports. 155 Booking and money reports. A union sees only its own data.

### Coordinator (Phase 9; design these in Stitch first)
C1 Find or add caller by phone, record consent.
C2 Book for caller.
C3 Follow up and call driver.
C4 Report a route or driver issue.
C5 Daily list.
Every action is logged as "booked by coordinator". The pickup code is given to the caller by phone.

## 8. Phases, steps and prompts

### Phase 0: read the design
Steps: connect Stitch, pull screens, compare with Section 7.
You test: open five screens and compare names and colours. Fix missing screens in Stitch.

### Phase 1: foundation
Steps: folders, Docker database, server, two apps, web, theme, translations, checks.
You test: everything starts; both apps open on your phone; stopping the server shows a failure, not data.

### Phase 2: login and profile (screens 1–12, 82–84, 120)
You test: log in with a Firebase test number; reinstall and your profile returns; wrong code is refused.

### Phase 3: driver checks (85–92, 116, 118, 121, 125–127, 142, 143)
You test: upload on the phone, reject once, approve, set a past expiry and see the driver go offline.

### Phase 4: places and home (13–22, 93–96, 128, 129)
You test: add 10 real places you know; search them; map pins are correct.

### Phase 5: Ride Now (23–40, 97–106, 123, 132)
Steps in order: create booking, offers, accept and fare, confirm, arrive, code, complete, rating, share and emergency.
You test: full ride on two phones outdoors; turn data off during Book; no driver online shows screen 20.

### Phase 6: Schedule a Ride (41–52, 109, 110, 130)
You test: book for tomorrow, let one expire, cancel one, confirm one and receive the reminder.

### Phase 7: account and help (65–81, 107, 108, 114, 115, 117, 119, 124, 133–136)
You test: book for a second phone number; file a complaint and close it from admin.

### Phase 8: Shared Seat (53–64, 111–113, 131)
You test: run with the setting on in your test system only.

### Phase 9: coordinator and union (137, 138, 145–155, C1–C5)
You test: book for a person with a basic phone, start to finish.

### Phase 10: reports and settings (122, 139–141, 144)
You test: match three report numbers by counting bookings yourself.

### Phase 11: release
You test: restore a backup; run Section 10.

First real pilot: after Phases 0–5 and 7, with a few verified drivers on one route group, once the launch gates pass. On free services, only the people on Firebase's 10 test numbers can log in; the Section 10 group of 9 fits. Wider use needs real SMS.

## 9. Check prompt (after every phase)
Audit this phase against `docs/PRD.md` and `AGENTS.md`.
1. Search the code for mock, dummy, sample, fake, hardcoded, setTimeout used as a
   network delay, empty catch blocks and success messages not driven by a server
   response. Show every hit.
2. Stop the server and the network and show what each new screen does.
3. List each screen number as Working, Partly or Missing, with proof
   (test name or steps I can repeat).
4. Compare each screen with Stitch and list differences.
Fix the problems, then run all tests again and show the output.

## 10. Real user test (before launch)
Use real people: 5 passengers (include an elderly one), 3 verified drivers, 1 coordinator, in the pilot villages.

| Try | Passes when |
|---|---|
| Ride now with a driver available | Both phones show the same status at each step |
| No driver online | Clear message and a way forward |
| Book for tomorrow | Driver actually comes |
| Weak or lost network | No double booking, no false confirmation |
| Driver does not come | Passenger can report; admin sees it |
| Passenger misses pickup | Driver can record it after the wait |
| Elderly person by phone | Coordinator completes the booking |
| Hindi user | Completes a booking without help |

Track: requests, confirmed, completed, no driver found, cancellations by side, no-shows and complaints. Widen the area only when most requests end in a completed ride and every safety complaint is closed.
