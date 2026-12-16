import { memo, useState } from '../../lib/teact/teact';

import useLastCallback from '../../hooks/useLastCallback';
import { tmnAuthStart, tmnAuthVerify, tmnGetMe } from '../../tmn/api';
import { TMN_STRINGS } from '../../tmn/strings';
import { patchTmnState } from '../../tmn/store';

import Button from '../ui/Button';
import InputText from '../ui/InputText';

import nameLogo from '../../assets/tmn-name-logo.png';

import styles from './Tmn.module.scss';

function looksLikeEmail(value: string) {
  return value.includes('@');
}

const TmnSignIn = () => {
  const [identifier, setIdentifier] = useState('');
  const [code, setCode] = useState('');
  const [sent, setSent] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();

  const payloadFor = useLastCallback(() => {
    const value = identifier.trim();
    if (looksLikeEmail(value)) return { email: value };
    return { phone: value };
  });

  const handleSend = useLastCallback(async () => {
    if (!identifier.trim()) return;
    setBusy(true);
    setError(undefined);
    try {
      await tmnAuthStart(payloadFor());
      setSent(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not send code');
    } finally {
      setBusy(false);
    }
  });

  const handleVerify = useLastCallback(async () => {
    if (!code.trim()) return;
    setBusy(true);
    setError(undefined);
    try {
      await tmnAuthVerify({ ...payloadFor(), code: code.trim() });
      const me = await tmnGetMe();
      patchTmnState({ me, gate: me.profile ? 'ready' : 'onboarding', error: undefined });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not sign in');
    } finally {
      setBusy(false);
    }
  });

  return (
    <div className={styles.pad}>
      <div className={styles.logoRow}>
        <img src={nameLogo} alt="" className={styles.logo} />
      </div>
      <p className={styles.lead}>{TMN_STRINGS.signInLead}</p>
      <p className={styles.muted}>{TMN_STRINGS.signInSeparate}</p>
      <InputText
        label={TMN_STRINGS.emailOrPhone}
        value={identifier}
        placeholder="you@example.com"
        onChange={(e) => setIdentifier(e.currentTarget.value)}
      />
      {sent && (
        <InputText
          label={TMN_STRINGS.codeLabel}
          value={code}
          placeholder={TMN_STRINGS.codePlaceholder}
          inputMode="numeric"
          maxLength={6}
          onChange={(e) => setCode(e.currentTarget.value)}
        />
      )}
      {sent && import.meta.env.DEV && (
        <p className={styles.muted}>{TMN_STRINGS.localOtpHint}</p>
      )}
      {error && <p className={styles.error}>{error}</p>}
      {!sent ? (
        <Button color="primary" fluid isLoading={busy} onClick={handleSend}>
          {TMN_STRINGS.sendCode}
        </Button>
      ) : (
        <>
          <Button color="primary" fluid isLoading={busy} onClick={handleVerify}>
            {TMN_STRINGS.signIn}
          </Button>
          <Button isText fluid disabled={busy} onClick={handleSend}>
            {TMN_STRINGS.sendCodeAgain}
          </Button>
        </>
      )}
      <p className={styles.muted}>{TMN_STRINGS.newContributor}</p>
    </div>
  );
};

export default memo(TmnSignIn);
