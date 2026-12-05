Status: clean

## Sécurité
- [minor] [cost] /Users/yanismohamed/dev/qltur-g/src/qltur_g/store.py:147 (`reserver_generation`), entry point `POST /api/rooms/{code}/start`: anyone, without an account, can use up the whole daily cap (default 200). About 10 rooms × `room_cap` 20 is enough. Haiku is then closed to all players until midnight UTC. Cost stays bounded by the cap, so there is no budget risk. But this denial for other players is not in the « Risques acceptés » of /Users/yanismohamed/dev/qltur-g/docs/features/qltur-g/architecture.md. Fix: add this to the accepted risks, or add a per-IP limit in Caddy (a `tooling` ticket).

**Open questions:**
1. Should the architecture accept in writing that the daily cap can be used up by anyone (a denial for the day, at bounded cost)? Recommendation: yes. Add one line to « Risques acceptés » at integration, next to the existing line about no per-IP limit.
