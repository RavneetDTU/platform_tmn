import { getGlobal } from '../global';
import { getMainUsername } from '../global/helpers';
import { selectUser } from '../global/selectors';
import type { GlobalState } from '../global/types';

export type TmnTelegramIdentity = {
  handle: string;
  label: string;
  hasPublicUsername: boolean;
};

export function telegramIdentityFromGlobal(global: GlobalState): TmnTelegramIdentity | undefined {
  const userId = global.currentUserId;
  if (!userId) return undefined;

  const user = selectUser(global, userId);
  if (!user) return undefined;

  const username = getMainUsername(user) || user.usernames?.[0]?.username;
  if (username) {
    return {
      handle: username,
      label: `@${username}`,
      hasPublicUsername: true,
    };
  }

  const name = [user.firstName, user.lastName].filter(Boolean).join(' ').trim();
  return {
    handle: `tg:${userId}`,
    label: name || 'your Telegram account',
    hasPublicUsername: false,
  };
}

export function getTelegramIdentity(): TmnTelegramIdentity | undefined {
  return telegramIdentityFromGlobal(getGlobal());
}
