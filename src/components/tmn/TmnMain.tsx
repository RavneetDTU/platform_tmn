import { memo } from '../../lib/teact/teact';

import type { TmnWorkspaceTab } from '../../tmn/types';

import buildClassName from '../../util/buildClassName';
import { patchTmnState, useTmnStore } from '../../tmn/store';
import { TMN_STRINGS } from '../../tmn/strings';

import useAppLayout from '../../hooks/useAppLayout';

import TmnChatTab from './TmnChatTab';
import TmnGuideTab from './TmnGuideTab';
import TmnPaymentsTab from './TmnPaymentsTab';
import TmnTasksTab from './TmnTasksTab';

import styles from './Tmn.module.scss';

const TABS: { id: TmnWorkspaceTab; label: string }[] = [
  { id: 'chat', label: TMN_STRINGS.tabChat },
  { id: 'tasks', label: TMN_STRINGS.tabTasks },
  { id: 'payments', label: TMN_STRINGS.tabPayments },
];

const TmnMain = () => {
  const { isMobile } = useAppLayout();
  const { activeTab, gate } = useTmnStore();

  if (activeTab === 'guide') {
    if (isMobile) return undefined;
    return (
      <div className={styles.middleFill}>
        <TmnGuideTab />
      </div>
    );
  }

  if (gate !== 'ready') return undefined;

  return (
    <div className={styles.middleFill}>
      <div className={styles.workspace}>
        <div className={styles.tabs}>
          {TABS.map((tab) => (
            <button
              type="button"
              key={tab.id}
              className={buildClassName(styles.tab, activeTab === tab.id && styles.tabOn)}
              onClick={() => patchTmnState({ activeTab: tab.id })}
            >
              {tab.label}
            </button>
          ))}
        </div>
        <div className={styles.workspaceBody}>
          {activeTab === 'chat' && <TmnChatTab />}
          {activeTab === 'tasks' && <TmnTasksTab />}
          {activeTab === 'payments' && <TmnPaymentsTab />}
        </div>
      </div>
    </div>
  );
};

export default memo(TmnMain);
