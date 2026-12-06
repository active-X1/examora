import { useEffect, useState } from 'react'
import type { Subject } from '../types/api'
import { api } from './api'

/** JAMB subjects (code, name). `null` while loading or if the request failed. */
export function useSubjects(): Subject[] | null {
  const [subjects, setSubjects] = useState<Subject[] | null>(null)
  useEffect(() => {
    api<Subject[]>('/subjects/?examination=JAMB').then(setSubjects).catch(() => setSubjects(null))
  }, [])
  return subjects
}

export function subjectName(subjects: Subject[] | null, code: string): string {
  return subjects?.find((s) => s.code === code)?.name ?? code
}
