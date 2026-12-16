import { useEffect, useState } from '../lib/teact/teact';

import type { GuideSectionId } from './guideContent';
import type {
  TmnGate,
  TmnGuideLang,
  TmnLanguage,
  TmnMe,
  TmnMovedChat,
  TmnRemoteConfig,
  TmnStats,
  TmnTaskNext,
  TmnWorkspaceTab,
} from './types';

import {
  TMN_DEFAULT_MESSAGE_COUNT,
  TMN_MAX_MESSAGE_COUNT,
  TMN_MIN_MESSAGE_COUNT,
  TMN_STORAGE,
} from './config';
import { clearTmnAuth, readTmnAuth } from './api';

export type TmnState = {
  gate: TmnGate;
  me?: TmnMe;
  messageCount: number;
  activeTab: TmnWorkspaceTab;
  activeChatKey?: string;
  chats: TmnMovedChat[];
  config?: TmnRemoteConfig;
  languages: TmnLanguage[];
  stats?: TmnStats;
  currentTask?: TmnTaskNext;
  hasNoTasks: boolean;
  submitProgress?: string;
  lastSubmitOk?: boolean;
  error?: string;
  guideLang: TmnGuideLang;
  guideSection: GuideSectionId;
};

const listeners = new Set<() => void>();

function readMessageCount(): number {
  try {
    const raw = Number(localStorage.getItem(TMN_STORAGE.messageCount));
    if (!Number.isFinite(raw)) return TMN_DEFAULT_MESSAGE_COUNT;
    return Math.min(TMN_MAX_MESSAGE_COUNT, Math.max(TMN_MIN_MESSAGE_COUNT, Math.round(raw)));
  } catch {
    return TMN_DEFAULT_MESSAGE_COUNT;
  }
}

function readChats(): TmnMovedChat[] {
  try {
    const raw = localStorage.getItem(TMN_STORAGE.drafts);
    if (!raw) return [];
    return JSON.parse(raw) as TmnMovedChat[];
  } catch {
    return [];
  }
}

function persistChats(chats: TmnMovedChat[]) {
  try {
    localStorage.setItem(TMN_STORAGE.drafts, JSON.stringify(chats));
  } catch {
    // ignore quota
  }
}

function readGuideLang(): TmnGuideLang {
  try {
    return localStorage.getItem(TMN_STORAGE.guideLang) === 'zu' ? 'zu' : 'en';
  } catch {
    return 'en';
  }
}

let state: TmnState = {
  gate: readTmnAuth() ? 'loading' : 'signin',
  messageCount: readMessageCount(),
  activeTab: 'chat',
  chats: readChats(),
  languages: [],
  hasNoTasks: false,
  guideLang: readGuideLang(),
  guideSection: 'getting-started',
};

function emit() {
  listeners.forEach((listener) => listener());
}

export function getTmnState(): TmnState {
  return state;
}

export function patchTmnState(partial: Partial<TmnState>) {
  state = { ...state, ...partial };
  if (partial.chats) persistChats(partial.chats);
  if (partial.guideLang) {
    try {
      localStorage.setItem(TMN_STORAGE.guideLang, partial.guideLang);
    } catch {
      // ignore quota
    }
  }
  emit();
}

export function upsertMovedChat(chat: TmnMovedChat) {
  const chats = [...state.chats];
  const index = chats.findIndex((item) => item.localKey === chat.localKey);
  if (index >= 0) chats[index] = chat;
  else chats.unshift(chat);
  patchTmnState({ chats, activeChatKey: chat.localKey, lastSubmitOk: false, submitProgress: undefined });
}

export function updateMovedChat(localKey: string, patch: Partial<TmnMovedChat>) {
  const chats = state.chats.map((chat) => (
    chat.localKey === localKey ? { ...chat, ...patch } : chat
  ));
  patchTmnState({ chats });
}

export function tmnLogout() {
  clearTmnAuth();
  patchTmnState({
    gate: 'signin',
    me: undefined,
    currentTask: undefined,
    stats: undefined,
    error: undefined,
  });
}

export function useTmnStore(): TmnState {
  const [, setVersion] = useState(0);

  useEffect(() => {
    const listener = () => {
      setVersion((value) => value + 1);
    };
    listeners.add(listener);
    return () => {
      listeners.delete(listener);
    };
  }, []);

  return state;
}
