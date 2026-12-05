Status: clean

## Sécurité
- [minor] [cost] `src/qltur_g/api.py:183-185` (`ouvrir`, called by `GET /api/rooms/{code}`): every poll takes `BEGIN IMMEDIATE`, even when nothing needs to be written. Reviews 02-1 and 02-2 already reported this, and it is still not fixed. On a single SQLite database, write contention grows with the number of players. Fix: read without the lock, and take the lock only when `avancer` changes the state or the generation timed out.
- [minor] [cost] `src/qltur_g/api.py:205-208` (`POST /start`): the code catches only `EchecGeneration`. Any other exception from the generator returns a 500 and leaves the room in `generation` until the 90 s timeout. Reviews 02-1 and 02-2 already reported this. Fix: catch every exception, send the room back to `attente`, and show the same generic message. This matters as soon as ticket 04 adds the Haiku generator.
- [minor] [hardening] `src/qltur_g/api.py:163-165` (`POST /api/rooms`, C19): the cap of 500 live rooms is global, and empty rooms are deleted. About 500 anonymous requests can therefore keep the cap full for 24 h. Every new room then gets a 503. This is not cost, because creating a room does not call Haiku. The section « Risques acceptés » does not mention this case. Fix: a rate limit per IP in Caddy (a `tooling` ticket), or record it as an accepted risk.

**Open questions:**
1. Should the two `cost` minors carried over from 02-1 be fixed in ticket 04? Recommendation: yes. Add them to the notes of ticket 04, because the real generator raises SDK exceptions and makes the generic catch necessary.
2. C19 lets anyone fill the room cap for 24 h. Recommendation: add this case to « Risques acceptés » in `/Users/yanismohamed/dev/qltur-g/docs/features/qltur-g/architecture.md`, and plan a rate limit per IP in Caddy as a separate `tooling` ticket.
