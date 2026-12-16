export const TMN_API_URL = import.meta.env.TG_TMN_API_URL || '';
export const TMN_SOURCE_URL = import.meta.env.TG_TMN_SOURCE_URL
  || 'https://github.com/translateme-network/telegram-translator-unofficial';
export const TMN_PRIVACY_URL = import.meta.env.TG_TMN_PRIVACY_URL
  || 'https://translateme.network/privacy';

export const TMN_STORAGE = {
  auth: 'tmn.auth',
  messageCount: 'tmn.workspace.messageCount',
  consentPrefix: 'tmn.consent.',
  drafts: 'tmn.drafts',
  guideLang: 'tmn.guideLang',
} as const;

export const TMN_FALLBACK_LANGUAGES = [
  { code: 'isiZulu', name: 'isiZulu' },
  { code: 'English', name: 'English' },
  { code: 'Mixed', name: 'Mixed' },
  { code: 'Other', name: 'Other' },
] as const;

export const TMN_DEFAULT_MESSAGE_COUNT = 50;
export const TMN_MIN_MESSAGE_COUNT = 10;
export const TMN_MAX_MESSAGE_COUNT = 200;
