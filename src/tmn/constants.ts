export const TMN_SECTORS = [
  { id: 'banking_fintech', label: 'Banking & Fintech' },
  { id: 'healthcare', label: 'Healthcare' },
  { id: 'education', label: 'Education' },
  { id: 'hospitality', label: 'Hospitality' },
] as const;

export const TMN_PROVINCES = [
  'Eastern Cape',
  'Free State',
  'Gauteng',
  'KwaZulu-Natal',
  'Limpopo',
  'Mpumalanga',
  'Northern Cape',
  'North West',
  'Western Cape',
] as const;

export const TMN_FIRST_LANGUAGES = ['isiZulu', 'isiXhosa', 'Sesotho', 'Afrikaans', 'English'] as const;

export const TMN_OTHER_LANGUAGES = ['English', 'isiXhosa', 'Sesotho', 'Afrikaans'] as const;

export const TMN_WRITING_LEVELS = [
  { id: 'native', label: 'Native — I write it every day' },
  { id: 'fluent', label: 'Fluent — I write well' },
  { id: 'intermediate', label: 'I write it often' },
  { id: 'beginner', label: 'I am still learning' },
] as const;

export const TMN_WORK_OPTIONS = [
  'Nurse',
  'Doctor',
  'Teacher',
  'Bank or fintech worker',
  'Hotel or restaurant worker',
  'Student',
  'Translator',
  'Other',
] as const;

export const TMN_LANG_CHIPS = ['isiZulu', 'English', 'Mixed', 'Other'] as const;
export const TMN_PHOTO_CHIPS = ['isiZulu', 'English', 'No text'] as const;

export const TMN_TASK_TYPE_LABELS: Record<string, string> = {
  image_text: 'Image → isiZulu text',
  translate: 'Translate',
  summarise: 'Summarise',
  answer: 'Answer',
  rank: 'Rank',
};
