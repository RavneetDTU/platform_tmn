import { memo } from '../../lib/teact/teact';

import buildClassName from '../../util/buildClassName';
import { TMN_SECTORS } from '../../tmn/constants';
import { patchTmnState, tmnLogout, useTmnStore } from '../../tmn/store';
import { TMN_STRINGS } from '../../tmn/strings';

import useAppLayout from '../../hooks/useAppLayout';
import useHistoryBack from '../../hooks/useHistoryBack';

import Button from '../ui/Button';
import TmnGuideTab, { TmnGuideToc } from './TmnGuideTab';
import TmnMain from './TmnMain';
import TmnOnboarding from './TmnOnboarding';
import TmnSignIn from './TmnSignIn';

import styles from './Tmn.module.scss';

const AVATAR_CLASS = {
  group: styles.avatar_group,
  channel: styles.avatar_channel,
  private: styles.avatar_private,
};

type OwnProps = {
  isActive?: boolean;
  onReset: () => void;
};

const TmnColumn = ({ isActive, onReset }: OwnProps) => {
  const { isMobile } = useAppLayout();
  const {
    gate, activeTab, chats, activeChatKey, stats, me,
  } = useTmnStore();

  useHistoryBack({
    isActive,
    onBack: onReset,
  });

  const title = activeTab === 'guide'
    ? TMN_STRINGS.guideHeader
    : gate === 'signin'
      ? TMN_STRINGS.signInTitle
      : gate === 'onboarding'
        ? TMN_STRINGS.onboardingTitle
        : activeTab === 'tasks'
          ? TMN_STRINGS.tabTasks
          : activeTab === 'payments'
            ? TMN_STRINGS.tabPayments
            : TMN_STRINGS.tabChat;

  return (
    <div className={styles.root} id="TmnColumn">
      <div className={styles.header}>
        <Button
          round
          size="smaller"
          color="translucent"
          iconName="arrow-left"
          ariaLabel="Back"
          onClick={onReset}
        />
        <h3 className={styles.headerTitle}>{title}</h3>
      </div>
      <div className={buildClassName(styles.body, 'custom-scroll')}>
        {activeTab === 'guide' && (
          <>
            <TmnGuideToc />
            {isMobile && <TmnGuideTab embedded />}
          </>
        )}
        {activeTab !== 'guide' && gate === 'signin' && <TmnSignIn />}
        {activeTab !== 'guide' && gate === 'onboarding' && <TmnOnboarding />}
        {activeTab !== 'guide' && gate === 'loading' && (
          <p className={styles.pad}>
            {TMN_STRINGS.signInTitle}
            …
          </p>
        )}
        {gate === 'ready' && activeTab === 'chat' && (
          <>
            <p className={styles.intro}>{TMN_STRINGS.chatListLead}</p>
            {chats.map((chat) => {
              const done = chat.items.filter((item) => {
                const draft = chat.drafts[item.localId];
                return Boolean(draft && (draft.skipped || draft.outputText.trim()));
              }).length;
              const sector = TMN_SECTORS.find((item) => item.id === chat.sector)?.label || chat.sector;
              const kind = chat.chatType === 'private' ? 'Private chat'
                : chat.chatType === 'channel' ? 'Channel' : 'Group';
              const initials = chat.chatType === 'private' ? 'PC'
                : chat.chatType === 'channel' ? 'CH' : 'GR';
              const ratio = chat.items.length ? done / chat.items.length : 0;
              return (
                <div
                  key={chat.localKey}
                  className={buildClassName(styles.listItem, activeChatKey === chat.localKey && styles.listItemOn)}
                  onClick={() => patchTmnState({
                    activeChatKey: chat.localKey,
                    activeTab: 'chat',
                    lastSubmitOk: false,
                  })}
                >
                  <div className={buildClassName(styles.avatar, AVATAR_CLASS[chat.chatType])}>
                    {initials}
                  </div>
                  <div className={styles.listMeta}>
                    <div className={styles.listTitle}>{kind}</div>
                    <div className={styles.listSub}>
                      {chat.chatType}
                      {' '}
                      ·
                      {' '}
                      {sector}
                      {' '}
                      ·
                      {' '}
                      {chat.items.length}
                      {' '}
                      items
                    </div>
                    <div className={styles.progressTrack}>
                      <span style={`width: ${Math.round(ratio * 100)}%`} />
                    </div>
                  </div>
                  <div className={styles.progress}>
                    {chat.submitted ? TMN_STRINGS.sent : `${done}/${chat.items.length}`}
                  </div>
                </div>
              );
            })}
            {!chats.length && <p className={styles.pad}>{TMN_STRINGS.noSnapshot}</p>}
          </>
        )}
        {gate === 'ready' && activeTab === 'tasks' && (
          <div className={styles.pad}>
            <p className={styles.muted}>Work sent by TranslateMe. Transcribe and submit.</p>
            <div className={styles.statsGrid}>
              <div className={styles.statCard}>
                <div className={styles.statValue}>{stats?.done_today ?? 0}</div>
                <div className={styles.statLabel}>{TMN_STRINGS.tasksDoneToday}</div>
              </div>
              <div className={styles.statCard}>
                <div className={styles.statValue}>{stats?.approved_total ?? 0}</div>
                <div className={styles.statLabel}>{TMN_STRINGS.tasksApproved}</div>
              </div>
            </div>
            <SelectLike label={TMN_STRINGS.myLanguage} value={me?.profile?.first_language || 'isiZulu'} />
            <div className={styles.statRow}>
              <span>{TMN_STRINGS.assignedToYou}</span>
              <strong>{stats?.assigned_count ?? 0}</strong>
            </div>
            <div className={styles.statRow}>
              <span>{TMN_STRINGS.openPool}</span>
              <strong>{stats?.open_pool_count ?? 0}</strong>
            </div>
            <div className={styles.statRow}>
              <span>{TMN_STRINGS.waitingReview}</span>
              <strong>{stats?.waiting_review ?? 0}</strong>
            </div>
          </div>
        )}
        {gate === 'ready' && activeTab === 'payments' && (
          <div className={styles.pad}>
            <div className={styles.statCard}>
              <div className={styles.statValue}>{stats?.approved_total ?? 0}</div>
              <div className={styles.statLabel}>{TMN_STRINGS.approvedItems}</div>
            </div>
            <p className={styles.muted}>{TMN_STRINGS.paymentsInfo}</p>
          </div>
        )}
        {gate === 'ready' && activeTab !== 'guide' && (
          <div className={buildClassName(styles.pad, styles.logout)}>
            <Button isText size="smaller" onClick={tmnLogout}>{TMN_STRINGS.logOutTmn}</Button>
          </div>
        )}
        {isMobile && gate === 'ready' && activeTab !== 'guide' && <TmnMain />}
      </div>
    </div>
  );
};

function SelectLike({ label, value }: { label: string; value: string }) {
  return (
    <p className={styles.statRow}>
      <span>{label}</span>
      <strong>{value}</strong>
    </p>
  );
}

export default memo(TmnColumn);
