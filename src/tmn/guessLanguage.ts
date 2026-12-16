export function guessLanguage(text?: string): 'isiZulu' | 'English' | 'Mixed' | 'Other' {
  if (!text) return 'English';
  const sample = text.trim();
  if (!sample) return 'English';
  const zulish = /\b(ukuthi|ngoba|kahle|impilo|umtholampilo|nansi|yebo|cha|sawubona|ngiyabonga)\b/i;
  const english = /\b(the|and|for|with|this|that|clinic|vaccine|please|bring)\b/i;
  const hasZu = zulish.test(sample);
  const hasEn = english.test(sample);
  if (hasZu && hasEn) return 'Mixed';
  if (hasZu) return 'isiZulu';
  if (/[A-Za-z]/.test(sample)) return 'English';
  return 'Other';
}
