export interface PageSnapshot<T> {
  items: T[]
  total: number
}

export async function collectAllPages<T>(
  fetchPage: (page: number, perPage: number) => Promise<boolean>,
  snapshot: () => PageSnapshot<T>,
  perPage = 200,
): Promise<T[] | null> {
  const all: T[] = []
  let page = 1
  let total = Infinity
  while (all.length < total) {
    if (!(await fetchPage(page, perPage))) return null
    const current = snapshot()
    total = current.total
    all.push(...current.items)
    if (current.items.length === 0) break
    page += 1
  }
  return all
}
