# RollCall business rules

- The MCP server acts as a **coordinator**. It only sees its own programmes and their lessons.
  Anything else returns **403** or **404**.
- A lesson needs `title`, `starts_at` and `ends_at`; `ends_at` must be later than `starts_at`.
- Times are ISO 8601. A time without an offset is Europe/Ljubljana local time. Responses show times with an offset.
- Lecturers are assigned in the app, not through this server.

## Error codes

| Code | Meaning                                                  |
| ---- | -------------------------------------------------------- |
| 400  | invalid input; the message names the field               |
| 401  | login failed; check ROLLCALL_EMAIL / ROLLCALL_PASSWORD   |
| 403  | the agent account is not allowed to do this              |
| 404  | the object does not exist or is not visible to the agent |
