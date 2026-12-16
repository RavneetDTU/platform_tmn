import { memo } from '../../../lib/teact/teact';
import { getActions } from '../../../global';

import useHistoryBack from '../../../hooks/useHistoryBack';
import { TMN_PRIVACY_URL, TMN_SOURCE_URL } from '../../../tmn/config';
import { TMN_STRINGS } from '../../../tmn/strings';

import Island, { IslandDescription } from '../../gili/layout/Island';
import Row, { RowDividerInset } from '../../gili/layout/Row';

type OwnProps = {
  isActive?: boolean;
  onReset: () => void;
};

const SettingsAbout = ({ isActive, onReset }: OwnProps) => {
  const { openUrl } = getActions();

  useHistoryBack({
    isActive,
    onBack: onReset,
  });

  return (
    <div className="settings-content custom-scroll">
      <Island>
        <IslandDescription>{TMN_STRINGS.unofficialNotice}</IslandDescription>
        <IslandDescription>{TMN_STRINGS.gplNotice}</IslandDescription>
        <Row
          title={TMN_STRINGS.sourceCode}
          dividerInset={RowDividerInset.Edge}
          onClick={() => openUrl({ url: TMN_SOURCE_URL })}
        />
        <Row
          title={TMN_STRINGS.privacyPolicy}
          dividerInset={RowDividerInset.Edge}
          onClick={() => openUrl({ url: TMN_PRIVACY_URL })}
        />
      </Island>
    </div>
  );
};

export default memo(SettingsAbout);
