import { memo, useEffect } from '../../lib/teact/teact';

import type { TmnGuideLang } from '../../tmn/types';

import buildClassName from '../../util/buildClassName';
import {
  GUIDE,
  GUIDE_ACTIVE_STEP,
  GUIDE_SECTION_IDS,
  GUIDE_SUPPORT_EMAIL,
  type GuideBlock,
  type GuideSectionId,
} from '../../tmn/guideContent';
import { getTmnState, patchTmnState, useTmnStore } from '../../tmn/store';

import useLastCallback from '../../hooks/useLastCallback';

import styles from './Tmn.module.scss';

type OwnProps = {
  embedded?: boolean;
};

function scrollToSection(id: GuideSectionId) {
  document.getElementById(`tmn-guide-${id}`)?.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

export function TmnGuideToc() {
  const { guideLang, guideSection } = useTmnStore();
  const copy = GUIDE[guideLang];

  const handleJump = useLastCallback((id: GuideSectionId) => {
    patchTmnState({ guideSection: id });
    scrollToSection(id);
  });

  return (
    <nav className={styles.toc} aria-label={copy.tocLabel}>
      <p className={styles.tocLabel}>{copy.tocLabel}</p>
      {GUIDE_SECTION_IDS.map((id) => (
        <button
          type="button"
          key={id}
          className={buildClassName(styles.tocItem, guideSection === id && styles.tocItemOn)}
          onClick={() => handleJump(id)}
        >
          {copy.sections[id].nav}
        </button>
      ))}
    </nav>
  );
}

const TmnGuideTab = ({ embedded }: OwnProps) => {
  const { guideLang } = useTmnStore();
  const copy = GUIDE[guideLang];

  const setLang = useLastCallback((next: TmnGuideLang) => {
    patchTmnState({ guideLang: next });
  });

  useEffect(() => {
    const nodes = GUIDE_SECTION_IDS
      .map((id) => document.getElementById(`tmn-guide-${id}`))
      .filter((node): node is HTMLElement => Boolean(node));
    if (!nodes.length) return undefined;

    const observer = new IntersectionObserver((entries) => {
      const visible = entries
        .filter((entry) => entry.isIntersecting)
        .sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top);
      const id = visible[0]?.target.getAttribute('id')?.replace('tmn-guide-', '') as GuideSectionId | undefined;
      if (id && GUIDE_SECTION_IDS.includes(id) && id !== getTmnState().guideSection) {
        patchTmnState({ guideSection: id });
      }
    }, { rootMargin: '-15% 0px -65% 0px', threshold: [0, 0.25, 1] });

    nodes.forEach((node) => observer.observe(node));
    return () => observer.disconnect();
  }, [guideLang]);

  const article = (
    <article className={styles.guideArticle}>
      <div className={styles.guideLangBar}>
        <button
          type="button"
          className={buildClassName(styles.chip, guideLang === 'en' && styles.chipOn)}
          onClick={() => setLang('en')}
        >
          {copy.langEnglish}
        </button>
        <button
          type="button"
          className={buildClassName(styles.chip, guideLang === 'zu' && styles.chipOn)}
          onClick={() => setLang('zu')}
        >
          {copy.langZulu}
        </button>
      </div>
      <p className={styles.guideKicker}>TRANSLATEME · 2026</p>
      <h2 className={styles.guideTitle}>{copy.pageTitle}</h2>
      <p className={styles.guideIntro}>{copy.intro}</p>
      <ol className={styles.guideSteps}>
        {copy.steps.map((step, index) => (
          <li
            key={step.title}
            className={buildClassName(styles.guideStep, index === GUIDE_ACTIVE_STEP && styles.guideStepOn)}
          >
            <strong>{step.title}</strong>
            <span>{step.blurb}</span>
          </li>
        ))}
      </ol>
      {GUIDE_SECTION_IDS.map((id) => {
        const section = copy.sections[id];
        return (
          <section key={id} id={`tmn-guide-${id}`} className={styles.guideSection}>
            <h3>{section.title}</h3>
            {section.blocks.map((block, index) => (
              <GuideBlockView key={index} block={block} />
            ))}
          </section>
        );
      })}
    </article>
  );

  if (embedded) {
    return article;
  }

  return (
    <div className={styles.panel}>
      <div className={buildClassName(styles.scroll, styles.guideScroll, 'custom-scroll')}>
        {article}
      </div>
    </div>
  );
};

function GuideBlockView({ block }: { block: GuideBlock }) {
  if (block.type === 'paras') {
    return (
      <>
        {block.text.map((line) => <p key={line} className={styles.guideBody}>{withEmail(line)}</p>)}
      </>
    );
  }

  if (block.type === 'bullets') {
    return (
      <ul className={styles.guideList}>
        {block.items.map((item) => <li key={item}>{withEmail(item)}</li>)}
      </ul>
    );
  }

  if (block.type === 'cards') {
    return (
      <div className={styles.guideCards}>
        {block.items.map((item) => (
          <div key={item.title} className={styles.guideWay}>
            <h4>{item.title}</h4>
            <p>{item.body}</p>
          </div>
        ))}
      </div>
    );
  }

  if (block.type === 'steps') {
    return (
      <ol className={styles.guideNumbered}>
        {block.items.map((item, index) => (
          <li key={item.title}>
            <span className={styles.guideNum}>{index + 1}</span>
            <div>
              <p className={styles.guideStepTitle}>{item.title}</p>
              {item.body && <p className={styles.guideBody}>{item.body}</p>}
              {item.bullets && (
                <ul className={styles.guideList}>
                  {item.bullets.map((bullet) => <li key={bullet}>{bullet}</li>)}
                </ul>
              )}
            </div>
          </li>
        ))}
      </ol>
    );
  }

  if (block.type === 'table') {
    return (
      <div className={styles.guideTableWrap}>
        <table className={styles.guideTable}>
          <thead>
            <tr>
              <th>{block.headers[0]}</th>
              <th>{block.headers[1]}</th>
            </tr>
          </thead>
          <tbody>
            {block.rows.map((row) => (
              <tr key={row[0]}>
                <th>{row[0]}</th>
                <td>{row[1]}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    );
  }

  if (block.type === 'split') {
    return (
      <div className={styles.guideSplit}>
        <div className={styles.guideDo}>
          <h4>{block.left.title}</h4>
          <ul>
            {block.left.items.map((item) => <li key={item}>{item}</li>)}
          </ul>
        </div>
        <div className={styles.guideDont}>
          <h4>{block.right.title}</h4>
          <ul>
            {block.right.items.map((item) => <li key={item}>{item}</li>)}
          </ul>
        </div>
      </div>
    );
  }

  if (block.type === 'tokens') {
    return (
      <>
        <p className={styles.guideBody}>{block.lead}</p>
        <div className={styles.guideTokens}>
          {block.items.map((token) => (
            <code key={token} className={styles.guideToken}>{token}</code>
          ))}
        </div>
        <p className={styles.guideBody}>{block.after}</p>
      </>
    );
  }

  return (
    <dl className={styles.guideQa}>
      {block.items.map((item) => (
        <div key={item.q}>
          <dt>{item.q}</dt>
          <dd>{withEmail(item.a)}</dd>
        </div>
      ))}
    </dl>
  );
}

function withEmail(text: string) {
  const email = GUIDE_SUPPORT_EMAIL;
  const index = text.indexOf(email);
  if (index < 0) return text;
  return (
    <>
      {text.slice(0, index)}
      <a href={`mailto:${email}`}>{email}</a>
      {text.slice(index + email.length)}
    </>
  );
}

export default memo(TmnGuideTab);
