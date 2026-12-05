# Sync this fork with upstream (Shopvpn)

This file is the authoritative, reusable procedure for pulling new upstream work
into this fork **without breaking anything we changed ourselves**.

- fork: `https://github.com/amir12120/shopvpn-amir` (branch `main`)
- upstream: `https://github.com/mehdirafatpanah/Shopvpn`

## How to use this file

Give your coding agent (Freebuff, Codex, Cursor, Claude Code, ...) this one line:

> Read `SYNC_UPSTREAM.md` in the repo root and execute every step in it exactly.
> Start with Step 1 and show me the classification report; wait for my approval
> before merging anything.

Persian equivalent, if you prefer:

> فایل `SYNC_UPSTREAM.md` در ریشه‌ی ریپو را کامل بخوان و دقیقاً طبق همان اجرا کن؛
> اول گزارش مرحله‌ی ۱ را بده و قبل از merge منتظر تأیید من بمان.

The agent must read the whole file before touching anything. Everything below is
binding: if a step cannot be completed safely, the agent reports it instead of
guessing.

---

## 0. Environment and hard rules

- Repo root on this machine: `E:\Z\new shop\Shopvpn`, branch `main`.
- Helper Python: `PY="/e/Z/new shop/TEMp/shopvpn-venv/Scripts/python.exe"`.
  Prefix every Python/test command with `PYTHONUTF8=1`, otherwise Persian output
  crashes with a cp1252 error.
- Shell is Git Bash on Windows: bash syntax everywhere, never cmd.exe.
- `core.autocrlf=true`: the working tree is CRLF, repo blobs are LF. Never
  "fix" line endings and never include a line-ending-only diff.
- **Never execute `install.sh`, `manage.sh`, `update.sh`, `cleanup.sh`,
  `preflight.sh`, `setup_local_translation.sh`, or anything that touches
  systemd, apt, pip installs, or a live server.** Verify statically and with the
  test suite only.
- If `git status` is not clean at the start, stop and report. Never discard,
  stash, or overwrite changes you did not make.
- This is a released, user-installed product (v4.17.0+) running on Ubuntu 22.04
  with systemd, Argos offline translation and SQLite. A broken merge ships real
  damage to real servers. Be conservative and evidence-driven.
- The repository is **standalone** now (not a GitHub fork). There is no automatic
  upstream merge and no "behind" badge; compare content, not the fork counter.

## 1. Investigate BEFORE changing anything

0. Make sure the upstream remote exists. `bash check_upstream.sh` adds or
   updates it, fetches the source, and prints a read-only comparison; use the
   commands below when you need the raw diff.
1. `git fetch upstream main` (or `bash check_upstream.sh`)
2. `git log --oneline HEAD..upstream/main`
3. `git diff --stat HEAD...upstream/main`
4. Read the real upstream diffs for Python changes: `git diff HEAD...upstream/main -- '*.py'`
5. Write a short report classifying each upstream commit as one of:
   - `NEW PYTHON FEATURE`
   - `PYTHON BUGFIX`
   - `INSTALL / SCRIPT CHANGE` (reject)
   - `DOCS` (reject unless it documents a feature we take)
   - `CI` (reject)
6. State, before merging, which category you take and which you reject.
   Do not start the merge before presenting this plan.
7. If anything is ambiguous or destructive, ask. Do not improvise.

## 2. Protected files — the fork side ALWAYS wins

Upstream re-uploads its own older shell files on every merge. These never change:

- `install.sh`, `manage.sh`, `update.sh`, `preflight.sh`, `cleanup.sh`,
  `setup_local_translation.sh`, `check_upstream.sh`
  → **the install/update flow is never modified**
- everything under `.github/`
- everything under `tests/`
- `VERSION`
- `README.md`, `README.fa.md`, `INSTALL.md`, `INSTALL.fa.md`
  (ru/zh readmes are deliberately absent; this project is fa/en only)
- `i18n_extra.py`, and `i18n.py` where it declares
  `SUPPORTED_LANGUAGES = ("fa", "en")` — never add a third language

Also: do not import upstream's donation / crypto-wallet lines.

## 3. Merge procedure

- `git merge --no-commit --no-ff upstream/main`
- Resolve conflicts deterministically in favour of the fork:
  `git checkout --ours install.sh manage.sh update.sh preflight.sh cleanup.sh setup_local_translation.sh check_upstream.sh VERSION README.md README.fa.md INSTALL.md INSTALL.fa.md i18n_extra.py`
  and restore `.github/` and `tests/` wholesale to the fork side.
- Accept upstream only for new/modified Python code (features, bug fixes).
- If upstream **deleted** a file the fork needs, do not delete it. Keep it and
  report the deletion.
- A new third-party dependency from upstream: add it to `requirements.txt`
  keeping the lean flags (`--no-cache-dir`, CPU torch index when relevant), and
  add an import assertion for it to the CI job's
  "Runtime project-module import (merged upstream features)" step. If the local
  venv cannot import it (for example `aiohttp` is missing locally), say so and
  let CI prove it instead of claiming success.
- No cosmetic reformatting, no import reordering, no "while I was here" edits.
  Keep every diff minimal and reviewable.

## 4. Pin new features in the integrity test

- Update `tests/test_merge_integrity.py`: append every newly added upstream
  module to `UPSTREAM_FEATURE_MODULES` and add **real wiring** assertions — the
  module must be imported and actually reachable from a handler / menu / DB
  path. File existence alone is not enough.
- If a new module is wired through a dispatcher or registry, find that edge and
  assert it too.

## 5. Fork improvements that MUST survive every merge

Verify each of these still holds after merging. They are already pinned in the
test suite; if one fails, fix the merge — never the test.

- `force_join.py`, `config_delivery.py`, `handlers_admin.py`: line 1 is
  `# -*- coding: utf-8 -*-`, with `from i18n import tr` **below** the docstring.
- `handlers_admin.py` contains `call.bot.send_message(uid, notification)`.
- `handlers_user.py` contains at least two `call.bot, db,` occurrences.
- `keyboards.py` contains exactly one `def blupal_settings_kb(`.
- `admin_panel/server.py` imports `is_language_enabled`.
- The `language_selected` migration exists.
- `setup_local_translation.sh` installs Argos models **as the service account**:
  `SERVICE_USER` resolved via `systemctl show -p User --value "$SERVICE_NAME"`
  plus `getent passwd`; `as_service_user` sets `HOME=$SERVICE_HOME` and unsets
  `XDG_DATA_HOME` / `XDG_CACHE_HOME` / `XDG_CONFIG_HOME`; the LibreTranslate
  unit sets `Environment=HOME=$SERVICE_HOME`. This is the fix that stopped
  `/root` from filling up with a duplicate copy of every model.
- `cleanup.sh` sweeps pip + Argos download caches for **all** relevant homes
  (caller, service account, `/root`) using `while IFS= read -r h` — a plain
  `for h in $LIST` breaks on paths containing spaces; it also removes stale
  `/tmp/{restore_,restore_full_,xui_restore_,qr_bg_,image_,media_}*` dirs and
  vacuums the journal with `journalctl --vacuum-size=` (`SHOPVPN_JOURNAL_MAX`,
  default 200M).
- `manage.sh` has `wait_for_service_ready()` / `restart_service_and_wait()`
  (three consecutive `systemctl is-active` polls, 30 s budget, prints journal
  lines on failure) and `update_bot()` runs in this order:
  fetch → pip → translation → cleanup.sh → restart-and-wait. A failed
  translation step is a warning (`warned=1`), never `failed=1`; "Bot did not
  start" is printed only when the unit is actually inactive.
- `setup_local_translation.sh` must keep `set -uo pipefail` (not `-e`) and read
  `SHOPVPN_TRANSLATION_LANGS` with `sed ... || true`, then write the key before
  any download. This is the fix for the silent `✗ translation` failure.
- `install.sh` writes the journald drop-in
  (`/etc/systemd/journald.conf.d/shopvpn-disk.conf`, `SystemMaxUse`,
  `SystemKeepFree=1G`, opt out with `SHOPVPN_SKIP_JOURNAL_LIMIT=1`) and has the
  `BOT_READY` readiness loop.

## 6. Quality gates — ALL must pass, never work around one

- `PYTHONUTF8=1 "$PY" -m pytest tests -q` (baseline: 140+ passed)
- `PYTHONUTF8=1 "$PY" -m ruff check --select F821,F811,E9 .`
  (ruff ships in the helper venv; a bare `ruff` may be "command not found")
- `bash -n` on every `*.sh`, plus a scan for the shell-glue bug class:
  `grep -nE '^(fi|done|esac|else)[A-Za-z_"]' *.sh` must return nothing.
- `"$PY" -m compileall -q .`
- `"$PY" check_i18n_coverage.py` must **exit 0**. Every new uncovered Persian
  string needs an English entry in `i18n_extra.EXTRA_PHRASES` (write ZWNJ as
  `\u200c`). Never "fix" this by weakening the checker.
- The workflow YAML must still parse.
- Known traps to re-check after every merge: a doubled backslash, or a size
  regex that requires a trailing `B`, makes the journal-size parse print `-`.
- Never delete, skip, or weaken a test to get green. If a gate cannot run in
  this environment, report it as NOT RUN instead of claiming success.

## 7. Release

1. Bump `VERSION` (e.g. 4.9.1 → 4.10.0). The file is CRLF in the working copy —
   preserve that.
2. Commit message in English that explains **why** (which upstream commits and
   which features), not a restatement of the diff.
3. `git tag -a v<VERSION> -m "..."` and `git push origin main --tags`.
   Pushes sometimes do not land on the first attempt: retry with
   `timeout 200 git -c http.version=HTTP/1.1 push origin main`, then **prove** it
   landed via `git fetch origin main -q` and comparing `git rev-parse HEAD` with
   `git rev-parse origin/main`.
4. Create the GitHub release for that tag via the REST API. Use the workspace
   token source described in `AGENTS.md`; never paste a token into the repo or
   a release body.
5. Wait for CI: `Deploy Smoke Test` and `Cleanup Caches` must be green. Poll in
   short calls; a long poll can exceed the command timeout. If red, fix the
   cause, never suppress it.
6. Final check: `git status` clean, `VERSION` correct, and a fresh
   `git diff --stat HEAD upstream/main` contains only the documented exclusions
   (install/scripts, ru/zh docs, root upload duplicates, and upstream's
   zero-width watermark lines). Because this is a standalone repo,
   `HEAD..upstream/main == 0` is **not** the goal and must not be used as a
   success test.

## 8. Final report (short, factual)

- Which upstream commits/features came in, and what each one does.
- Which upstream changes were REJECTED and why.
- What was added to the tests and CI.
- Result of each quality gate, plus the CI run number/URL.
- Tag, release link, and the list of upstream changes still excluded.
- Anything you could NOT do, stated plainly. Never invent success, never hide a
  failing check.

## 9. Sync log

| Date | Fork version | Ported | Rejected and why |
|---|---|---|---|
| 2026-10-30 | 4.19.0 | Storefront network map (`web_store/static/assets/network-map.*`) and its server-side `/api/web/world-map` cache. It is a static, clearly-labelled illustrative map with no CDN call and no new Python dependency. | The 41 new upstream uploads are mostly zero-width watermark noise; upstream also removed the reseller-section switch, web-store branding fields, the SSH node install package and node creation, and regressed the SSH username digit guard. Root `catalog.py`/`users.py`/`system.py`/`orders.py` are unimported upload duplicates with package-relative imports. Russian/Chinese READMEs violate the fa/en-only policy. None of those were copied. |
| 2026-10-31 | 4.21.0 | Multi-target extra panels/nodes (`multi_target`, `db/multi_target`), SSH hosts/URI/service, SSH admin wiring, quota/renewal/dedicated-sub/provider deltas, web-store/miniapp/admin panel Python+JS. Restored fork SSH install-package + web-store preview URL + renderSSHInstall. | Upstream VERSION 7.5.0; deploy SSH/OVPN/WG agent scripts and systemd units; root `test_*.py`; install.sh family; donation; ru/zh. |
| 2026-11-04 | 4.22.0 | Product targets per product (`product_targets`, db/orders/catalog/admin+direct provisioning), one source of panel capabilities (`panel_capabilities` + startup repair so old products match real panel support), config healing on subscription fetch (`panel_resync` + `quota_reconciler` stale_grace), per-product full-renewal rules (`renewal_rules` in bot/web/miniapp), extra-settings editor inside the bot (`admin_extra_settings`) and desktop QR-background upload, release link in the update message, plus `check_settings_sync.py` with its baseline/tests. Two upstream bugs fixed instead of suppressed: undefined `logger` in `miniapp/server.py`, duplicate local imports in `admin_panel/server.py`. | Upstream VERSION 7.9.0; `release.sh` (re-added upstream with `git push -f`); `deploy/` SSH-agent and OVPN auth scripts (fork keeps its lean install flow); ru/zh READMEs and the re-added `README.ru.md`/`README.zh.md` (fa/en only); `test_multi_target.py` (deleted in the fork on purpose); empty commit 10dca66; donation/crypto-wallet lines. |
| 2026-11-05 | 4.23.0 | W-UI panel type (`panel_providers/wui_provider.py`, registered in PROVIDERS/TEMPLATE_BASED/TOKEN_ONLY with its secret and template prompts); cross-panel user migration (`panel_migration.py`, `db/panel_migration.py`, `admin_panel_migration.py`, wired in `handlers_admin.py` and `db/__init__.py`); several manual card-to-card cards with weighted shares (`payment_cards` and `payment_card_assignments` schema, `db/payments.py`, receipt matching in `db/orders.py`, bot editor in `states.py`/`keyboards.py`/`handlers_admin.py`, card API in the mini app); W-UI dedicated-sub files and OpenConnect/L2TP/PPTP/IKEv2 logins (`dedicated_sub.py`, `sub_server/server.py`, `sub_server/sub_page.html`, CSP connect-src narrowed to 'self'); web settings navigation groups/sub-tabs/search (`admin_panel/static/*`); Aban Gateway availability diagnostics. Bugfixes: auto-provision products are no longer tied to config-bank stock (bot + mini app), referral level 2/3 commission is now actually paid (`db/system.py`, `db/users.py`), an empty welcome text no longer crashes /start, and receipts match the new card numbers. | Upstream VERSION 8.8.0; all four READMEs (fa/en only, ru/zh stay deleted); upstream's Persian AUDIT_AND_SALES_SETUP note; the re-added 9k-line root `app.js` upload duplicate (deleted here too); root `test_dedicated_sub.py` (moved to `tests/` so CI runs it); the zero-width watermark comment line injected into `panel_providers/__init__.py`. |
| 2026-11-05 | 4.23.1 | CI fix only: the smoke job now installs `python-dotenv`, `aiohttp` and `cryptography`, because `tests/test_dedicated_sub.py` imports `config` and `panel_providers`. No product code changed; the 4.23.0 sync-log rows were added in this same commit. | Nothing new; the 4.23.0 exclusions still apply. |
| 2026-11-07 | 4.24.0 | Per-panel account naming (`account_naming.py`); smart buy guide (`buy_guide.py`); card-to-card UI (`card_payment_ui.py`); admin links menu (`admin_links.py`); unlimited forced-join channels (`force_join_channels.py`); related db/admin-panel/miniapp/web-store wiring and dedicated-sub HTML/client-reply hardening. Copied `admin_panel/static/settings_schema.py` onto root `settings_schema.py` for parity. | Upstream VERSION 8.8.6/8.9.2; deletion of AUDIT_AND_SALES_SETUP.fa.md (file was already absent on the fork); install.sh family; ru/zh; donation. |
| 2026-11-10 | 4.25.0 | Hourly system cron (`cron_checks.py`, wired in `bot_manager.py` and exposed as `/api/cron/status` + `/api/cron/run`); signup config gift (`welcome_gift.py`, `welcome_gift_queue` table with its DB methods, admin editor and the user `welcome_gift_claim` button); configurable emojis (`emoji_prefs.py` + admin emoji menu + per-category/product/test-plan emoji); Stealth VLESS panel type (`panel_providers/stealth_provider.py`, registered in PROVIDERS/TOKEN_ONLY/NO_SETUP with its secret prompt) with its standalone node installer and agent (`deploy/install-shopvpn-stealth.py`, `deploy/shopvpn-stealth-agent.py`); the web DB manager (tables, schema, WAL backup, SELECT-only console, masked columns, row edit/delete with pre-change backup, `_shopvpn_db_audit`, CSV/JSON export, JSON import, VACUUM, owner-only) plus `docs/database-manager.md`; sectioned admin hub with settings search (`ADMIN_HUB_SECTIONS`, `resolve_admin_category`, `admin_hub_text`, `admin_search_results`, `adm_hub:` / `adm_search`); broadcast section (single user, forward-all, targeting by service state, channel post, status/cancel, `/pin` + `/unpin`); per-config management (search, add/reduce volume and days, delete, dedicated-sub token); per-user test cap (`test_max_per_user`, `get_effective_test_limit`, override); product list layout/order toggles; test plans now provision through `direct_panel_provision` (`plan_to_product`). Bugfixes taken: `ai_support.py` honours the per-user test cap, `_migrate_test_config_plans` column migration, gift/test configs excluded from real-service counts. Wrote the missing `stealth_auto_install.py` (upstream calls it from six places but never shipped it). Restored the fork's `# -*- coding: utf-8 -*-` line 1 and the single `blupal_settings_kb`. Added 94 literal + 27 template English translations so `check_i18n_coverage.py` exits 0. Pinned all new modules in `UPSTREAM_FEATURE_MODULES` with real wiring assertions. | Upstream VERSION 9.0.0; `README.ru.md` / `README.zh.md` (fa/en only); the zero-width watermark lines upstream injects into `handlers_admin.py`, `force_join.py`, `config_delivery.py` and `panel_providers/__init__.py`; the duplicate `blupal_settings_kb` definition; the `deploy/` OVPN/WG units and auth scripts (the fork keeps its lean install flow); `test_stealth_node.py` and root `test_*.py` upload duplicates; upstream's `Create Test` / `Delete docs/Test` noise commits. No donation/crypto-wallet lines were present in this batch. |
| 2026-11-11 | 4.26.0 | Phone-prefix verification (`phone_gate.py`, bot callback middleware, miniapp `/api/phone/*`, confirm-contact handler); saved user groups (`db/user_groups.py`, `/api/user-groups*` CRUD + member/action endpoints); subscriptions page (`db/subscriptions.py`, `/api/subscriptions`, SSH account action); auto banners (`DEFAULT_AUTO_BANNERS` + panel UI); stealth node settings endpoints with upstream's stealth auto-install/agent updates (fork `renderSSHInstall` kept); report-topic flood/sync fallback and order-approval group sync. | Upstream VERSION 9.1.0; install.sh family and deploy SSH/OVPN/WG scripts; ru/zh docs; `stealth_auto_install.py` merged to upstream's validated version. |
| 2026-11-12 | 4.27.0 | Upstream 9.3.0: PayG billing (`payg.py` with five tables, `/payg` and `adm_payg`), Telegram widgets (`widgets.py`, `widgets_pro.py`, `widget_html.py`, `widget_html_pro.py`), bot profile description/short-description (`bot_profile.py`), category description media (`category_media.py`), delivery extras (per-product delivery text/sticker, VPN files and panel accounts on delivery), `telegram_media.py` album copying, scheduled broadcast with media and audience targeting, smart subscription, payment-card photo/description, admin-panel built assets with `_built_manifest`, web-store 3D scene modes, per-thread read-only SQLite connections in `db/_base.py`, the stealth-agent `adu` port/parse fix, plus the matching English i18n entries and integrity assertions. | Upstream VERSION 9.3.0; `README.ru.md`/`README.zh.md` (fa/en only); install/update scripts (unchanged); `admin_panel/build_assets.sh` and `fetch_fonts.py` (dev-only tooling; the built output itself is kept); the dead `miniapp_button_style` settings field; donation/crypto-wallet lines. |
| 2026-11-14 | 4.28.0 | Upstream 9.4.0: custom glass-menu buttons (`custom_menu_buttons.py`, `db/custom_menu.py` with its table and menu-order keys), pricing formulas / accounting mode (`accounting.py` plus `/api/accounting/panel-costs`), ticket and live-chat upgrade (priority, service reference, search, reopen, per-department counts in `db/tickets.py`, bot handlers and mini-app routes), web-admin TOTP 2FA with idle session refresh (`admin_panel/security.py`, `web_admins.totp_*`), the web-panel assistant (`web_assistant.py` with `ai_admin` tool injection), PayG multi-target/multi-node billing and panel-cost quotes, mini-app home tiles and home icons (`home_tiles.py`, `/api/home/config`, icon upload), category photos stored as Telegram `file_id`, ticket/support sort settings, the five new upstream tests moved into `tests/`, English i18n entries for every new Persian string, and the matching integrity/CI wiring assertions. | Upstream VERSION 9.4.0; `update.sh` / `update_runner.sh` / `admin_panel/build_assets.sh` (the fork keeps its own install/update flow); upstream `i18n_extra.py` (translated here instead); donation/crypto-wallet lines. |
| 2026-11-15 | 4.34.0 | Upstream 9.6.0: hidden web-panel entry path (`web_entry_gate.py` + `admin_panel/entry_path_cli.py` + `/api/security/entry-path`), central slash-command registry (`bot_commands.py`: `set_my_commands` scopes for users/admins + `/commands`), accounting ledger (`accounting.py` tables/CRUD/summary/CSV behind `/api/accounting/ledger/*`), web-store customization and maintenance page (`web_store/customize.py`, `web_store/maintenance_page.py`, `gear_svg.py`) with order/invoice POSTs blocked while maintenance is on, raw Bot-API notifications from the standalone web panel (`admin_panel/telegram_notify.py`), per-product start mode (`start_on_first_use` on products + `ONHOLD_PANEL_TYPES`), simplified panel connect (no group/inbound at connect time; Marzban/PasarGuard tolerate a missing sample user), cleanup interval + one report-topic announcement, ticket priority and group-topic ticket buttons, mini-app themes/labels and bank-card name/photo. 70 literal + 12 template English i18n entries, wiring assertions in `tests/test_merge_integrity.py`, the six new upstream tests moved into `tests/`, and a shared light-environment aiogram stub for them. | Upstream VERSION 9.6.0; the zero-width watermark comment lines upstream injects into Python files; the six root-level `test_*.py` uploads (kept, but under `tests/`); upstream's edits to `tests/` and `VERSION`; install/update scripts (unchanged upstream this round). |
| 2026-11-16 | 4.35.0 | Upstream 9.7.0: Doctor DNS panel type (`panel_providers/doctordns_provider.py`, registered in PROVIDERS/TOKEN_ONLY with its API-key prompt), its dedicated-sub DNS/DoT/DoH section (`dedicated_sub.dns_for_page`, `build_page_data(dns=...)`, `sub_server._dns_bundle`/`_dns_page` + plain-text output, `sub_page.html` DNS block, WireGuard profiles in `delivery_extras`), the multi-panel dedicated-sub fix (`_mergeable_primary` so Clash/JSON clients also get every linked panel), PayG settlement-interval text (`payg.cycle_text`), renewal reminders with a renewal button + Markdown escaping, the LICENSE section-6 source offer (`source_offer.py`, `/source` in bot/mini app/web store), the new LICENSE 1.0 + LICENSE.fa.md + NOTICE, the mini-app pinball game (`miniapp/static/pinball.js`), the Glass Ops admin dashboard, and the four new upstream tests moved into `tests/`. Integrity test pins both new modules and their wiring. | Upstream VERSION 9.7.0; the four READMEs (fa/en only, ru/zh stay deleted); the zero-width watermark comment lines upstream injects into Python/CSS/JS files. |
| 2026-11-18 | 4.36.0 | Upstream 9.8.0: per-panel dedicated-sub switch (`panel_servers.dsub_enabled`, `dedicated_sub.panel_enabled`/`panels_dsub_off_message`, gating in payg, direct provisioning, the mini app and the web-panel product form); PayG minimum wallet balance (`payg_min_balance`) and admin-defined delivery text/photo (`payg_delivery_text`/`payg_delivery_photo`, `render_delivery_text`/`send_delivery_message`, web-panel upload/delete/preview); accounting-priced service add-ons (`accounting.suggest_service_addon`, used by the bot's volume increase and user-count upgrade); backups delivered to the report-group «backup» topic with a `backup_skip_admin_dm` toggle (keyboard + extra settings); Doctor DNS user count / device limit (`supports_user_limit`, `_apply_devices`, 1–10 devices, clear "update the panel" error on old panels); one-time Doctor DNS SSH bootstrap (`doctor_dns_ssh_setup.py`, scoped IP-restricted admin key only, `POST /api/panel-servers/doctordns/auto-setup`); runtime public URLs from settings (`miniapp_public_url` for keyboard/mini-app/gateway links) plus a web-panel «links & SSL» page (setChatMenuButton, certbot issue/renew); `dsub_base_url` is now editable from the mini app too, which keeps settings parity; three upstream tests moved into `tests/`, integrity pins + CI import assertions, and five English i18n entries. | Upstream VERSION 9.8.0 and `update.json` 9.8.0; `web_store/server.py` from commit 301d24a (byte-identical copy of `miniapp/server.py`; taking it would delete the 305-line web-store server and break the storefront); `UPDATE-NOTES-FA.md`; re-added `README.ru.md`/`README.zh.md` (fa/en only); the install/update scripts (untouched upstream this round); the doubled backslash in the new certbot output strings (`"\\n"` fixed to `"\n"`). |
| 2026-11-20 | 4.38.0 | Upstream 9.8.2 plus the 9.8.0 uploads that 4.36.0 left behind: full-reseller conversion (`db/resellers.convert_reseller_to_full`, `db/users.is_unrestricted_full`, `cb_admin_resbot_makefull*` + web-panel credential flow in `handlers_admin.py`, `resbot_makefull_confirm_kb`), per-bot userbot/leak sessions and state (`tenant_ctx.py`, `userbot_login.py` — in-bot api_id/api_hash/phone/code/2FA login, wired into `userbot.py`, `leak_scanner.py`, `leak_admin.py`), bulk provisioning from the web panel (`api_bulk_products` + `_bulk_run_job` in `admin_panel/server.py` and `app.js`), shared quota pool that starts on first use (`db/usage.quota_pool_first_use*`, `direct_panel_provision.pool_first_use`), SSH node UDPGW status/migration plus node uninstall and account deletion (`ssh_node_agent.py`, `ssh_providers.uninstall_node`, `ssh_service.start_node_upgrade`/`delete_node`, `deploy/install-shopvpn-ssh-agent.sh`), Doctor DNS SSH bootstrap 9.8.2 (`doctor_dns_ssh_setup._patch_panel_source`), command menus by role (`bot_commands`), the two new tests moved into `tests/`, integrity pins + English i18n entries. Fixed in what we took: upstream's `_udpgw_status` was a `@staticmethod` that still used `self` (F821) — kept as a normal method. | Upstream VERSION 9.8.2 and `update.json` 9.8.2; root `catalog.py`/`orders.py`/`system.py`/`users.py` upload duplicates (unimported, package-relative imports); `web_store/server.py` (byte-identical copy of `miniapp/server.py` that would delete the 305-line storefront server); the progressive/tiered PayG rate helpers (`get_rates`, `_progressive_cost`, `_panel_traffic_rates` — the fork bills one per-GB rate and nothing calls them); `release.sh`, `admin_panel/build_assets.sh`, `fetch_fonts.py`; `README.ru.md`/`README.zh.md`; install/update scripts; zero-width watermark lines; donation/crypto-wallet lines. |
| 2026-11-21 | 4.39.0 | Upstream 9.8.3: the SSH-node «connected but no ping» fix (`ssh_node_agent._firewall_ranges`/`_firewall_open_ranges`/`_nft_input_accept`/`_ensure_icmp_ping`/`_prefer_ipv4_resolution`/`_ensure_network_access`, re-applied at start-up and every 10th enforcement tick, `/v1/diagnose` plus `--diagnose --fix`; the default 20000-39999 range is no longer skipped as «already open»), panel-side reachability (`ssh_service.probe_ssh_endpoint`/`diagnose_node`, `reachable` on `create_account`, `GET /api/ssh/nodes/{id}/diagnose`, `refresh` on `start_node_upgrade`, web-panel refresh toggle), buyer-visible node accounts in «my services» (`handlers_user` list/detail/`mo_ssh_action:*`, mini app `GET /api/ssh-accounts` + `POST /api/ssh-accounts/{id}/action` + `renderNodeAccountDetail`), admin-defined PayG status text (`payg.render_status_text`, `PAYG_STATUS_TEXT_ACTIVE/INACTIVE_KEY`, web-panel editor), and the node self-check line in `deploy/install-shopvpn-ssh-agent.sh`. The new upstream test moved into `tests/` (with a `pwd` stub for Windows), 41 literal + 1 template English i18n entries, and a wiring test in `tests/test_merge_integrity.py`. Fixed in what we took: upstream's `_my_orders_item_text` referenced an undefined `user_tg_id` (3× F821) — the account row's own `user_id` is used instead. | Upstream VERSION 9.8.3 and `update.json` 9.8.3; `web_store/server.py` (upstream's 8.6k-line copy of `miniapp/server.py`, which would delete the fork's 261-line storefront); `.env.example` (upstream's 7-line Turnstile-only file would erase the fork's full template); `ssh_auto_install.py` (adds `deploy/shopvpn-ovpn-auth.py` to `_FILES`, a file the fork does not ship, so every auto-install would raise `InstallError`); `README.ru.md`/`README.zh.md` (fa/en only); the `ru`/`zh` blocks inside upstream's new `_PAYG_TRANSLATIONS` (only `en` kept); the four READMEs; zero-width watermark lines. |
| 2026-11-22 | 4.42.0 | Upstream 9.9.2: node-only products with real dedicated subscriptions (`node_subscriptions` table + `ssh_accounts.node_subscription_id`, creation and rollback in `direct_panel_provision`, token/page/QR serving in `sub_server`, `dedicated_sub.link_for_node_subscription`, node renewal in `renewal_engine`, `db/usage` methods); the buyer's unified node service menu (`_ssh_service_kb` with renew/rename/history/inquiry/disruption/refresh, `ssh_service.refresh_account`, `db.orders.list_node_subscription_renewals`); membership gift subscriptions with admin-defined options (`welcome_gift_options`/`welcome_gift_resends`, one shared quota, «later», account-hub button, web-panel card, admin resend queue, global reset); tickets and live chat split into separate group topics (`live_chat` TopicSpec, per-topic reply routing, `support_to_admin_private`, duplicate admin replies suppressed in bot/web/mini app); deep-link buttons on single and bulk broadcasts plus new deeplink targets; `dsub_profile_id` now implies the panel's dedicated sub is enabled. Bugfixes taken: PayG multi-target provisioning repairs or recreates a stale/missing quota pool instead of rolling the service back (`_central_link` also gives every PayG service a central sub link), node enable/disable/delete only record state when the agent confirms, time-only renewal no longer requires an existing expiry, and upstream's form-feed typo in the `auto_bc026085` fallback was corrected to ZWNJ. Deploy changes reviewed individually: the badvpn `-DCMAKE_POLICY_VERSION_MINIMUM=3.5` build flag was taken; the removal of the node sshd sandboxing directives (`NoNewPrivileges`/`PrivateTmp`/`ProtectSystem`/`ProtectHome`/`RestrictAddressFamilies`) was rejected as a hardening regression. The four new upstream tests moved into `tests/`, the hunk that drops the fork's category-colour picker was rejected, the four new wiring edges are pinned in `tests/test_merge_integrity.py`, and 24 literal + 3 template English i18n entries were added. | Upstream VERSION 9.9.2; the `UPDATE-NOTES-FA.md` deletion (the file is absent here); `deploy/shopvpn-sshd@.service` sandbox removal; the `admin_panel/static/app.js` hunk that drops the category colour picker; zero-width watermark lines. |
| 2026-11-21 | 4.41.0 | Upstream 9.9.0: multi-domain dedicated-sub profiles (`dsub_profiles` table + `panel_servers.dsub_profile_id`, `db/dedicated_sub.dsp_*`, `dedicated_sub.PROFILE_SETTING_KEYS`/`all_settings(db, profile)`/`base_url(db, profile)`/`is_enabled(db, profile)`/`profile_for_host`/`profile_for_panel`/`profile_for_config`, Host-header profile resolution in `sub_server`, the eight `/api/dsub-profiles*` routes with nginx+certbot SSL issuance, the web-panel profile card and the per-profile sub-page preview); per-panel sub links for multi-panel services (`panel_entries`/`scoped_config`/`panel_page_links`/`sort_panel_ids`, the seven `/s/{token}/p/{pid}` routes, the page section, and scoped services no longer leaking SSH/OVPN/WG node accounts); PayG in the mini app (`provision_blocker`, `provision_service_for_user`, `miniapp_overview`, `/api/payg/info`, `/api/payg/provision`); the `svc_show_links` toggle with bulk enable/disable for the account hub. Bugfixes taken: the W-UI/DNS caches are keyed per account instead of per config (two panels of one service no longer poison each other), linked-panel URIs skip panels that own their own sub page, and a missing PayG account no longer KeyErrors on `month_used_bytes`. The two new upstream tests moved into `tests/`, three wiring tests added to `tests/test_merge_integrity.py`, `payg`/`miniapp.server` added to the CI import list, and three English i18n entries. | Upstream VERSION 9.9.0 and `update.json` 9.9.0; `manage.sh` (label-only rename to «ساب مرکزی»; the fork keeps its own install flow); the four READMEs (their only change is new donation/crypto-wallet addresses; fa/en only, ru/zh stay deleted); the tiered PayG rate helpers (`get_rates`/`_progressive_cost`/`_panel_traffic_rates` — the fork bills one per-GB rate, so `payg_status` keeps `rate` and the upstream `rates` list was not taken). |
| 2026-11-23 | 4.43.0 | Upstream 10.0.0: configurable PayG billing controls (custom subscription name `payg_name`, three alert thresholds in percent or toman with editable texts and placeholders, a cut threshold, `cut_at`/`purged_at` columns, retention days with `retention_sweep`/`purge_cut_account`, `_account_usage` and `cutoff_reached`, status-text defaults served to the web panel), socat/iptables port forwarding (`port_forward.py` with its `/api/port-forwards*` routes, encrypted relay SSH password, web-panel card), per-panel delivery templates with new placeholders and `split_custom_delivery_text`, per-product and global delivery text moved to the products page (`/api/products/delivery-text`), gifted configs in «my orders» (`db.get_gifted_in_configs`), dedicated-sub template cap raised to 2 MB with the accent2 fallback fix in `sub_server/sub_page.html`, and the 3X-UI stale-inbound fix (`_resolve_inbound_ids`) with its test. The fork's single-rate PayG engine (`_affordable_payg_limit`/`_apply_pool_limit`) is kept while the new cut/retention bookkeeping was merged into it. Five English i18n entries plus three templates, `port_forward.py` pinned in `UPSTREAM_FEATURE_MODULES` with wiring assertions and added to the CI import list, and the two new upstream tests moved into `tests/`. | Upstream VERSION 10.0.0 and `update.json` 10.0.0; `admin_panel/build_assets.sh` (still absent here, so the web panel serves the unminified source); the zero-width watermark lines; upstream's tiered PayG rate helpers (the fork bills one per-GB rate). |
| 2026-11-24 | 4.44.0 | Upstream 10.0.1: configurable PayG emoji (`payg_emoji`, `get_payg_emoji`/`button_texts`, admin-panel validation and web editor, bot menu and mini app), the standalone PayG daily report (`build_payg_daily_report`/`send_payg_daily_report`, per-user usage/withdrawals/active-account summary split into sub-3500-char messages through the `payg` report topic, run from `daily_report.daily_report_loop`) with `_report_payg_event` announcements on provisioning/activation, signup-report claiming (`signup_reported` column + `claim_signup_report`), the display-link fixes (`_shown_item_link`, `_sub_info_block`, `_order_panel_line`, `dedicated_sub.link_for_config`/`display_link` logging instead of silent fallback), reseller-database relocation (`resolve_reseller_db_path` now used by `backup.restore_full_backup`, `main.py` and `bot_manager`, so a restored or moved install rewrites tenant paths into `reseller_dbs/` and a missing tenant DB is never silently recreated), the QR fallback on web-panel deliveries (`qr_bytes_with_fallback` plus a caption-less retry so a bad delivery template cannot lose the QR), product-target healing in `panel_resync` (`_effective_server` + `product_targets.apply_target_config`), the web-store catalog tree (`_web_catalog_payload` with `parent_id`/`path`/`total`), dedicated-sub profile inheritance reset (`merge_profile_settings`), and the matching web-store/mini-app/admin frontend updates. Three root upload tests (`test_payg_emoji`, `test_qr_delivery_fallback`, `test_web_catalog_tree`) plus the updated `test_panel_resync` moved into `tests/` so CI runs them, one English i18n template added, and a wiring test pins the whole batch. Fixed in what we took: `send_payg_daily_report` called `report_router.report` without importing it (F821) - a local import was added. | Upstream VERSION 10.0.1 and `update.json`; `web_store/server.py` (upstream's byte-identical copy of `miniapp/server.py`, which would delete the fork's 305-line storefront server); the `README.md` screenshot section; the zero-width watermark lines; install/update scripts and `tests/` (both untouched upstream this round). |
| 2026-11-25 | 4.45.0 | Upstream 10.1.0: assigning a free product to a user from the web panel (`/api/users/{tg_id}/assignable-products`, `/api/users/{tg_id}/assign-product`, `_grant_product_kind`, `create_admin_grant_order`/`finish_admin_grant_order`/`discard_admin_grant_order`/`get_user_approved_product_ids` and the panel modal); chunked sub-page template upload (`dedicated_sub.TemplateUploadBuffer` with a 2 MB cap, `POST /api/settings/sub-page-template/chunk`, 192 KB browser chunks with retry) plus sub-profile settings that are re-read from the server after saving; a portable full backup (`manifest.json` v2 with per-DB SHA-256, `PRAGMA quick_check`, zip-slip/hash preflight, atomic replace and rollback, «incomplete» reporting, no silently created empty tenant DB) with the new `server_migration.py` assistant (machine fingerprint, `.env` URL wizard, owner notice from `main.py`) and restoring that stops every tenant first; correct channel-membership checks (`membership_from_status`/`is_not_member_error`: `restricted` with `is_member=false` and "user not found" are no longer members, transient errors still fail open) in the bot, the mini app and the web store; and product-scoped W-UI output (`resync_needs_snapshot` + `panel_resync._snapshot_ok` so a service without its own target snapshot is never rewritten, interface verification and repair after `create_user`, relative subscription links resolved, `_config_http_get` reusing the panel SOCKS/relaxed-SSL connector, no stale bundle for product-scoped services, product targets applied in `reseller_auto_provision` and in `delivery_extras`). The three new upstream tests were moved into `tests/` (with aiogram/starlette import guards so the lean CI job still collects) and every behaviour is pinned in `tests/test_merge_integrity.py`. Install/CLI review: the mother's installer is a git-clone flow with a plain `pip install` (keeps the pip cache), unconditional Argos downloads, no journald cap and no `cleanup.sh`, i.e. it is heavier on small disks than ours, so it was NOT adopted; from its CLI only the Telegram-accounts menu (userbot / leak-scanner login, status, logout) was ported onto our own `userbot.py login|logout|status|login-scanner|…` commands, menu option 44, with `--no-cache-dir` and a pip-cache purge. | Upstream VERSION 10.1.0 and `update.json`; `web_store/server.py` (its 8722-line copy of `miniapp/server.py`, which would delete the fork's 305-line storefront; the membership fix was applied to the fork's own force-join path instead); the empty commit `e4118f0`; the root `test_*.py` uploads (kept, but under `tests/`); upstream's instant-restore-delete step order was kept as upstream wrote it but its rewritten `backup.py` was merged with our `resolve_reseller_db_path` relocation; `release.sh`, `update_runner.sh`, `admin_panel/build_assets.sh`, `fetch_fonts.py`, `deploy/` OVPN/WG units; `README.ru.md`/`README.zh.md`; install/update scripts. |
| 2026-12-01 | 4.46.0 | Upstream 10.2.0: configurable delivery-message styles (`delivery_styles.py`, the `delivery_style` setting with a live sample preview in the admin delivery menu, the extra-settings select and the `config_delivery.prepare_delivery` hook that falls back to the classic template on any error); persistent bulk-provisioning batches (`db/bulk_ops.py` with `bulk_batches`/`bulk_batch_items` and the live item join, `/api/bulk/jobs*` list/detail/resume/label/delete/action, and interrupted batches now resume instead of restarting); wallet-topup referral commission (`referral_topup_percent`, `_max_count`, `_min_amount`, `reward_referrer_on_topup`, the `wallet_topups.referral_reward_*` columns, the admin editor and the referrer notice on approval); tutorial document steps (`tutorial_steps.document_file_id`/`document_name`, `send_document`, the 📎 badge in the admin keyboard and the old-database migration); the reseller tier discount now also applies to full renewals in the bot and the mini app (new `orders.tier_discount_amount`), with no retroactive refund (4.46.1 removed the `init_db` backfill: the fix is forward-only, by request); inline-reseller commission fixes (`_inline_commission_owner` so a plain referral link pays its commission, no double payout when the referrer is also the owner, customer counts include referred users and the granted percent is honoured on approval); unique discount codes for the wheel, renewal, volume and churn offers; and the small fixes: panel ids purged from the PayG and accounting settings on panel delete with the panel number named in the tariff error, stale panels filtered out of `get_payg_panel_ids`, expired callback queries no longer reported as errors, a W-UI account without config files no longer breaks the sub page, `panel_resync` also requires a non-empty `group_ids`, and the dedicated-sub page shows up to 100 OVPN/WG profiles. The five new upstream tests moved into `tests/`; the four new W-UI sub-page tests landed in `tests/test_wui_subscription_targets.py`; the batch is pinned in `tests/test_merge_integrity.py`, both new modules were added to the CI import step, and 21 literal + 4 template English i18n entries were written. | Upstream VERSION 10.2.0 and `update.json` (still deliberately absent); `web_store/server.py` (upstream's 237-line `import miniapp.server as mini` shim would replace the fork's 305-line storefront server); `backfill_renewal_tier_discount.py` (a CLI that writes to the live database with `--apply`; no automatic refund is run at all — 4.46.1 removed the `init_db` backfill too, so the discount is forward-only); the install/update script family (untouched by upstream this round); `README.ru.md`/`README.zh.md` (fa/en only); the zero-width watermark comment lines. |
| 2026-12-01 | 4.46.1 | Patch on top of 4.46.0 at the owner's request: the automatic tier-discount refund is gone (`_backfill_renewal_tier_discount_v1` and its `init_db` call removed, together with the then-unused `_wallet_tag` import). The tier discount itself still applies to every **new** full renewal in the bot and the mini app; only the write-back into the wallets of already-placed orders was dropped. `tests/test_merge_integrity.py` now pins the absence of the backfill so a later sync cannot quietly re-add it. | Nothing new from upstream; this release only removes the refund. |
| 2026-12-05 | 4.48.0 | Upstream 10.3.0: Telegram rich messages (`rich_message`, `rich_modes`, `rich_markdown`, the `rich_messages_mode` setting with its `/richmsg` per-user opt-out, the `rich` delivery style in `delivery_styles`/`config_delivery` with a classic fallback, rich card-to-card invoices, rich AI answers, season page, renewal/volume reminders and tutorial steps); plan comparison table (`plan_compare` + its button in `products_kb`); per-service panel migration with an optional destination product (`panel_migration.migrate_single`, `db/panel_migration.pm_dest_products`/`pm_resolve_product`/`pm_apply_product`, `/api/custom-configs/{id}/panel-targets` and `/migrate-panel`, web-panel dialog) plus `custom_configs.product_label`; the “main app” card on the dedicated-sub page (`dsub_main_app_*`, `resolve_main_apps`, `sub_page.html`); forced-join diagnostics (`force_join.diagnose_channel` + admin button); configurable slash-command menu (`bot_slash_menu_enabled`); editable wallet-topup prompt; emoji/colour/order for test and gift buttons (`btn_style`, `move_test_config_plan`, `move_welcome_gift_option`, `welcome_gift_pick_kb`); PayG menu title in the mini app; wallet-topup commission guard on renewals and the inline-reseller double-payout fix; discount-code normalisation; live volume/expiry sync with the panel (`sync_custom_config_from_panel`); and the extra-settings groups are now reachable only through the admin hub (the old `adm_extra_settings` button and its help text are gone). Four new modules pinned in `tests/test_merge_integrity.py` with wiring assertions and added to the CI import list, the four new upstream tests moved into `tests/`, 32 English i18n entries. Fixed in what we took: `render_style("rich")` returned `None`, so the rich style had no classic fallback caption and no admin sample — it now builds the “detailed” caption. | Upstream VERSION 10.3.0 and `update.json`; `install.sh`/`manage.sh` (the SSL check/renew menu and the `shopvpn_certbot_issue` wrapper stay out); `deploy/ensure-ssl-autorenew.sh` and the web-panel startup hook that ran it with sudo; `deploy/install-shopvpn-stealth.py` certbot hooks; zero-width watermark lines. |
| 2026-12-05 | 4.48.1 | CI fix only: the lean smoke job has no aiogram, and `rich_message` subclasses `TelegramMethod[Message]` at import time. `tests/_aiogram_stub.py` now gives its stub base a `__class_getitem__`, so the four test modules that import `config_delivery`/`tutorial` collect again. No product code changed. | Nothing new from upstream; the 4.48.0 exclusions still apply. |
