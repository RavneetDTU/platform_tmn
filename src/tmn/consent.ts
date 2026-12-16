import { TMN_STORAGE } from './config';
import { sha256Hex } from './hash';

export async function chatConsentKey(chatId: string): Promise<string> {
  const hash = await sha256Hex(chatId);
  return `${TMN_STORAGE.consentPrefix}${hash}`;
}

export async function hasChatConsent(chatId: string): Promise<boolean> {
  try {
    const key = await chatConsentKey(chatId);
    return localStorage.getItem(key) === '1';
  } catch {
    return false;
  }
}

export async function rememberChatConsent(chatId: string) {
  const key = await chatConsentKey(chatId);
  localStorage.setItem(key, '1');
}
