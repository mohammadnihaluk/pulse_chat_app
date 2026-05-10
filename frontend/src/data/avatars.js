const BASE = 'https://cdn.jsdelivr.net/gh/alohe/avatars/png'

export const AVATAR_URLS = [
  ...Array.from({ length: 27 }, (_, i) => `${BASE}/vibrent_${i + 1}.png`),
  ...Array.from({ length: 5 }, (_, i) => `${BASE}/3d_${i + 1}.png`),
  ...Array.from({ length: 10 }, (_, i) => `${BASE}/bluey_${i + 1}.png`),
  ...Array.from({ length: 35 }, (_, i) => `${BASE}/memo_${i + 1}.png`),
  ...Array.from({ length: 15 }, (_, i) => `${BASE}/notion_${i + 1}.png`),
  ...Array.from({ length: 9 }, (_, i) => `${BASE}/teams_${i + 1}.png`),
  ...Array.from({ length: 10 }, (_, i) => `${BASE}/toon_${i + 1}.png`),
  ...Array.from({ length: 22 }, (_, i) => `${BASE}/upstream_${i + 1}.png`),
]

export const GENDER_OPTIONS = [
  { value: '', label: 'Prefer not to say' },
  { value: 'male', label: 'Male' },
  { value: 'female', label: 'Female' },
  { value: 'other', label: 'Other' },
]
