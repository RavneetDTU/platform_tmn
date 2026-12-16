# Task batch file format

Admins upload a CSV, JSON, or ZIP on `POST /v1/admin/batches` (multipart) or on the admin Tasks page.

Each row becomes one task. `answers_needed` is how many assignment slots that task gets.

## CSV

Header row required. Empty rows are ignored.

```csv
source_text,media_key
Sawubona,
Please translate this notice into isiZulu.,
,posters/clinic-01.jpg
```

| Column | Required | Meaning |
| --- | --- | --- |
| `source_text` | no | Text shown to the contributor |
| `media_key` | no | Object key, or a filename inside the ZIP |

A row needs at least one of `source_text` or `media_key`.

## JSON

An array, or an object with a `tasks` array. Fields match the CSV columns.

```json
[
  {"source_text": "Sawubona", "media_key": null},
  {"source_text": "Where is the clinic?", "media_key": null},
  {"source_text": null, "media_key": "posters/clinic-01.jpg"}
]
```

## ZIP

A `.zip` with one `.csv` or `.json` manifest plus media files (jpg, png, webp, mp3, ogg).

If `media_key` matches a file in the archive, that file is stored in object storage and the task keeps the stored key. Other `media_key` values are kept as given.

## Form fields

| Field | Values |
| --- | --- |
| `name` | Batch name. Defaults to the file name. |
| `task_type` | `image_text`, `translate`, `summarise`, `answer`, `rank` |
| `sector` | `banking_fintech`, `healthcare`, `education`, `hospitality` |
| `language` | `isiZulu`, `English`, `Mixed`, `Other` |
| `instructions` | Shown to contributors |
| `assign_mode` | `usernames`, `group`, `open_pool` |
| `assign_usernames` | Repeated field or comma-separated. Used when mode is `usernames`. |
| `due_date` | `YYYY-MM-DD`, optional |
| `answers_needed` | Integer >= 1. Default 1. |

`usernames` splits slots round-robin across those usernames. `group` matches an approved contributor's first language (or other languages) and sector. `open_pool` is any approved contributor in that language.

Exports and the vetting payload include language, sector, task type, the text, and profile fields. They do not include display names or group names. Usernames are included.
