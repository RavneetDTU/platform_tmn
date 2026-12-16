import { ApiMediaFormat } from '../api/types';
import { getGlobal } from '../global';
import { getMessagePhoto, getPhotoMediaHash } from '../global/helpers/messageMedia';
import { selectChatMessage } from '../global/selectors';
import * as mediaLoader from '../util/mediaLoader';

function dataUriToBlob(dataUri: string): Blob {
  const [header, data] = dataUri.split(',');
  const mime = /data:([^;]+)/.exec(header)?.[1] || 'image/jpeg';
  const binary = atob(data);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) {
    bytes[i] = binary.charCodeAt(i);
  }
  return new Blob([bytes], { type: mime });
}

export async function blobForPhotoMessage(chatId: string, messageId: number): Promise<Blob | undefined> {
  const message = selectChatMessage(getGlobal(), chatId, messageId);
  if (!message) return undefined;
  const photo = getMessagePhoto(message);
  if (!photo) return undefined;
  if (photo.blobUrl) {
    const response = await fetch(photo.blobUrl);
    if (response.ok) return response.blob();
  }
  try {
    const hash = getPhotoMediaHash(photo, 'full');
    if (hash) {
      const url = await mediaLoader.fetch(hash, ApiMediaFormat.BlobUrl);
      if (url) {
        const response = await fetch(url);
        if (response.ok) return response.blob();
      }
    }
  } catch {
    // fall through to thumbnail
  }
  if (photo.thumbnail?.dataUri) {
    return dataUriToBlob(photo.thumbnail.dataUri);
  }
  return undefined;
}

export function photoPreviewUrl(chatId: string, messageId: number): string | undefined {
  const message = selectChatMessage(getGlobal(), chatId, messageId);
  const photo = message && getMessagePhoto(message);
  return photo?.blobUrl || photo?.thumbnail?.dataUri;
}
