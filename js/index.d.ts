export type Target = "new" | "latin" | "cyrillic";
export interface Issue { start: number; end: number; kind: string; message: string; suggestion: string | null; }
export interface Result { text: string; issues: Issue[]; }
export const TUTUQ: string;
export const ALPHABET: string[];
export function convert(text: string, to?: Target, keep?: string[] | null): Result;
/** Convert text split into formatted pieces (Word runs) as one text; returns one string per piece. */
export function convertRuns(texts: string[], to?: Target, keep?: string[] | null): string[];
export function toNew(text: string, keep?: string[]): string;
export function toLatin(text: string, keep?: string[]): string;
export function toCyrillic(text: string, keep?: string[]): string;
export function searchKey(text: string): string;
export function looseKey(text: string): string;
export function sortKey(text: string): number[];
export function compare(a: string, b: string): number;
export function detectScript(text: string): "cyrillic" | "new" | "latin" | "mixed" | "unknown";
export function check(text: string): Issue[];
export function normalizeChat(text: string, to?: Script | null, keep?: string[]): string;
