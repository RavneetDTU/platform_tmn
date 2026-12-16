import { memo, useEffect } from '../../../lib/teact/teact';
import { getActions } from '../../../global';

import { LeftColumnContent } from '../../../types';

type OwnProps = {
  isActive?: boolean;
  onReset: () => void;
};

const SettingsTmnWorkspace = ({ isActive }: OwnProps) => {
  const { openLeftColumnContent } = getActions();

  useEffect(() => {
    if (isActive) {
      openLeftColumnContent({ contentKey: LeftColumnContent.Tmn });
    }
  }, [isActive, openLeftColumnContent]);

  return undefined;
};

export default memo(SettingsTmnWorkspace);
