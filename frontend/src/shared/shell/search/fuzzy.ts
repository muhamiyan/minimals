export interface FuzzyMatch {
  isMatch: boolean
  score: number
}

/** A subsequence match of `query` in `text`, scoring consecutive runs higher. */
export function fuzzyMatch(query: string, text: string): FuzzyMatch {
  const needle = query.toLowerCase()
  const haystack = text.toLowerCase()
  if (!needle) return { isMatch: true, score: 0 }

  let index = 0
  let score = 0
  let run = 0
  for (const char of needle) {
    const found = haystack.indexOf(char, index)
    if (found === -1) return { isMatch: false, score: 0 }
    run = found === index ? run + 1 : 0
    score += 1 + run
    index = found + 1
  }
  return { isMatch: true, score }
}

/** The best score across an entry's searchable keys; 0 when none match. */
export function scoreKeys(query: string, keys: (string | undefined)[]): number {
  return Math.max(
    0,
    ...keys.map((key) => (key ? fuzzyMatch(query, key).score : 0)),
  )
}
