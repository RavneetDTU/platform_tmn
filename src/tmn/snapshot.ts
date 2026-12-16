import type { ApiMessage } from '../api/types';
import type { ThreadId } from '../types';
import type { GlobalState } from '../global/types';
import { isChatChannel } from '../global/helpers';
import { getMessagePhoto } from '../global/helpers/messageMedia';
import { selectChat, selectChatMessages, selectListedIds } from '../global/selectors';
import { isUserId } from '../util/entities/ids';

import type { TmnChatType, TmnPhotoLookup, TmnSnapshot, TmnSnapshotItem } from './types';

function speakerLabel(index: number): string {
  let n = index;
  let label = '';
  do {
    label = String.fromCharCode(65 + (n % 26)) + label;
    n = Math.floor(n / 26) - 1;
  } while (n >= 0);
  return `Speaker ${label}`;
}

function chatTypeOf(chatId: string, global: GlobalState): TmnChatType | undefined {
  const chat = selectChat(global, chatId);
  if (!chat) return undefined;
  if (isChatChannel(chat)) return 'channel';
  return isUserId(chatId) ? 'private' : 'group';
}

function toItem(message: ApiMessage, speaker: string): TmnSnapshotItem | undefined {
  const photo = getMessagePhoto(message);
  const text = message.content.text?.text;
  if (photo) {
    return {
      localId: String(message.id),
      kind: 'photo',
      speaker,
      text: text || undefined,
      photoMessageId: message.id,
    };
  }
  if (text) {
    return {
      localId: String(message.id),
      kind: 'text',
      speaker,
      text,
    };
  }
  return undefined;
}

export function buildChatSnapshot(
  global: GlobalState,
  chatId: string,
  threadId: ThreadId,
  limit: number,
): { snapshot: TmnSnapshot; photoLookup: TmnPhotoLookup } | undefined {
  const chatType = chatTypeOf(chatId, global);
  if (!chatType) return undefined;

  const byId = selectChatMessages(global, chatId);
  if (!byId) return undefined;

  const listedIds = selectListedIds(global, chatId, threadId)
    || Object.keys(byId).map(Number).sort((a, b) => a - b);
  const lastIds = listedIds.slice(-limit);

  const speakerMap = new Map<string, string>();
  const items: TmnSnapshotItem[] = [];
  const photoLookup: TmnPhotoLookup = {};

  lastIds.forEach((id) => {
    const message = byId[id];
    if (!message) return;
    const senderKey = message.senderId || 'unknown';
    if (!speakerMap.has(senderKey)) {
      speakerMap.set(senderKey, speakerLabel(speakerMap.size));
    }
    const item = toItem(message, speakerMap.get(senderKey)!);
    if (!item) return;
    items.push(item);
    if (item.kind === 'photo') {
      photoLookup[item.localId] = { chatId, messageId: message.id };
    }
  });

  return {
    snapshot: {
      chatType,
      takenAt: new Date().toISOString(),
      items,
    },
    photoLookup,
  };
}
