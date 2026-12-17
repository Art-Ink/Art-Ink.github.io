// Approved comments, written by scripts/comments/fetch_comments.py before the build.
// The file is git-ignored; without it (local builds, CI) every post has no comments.
import { existsSync, readFileSync } from 'node:fs';

export interface Comment {
  id: string;
  post: string;
  name: string;
  message: string;
  date: string; // ISO 8601, Europe/Berlin
}

const FILE = new URL('../data/comments.json', import.meta.url);

let cache: Record<string, Comment[]> | undefined;

export function commentsFor(postId: string): Comment[] {
  cache ??= existsSync(FILE)
    ? (JSON.parse(readFileSync(FILE, 'utf-8')) as Record<string, Comment[]>)
    : {};
  return cache[postId] ?? [];
}
