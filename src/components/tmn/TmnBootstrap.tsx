import { memo, useEffect } from '../../lib/teact/teact';

import { tmnGetConfig, tmnGetMe, tmnGetStats, readTmnAuth } from '../../tmn/api';
import { patchTmnState, tmnLogout } from '../../tmn/store';

const TmnBootstrap = () => {
  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const config = await tmnGetConfig();
        if (!cancelled) patchTmnState({ config });
      } catch {
        // config is public; ignore offline
      }
      if (!readTmnAuth()) {
        if (!cancelled) patchTmnState({ gate: 'signin' });
        return;
      }
      try {
        const [me, stats] = await Promise.all([
          tmnGetMe(),
          tmnGetStats().catch(() => undefined),
        ]);
        if (cancelled) return;
        patchTmnState({
          me,
          stats,
          gate: me.profile ? 'ready' : 'onboarding',
        });
      } catch {
        if (!cancelled) tmnLogout();
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  return undefined;
};

export default memo(TmnBootstrap);
