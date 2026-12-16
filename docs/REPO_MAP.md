# TranslateMe Network — repo map

This is **Telegram Web A** (telegram-tt / Teact), not Web K.

Evidence: [README.md](../README.md) title “Telegram Web A”; `package.json` name `telegram-t`; `src/config.ts` `APP_CODE_NAME = 'A'`; Teact in `src/lib/teact/`; hamburger item “Switch to K”.

## Run and build

```sh
cp .env.example .env   # TELEGRAM_API_ID, TELEGRAM_API_HASH from my.telegram.org
npm i
npm run dev            # Vite, development
npm run build:production
```

Node `^24.15 || ^26`, npm `^12`. Cloudflare Pages: build `npm run build:production`, output `dist`.

## api_id / api_hash

1. `.env`: `TELEGRAM_API_ID`, `TELEGRAM_API_HASH`
2. `vite.config.ts` maps them to `TG_TELEGRAM_API_ID` / `TG_TELEGRAM_API_HASH`
3. `src/config.ts` reads `import.meta.env.TG_TELEGRAM_API_*`
4. GramJS client: `src/api/gramjs/methods/client.ts`

## UI framework

In-repo **Teact** (React-like). State: **teactn** (`src/lib/teact/teactn.tsx`). Styles: SCSS modules. i18n: `useLang()` for Telegram strings; TMN copy is `src/tmn/strings.ts`.

Example — `src/components/left/settings/SettingsAbout.tsx`:

- `import { memo } from '../../../lib/teact/teact'`
- `getActions` from `../../../global`
- TMN strings + config URLs
- Island/Row layout components

A typical Telegram screen: `memo(withGlobal(mapState)(Component))`, `const { openX } = getActions()`, `useLang()`.

## Global state

| Role | Path |
|---|---|
| `getGlobal`, `setGlobal`, `getActions`, `withGlobal`, `addActionHandler` | `src/global/index.ts` |
| Shape | `src/global/types/globalState.ts`, `tabState.ts`, `actions.ts` |
| Handlers | `src/global/actions/` (`api/`, `apiUpdaters/`, `ui/`) |
| Selectors | `src/global/selectors/` |

Read: wrap with `withGlobal`. Write: `getActions().name(payload)` or `addActionHandler`.

Open a left-column screen like Settings: `openLeftColumnContent({ contentKey: LeftColumnContent.Settings })` (`src/global/actions/ui/settings.ts`). Settings sub-screens: `openSettingsScreen`. Back: `LeftColumn.tsx` `handleReset` → chat list.

## Exact paths for SPEC screens

| What | Path |
|---|---|
| Login / QR | `src/components/auth/Auth.tsx`, `AuthQrCode.tsx`, `AuthPhoneNumber.tsx`, `Auth.scss` |
| QR centre image | `src/util/qrCode/buildStyledQrCode.ts` (`image` option); overlay `.qr-plane` in `AuthQrCode.tsx` |
| App name / title | `.env` `APP_TITLE`/`APP_NAME`; `src/config.ts` `APP_NAME`; `index.html` `%TG_APP_TITLE%` |
| Manifest | `plugins/webManifest.ts` (generated `site.webmanifest`) |
| Favicons / PWA | `public/favicon.ico`, `public/icon-192x192.png`, `public/icon-512x512.png`, `apple-touch-icon.png` |
| Hamburger items | `src/components/left/main/LeftSideMenuItems.tsx` via `MainMenuDropdown.tsx` |
| Menu footer | `MainMenuDropdown.tsx` `footer` prop |
| Left column screens | enum `LeftColumnContent` in `src/types/index.ts`; render `src/components/left/LeftColumn.tsx` |
| Settings | `src/components/left/settings/Settings.tsx` |
| Chat top bar | `src/components/middle/MiddleHeader.tsx` → `HeaderActions.tsx` |
| Loaded messages | `selectListedIds`, `selectChatMessages` (`src/global/selectors/messages.ts`); type: `isChatChannel` / `isUserId` |
| Photo blob/URL | `useMedia` / `mediaLoader.fetch` → `URL.createObjectURL`; TMN helper `src/tmn/media.ts` |
| Right column | `src/components/right/RightColumn.tsx`, enum `RightColumnContent` |
| Accent | `src/styles/_variables.scss` `$color-primary` → `--color-primary` |

## Never touch

- `src/lib/gramjs/` (MTProto, crypto, sessions)
- `src/api/gramjs/` workers, `methods/client.ts`, `methods/auth.ts`, `updates/`
- `src/global/actions/api/sync.ts`
- Other workers: `src/serviceWorker/`, `src/lib/mediaWorker/`, `src/global/shared/`

TMN code lives in `src/tmn/` and `src/components/tmn/` (plus small `// TMN` hooks). All backend calls go through `src/tmn/api.ts`.

## Risks for SPEC §4 and §5

- QR currently used a Telegram plane overlay; login branding must not change GramJS auth.
- Chat snapshots must not include names, ids, titles. Speaker labels A/B/C stay local; consent hash of chat id, never the id itself.
- TMN JWT must never include Telegram session/auth keys/phone.
- Sponsored messages must stay visible.
- `GET /v1/config.chat_workspace_enabled` gates the Move button and `POST /chats`.
- Accent and logos must use existing CSS variables and static assets only (no new UI framework).
