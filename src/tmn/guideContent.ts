/* eslint-disable @stylistic/max-len */
import type { TmnGuideLang } from './types';

export type GuideSectionId =
  | 'getting-started'
  | 'two-ways'
  | 'chat-workspace'
  | 'doing-tasks'
  | 'translate-well'
  | 'privacy'
  | 'after-submit'
  | 'payments'
  | 'quick-answers';

export const GUIDE_SECTION_IDS: GuideSectionId[] = [
  'getting-started',
  'two-ways',
  'chat-workspace',
  'doing-tasks',
  'translate-well',
  'privacy',
  'after-submit',
  'payments',
  'quick-answers',
];

export const GUIDE_SUPPORT_EMAIL = 'support@Translateme.network';
export const GUIDE_PRIVACY_TOKENS = ['[NAME]', '[PHONE]', '[ID]', '[ADDRESS]', '[ACCOUNT]'] as const;
export const GUIDE_ACTIVE_STEP = 3;

export type GuideBlock =
  | { type: 'paras'; text: string[] }
  | { type: 'bullets'; items: string[] }
  | { type: 'cards'; items: { title: string; body: string }[] }
  | { type: 'steps'; items: { title: string; body?: string; bullets?: string[] }[] }
  | { type: 'table'; headers: [string, string]; rows: [string, string][] }
  | { type: 'split'; left: { title: string; items: string[] }; right: { title: string; items: string[] } }
  | { type: 'tokens'; lead: string; items: readonly string[]; after: string }
  | { type: 'qa'; items: { q: string; a: string }[] };

export type GuideCopy = {
  pageTitle: string;
  intro: string;
  tocLabel: string;
  langEnglish: string;
  langZulu: string;
  steps: { title: string; blurb: string }[];
  sections: Record<GuideSectionId, { nav: string; title: string; blocks: GuideBlock[] }>;
};

const EN: GuideCopy = {
  pageTitle: 'How TranslateMe works',
  intro:
    'You help build a first isiZulu language model for South Africa. Your translations and transcriptions train a language model so it can become a trustworthy assistant in healthcare and other jobs. This guide shows your work from sign-in to payout.',
  tocLabel: 'On this page',
  langEnglish: 'English',
  langZulu: 'isiZulu',
  steps: [
    { title: 'Set up', blurb: 'Sign in and fill your profile' },
    { title: 'Work', blurb: 'Chat Workspace or Tasks' },
    { title: 'Submit', blurb: 'Send what you translated' },
    { title: 'Checked', blurb: 'Team then experts look at it' },
    { title: 'Paid', blurb: 'Approved work is paid' },
  ],
  sections: {
    'getting-started': {
      nav: 'Getting started',
      title: '1. Getting started',
      blocks: [
        {
          type: 'bullets',
          items: [
            'Sign in to TranslateMe. Open this app from the menu. Sign in with your email or phone. We send a 6-digit code. This is separate from Telegram. We never see your Telegram account.',
            'Fill in your profile once. Username, first language, writing level and sectors. We then send you work that fits.',
            'Your account starts under review. You can work straight away. We check every new contributor before we pay. Your approved work is saved.',
          ],
        },
      ],
    },
    'two-ways': {
      nav: 'Two ways to work',
      title: '2. Two ways to work',
      blocks: [
        {
          type: 'cards',
          items: [
            {
              title: 'Chat Workspace',
              body: 'Bring your own chats from Telegram. You move a group, channel or private chat here, confirm each message’s language, write the isiZulu, then submit.',
            },
            {
              title: 'Tasks',
              body: 'Work TranslateMe sends you. Translate, summarise, write answers or rank lines. You see assigned work first, then the open pool.',
            },
          ],
        },
      ],
    },
    'chat-workspace': {
      nav: 'Using the Chat Workspace',
      title: '3. Using the Chat Workspace',
      blocks: [
        {
          type: 'steps',
          items: [
            { title: 'Open a group, channel or private chat you want to submit.' },
            {
              title: 'Tap Move to workspace at the top of the chat. It copies the latest 50 messages.',
            },
            {
              title: 'Confirm that everyone in the chat agreed to share. If they did not, do not move the chat.',
            },
            {
              title: 'Pick a sector: Healthcare, Banking & Fintech, Education or Hospitality.',
            },
            {
              title: 'For each message:',
              bullets: [
                'Confirm its language: isiZulu, English, Mixed or Other',
                'Write the isiZulu if it was not already isiZulu',
                'Photos: write any text you see, or tap No text',
              ],
            },
            {
              title: 'Optional: write a short 2 to 4 sentence isiZulu summary of the chat.',
            },
            {
              title: 'Tick the consent box, then press Submit. Your draft saves by itself, so you can stop and come back later.',
            },
          ],
        },
        {
          type: 'paras',
          text: ['Skip anything you do not want to send. Then press Submit.'],
        },
      ],
    },
    'doing-tasks': {
      nav: 'Doing tasks',
      title: '4. Doing tasks',
      blocks: [
        {
          type: 'table',
          headers: ['Task', 'What to do'],
          rows: [
            [
              'Image → isiZulu text',
              'Look at the image. Write the isiZulu text you see, or write “No text”.',
            ],
            ['Translate', 'Write the English or mixed source in clear isiZulu.'],
            ['Summarise', 'Read the source. Write 2 to 4 sentences in isiZulu.'],
            [
              'Write an answer',
              'Answer the question in isiZulu, as a person in that job would.',
            ],
            ['Rank', 'Pick the better isiZulu line, or write a clearer one.'],
          ],
        },
        {
          type: 'paras',
          text: [
            'Read the task type at the top of every task. Skip anything you cannot do. Press Ctrl + Enter to submit and get the next one.',
          ],
        },
      ],
    },
    'translate-well': {
      nav: 'How to translate well',
      title: '5. How to translate well',
      blocks: [
        {
          type: 'split',
          left: {
            title: 'Do',
            items: [
              'Translate the meaning, not word by word',
              'Write as a person really speaks it',
              'Keep numbers, names, amounts and medical doses exactly as they are',
              'Keep the same tone: polite, urgent or informal',
              'Use the words people in that job would use',
            ],
          },
          right: {
            title: 'Don’t',
            items: [
              'Do not use Google Translate, ChatGPT or other AI tools. Work made with AI tools is rejected.',
              'Do not skip words because they are hard',
              'Do not add English slang, links or extra meaning',
              'Do not guess. Leave a note or skip',
              'Do not rush. Quality checks will send poor work back',
            ],
          },
        },
      ],
    },
    privacy: {
      nav: 'Privacy: what never to submit',
      title: '6. Privacy: what never to submit',
      blocks: [
        {
          type: 'tokens',
          lead: 'Only move chats where everyone agreed to share. Replace personal details with these tokens:',
          items: GUIDE_PRIVACY_TOKENS,
          after: 'Never submit a PIN, OTP, password or bank card number.',
        },
      ],
    },
    'after-submit': {
      nav: 'After you submit',
      title: '7. After you submit',
      blocks: [
        {
          type: 'steps',
          items: [
            { title: 'Team check', body: 'Our staff looks at every item.' },
            {
              title: 'Expert check',
              body: 'Healthcare items are checked by nurses or doctors. Other sectors are checked by trained contributors.',
            },
            {
              title: 'Result',
              body: 'You see items as approved or rejected. Rejected work is not paid. You can see your stats on Tasks and Payments.',
            },
          ],
        },
      ],
    },
    payments: {
      nav: 'Payments',
      title: '8. Payments',
      blocks: [
        {
          type: 'bullets',
          items: [
            'Only approved work counts.',
            'Payments open after your account is approved. Send a request from the Payments tab. The TranslateMe team will contact you.',
            'Payout can be TMN token or bank transfer. You choose in the form.',
            'Rates are shared when your account is approved.',
            'Repeat work on the same text is not paid twice.',
          ],
        },
      ],
    },
    'quick-answers': {
      nav: 'Quick answers',
      title: '9. Quick answers',
      blocks: [
        {
          type: 'qa',
          items: [
            {
              q: 'Why is my account under review?',
              a: 'We check every new contributor before payouts start. You can keep working. Approved work is saved.',
            },
            {
              q: 'Can I work on any chat?',
              a: 'Only chats where everyone agreed to share with TranslateMe.',
            },
            {
              q: 'What if the chat is mixed?',
              a: 'Confirm each message’s language. Write the isiZulu version for English or mixed lines.',
            },
            {
              q: 'Can I skip the hard bits?',
              a: 'Yes. Skip anything you do not want to send, then press Submit.',
            },
            {
              q: 'How do I get help?',
              a: `Email ${GUIDE_SUPPORT_EMAIL}. We reply in English or isiZulu.`,
            },
          ],
        },
      ],
    },
  },
};

const ZU: GuideCopy = {
  pageTitle: 'Indlela u-TranslateMe asebenza ngayo',
  intro:
    'Usiza ukwakha imodeli yokuqala yolimi lwesiZulu eNingizimu Afrika. Izinguqulo nezibhalo zakho ziqeqesha imodeli yolimi ukuba ibe umsizi othembekile kwezempilo nakweminye imisebenzi. Lo mhlahlandlela ukhombisa umsebenzi wakho kusukela ekungeneni kuze kufike ekukhokhelweni.',
  tocLabel: 'Kuleli khasi',
  langEnglish: 'English',
  langZulu: 'isiZulu',
  steps: [
    { title: 'Lungisa', blurb: 'Ngena bese ugcwalisa iphrofayela' },
    { title: 'Sebenza', blurb: 'I-Chat Workspace noma iMisebenzi' },
    { title: 'Thumela', blurb: 'Thumela okuhumushe' },
    { title: 'Kuhlolwe', blurb: 'Ithimba bese ochwepheshe bakuhlola' },
    { title: 'Kukhokhelwe', blurb: 'Umsebenzi owugunyaziwe uyakhokhelwa' },
  ],
  sections: {
    'getting-started': {
      nav: 'Ukuqala',
      title: '1. Ukuqala',
      blocks: [
        {
          type: 'bullets',
          items: [
            'Ngena ku-TranslateMe. Vula lolu hlelo kumenyu. Ngena nge-imeyili noma ngocingo. Sithumela ikhodi enezinhlamvu eziyisithupha. Lokhu kuhlukile ekungeneni ku-Telegram. Asikuboni i-akhawunti yakho ye-Telegram.',
            'Gcwalisela iphrofayela yakho kanye. Igama lokusebenzisa, ulimi lwebele, izinga lokubhala nemikhakha. Khona-ke sikuthumela umsebenzi ofanele.',
            'I-akhawunti yakho iqala isahlolwa. Ungaqala ukusebenza khona manjalo. Sihlola umnikeli ngamunye omusha ngaphambi kokukhokha. Umsebenzi wakho owugunyaziwe uyagcinwa.',
          ],
        },
      ],
    },
    'two-ways': {
      nav: 'Izindlela ezimbili zokusebenza',
      title: '2. Izindlela ezimbili zokusebenza',
      blocks: [
        {
          type: 'cards',
          items: [
            {
              title: 'Chat Workspace',
              body: 'Letha izingxoxo zakho ku-Telegram. Uhambisa iqembu, isiteshi noma ingxoxo yangasese lapha, uqinisekisa ulimi lomlayezo ngamunye, ubhale isiZulu, bese uthumela.',
            },
            {
              title: 'Imisebenzi',
              body: 'Umsebenzi othunyelwa u-TranslateMe. Humusha, fingqa, phendula noma khetha umugqa ongcono. Ubona okukwabelwe kuqala, bese ibhange elivulekile.',
            },
          ],
        },
      ],
    },
    'chat-workspace': {
      nav: 'Ukusebenzisa i-Chat Workspace',
      title: '3. Ukusebenzisa i-Chat Workspace',
      blocks: [
        {
          type: 'steps',
          items: [
            { title: 'Vula iqembu, isiteshi noma ingxoxo yangasese ofuna ukuyithumela.' },
            {
              title: 'Thepha u-Move to workspace phezulu engxoxweni. Kukopisha imilayezo engama-50 yakamuva.',
            },
            {
              title: 'Qinisekisa ukuthi wonke umuntu engxoxweni uvumile ukwabelana. Uma bengavumanga, ungayihambisi ingxoxo.',
            },
            {
              title: 'Khetha umkhakha: Ezempilo, Amabhange ne-Fintech, Ezemfundo noma Ezokuvakasha.',
            },
            {
              title: 'Kumlayezo ngamunye:',
              bullets: [
                'Qinisekisa ulimi: isiZulu, English, Mixed noma Other',
                'Bhala isiZulu uma lalingesiZulu',
                'Izithombe: bhala umbhalo owuqolayo, noma thepha u-No text',
              ],
            },
            {
              title: 'Ungakhetha: bhala isifinyezo sesiZulu esinemisho emi-2 kuya kwemi-4 yengxoxo.',
            },
            {
              title: 'Qhakaza ibhokisi lemvume, bese ucindezela u-Submit. Okubhalile kuyazigcina, ngakho ungayeka uphinde ubuye.',
            },
          ],
        },
        {
          type: 'paras',
          text: ['Yeqa noma yini ongayifuni ukuyithumela. Bese ucindezela u-Submit.'],
        },
      ],
    },
    'doing-tasks': {
      nav: 'Ukwenza imisebenzi',
      title: '4. Ukwenza imisebenzi',
      blocks: [
        {
          type: 'table',
          headers: ['Umsebenzi', 'Okufanele ukwenze'],
          rows: [
            [
              'Isithombe → umbhalo wesiZulu',
              'Bheka isithombe. Bhala umbhalo wesiZulu owuqolayo, noma bhala “No text”.',
            ],
            ['Humusha', 'Bhala umthombo wesiNgisi noma oxubile ngesiZulu esicacile.'],
            ['Fingqa', 'Funda umthombo. Bhala imisho emi-2 kuya kwemi-4 ngesiZulu.'],
            [
              'Bhala impendulo',
              'Phendula umbuzo ngesiZulu, njengomuntu osemsebenzini walowo mkhakha.',
            ],
            ['Khetha', 'Khetha umugqa wesiZulu ongcono, noma ubhale ocace kakhulu.'],
          ],
        },
        {
          type: 'paras',
          text: [
            'Funda uhlobo lomsebenzi phezulu. Yeqa noma yini ongenakuyenza. Cindezela u-Ctrl + Enter ukuze uthumele uthole olandelayo.',
          ],
        },
      ],
    },
    'translate-well': {
      nav: 'Indlela yokuhumusha kahle',
      title: '5. Indlela yokuhumusha kahle',
      blocks: [
        {
          type: 'split',
          left: {
            title: 'Yenza',
            items: [
              'Humusha incazelo, hhayi igama negama',
              'Bhala njengomuntu okhulumayo ngempela',
              'Gcina izinombolo, amagama, izimali nemithamo yemithi njengoba injalo',
              'Gcina ithoni efanayo: inenhlonipho, ephuthumayo noma engahlelekile',
              'Sebenzisa amagama abantu kulowo msebenzi abangawasebenzisa',
            ],
          },
          right: {
            title: 'Ungakwenzi',
            items: [
              'Ungasebenzisi i-Google Translate, i-ChatGPT noma amanye amathuluzi e-AI. Umsebenzi owenziwe ngamathuluzi e-AI uyenqatshwa.',
              'Ungawashiqi amagama ngoba anzima',
              'Ungangezi isilili sesiNgisi, izixhumanisi noma incazelo eyengeziwe',
              'Ungaqageli. Shiya umbhalo noma yeqa',
              'Ungaphuthumi. Ukuhlolwa kwekhwalithi kuzobuyisela umsebenzi ongekho ezingeni',
            ],
          },
        },
      ],
    },
    privacy: {
      nav: 'Ubumfihlo: okungalokotha uthumele',
      title: '6. Ubumfihlo: okungalokotha uthumele',
      blocks: [
        {
          type: 'tokens',
          lead: 'Hambisa izingxoxo lapho wonke umuntu evumile ukwabelana. Faka lezi zimpawu esikhundleni salo ulwazi lomuntu siqu:',
          items: GUIDE_PRIVACY_TOKENS,
          after: 'Ungalokotha uthumele i-PIN, i-OTP, iphasiwedi noma inombolo yekhadi lebhange.',
        },
      ],
    },
    'after-submit': {
      nav: 'Ngemuva kokuthumela',
      title: '7. Ngemuva kokuthumela',
      blocks: [
        {
          type: 'steps',
          items: [
            { title: 'Ukuhlolwa yithimba', body: 'Abasebenzi bethu babheka into ngayinye.' },
            {
              title: 'Ukuhlolwa ngongoti',
              body: 'Izinto zezempilo zihlolwa ngabahlengikazi noma odokotela. Eminye imikhakha ihlolwa ngabanikeli abaqeqeshiwe.',
            },
            {
              title: 'Umphumela',
              body: 'Uzibona izinto zivunyiwe noma zenqatshiwe. Umsebenzi owenqatshiwe awukhokhelwa. Ungabona izibalo zakho ku-Tasks naku-Payments.',
            },
          ],
        },
      ],
    },
    payments: {
      nav: 'Izinkokhelo',
      title: '8. Izinkokhelo',
      blocks: [
        {
          type: 'bullets',
          items: [
            'Umsebenzi owugunyaziwe kuphela obalwa.',
            'Izinkokhelo zivuleka ngemva kokugunyazwa kwe-akhawunti yakho. Thumela isicelo kuthebhu ye-Payments. Ithimba le-TranslateMe lizoxhumana nawe.',
            'Inkokhelo ingaba i-TMN token noma ukudluliselwa ebhange. Ukhetha efomini.',
            'Amanani ashiwo lapho i-akhawunti yakho igunyazwa.',
            'Umsebenzi ophindwe kumbhalo ofanayo awukhokhelwa kabili.',
          ],
        },
      ],
    },
    'quick-answers': {
      nav: 'Izimpendulo ezisheshayo',
      title: '9. Izimpendulo ezisheshayo',
      blocks: [
        {
          type: 'qa',
          items: [
            {
              q: 'Kungani i-akhawunti yami ihlolwa?',
              a: 'Sihlola umnikeli ngamunye omusha ngaphambi kokuba izinkokhelo ziqale. Ungaqhubeka usebenza. Umsebenzi owugunyaziwe uyagcinwa.',
            },
            {
              q: 'Ngingasebenza kunoma iyiphi ingxoxo?',
              a: 'Kuzingxoxo lapho wonke umuntu evumile ukwabelana no-TranslateMe kuphela.',
            },
            {
              q: 'Kuthiwani uma ingxoxo ixubile?',
              a: 'Qinisekisa ulimi lomlayezo ngamunye. Bhala inguqulo yesiZulu yemigqa yesiNgisi noma exubile.',
            },
            {
              q: 'Ngingayeqa imikhakha enzima?',
              a: 'Yebo. Yeqa noma yini ongayifuni ukuyithumela, bese ucindezela u-Submit.',
            },
            {
              q: 'Ngithola kanjani usizo?',
              a: `Thumela i-imeyili ku-${GUIDE_SUPPORT_EMAIL}. Siphendula ngesiNgisi noma ngesiZulu.`,
            },
          ],
        },
      ],
    },
  },
};

export const GUIDE: Record<TmnGuideLang, GuideCopy> = {
  en: EN,
  zu: ZU,
};
