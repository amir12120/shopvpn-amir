# HANDOFF — shared task board

Both agents (CodeGPT and freebuff) read and update this file. One line per task.

Status values: `todo` · `claimed:<agent>` · `done` · `blocked:<reason>`

| # | Task | Status | Owner | Notes |
| - | ---- | ------ | ----- | ----- |
| 1 | Uncommitted working-tree changes in `Shopvpn` (49 entries) | `done` | — | Reviewed and released as 4.38.0 (`v4.38.0`); `git status` is clean. |
| 2 | Migrate agent workspace from `E:\codegpt` to `e:\Z\new shop\Shopvpn` | `done` | CodeGPT | Files copied to `E:\Z\_backup_codegpt_workspace`; CodeGPT workspace key in its DB now points only at this repo. |
| 3 | Add an on/off switch for the reseller (نمایندگی) section in the Telegram admin panel | `done` | freebuff | Toggle lives in admin → نمایندگی‌ها; hides user-facing reseller buttons and blocks their handlers when off. Changes are in the working tree (not committed). Tests: 132 passed, ruff/i18n clean. |

| 4 | PAYG button in config purchase raised `AttributeError: sqlite3.Row has no .get` (`payg._account_rate`) | `done` | freebuff | Row normalised to a dict in `payg._account_rate`; regression test in `tests/test_payg_metering.py`; released as 4.40.0 (`v4.40.0`). |
| 5 | Rebrand the shop as MY-VPN with the owner's logo on bot/web store/miniapp/admin panel, add purchase music (per-user setting, 3 built-in tracks + off, sent as an audio message at checkout start), and review/fix bugs | `done` | freebuff | Brand assets in `assets/brand`, `assets/music`; new `purchase_music.py`, `bot_profile` photo apply; `text_scanner` per-file cache; i18n coverage restored; stale tests fixed (`tests/test_merge_integrity.py`, `tests/test_sp_cli.py`, `tests/test_wui_send_zip.py`); committed in `e56c6dc`. |
| 6 | Remove the purchase music feature (Telegram bots cannot autoplay audio) | `done` | freebuff | Deleted `purchase_music.py` and `assets/music`; removed the music button, handlers, checkout hooks, DB column/migration, user helpers and i18n strings. Released as 4.53.0 (`v4.53.0`). |
| 7 | Deleted configs (soft-deleted by «حذف کانفیگ‌های بدون پنل», expiry cleanup, or hard-deleted by user/admin) still show in the support service picker, invoices, churn links, AI tool lookups and saved support/ticket refs | `done` | freebuff | Filtered deleted custom configs and hidden bank configs in support service lists, invoice items, subscription links, `get_custom_config_owned`, miniapp orders and admin user filters; deleted configs clear their support/ticket service refs (and startup cleanup handles old rows). Tests added in `tests/test_config_audit.py` and `tests/test_tickets_chat.py`; committed in `531a14f`. Released as 4.54.0 (`v4.54.0`). |
| 8 | Sync upstream 10.8.0 into the fork per `SYNC_UPSTREAM.md` and release a new version | `done` | freebuff | Ported upstream 10.8.0 Python + source JS: custom reseller tiers (`create_reseller_tier`/`delete_reseller_tier`, new tier flags), membership ops (`db/membership_ops.py`, `/api/membership-ops*`, bot renewal), bulk username templates (`bulk_naming.py`), reseller finalizer (`reseller_finalize.py`), W-UI QR independent of ZIP (`delivery_file_targets`, `wui_service_links`), hybrid supply model. Rejected donation files, `.github/workflows/donate*`, `VERSION`, `update.json`, READMEs, `NOTICE`, `admin_panel/static/built/*`. New tests moved into `tests/`, integrity pins + CI imports + 23 English i18n entries. Released as 4.55.0 (`v4.55.0`). |

## Rules

- Claim a row (`claimed:codegpt` / `claimed:freebuff`) **before** editing files.
- If you finish, set `done` and add the commit SHA in Notes.
- If you touch files another agent has claimed, stop and coordinate via this file.
- Never leave a row `claimed:` for more than one working session without a note.
