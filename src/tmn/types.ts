export type TmnChatType = 'private' | 'group' | 'channel';
export type TmnItemKind = 'text' | 'photo';
export type TmnWorkspaceTab = 'chat' | 'tasks' | 'payments' | 'guide';
export type TmnGuideLang = 'en' | 'zu';
export type TmnGate = 'loading' | 'signin' | 'onboarding' | 'ready';

export type TmnSnapshotItem = {
  localId: string;
  kind: TmnItemKind;
  speaker: string;
  text?: string;
  photoMessageId?: number;
};

export type TmnSnapshot = {
  chatType: TmnChatType;
  takenAt: string;
  items: TmnSnapshotItem[];
};

export type TmnPhotoLookup = Record<string, { chatId: string; messageId: number }>;

export type TmnItemDraft = {
  confirmedLanguage?: string;
  outputText: string;
  skipped: boolean;
};

export type TmnMovedChat = {
  localKey: string;
  chatType: TmnChatType;
  sector: string;
  consent: boolean;
  items: TmnSnapshotItem[];
  photoLookup: TmnPhotoLookup;
  drafts: Record<string, TmnItemDraft>;
  summaryText: string;
  serverId?: string;
  submitted?: boolean;
};

export type TmnUser = {
  id: string;
  email?: string | null;
  phone?: string | null;
  username?: string | null;
  role: string;
  status: 'under_review' | 'approved' | 'on_hold' | string;
};

export type TmnProfile = {
  display_name: string;
  province: string;
  first_language: string;
  writing_level: string;
  dialect?: string | null;
  mixes_english: boolean;
  other_languages: string[];
  sectors: string[];
  work?: string | null;
  age_confirmed: boolean;
};

export type TmnMe = {
  user: TmnUser;
  profile?: TmnProfile | null;
};

export type TmnRemoteConfig = {
  chat_workspace_enabled: boolean;
};

export type TmnLanguage = {
  code: string;
  name: string;
};

export type TmnStats = {
  done_today: number;
  approved_total: number;
  assigned_count: number;
  open_pool_count: number;
  waiting_review: number;
};

export type TmnTaskNext = {
  assigned: boolean;
  task: {
    id: string;
    source_text?: string | null;
    media_key?: string | null;
    media_url?: string | null;
    status: string;
  };
  batch: {
    id: string;
    name: string;
    task_type: string;
    sector: string;
    language: string;
    instructions: string;
    answers_needed: number;
  };
};

export type TmnAuthTokens = {
  access_token: string;
  refresh_token: string;
};

export type TmnChatServer = {
  id: string;
  chat_type: TmnChatType;
  sector: string;
  consent_confirmed: boolean;
  summary_text?: string | null;
  done: number;
  total: number;
  items?: Array<{
    id: string;
    position: number;
    kind: TmnItemKind;
    speaker_label: string;
    source_text?: string | null;
    photo_key?: string | null;
    detected_language?: string | null;
    confirmed_language?: string | null;
    output_text?: string | null;
    skipped: boolean;
    status: string;
  }>;
};
