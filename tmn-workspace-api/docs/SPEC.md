# TranslateMe Network Telegram — Product spec

## 1. What we build
- CONTRIBUTOR APP: a fork of Telegram's open-source web client (this repo, already running).
  Name: "TranslateMe Network · Unofficial Telegram". TranslateMe logo (docs/logos). Never the Telegram logo.
  Telegram login, chat list, chat sync, messaging, sponsored messages: UNCHANGED.
- BACKEND + ADMIN PANEL: FastAPI in repo tmn-platform-api. Admin panel is served by the same
  backend at /admin using Jinja2 templates + HTMX. No React/Vue/Next for admin.
- OUT OF SCOPE: the vetting platform. It is a separate product. We only send data to it.

## 2. Why we collect data
To fine-tune Mistral AI open-source models in isiZulu for 4 sectors:
Banking & Fintech, Healthcare, Education, Hospitality.

## 3. Two ways data comes in
A. CHAT WORKSPACE: in any group, channel or private chat the user taps "Move to workspace".
   The app copies the last N loaded messages (default 50) with photos into the workspace.
   For each item the user confirms its language (isiZulu / English / Mixed / Other),
   writes the isiZulu version (translation, or the text in a photo), or skips it.
   Optional: a 2-4 sentence isiZulu summary of the whole chat. Then Submit.
B. TASKS: admins upload task batches and assign them to usernames, a language+sector
   group, or the open pool. Users see assigned tasks first, then the open pool.
Both go: app -> TMN API -> Postgres + R2 -> admin Submissions -> vetting platform
-> vetted data -> training datasets -> fine-tune.

## 4. Screens (images in docs/screens)
Contributor app (dark, Telegram style, accent #2FB8A6):
- 01 Login: Telegram QR / phone / passkey, TMN logo in QR centre, title + "Unofficial Telegram",
  footer "Unofficial app by TranslateMe Network. Uses the Telegram API. Not made by Telegram."
- 02 Hamburger menu: all Telegram items stay. After Settings add a divider and a
  "TRANSLATEME" group: Chat Workspace (count of chats), Tasks (badge: open tasks), Payments.
- 03 Any chat: "Move to workspace" button in the chat top bar for groups, channels, private chats.
- 04 Chat Workspace: left = list of moved chats with sector and progress; right = tabs
  (Chat Workspace / Tasks / Payments), sector select, consent checkbox, item cards, summary card,
  footer "N of M done · draft saved" + Submit.
- 05 TMN sign-in: opens in the left column the first time a TRANSLATEME item is tapped.
  Email or phone + 6-digit code. Separate from Telegram login.
- 05b Onboarding (once, after first sign-in): username (unique, 3-20 chars, a-z 0-9 _),
  display name, province, first language, writing level, dialect (optional), mixes English?,
  other languages, sectors (the 4 above), work (Nurse, Doctor, Teacher, Bank or fintech worker,
  Hotel or restaurant worker, Student, Translator, Other), "I am 18 or older", terms consent.
- 06 Tasks: badges (Assigned to you, task type, sector), instructions, media, isiZulu answer box,
  Skip / Submit and next, counts: done today, approved total, assigned, open pool, waiting review.
- 07 Payments: pop-up "Your account is under review" with Close and Go to Tasks.
  (When approved later: info card + payout request form. Not needed now.)
Admin panel (light theme, sidebar: Users, Tasks, Submissions, Payment requests):
- A1 Users: stats, filters (language, sector, status, province), table, Approve / Hold,
  select users -> Assign tasks.
- A2 Load and assign tasks: upload CSV / JSON / ZIP, task type, sector, language, instructions,
  assign to usernames / group / open pool, due date, answers per task, recent batches.
- A3 Submissions: filters (source, sector, type, status, username), table,
  Send selected to vetting platform, Download CSV, Download JSONL.

## 5. Data rules (must always hold)
- Telegram session, auth keys and phone number never leave the browser.
- Chat snapshots carry NO sender names, user ids, usernames, phone numbers, chat ids or group
  names. Senders become "Speaker A, B, C". A chat is stored only as type + sector.
- Consent checkbox per chat. The server rejects chat submissions without consent_confirmed=true.
- Remote switch: GET /v1/config -> chat_workspace_enabled. When false, hide the button and reject.
- No ID numbers or bank details anywhere in this version.
- Logs never contain message text. Log ids and counts only.
- Downloads and vetting exports contain language, sector, task type and contributor profile
  fields, never names or group names.

## 6. Data model (Postgres, SQLAlchemy 2 + Alembic)
users(id, email?, phone?, username unique, role: contributor|admin,
      status: under_review|approved|on_hold, created_at)
profiles(user_id, display_name, province, first_language, writing_level, dialect?,
      mixes_english, other_languages[], sectors[], work?, age_confirmed, terms_accepted_at)
chats(id, user_id, chat_type: private|group|channel, sector, consent_confirmed, summary_text?,
      created_at)
chat_items(id, chat_id, position, kind: text|photo, speaker_label, source_text?, photo_key?,
      detected_language, confirmed_language, output_text?, skipped, status)
task_batches(id, name, task_type: image_text|translate|summarise|answer|rank, sector, language,
      instructions, answers_needed, due_date?, created_by)
tasks(id, batch_id, source_text?, media_key?, status: open|done)
task_assignments(id, task_id, user_id?, group_filter_json?, open_pool bool, status:
      assigned|submitted|skipped, assigned_at)
task_submissions(id, task_id, user_id, output_text, language, created_at)
item_status for chat_items and task_submissions: new|sent_to_vetting|vetted|rejected,
      vetting_score?, vetted_at?
payment_requests(id, user_id, method, message?, status: new|contacted|closed, created_at)

## 7. API (/v1, JWT for all but /health, /config, /auth/*)
Contributor: POST /auth/start, POST /auth/verify, POST /auth/refresh, GET /config,
  GET /me, PUT /me/profile (onboarding), GET /me/stats, GET /languages,
  POST /uploads/presign (R2, 10 MB, jpg/png/webp/mp3/ogg),
  POST /chats (snapshot + consent), PUT /chats/{id}/items (drafts), POST /chats/{id}/submit,
  GET /tasks/next (assigned first, then open pool; FOR UPDATE SKIP LOCKED),
  POST /tasks/{id}/submit, POST /tasks/{id}/skip, POST /payment-requests.
Admin (role=admin): GET /admin/users, POST /admin/users/{id}/approve|hold,
  POST /admin/batches (upload + assign), GET /admin/batches,
  GET /admin/submissions, POST /admin/submissions/send-to-vetting,
  GET /admin/submissions/export?format=csv|jsonl, GET /admin/payment-requests.
Vetting hand-off: POST to VETTING_API_URL with a JSONL batch; store the batch id;
  vetting platform calls back POST /v1/vetting/callback with scores (shared secret).
