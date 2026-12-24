# AGENTS.md

Read `docs/PRD.md` before every task. Work only on the phase I name.

## TRUTH RULES
- No mock, sample, hard-coded or seeded business data in app or server code:
  no fake drivers, vehicles, fares, routes, times, ratings or bookings.
- Never show success unless the server saved the change and returned it.
- No fallback data in catch blocks. A failed request shows a failure and a retry.
- No optimistic "Booked" or "Paid". Show the status the server returns.
- No TODO buttons. If a feature is not built, hide its entry point.
- Test fixtures are allowed only inside `tests/` with a separate test database.
- If a key, rule or fact is missing, stop and ask me. Do not invent it.

## UI RULES
- Stitch screens are the source for layout, colours, type, spacing and wording.
  Read them through the Stitch MCP. Do not redesign.
- Use the same labels as Stitch: Ride Now, Schedule a Ride, Shared Seat, My Bookings.
- Never show users technical words: API, server, backend, database, sync,
  payload, token, null, error codes, AI.
- All text lives in translation files (English and Hindi).

## ENGINEERING RULES
- Server decides status, price and permission. The app only asks.
- Money is stored in paise as integers. Times stored in UTC, shown in IST.
- Every create or confirm request carries an `Idempotency-Key`.
- Secrets only in `.env` files that are git-ignored.
- Use free services only. Ask me before adding anything that needs a card or a paid plan.
- After each task: run tests, type check and lint, then show me the real output.
  Do not say "done" without it.
