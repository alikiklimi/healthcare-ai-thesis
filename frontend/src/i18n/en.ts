/**
 * English UI text: the source of truth for the shape of every dictionary.
 * `el.ts` must have exactly the same keys and function signatures (TypeScript enforces it).
 * Functions take values that are already formatted for the active language.
 */
export const en = {
  langName: 'English',
  switchLabel: 'Language',
  skipLink: 'Skip to main content',
  tableScrollHint: 'Scroll sideways to see the whole table.',
  brandTagline: 'Healthcare AI · research prototype',
  intro:
    'A research environment for evaluating machine-learning models on public medical datasets — tabular classification, dermoscopic imaging and descriptive analytics — with explanations clearly labelled as model-based.',
  disclaimerLabel: 'Disclaimer',
  disclaimerLead: 'Not for medical use.',
  disclaimer:
    'Research prototype for a BSc dissertation. Not a medical device. Not for diagnosis, treatment or any medical decision.',
  footer: 'BSc dissertation research prototype. No patient data is stored.',

  nav: {
    label: 'Main',
    home: 'Home',
    diabetes: 'Diabetes',
    dermatology: 'Dermatology',
    analytics: 'Analytics',
  },

  pages: {
    docTitle: (page: string) => `${page} · Αλικάντζαρος`,
    explore: 'Explore the research',
    cards: {
      diabetes: 'Final-test results of seven models on three public diabetes datasets, with explanations, and a demo of the D5 Pima model.',
      dermatology: 'Upload pipeline for dermoscopic images: validation and privacy now; the trained CNN will be connected after its evaluation.',
      analytics: 'Aggregate charts only: WHO weekly COVID-19 cases with simple forecasts, and outcome shares by age and BMI band.',
    },
    diabetesLead:
      'Three public datasets, each its own task. Results come from the one-time final test (D5); the demo runs the Pima model.',
    dermatologyLead:
      'The image pipeline of the dermatology module. The trained model is still being evaluated, so this page only checks images.',
    analyticsLead: 'Descriptive, aggregate figures from committed records. Nothing here is about you or any individual.',
    notFoundTitle: 'Page not found',
    notFoundBody: 'There is no page at this address.',
    notFoundBack: 'Go to the home page',
  },

  status: {
    loading: 'Connecting…',
    online: 'API online',
    offline: 'API offline',
    staticDemo: 'Static demo · runs in your browser',
  },

  modules: {
    heading: 'Research modules',
    loading: 'Loading modules…',
    staticUnavailable: 'The module overview is not available in this static demo.',
    offlineBefore: (error: string) => `Can’t reach the API (${error}). Start the backend with`,
    offlineIn: 'in',
    core: 'Core',
    timeBoxed: 'Time-boxed',
    statusPlanned: 'Planned',
    statusInProgress: 'In progress',
    statusAvailable: 'Available',
    // Titles/descriptions by module id; unknown ids fall back to the server's English text.
    catalogue: {
      diabetes: ['Diabetes classification', 'Tabular baselines and an MLP on a public research dataset.'],
      dermatology: ['Dermoscopic image classification', 'Transfer-learning CNN on a defined set of dermoscopic images.'],
      analytics: ['Age / BMI analytics', 'Descriptive statistics on the designated research dataset.'],
      explainability: ['Explainability', 'SHAP and Grad-CAM, labelled as model-based explanations.'],
      covid: ['COVID-19 classification', 'Exploratory; only if a defensible labelled dataset exists.'],
      forecasting: ['Time-series forecasting', 'Only with genuine longitudinal data and backtesting.'],
    } as Record<string, [string, string]>,
  },

  diabetesDemo: {
    title: 'Diabetes model demo (D5 Pima model)',
    intro:
      'The formal Pima logistic regression from the final evaluation (D5), fitted on development rows only. Not a diagnosis and not for medical use.',
    caveat:
      'Pima results are not confirmatory: its test rows were seen in an earlier proof of concept (Experiment 0). The model was trained with balanced class weights, so its score is not a probability.',
    fields: {
      Pregnancies: 'Pregnancies',
      Glucose: 'Glucose (mg/dL)',
      BloodPressure: 'Diastolic blood pressure (mm Hg)',
      SkinThickness: 'Skin thickness (mm)',
      Insulin: 'Insulin (µU/mL)',
      BMI: 'BMI (kg/m²)',
      DiabetesPedigreeFunction: 'Diabetes pedigree function',
      Age: 'Age (years)',
    },
    required: 'Required',
    notNumber: 'Must be a number',
    notWhole: 'Must be a whole number',
    range: (min: string, max: string) => `Must be between ${min} and ${max}`,
    run: 'Run research model',
    running: 'Running…',
    failed: 'Prediction failed',
    outputTitle: 'Research model output',
    predictedClass: 'Predicted dataset class:',
    outcomeLabel: 'label',
    score: 'Model score:',
    scoreNote: '(0–1, uncalibrated; not a probability or a risk estimate)',
    model: 'Model:',
  },

  results: {
    title: 'Diabetes results: final test (D5)',
    intro:
      'Each dataset is a different task with its own target and population, so scores must not be compared across datasets.',
    datasetTabs: 'Dataset',
    caveat: 'Caveat:',
    heldOut: (rows: string, prevalence: string, dummy: string) =>
      `Held-out test set: ${rows} rows, evaluated once; positive share ${prevalence} (a model with no skill has PR-AUC ≈ ${dummy}).`,
    tableCaption: (title: string) => `${title}: test performance by model, with 95% intervals`,
    colModel: 'Model',
    colPrAuc: 'PR-AUC [95% CI]',
    colRocAuc: 'ROC-AUC [95% CI]',
    colDiff: 'PR-AUC minus logistic regression',
    selected: 'selected by CV',
    baseline: 'baseline',
    diffNote: 'An interval for the difference that contains 0 means this test set does not distinguish the two models.',
    rulesTitle: (model: string) => `Decision rules for the selected model (${model})`,
    rulesCaption: 'Recall, specificity and precision of each decision rule on the test set',
    colRule: 'Rule (threshold fixed before testing)',
    colRecall: 'Recall',
    colSpecificity: 'Specificity',
    colPrecision: 'Precision',
    featuresTitle: 'What the selected model relies on most',
    featuresNote: 'SHAP-style explanations on development rows. They describe the model, not causes of diabetes.',
    directionMixed: 'mixed',
    directionUp: 'higher value → higher score',
    directionDown: 'higher value → lower score',
    coding: 'Coding:',
    modelCard: 'Model card:',
    d5Record: 'D5 record',
    models: {
      logreg: 'Logistic regression',
      tree: 'Decision tree',
      random_forest: 'Random forest',
      hist_gb: 'Gradient boosting',
      svm: 'Support vector machine',
      mlp: 'Neural network (MLP)',
    } as Record<string, string>,
    policies: {
      default: 'Default rule',
      max_f1: 'Best F1 on development',
      'recall_0.80': 'Recall ≥ 0.80 on development',
    } as Record<string, string>,
  },

  analytics: {
    title: 'Analytics (aggregates only)',
    covidTitle: 'COVID-19: weekly reported cases (WHO)',
    covidIntro: (weeks: string) =>
      `Cases reported to WHO each week, which depend on testing and reporting policy; they are not infections. Each panel has its own scale. Lines start at the first week that was forecast (after ${weeks} weeks of history) and show counts rounded to 3 significant figures; totals and peaks below are exact.`,
    chartSummary: (country: string, from: string, to: string, peakWeek: string, peak: string) =>
      `Weekly reported COVID-19 cases in ${country}, ${from} to ${to}. Highest week: ${peakWeek}, ${peak} cases.`,
    chartKeys: 'Use the left and right arrow keys to read individual weeks.',
    peak: (n: string) => `Peak ${n}`,
    weekReadout: (date: string, n: string) => `Week ending ${date}: about ${n} reported cases`,
    weekEnding: (date: string) => `week ending ${date}`,
    totalsCaption: (from: string, to: string) => `${from} to ${to} (exact totals from the report)`,
    colCountry: 'Country',
    colCases: 'Reported cases',
    colDeaths: 'Reported deaths',
    colPeak: 'Highest week',
    weeksMissing: (n: string) => `(${n} weeks missing)`,
    forecastTitle: 'Can simple models forecast these counts better than “same as last week”?',
    forecastIntro:
      'Rolling-origin evaluation on log(1 + cases). Δ = mean absolute error minus that of the naive forecast (negative is better), with a 95% moving-block bootstrap interval. A model counts as better or worse only when the interval excludes 0.',
    countryGroup: 'Country',
    forecastCaption: (country: string) => `Forecast errors relative to naive for ${country}`,
    colForecastModel: 'Model',
    colH1: '1 week ahead: Δ [95% CI]',
    colH4: '4 weeks ahead: Δ [95% CI]',
    verdicts: {
      baseline: 'baseline',
      identical: 'identical to naive',
      better: 'better than naive',
      worse: 'worse than naive',
      'not distinguishable': 'not distinguishable',
    },
    forecastModels: {
      naive: 'Naive (last week)',
      drift: 'Drift',
      snaive: 'Seasonal naive (52 weeks)',
      ses: 'Exponential smoothing',
      holt_damped: 'Damped trend',
      lag_ridge: 'Ridge on recent changes',
    } as Record<string, string>,
    countries: { GR: 'Greece', IT: 'Italy', PT: 'Portugal', MK: 'North Macedonia' } as Record<string, string>,
    dataSource: (citation: string, sha: string, code: string) => `Data: ${citation} (file sha256 ${sha}…, code ${code}).`,
    ageBmiTitle: 'Diabetes datasets: share labelled positive by age and BMI',
    ageBmiIntro:
      'Development rows only (the held-out test rows are never described). Datasets have different targets and samples, so their shares are not comparable.',
    datasetGroup: 'Dataset',
    ageBmiRows: (rows: string, share: string) => `${rows} development rows; ${share} labelled positive overall.`,
    ageBmiNote: (min: string) =>
      `Share of development rows labelled positive in each band; bands with fewer than ${min} rows are suppressed. A description of this sample, not prevalence or anyone's risk.`,
    byAge: 'By age band',
    byBmi: 'By BMI band (kg/m²)',
    noBmi: 'This dataset has no BMI variable.',
    showTable: 'Show as table',
    colBand: 'Band',
    colRows: 'Rows',
    colShare: 'Share labelled positive [95% CI]',
    fewerThanMin: 'fewer than the minimum',
    suppressed: 'suppressed',
    suppressedShort: 'suppressed (too few rows)',
    suppressedLabel: (band: string) => `${band}: suppressed (fewer rows than the minimum)`,
    bandLabel: (band: string, share: string, n: string, lo: string, hi: string) =>
      `${band}: ${share} of ${n} rows, 95% interval ${lo} to ${hi}`,
    bandTooltip: (band: string, lo: string, hi: string, n: string) => `${band} · 95% interval ${lo}–${hi} · ${n} rows`,
    allRows: (share: string) => `all rows ${share}`,
  },

  dermatology: {
    title: 'Dermoscopic image demo (skeleton)',
    intro:
      'Upload pipeline for the dermatology research module. No trained model is connected yet, so the backend only validates the image and returns a placeholder response. Not a diagnosis and not for medical use.',
    privacyBefore: 'The image is sent to the research backend for this one request and is',
    privacyStrong: 'not stored',
    privacyAfter: '. Please do not upload photos that show a face or anything else that could identify a person.',
    staticNote: 'Image analysis needs the research backend and is not available in this static demo.',
    fileLabel: 'Image (JPEG or PNG, up to 5 MB)',
    wrongType: 'Choose a JPEG or PNG image.',
    empty: 'The file is empty.',
    tooLarge: 'The image must be at most 5 MB.',
    preview: 'Preview of the selected image (shown locally in your browser)',
    check: 'Check image',
    checking: 'Checking…',
    failed: 'Analysis failed',
    outputTitle: 'Research pipeline output',
    accepted: (type: string, w: string, h: string) => `Image accepted: ${type}, ${w}×${h} px. Stored on the server:`,
    yes: 'yes',
    no: 'no',
    model: 'Model:',
  },

  // Known server/library messages (matched in i18n/server.ts); anything unknown is shown as sent.
  server: {
    unreachable: 'Backend unreachable',
    outOfRange: 'Some values are outside the accepted range.',
    requestFailed: (status: string) => `Request failed with ${status}`,
    demoModelMissing: 'The demo model is not available on this site.',
    demoModelMalformed: 'Demo model file is malformed',
    staticImage: 'Image analysis needs the research backend and is not available in this static demo.',
    modelUnavailable: 'The diabetes research model is not available on this server.',
    d5Unavailable: 'The D5 diabetes research model is not available on this server.',
    imageTooLarge: (mb: string) => `The image must be at most ${mb} MB.`,
    onlyJpegPng: 'Only JPEG and PNG images are accepted.',
    typeMismatch: 'The file content does not match its declared image type.',
    emptyUpload: 'The uploaded file is empty.',
    dimensions: (min: string, max: string) => `Image dimensions must be between ${min} and ${max} pixels per side.`,
    animated: 'Animated or multi-frame images are not accepted.',
    tooLargeToProcess: 'The image is too large to process.',
    unreadable: 'The file could not be read as an image.',
    damaged: 'The image is damaged or incomplete.',
    d5Disclaimer:
      'Educational research prototype only. Not a medical diagnosis. The score is an uncalibrated model output, not a risk estimate.',
    staticDisclaimer:
      'Educational research prototype only. Not a medical diagnosis. Computed in your browser; nothing is sent anywhere.',
    exp0Disclaimer: 'Educational research prototype only. Not a medical diagnosis.',
    dermDisclaimer:
      'Educational research prototype only. Not a medical device and not a diagnosis. Do not use for any medical decision; consult a qualified clinician about any skin concern.',
    placeholder:
      'The image passed validation, but no trained dermatology model is connected yet. This placeholder returns no class and no scores.',
    placeholderModel: 'Placeholder (no trained model)',
  },
}

export type Messages = typeof en
