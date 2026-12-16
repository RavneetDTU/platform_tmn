import { memo, useEffect } from '../../lib/teact/teact';

import useLastCallback from '../../hooks/useLastCallback';
import { tmnGetStats, tmnNextTask, tmnSkipTask, tmnSubmitTask } from '../../tmn/api';
import { TMN_SECTORS, TMN_TASK_TYPE_LABELS } from '../../tmn/constants';
import { TMN_STRINGS } from '../../tmn/strings';
import { patchTmnState, useTmnStore } from '../../tmn/store';

import Button from '../ui/Button';
import TextArea from '../ui/TextArea';

import styles from './Tmn.module.scss';

import buildClassName from '../../util/buildClassName';
import { useState } from '../../lib/teact/teact';

const TmnTasksTab = () => {
  const { currentTask, hasNoTasks, stats, me } = useTmnStore();
  const [answer, setAnswer] = useState('');
  const [busy, setBusy] = useState(false);

  const loadNext = useLastCallback(async () => {
    setBusy(true);
    try {
      const [task, nextStats] = await Promise.all([
        tmnNextTask(),
        tmnGetStats().catch(() => undefined),
      ]);
      patchTmnState({
        currentTask: task,
        hasNoTasks: !task,
        stats: nextStats || getPlaceholderStats(),
      });
      setAnswer('');
    } catch {
      patchTmnState({ hasNoTasks: true });
    } finally {
      setBusy(false);
    }
  });

  const handleSubmit = useLastCallback(async () => {
    if (!currentTask || !answer.trim()) return;
    setBusy(true);
    try {
      await tmnSubmitTask(currentTask.task.id, answer.trim(), 'isiZulu');
      await loadNext();
    } finally {
      setBusy(false);
    }
  });

  useEffect(() => {
    void loadNext();
  }, [loadNext]);

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if ((event.ctrlKey || event.metaKey) && event.key === 'Enter') {
        event.preventDefault();
        void handleSubmit();
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  });

  const handleSkip = useLastCallback(async () => {
    if (!currentTask) return;
    setBusy(true);
    try {
      await tmnSkipTask(currentTask.task.id);
      await loadNext();
    } finally {
      setBusy(false);
    }
  });

  const language = me?.profile?.first_language || 'isiZulu';
  const sectorLabel = TMN_SECTORS.find((item) => item.id === currentTask?.batch.sector)?.label
    || currentTask?.batch.sector;

  return (
    <div className={styles.panel}>
      <div className={buildClassName(styles.scroll, 'custom-scroll', styles.pad)}>
        {hasNoTasks && !currentTask && (
          <p className={styles.lead}>{TMN_STRINGS.noTasks}</p>
        )}
        {currentTask && (
          <>
            <div className={styles.chips}>
              {currentTask.assigned && <span className={buildClassName(styles.chip, styles.chipOn)}>{TMN_STRINGS.assignedToYou}</span>}
              <span className={styles.chip}>{TMN_TASK_TYPE_LABELS[currentTask.batch.task_type] || currentTask.batch.task_type}</span>
              {sectorLabel && <span className={styles.chip}>{sectorLabel}</span>}
            </div>
            <p className={styles.lead}>{currentTask.batch.instructions}</p>
            {currentTask.task.source_text && <div className={styles.card}>{currentTask.task.source_text}</div>}
            {currentTask.task.media_url && (
              currentTask.task.media_url.match(/\.(mp3|ogg|mpeg)(\?|$)/i)
                ? <audio src={currentTask.task.media_url} controls />
                : <img src={currentTask.task.media_url} alt="" className={styles.photo} />
            )}
            <TextArea
              label={`${language} version`}
              value={answer}
              placeholder={`Write it in ${language}`}
              onChange={(e) => setAnswer(e.currentTarget.value)}
            />
          </>
        )}
      </div>
      {currentTask && (
        <div className={styles.footer}>
          <span className={styles.muted}>{TMN_STRINGS.ctrlEnter}</span>
          <div className={styles.footerActions}>
            <Button disabled={busy} onClick={handleSkip}>{TMN_STRINGS.skip}</Button>
            <Button color="primary" isLoading={busy} onClick={handleSubmit}>
              {TMN_STRINGS.submitAndNext}
            </Button>
          </div>
        </div>
      )}
    </div>
  );
};

function getPlaceholderStats() {
  return {
    done_today: 0,
    approved_total: 0,
    assigned_count: 0,
    open_pool_count: 0,
    waiting_review: 0,
  };
}

export default memo(TmnTasksTab);
