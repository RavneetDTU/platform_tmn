import { memo, useState } from '../../lib/teact/teact';
import { getActions, getGlobal, withGlobal } from '../../global';

import { MAIN_THREAD_ID } from '../../api/types';
import { LeftColumnContent } from '../../types';
import { selectCurrentMessageList } from '../../global/selectors';

import useLastCallback from '../../hooks/useLastCallback';
import { hasChatConsent, rememberChatConsent } from '../../tmn/consent';
import { sha256Hex } from '../../tmn/hash';
import { buildChatSnapshot } from '../../tmn/snapshot';
import { TMN_STRINGS } from '../../tmn/strings';
import { upsertMovedChat, useTmnStore } from '../../tmn/store';
import { guessLanguage } from '../../tmn/guessLanguage';

import Button from '../ui/Button';
import Checkbox from '../ui/Checkbox';
import ConfirmDialog from '../ui/ConfirmDialog';

type OwnProps = {
  chatId: string;
};

type StateProps = {
  threadId?: number | string;
};

const CopyToWorkspaceButton = ({
  chatId,
  threadId,
}: OwnProps & StateProps) => {
  const { openLeftColumnContent, exitMessageSelectMode } = getActions();
  const { messageCount, config, gate, me } = useTmnStore();
  const [isConsentOpen, setConsentOpen] = useState(false);
  const [agreed, setAgreed] = useState(false);

  const paused = config?.chat_workspace_enabled === false;
  const signedIn = gate === 'ready';
  const resolvedThreadId = threadId ?? MAIN_THREAD_ID;

  const copySnapshot = useLastCallback(async () => {
    exitMessageSelectMode();
    const built = buildChatSnapshot(getGlobal(), chatId, resolvedThreadId, messageCount);
    if (!built) return;
    const localKey = await sha256Hex(chatId);
    const sector = me?.profile?.sectors?.[0] || 'healthcare';
    upsertMovedChat({
      localKey,
      chatType: built.snapshot.chatType,
      sector,
      consent: true,
      items: built.snapshot.items,
      photoLookup: built.photoLookup,
      drafts: Object.fromEntries(built.snapshot.items.map((item) => [item.localId, {
        confirmedLanguage: item.kind === 'photo' ? 'English' : guessLanguage(item.text),
        outputText: '',
        skipped: false,
      }])),
      summaryText: '',
    });
    openLeftColumnContent({ contentKey: LeftColumnContent.Tmn });
  });

  const handleClick = useLastCallback(async (e: React.MouseEvent<HTMLButtonElement>) => {
    e.stopPropagation();
    if (await hasChatConsent(chatId)) {
      void copySnapshot();
      return;
    }
    setAgreed(false);
    setConsentOpen(true);
  });

  const handleConfirm = useLastCallback(async () => {
    if (!agreed) return;
    await rememberChatConsent(chatId);
    setConsentOpen(false);
    void copySnapshot();
  });

  if (paused || !signedIn) return undefined;

  return (
    <>
      <Button
        color="primary"
        size="smaller"
        pill
        onClick={handleClick}
        ariaLabel={TMN_STRINGS.copyToWorkspace}
        testId="tmn-copy-to-workspace"
      >
        {TMN_STRINGS.copyToWorkspace}
      </Button>
      <ConfirmDialog
        isOpen={isConsentOpen}
        title={TMN_STRINGS.consentTitle}
        confirmLabel={TMN_STRINGS.consentConfirm}
        isConfirmDisabled={!agreed}
        confirmHandler={handleConfirm}
        onClose={() => setConsentOpen(false)}
      >
        <p>{TMN_STRINGS.consentBody}</p>
        <Checkbox
          label={TMN_STRINGS.consentCheckbox}
          checked={agreed}
          onCheck={setAgreed}
        />
      </ConfirmDialog>
    </>
  );
};

export default memo(withGlobal<OwnProps>(
  (global, { chatId }): Complete<StateProps> => {
    const current = selectCurrentMessageList(global);
    return {
      threadId: current?.chatId === chatId ? current.threadId : undefined,
    };
  },
)(CopyToWorkspaceButton));
