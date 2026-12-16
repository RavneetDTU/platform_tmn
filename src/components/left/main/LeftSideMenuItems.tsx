import { memo, useMemo } from '../../../lib/teact/teact';
import { getActions, withGlobal } from '../../../global';

import type { ApiUser } from '../../../api/types';
import type { GlobalState } from '../../../global/types';
import type { TmnWorkspaceTab } from '../../../tmn/types';
import type { AnimationLevel, ThemeKey } from '../../../types';
import { LeftColumnContent, SettingsScreens } from '../../../types';

import {
  ANIMATION_LEVEL_MAX,
  ANIMATION_LEVEL_MIN,
  ARCHIVED_FOLDER_ID,
  BETA_CHANGELOG_URL,
  FEEDBACK_URL,
  IS_BETA,
  IS_TEST,
  PRODUCTION_HOSTNAME,
  WEB_VERSION_BASE,
} from '../../../config';
import {
  INITIAL_PERFORMANCE_STATE_MAX,
  INITIAL_PERFORMANCE_STATE_MED,
  INITIAL_PERFORMANCE_STATE_MIN,
} from '../../../global/initialState';
import {
  selectIsNewsFeedAvailable, selectOldWalletBotId, selectTabState, selectTheme, selectUser,
} from '../../../global/selectors';
import { selectPremiumLimit } from '../../../global/selectors/limits';
import { selectSharedSettings } from '../../../global/selectors/sharedState';
import { IS_MULTIACCOUNT_SUPPORTED, IS_TAURI } from '../../../util/browser/globalEnvironment';
import { getPromptInstall } from '../../../util/installPrompt';
import { switchPermanentWebVersion } from '../../../util/permanentWebVersion';
import { getSystemTheme } from '../../../util/systemTheme';
import { patchTmnState, useTmnStore } from '../../../tmn/store';
import { TMN_STRINGS } from '../../../tmn/strings';

import useFlag from '../../../hooks/useFlag';
import { useFolderManagerForUnreadCounters } from '../../../hooks/useFolderManager';
import useLang from '../../../hooks/useLang';
import useLastCallback from '../../../hooks/useLastCallback';

import AttachBotItem from '../../middle/composer/AttachBotItem';
import ConfirmDialog from '../../ui/ConfirmDialog';
import MenuItem from '../../ui/MenuItem';
import MenuSeparator from '../../ui/MenuSeparator';
import NestedMenuItem from '../../ui/NestedMenuItem';
import Switcher from '../../ui/Switcher';
import Toggle from '../../ui/Toggle';
import AccountMenuItems from './AccountMenuItems';

type OwnProps = {
  onSelectSettings: NoneToVoidFunction;
  onSelectContacts: NoneToVoidFunction;
  onSelectNews: NoneToVoidFunction;
  onSelectArchived: NoneToVoidFunction;
  onBotMenuOpened: NoneToVoidFunction;
  onBotMenuClosed: NoneToVoidFunction;
  onSwitchAccount: (url: string) => void;
  footer?: string;
};

type StateProps = {
  animationLevel: AnimationLevel;
  currentUser?: ApiUser;
  theme: ThemeKey;
  canInstall?: boolean;
  attachBots: GlobalState['attachMenu']['bots'];
  accountsTotalLimit: number;
  hasPasscode?: boolean;
  isWalletAvailable?: boolean;
  isNewsFeedAvailable?: boolean;
  oldWalletBotId?: string;
} & Pick<GlobalState, 'currentUserId' | 'archiveSettings'>;

const LeftSideMenuItems = ({
  currentUserId,
  archiveSettings,
  animationLevel,
  theme,
  canInstall,
  attachBots,
  currentUser,
  accountsTotalLimit,
  hasPasscode,
  isWalletAvailable,
  isNewsFeedAvailable,
  oldWalletBotId,
  onSelectArchived,
  onSelectContacts,
  onSelectNews,
  onSelectSettings,
  onBotMenuOpened,
  onBotMenuClosed,
  onSwitchAccount,
  footer,
}: OwnProps & StateProps) => {
  const {
    openChat,
    setSharedSettingOption,
    updatePerformanceSettings,
    openChatByUsername,
    openUrl,
    openChatWithInfo,
    openSettingsScreen,
    openWalletModal,
    openLeftColumnContent,
  } = getActions();
  const lang = useLang();
  const { chats, stats } = useTmnStore(); // TMN
  const [isSwitchToWebKDialogOpen, openSwitchToWebKDialog, closeSwitchToWebKDialog] = useFlag();

  const animationLevelValue = animationLevel !== ANIMATION_LEVEL_MIN
    ? (animationLevel === ANIMATION_LEVEL_MAX ? 'max' : 'mid') : 'min';

  const withOtherVersions = !IS_TAURI && (window.location.hostname === PRODUCTION_HOSTNAME || IS_TEST);

  const archivedUnreadChatsCount = useFolderManagerForUnreadCounters()[ARCHIVED_FOLDER_ID]?.chatsCount || 0;

  const bots = useMemo(() => Object.values(attachBots).filter((bot) => (
    bot.isForSideMenu && bot.id !== oldWalletBotId
  )), [attachBots, oldWalletBotId]);

  const handleOpenWallet = useLastCallback(() => {
    openWalletModal();
  });

  const handleSelectMyProfile = useLastCallback(() => {
    openChatWithInfo({ id: currentUserId, shouldReplaceHistory: true, isOwnProfile: true });
  });

  const handleOpenTmn = useLastCallback((tab: TmnWorkspaceTab) => {
    patchTmnState({ activeTab: tab });
    openLeftColumnContent({ contentKey: LeftColumnContent.Tmn });
  });

  const handleSelectSaved = useLastCallback(() => {
    openChat({ id: currentUserId, shouldReplaceHistory: true });
  });

  const handleDarkModeToggle = useLastCallback((e: React.SyntheticEvent<HTMLElement>) => {
    e.stopPropagation();
    const newTheme = theme === 'light' ? 'dark' : 'light';
    const shouldUseSystemTheme = newTheme === getSystemTheme();

    setSharedSettingOption({ theme: newTheme });
    setSharedSettingOption({ shouldUseSystemTheme });
  });

  const handleAnimationLevelChange = useLastCallback((e: React.SyntheticEvent<HTMLElement>) => {
    e.stopPropagation();

    let newLevel = animationLevel + 1;
    if (newLevel > ANIMATION_LEVEL_MAX) {
      newLevel = ANIMATION_LEVEL_MIN;
    }
    const performanceSettings = newLevel === ANIMATION_LEVEL_MIN
      ? INITIAL_PERFORMANCE_STATE_MIN
      : (newLevel === ANIMATION_LEVEL_MAX ? INITIAL_PERFORMANCE_STATE_MAX : INITIAL_PERFORMANCE_STATE_MED);

    setSharedSettingOption({ animationLevel: newLevel as AnimationLevel, wasAnimationLevelSetManually: true });
    updatePerformanceSettings(performanceSettings);
  });

  const handleChangelogClick = useLastCallback(() => {
    window.open(BETA_CHANGELOG_URL, '_blank', 'noopener,noreferrer');
  });

  const handleSwitchToWebK = useLastCallback((e: React.SyntheticEvent<HTMLElement>) => {
    e.preventDefault();
    if (hasPasscode) {
      openSwitchToWebKDialog();
      return;
    }

    switchPermanentWebVersion('K');
  });

  const handleOpenPasscodeSettings = useLastCallback(() => {
    closeSwitchToWebKDialog();
    openSettingsScreen({ screen: SettingsScreens.PasscodeTurnOff });
  });

  const handleOpenTipsChat = useLastCallback(() => {
    openChatByUsername({ username: lang('TelegramFeaturesUsername') });
  });

  const handleBugReportClick = useLastCallback(() => {
    openUrl({ url: FEEDBACK_URL });
  });

  return (
    <>
      {IS_MULTIACCOUNT_SUPPORTED && currentUser && (
        <>
          <AccountMenuItems
            currentUser={currentUser}
            totalLimit={accountsTotalLimit}
            onSelectCurrent={onSelectSettings}
            onSwitchAccount={onSwitchAccount}
          />
          <MenuSeparator />
        </>
      )}
      <MenuItem
        icon="user"
        onClick={handleSelectMyProfile}
      >
        {lang('MenuMyProfile')}
      </MenuItem>
      <MenuItem
        icon="saved-messages"
        onClick={handleSelectSaved}
        testId="main-menu-saved"
      >
        {lang('MenuSavedMessages')}
      </MenuItem>
      {archiveSettings.isHidden && (
        <MenuItem
          icon="archive"
          onClick={onSelectArchived}
        >
          <span className="menu-item-name">{lang('MenuArchivedChats')}</span>
          {archivedUnreadChatsCount > 0 && (
            <div className="right-badge">{archivedUnreadChatsCount}</div>
          )}
        </MenuItem>
      )}
      <MenuItem
        icon="group"
        onClick={onSelectContacts}
      >
        {lang('MenuContacts')}
      </MenuItem>
      {isNewsFeedAvailable && (
        <MenuItem
          icon="news"
          onClick={onSelectNews}
        >
          {lang('NewsTitle')}
          <span className="menu-item-badge">{lang('New')}</span>
        </MenuItem>
      )}
      {isWalletAvailable && (
        <MenuItem
          icon="gram-outline"
          onClick={handleOpenWallet}
        >
          {lang('WalletMenuItem')}
        </MenuItem>
      )}
      {bots.map((bot) => (
        <AttachBotItem
          bot={bot}
          theme={theme}
          isInSideMenu
          canShowNew
          onMenuOpened={onBotMenuOpened}
          onMenuClosed={onBotMenuClosed}
        />
      ))}
      <MenuItem
        icon="settings"
        onClick={onSelectSettings}
        testId="main-menu-settings"
      >
        {lang('MenuSettings')}
      </MenuItem>
      <MenuSeparator />
      <div className="tmn-menu-label">{TMN_STRINGS.menuGroup}</div>
      <MenuItem
        icon="forums"
        onClick={() => handleOpenTmn('chat')}
      >
        <span className="menu-item-name">{TMN_STRINGS.tabChat}</span>
        {chats.length > 0 && <div className="right-badge">{chats.length}</div>}
      </MenuItem>
      <MenuItem
        icon="list"
        onClick={() => handleOpenTmn('tasks')}
      >
        <span className="menu-item-name">{TMN_STRINGS.tabTasks}</span>
        {Boolean(stats?.assigned_count || stats?.open_pool_count) && (
          <div className="right-badge">{(stats?.assigned_count || 0) + (stats?.open_pool_count || 0)}</div>
        )}
      </MenuItem>
      <MenuItem
        icon="card"
        onClick={() => handleOpenTmn('payments')}
      >
        {TMN_STRINGS.tabPayments}
      </MenuItem>
      <MenuItem
        icon="help"
        onClick={() => handleOpenTmn('guide')}
      >
        {TMN_STRINGS.tabGuide}
      </MenuItem>
      <NestedMenuItem
        icon="more"
        footer={footer}
        submenu={(
          <>
            <MenuItem
              icon="darkmode"
              onClick={handleDarkModeToggle}
            >
              <span className="menu-item-name">{lang('MenuNightMode')}</span>
              <Switcher
                id="darkmode"
                label={lang(theme === 'dark' ? 'AriaMenuDisableNightMode' : 'AriaMenuEnableNightMode')}
                checked={theme === 'dark'}
                noAnimation
              />
            </MenuItem>
            <MenuItem
              icon="animations"
              onClick={handleAnimationLevelChange}
            >
              <span className="menu-item-name">{lang('MenuUIFeaturesSwitch')}</span>
              <Toggle value={animationLevelValue} />
            </MenuItem>
            <MenuSeparator />
            <MenuItem
              icon="help"
              onClick={handleOpenTipsChat}
            >
              {lang('MenuTelegramFeatures')}
            </MenuItem>
            <MenuItem
              icon="bug"
              onClick={handleBugReportClick}
            >
              {lang('MenuReportBug')}
            </MenuItem>
            {IS_BETA && (
              <MenuItem
                icon="permissions"
                onClick={handleChangelogClick}
              >
                {lang('MenuBetaChangelog')}
              </MenuItem>
            )}
            {withOtherVersions && (
              <MenuItem
                icon="K"
                isCharIcon
                href={`${WEB_VERSION_BASE}k`}
                onClick={handleSwitchToWebK}
              >
                {lang('MenuSwitchToK')}
              </MenuItem>
            )}
            {canInstall && (
              <MenuItem
                icon="install"
                onClick={getPromptInstall()}
              >
                {lang('MenuInstallApp')}
              </MenuItem>
            )}
          </>
        )}
      >
        {lang('MenuMore')}
      </NestedMenuItem>
      <div className="tmn-menu-footer">{TMN_STRINGS.appName}</div>
      <ConfirmDialog
        isOpen={isSwitchToWebKDialogOpen}
        title={lang('MenuSwitchToK')}
        text={lang('PasscodeSwitchToKInfo')}
        confirmLabel={lang('Continue')}
        confirmHandler={handleOpenPasscodeSettings}
        onClose={closeSwitchToWebKDialog}
      />
    </>
  );
};

export default memo(withGlobal<OwnProps>(
  (global): Complete<StateProps> => {
    const tabState = selectTabState(global);
    const {
      currentUserId, archiveSettings,
    } = global;
    const { animationLevel } = selectSharedSettings(global);
    const attachBots = global.attachMenu.bots;

    return {
      currentUserId,
      currentUser: selectUser(global, currentUserId!),
      theme: selectTheme(global),
      animationLevel,
      canInstall: Boolean(tabState.canInstall),
      archiveSettings,
      attachBots,
      accountsTotalLimit: selectPremiumLimit(global, 'moreAccounts'),
      hasPasscode: global.passcode.hasPasscode,
      isWalletAvailable: Boolean(global.appConfig.isWalletAvailable),
      isNewsFeedAvailable: selectIsNewsFeedAvailable(global),
      oldWalletBotId: selectOldWalletBotId(global),
    };
  },
)(LeftSideMenuItems));
