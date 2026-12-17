// Approved comments, written by scripts/comments/fetch_comments.py before the build.
// The file is git-ignored; without it (local builds, CI) every post has no comments.
// import.meta.glob resolves at build time and returns nothing when the file is missing.

export interface Comment {
  id: string;
  post: string;
  name: string;
  message: string;
  date: string; // ISO 8601, Europe/Berlin
}

const files = import.meta.glob<Record<string, Comment[]>>('../data/comments.json', {
  eager: true,
  import: 'default',
});
const all: Record<string, Comment[]> = Object.values(files)[0] ?? {};

export const commentsFor = (postId: string): Comment[] => all[postId] ?? [];
