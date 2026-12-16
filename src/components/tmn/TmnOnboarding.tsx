import { memo, useState } from '../../lib/teact/teact';

import useLastCallback from '../../hooks/useLastCallback';
import { tmnPutProfile } from '../../tmn/api';
import {
  TMN_FIRST_LANGUAGES,
  TMN_OTHER_LANGUAGES,
  TMN_PROVINCES,
  TMN_SECTORS,
  TMN_WORK_OPTIONS,
  TMN_WRITING_LEVELS,
} from '../../tmn/constants';
import { TMN_STRINGS } from '../../tmn/strings';
import { patchTmnState } from '../../tmn/store';

import Button from '../ui/Button';
import Checkbox from '../ui/Checkbox';
import InputText from '../ui/InputText';
import Select from '../ui/Select';

import nameLogo from '../../assets/tmn-name-logo.png';

import styles from './Tmn.module.scss';

import buildClassName from '../../util/buildClassName';

const TmnOnboarding = () => {
  const [username, setUsername] = useState('');
  const [displayName, setDisplayName] = useState('');
  const [province, setProvince] = useState('KwaZulu-Natal');
  const [firstLanguage, setFirstLanguage] = useState('isiZulu');
  const [writingLevel, setWritingLevel] = useState('native');
  const [dialect, setDialect] = useState('');
  const [mixesEnglish, setMixesEnglish] = useState('yes');
  const [other, setOther] = useState<string[]>(['English']);
  const [sectors, setSectors] = useState<string[]>(['healthcare']);
  const [work, setWork] = useState('Nurse');
  const [age, setAge] = useState(false);
  const [terms, setTerms] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();

  const toggleChip = useLastCallback((list: string[], value: string, setter: (next: string[]) => void) => {
    setter(list.includes(value) ? list.filter((item) => item !== value) : [...list, value]);
  });

  const handleSave = useLastCallback(async () => {
    setBusy(true);
    setError(undefined);
    try {
      const me = await tmnPutProfile({
        username: username.trim().toLowerCase(),
        display_name: displayName.trim(),
        province,
        first_language: firstLanguage,
        writing_level: writingLevel,
        dialect: dialect.trim() || undefined,
        mixes_english: mixesEnglish === 'yes',
        other_languages: other,
        sectors,
        work,
        age_confirmed: age,
        terms_accepted: terms,
      });
      patchTmnState({ me, gate: 'ready', activeTab: 'chat' });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not save profile');
    } finally {
      setBusy(false);
    }
  });

  return (
    <div className={styles.pad}>
      <div className={styles.logoRow}>
        <img src={nameLogo} alt="" className={styles.logo} />
      </div>
      <h3>{TMN_STRINGS.onboardingTitle}</h3>
      <p className={styles.muted}>{TMN_STRINGS.onboardingLead}</p>
      <InputText
        label={TMN_STRINGS.username}
        value={username}
        placeholder="sipho_n"
        onChange={(e) => setUsername(e.currentTarget.value)}
      />
      <div className={styles.row2}>
        <InputText
          label={TMN_STRINGS.displayName}
          value={displayName}
          placeholder="How we should call you"
          onChange={(e) => setDisplayName(e.currentTarget.value)}
        />
        <Select label={TMN_STRINGS.province} value={province} onChange={(e) => setProvince(e.currentTarget.value)}>
          {TMN_PROVINCES.map((item) => <option value={item}>{item}</option>)}
        </Select>
      </div>
      <div className={styles.row2}>
        <Select
          label={TMN_STRINGS.firstLanguage}
          value={firstLanguage}
          onChange={(e) => setFirstLanguage(e.currentTarget.value)}
        >
          {TMN_FIRST_LANGUAGES.map((item) => <option value={item}>{item}</option>)}
        </Select>
        <Select
          label={TMN_STRINGS.writingLevel}
          value={writingLevel}
          onChange={(e) => setWritingLevel(e.currentTarget.value)}
        >
          {TMN_WRITING_LEVELS.map((item) => <option value={item.id}>{item.label}</option>)}
        </Select>
      </div>
      <div className={styles.row2}>
        <InputText
          label={TMN_STRINGS.dialect}
          value={dialect}
          placeholder="e.g. Durban, rural KZN"
          onChange={(e) => setDialect(e.currentTarget.value)}
        />
        <Select
          label={TMN_STRINGS.mixesEnglish}
          value={mixesEnglish}
          onChange={(e) => setMixesEnglish(e.currentTarget.value)}
        >
          <option value="yes">Yes, often</option>
          <option value="no">No</option>
        </Select>
      </div>
      <p className={styles.muted}>{TMN_STRINGS.otherLanguages}</p>
      <div className={styles.chips}>
        {TMN_OTHER_LANGUAGES.map((lang) => (
          <button
            type="button"
            className={buildClassName(styles.chip, other.includes(lang) && styles.chipOn)}
            onClick={() => toggleChip(other, lang, setOther)}
          >
            {lang}
          </button>
        ))}
      </div>
      <p className={styles.muted}>{TMN_STRINGS.sectors}</p>
      <div className={styles.chips}>
        {TMN_SECTORS.map((sector) => (
          <button
            type="button"
            className={buildClassName(styles.chip, sectors.includes(sector.id) && styles.chipOn)}
            onClick={() => toggleChip(sectors, sector.id, setSectors)}
          >
            {sector.label}
          </button>
        ))}
      </div>
      <Select label={TMN_STRINGS.work} value={work} onChange={(e) => setWork(e.currentTarget.value)}>
        {TMN_WORK_OPTIONS.map((item) => <option value={item}>{item}</option>)}
      </Select>
      <div className={styles.checkRow}>
        <Checkbox label={TMN_STRINGS.ageConfirm} checked={age} onCheck={setAge} />
      </div>
      <div className={styles.checkRow}>
        <Checkbox label={TMN_STRINGS.termsConfirm} checked={terms} onCheck={setTerms} />
      </div>
      {error && <p className={styles.error}>{error}</p>}
      <Button color="primary" fluid isLoading={busy} onClick={handleSave}>
        {TMN_STRINGS.finishStart}
      </Button>
    </div>
  );
};

export default memo(TmnOnboarding);
