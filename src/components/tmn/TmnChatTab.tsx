import { memo, useEffect, useMemo, useRef } from '../../lib/teact/teact';

import buildClassName from '../../util/buildClassName';
import useLastCallback from '../../hooks/useLastCallback';
import {
  tmnCreateChat,
  tmnPresign,
  tmnPutChatItems,
  tmnPutUpload,
  tmnSubmitChat,
} from '../../tmn/api';
import { TMN_LANG_CHIPS, TMN_PHOTO_CHIPS, TMN_SECTORS } from '../../tmn/constants';
import { guessLanguage } from '../../tmn/guessLanguage';
import { blobForPhotoMessage, photoPreviewUrl } from '../../tmn/media';
import { TMN_STRINGS } from '../../tmn/strings';
import { getTmnState, patchTmnState, updateMovedChat, useTmnStore } from '../../tmn/store';
import type { TmnItemDraft, TmnMovedChat } from '../../tmn/types';

import Button from '../ui/Button';
import Checkbox from '../ui/Checkbox';
import TextArea from '../ui/TextArea';

import styles from './Tmn.module.scss';

function draftFor(chat: TmnMovedChat, localId: string, kind: 'text' | 'photo', text?: string): TmnItemDraft {
  return chat.drafts[localId] || {
    confirmedLanguage: kind === 'photo' ? 'English' : guessLanguage(text),
    outputText: '',
    skipped: false,
  };
}

function isDone(draft: TmnItemDraft) {
  return draft.skipped || Boolean(draft.confirmedLanguage && draft.outputText.trim());
}

function chatTitle(chat: TmnMovedChat) {
  if (chat.chatType === 'private') return 'Private chat';
  if (chat.chatType === 'channel') return 'Channel';
  return 'Group';
}

const TmnChatTab = () => {
  const { chats, activeChatKey, submitProgress, config, error } = useTmnStore();
  const chat = chats.find((item) => item.localKey === activeChatKey) || chats[0];
  const timerRef = useRef<number>();

  const paused = config?.chat_workspace_enabled === false;

  const doneCount = useMemo(() => {
    if (!chat) return 0;
    return chat.items.filter((item) => isDone(draftFor(chat, item.localId, item.kind, item.text))).length;
  }, [chat]);

  const persistDraft = useLastCallback(async (next: TmnMovedChat, withPhotos = false) => {
    try {
      const photoKeys: Record<string, string> = {};
      if (withPhotos) {
        for (const item of next.items) {
          if (item.kind !== 'photo') continue;
          const lookup = next.photoLookup[item.localId];
          if (!lookup) continue;
          const blob = await blobForPhotoMessage(lookup.chatId, lookup.messageId);
          if (!blob) continue;
          const contentType = blob.type || 'image/jpeg';
          const presign = await tmnPresign(contentType, blob.size);
          await tmnPutUpload(presign.upload_url, blob, contentType);
          photoKeys[item.localId] = presign.key;
        }
      }
      let serverId = next.serverId;
      if (!serverId) {
        const created = await tmnCreateChat({
          chat_type: next.chatType,
          sector: next.sector,
          consent_confirmed: true,
          items: next.items.map((item, index) => ({
            position: index + 1,
            kind: item.kind,
            speaker_label: item.speaker,
            source_text: item.kind === 'text' ? item.text : undefined,
            photo_key: photoKeys[item.localId],
            detected_language: guessLanguage(item.text),
          })),
        });
        serverId = created.id;
        updateMovedChat(next.localKey, { serverId });
      }
      if (!serverId) return;
      const latest = getTmnState().chats.find((item) => item.localKey === next.localKey) || next;
      await tmnPutChatItems(serverId, {
        summary_text: latest.summaryText || undefined,
        items: latest.items.map((item, index) => {
          const draft = draftFor(latest, item.localId, item.kind, item.text);
          return {
            position: index + 1,
            confirmed_language: draft.confirmedLanguage === 'No text' ? undefined : draft.confirmedLanguage,
            output_text: draft.outputText,
            skipped: draft.skipped || draft.confirmedLanguage === 'No text',
            photo_key: photoKeys[item.localId],
          };
        }),
      });
    } catch (err) {
      patchTmnState({ error: err instanceof Error ? err.message : 'Draft save failed' });
    }
  });

  const scheduleSave = useLastCallback((next: TmnMovedChat) => {
    window.clearTimeout(timerRef.current);
    timerRef.current = window.setTimeout(() => {
      void persistDraft(next);
    }, 800);
  });

  useEffect(() => () => window.clearTimeout(timerRef.current), []);

  const patchItem = useLastCallback((localId: string, patch: Partial<TmnItemDraft>) => {
    if (!chat) return;
    const drafts = {
      ...chat.drafts,
      [localId]: { ...draftFor(chat, localId, 'text'), ...patch },
    };
    const next = { ...chat, drafts };
    updateMovedChat(chat.localKey, { drafts });
    scheduleSave(next);
  });

  const handleSector = useLastCallback((sector: string) => {
    if (!chat) return;
    const next = { ...chat, sector };
    updateMovedChat(chat.localKey, { sector });
    scheduleSave(next);
  });

  const handleSummary = useLastCallback((summaryText: string) => {
    if (!chat) return;
    const next = { ...chat, summaryText };
    updateMovedChat(chat.localKey, { summaryText });
    scheduleSave(next);
  });

  const handleConsent = useLastCallback((consent: boolean) => {
    if (!chat) return;
    updateMovedChat(chat.localKey, { consent });
  });

  const handleSubmit = useLastCallback(async () => {
    if (!chat || !chat.consent) return;
    patchTmnState({ submitProgress: TMN_STRINGS.submitting, lastSubmitOk: false, error: undefined });
    try {
      await persistDraft(chat, true);
      const latest = getTmnState().chats.find((item) => item.localKey === chat.localKey) || chat;
      if (!latest.serverId) throw new Error('Could not create chat');
      await tmnSubmitChat(latest.serverId);
      updateMovedChat(chat.localKey, { submitted: true });
      patchTmnState({ submitProgress: undefined, lastSubmitOk: false });
    } catch (err) {
      patchTmnState({
        submitProgress: undefined,
        error: err instanceof Error ? err.message : 'Submit failed',
      });
    }
  });

  if (paused) return <p className={styles.pad}>{TMN_STRINGS.featurePaused}</p>;
  if (!chat) return <p className={styles.pad}>{TMN_STRINGS.noSnapshot}</p>;
  if (chat.submitted) {
    return (
      <div className={styles.panel}>
        <div className={styles.successCard}>
          <p className={styles.lead}>{TMN_STRINGS.submittedThanks}</p>
          <p className={styles.hint}>This chat is sent. Open another chat on the left to keep working.</p>
        </div>
      </div>
    );
  }

  const canSubmit = chat.consent && !submitProgress;

  return (
    <div className={styles.panel}>
      <div className={styles.toolbar}>
        <div className={styles.toolTitleBlock}>
          <div className={styles.toolTitle}>{chatTitle(chat)}</div>
          <div className={styles.hint}>{TMN_STRINGS.namesHidden}</div>
        </div>
        <label className={styles.toolField}>
          <span>{TMN_STRINGS.sector}</span>
          <select
            className={styles.compactSelect}
            value={chat.sector}
            onChange={(e) => handleSector(e.currentTarget.value)}
          >
            {TMN_SECTORS.map((sector) => (
              <option key={sector.id} value={sector.id}>{sector.label}</option>
            ))}
          </select>
        </label>
        <label className={styles.toolField}>
          <span>{TMN_STRINGS.writeIn}</span>
          <select className={styles.compactSelect} value="isiZulu" disabled>
            <option value="isiZulu">{TMN_STRINGS.writeInZulu}</option>
          </select>
        </label>
      </div>
      <div className={styles.banner}>
        <Checkbox
          label={TMN_STRINGS.consentBanner}
          checked={chat.consent}
          onCheck={handleConsent}
        />
      </div>
      <div className={buildClassName(styles.scroll, 'custom-scroll')}>
        {chat.items.map((item, index) => {
          const draft = draftFor(chat, item.localId, item.kind, item.text);
          const lookup = chat.photoLookup[item.localId];
          const preview = lookup ? photoPreviewUrl(lookup.chatId, lookup.messageId) : undefined;
          const chips = item.kind === 'photo' ? TMN_PHOTO_CHIPS : TMN_LANG_CHIPS;
          const isZulu = draft.confirmedLanguage === 'isiZulu';
          const done = isDone(draft);
          const detected = item.kind === 'text' ? guessLanguage(item.text) : undefined;

          const languageRow = (
            <div className={styles.langRow}>
              <span className={styles.hint}>{TMN_STRINGS.confirmLanguage}</span>
              <div className={styles.chips}>
                {chips.map((chip) => (
                  <button
                    type="button"
                    key={chip}
                    className={buildClassName(styles.chip, draft.confirmedLanguage === chip && styles.chipOn)}
                    onClick={() => patchItem(item.localId, {
                      confirmedLanguage: chip,
                      skipped: chip === 'No text',
                    })}
                  >
                    {chip}
                  </button>
                ))}
              </div>
              {detected && (
                <span className={styles.hint}>· {TMN_STRINGS.autoDetected}</span>
              )}
            </div>
          );

          const output = (
            <TextArea
              label={
                item.kind === 'photo'
                  ? TMN_STRINGS.photoMessage
                  : (isZulu ? TMN_STRINGS.confirmZulu : TMN_STRINGS.translateToZulu)
              }
              value={draft.outputText}
              placeholder={TMN_STRINGS.writeIsiZulu}
              onChange={(e) => patchItem(item.localId, { outputText: e.currentTarget.value, skipped: false })}
            />
          );

          const skip = (
            <div className={styles.cardActions}>
              <Button
                size="tiny"
                isRectangular
                noForcedUpperCase
                disabled={draft.skipped}
                onClick={() => patchItem(item.localId, { skipped: true, outputText: draft.outputText })}
              >
                {draft.skipped ? 'Skipped' : TMN_STRINGS.skip}
              </Button>
            </div>
          );

          return (
            <div
              className={buildClassName(styles.card, done && styles.cardDone)}
              key={item.localId}
            >
              <div className={styles.cardHead}>
                <div className={styles.speaker}>
                  {item.speaker} · {item.kind === 'photo' ? 'Photo' : 'Text'}
                </div>
                <span className={buildClassName(styles.itemIndex, done && styles.itemDone)}>
                  {done ? 'Done' : `Item ${index + 1} of ${chat.items.length}`}
                </span>
              </div>
              {item.kind === 'photo' ? (
                <div className={styles.photoRow}>
                  {preview
                    ? <img src={preview} alt="" className={styles.photo} />
                    : <div className={styles.photoPh}>Photo</div>}
                  <div className={styles.photoFields}>
                    {languageRow}
                    {output}
                    {skip}
                  </div>
                </div>
              ) : (
                <>
                  <p className={styles.source}>{item.text}</p>
                  {languageRow}
                  {output}
                  {skip}
                </>
              )}
            </div>
          );
        })}
        <div className={styles.card}>
          <TextArea
            label={TMN_STRINGS.summaryTitle}
            value={chat.summaryText}
            placeholder={TMN_STRINGS.summaryPlaceholder}
            onChange={(e) => handleSummary(e.currentTarget.value)}
          />
        </div>
      </div>
      <div className={styles.footer}>
        <div className={styles.footerMeta}>
          <span>
            {TMN_STRINGS.doneOf(doneCount, chat.items.length)}
            {' · '}
            {submitProgress || TMN_STRINGS.draftSaved}
          </span>
          {error && <span className={styles.error}>{error}</span>}
          {!chat.consent && <span className={styles.hint}>{TMN_STRINGS.consentToSubmit}</span>}
          {chat.consent && <span className={styles.hint}>{TMN_STRINGS.submitHint}</span>}
        </div>
        <div className={styles.footerActions}>
          <Button
            color="primary"
            pill
            className={styles.submitBtn}
            noForcedUpperCase
            disabled={!canSubmit}
            isLoading={Boolean(submitProgress)}
            onClick={handleSubmit}
          >
            {submitProgress ? TMN_STRINGS.submitting : TMN_STRINGS.submitItems(doneCount)}
          </Button>
        </div>
      </div>
    </div>
  );
};

export default memo(TmnChatTab);
