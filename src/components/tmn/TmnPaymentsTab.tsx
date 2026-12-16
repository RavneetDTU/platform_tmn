import { memo, useState } from '../../lib/teact/teact';
import { getActions } from '../../global';

import { LeftColumnContent } from '../../types';

import buildClassName from '../../util/buildClassName';
import { patchTmnState, useTmnStore } from '../../tmn/store';
import { TMN_STRINGS } from '../../tmn/strings';

import useLastCallback from '../../hooks/useLastCallback';

import Button from '../ui/Button';
import InputText from '../ui/InputText';
import Select from '../ui/Select';

import styles from './Tmn.module.scss';

const TmnPaymentsTab = () => {
  const { openLeftColumnContent } = getActions();
  const { me } = useTmnStore();
  const [payout, setPayout] = useState('tmn_token');
  const blocked = me?.user.status !== 'approved';

  const handleClose = useLastCallback(() => {
    openLeftColumnContent({ contentKey: LeftColumnContent.ChatList });
  });

  const handleTasks = useLastCallback(() => {
    patchTmnState({ activeTab: 'tasks' });
  });

  return (
    <div className={styles.panel} style="position: relative">
      <div className={buildClassName(styles.scroll, styles.pad, blocked && styles.dim)}>
        <h3>{TMN_STRINGS.tabPayments}</h3>
        {me?.user.status === 'approved' ? (
          <p className={styles.lead}>{TMN_STRINGS.paymentsSoon}</p>
        ) : (
          <>
            <p className={styles.muted}>{TMN_STRINGS.paymentsInfo}</p>
            <InputText label="Full name" value="" />
            <InputText label="Email" value="" />
            <InputText label="Phone (optional)" value="" />
            <Select
              label="Preferred payout"
              value={payout}
              onChange={(e) => setPayout(e.currentTarget.value)}
            >
              <option value="tmn_token">TMN token</option>
              <option value="bank_transfer">Bank transfer</option>
            </Select>
          </>
        )}
      </div>
      {blocked && (
        <div className={styles.overlay}>
          <div className={styles.modal}>
            <div className={styles.modalIcon}>⏱</div>
            <h3>{TMN_STRINGS.underReviewTitle}</h3>
            <p className={styles.muted}>{TMN_STRINGS.underReviewBody}</p>
            <p className={styles.muted}>{TMN_STRINGS.underReviewNote}</p>
            <div className={styles.actions}>
              <Button onClick={handleClose}>{TMN_STRINGS.close}</Button>
              <Button color="primary" onClick={handleTasks}>{TMN_STRINGS.goToTasks}</Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default memo(TmnPaymentsTab);
