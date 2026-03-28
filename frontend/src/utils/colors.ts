/** Dark theme color palette — matches the original health-report midnight blue theme. */
export const C = {
  bg: '#08090F',
  panel: '#12141F',
  card: '#1A1D2E',
  border: '#272B42',
  accent: '#4F9EFF',
  green: '#22D37A',
  orange: '#FF8C42',
  red: '#FF4D6A',
  purple: '#9B7FEA',
  teal: '#1FCECB',
  yellow: '#FFD166',
  pink: '#FF6FA8',
  cyan: '#00C9FF',
  lime: '#A3E635',
  text: '#E8EDF8',
  sub: '#6B7594',
  grid: '#1E2135',

  // HR zones
  z1: '#4F9EFF',
  z2: '#22D37A',
  z3: '#FFD166',
  z4: '#FF8C42',
  z5: '#FF4D6A',

  // Sleep stages
  sleepRem: '#9B7FEA',
  sleepCore: '#4F9EFF',
  sleepDeep: '#1FCECB',
  sleepAwake: '#FF4D6A',

  // Body composition
  weight: '#95A5A6',
  bodyFat: '#FF4D6A',
  leanMass: '#22D37A',
  muscleMass: '#1FCECB',

  // Muscle groups
  muscleGroups: [
    '#4F9EFF', '#22D37A', '#FF8C42', '#9B7FEA',
    '#1FCECB', '#FFD166', '#FF4D6A', '#FF6FA8',
    '#A3E635', '#00C9FF',
  ],
} as const;

export const MUSCLE_GROUP_COLORS: Record<string, string> = {
  Quads: C.accent,
  Hamstrings: C.green,
  Glutes: C.orange,
  Calves: C.purple,
  Chest: C.teal,
  Back: C.yellow,
  Shoulders: C.red,
  Arms: C.pink,
  Core: C.lime,
  Cardio: C.cyan,
};
