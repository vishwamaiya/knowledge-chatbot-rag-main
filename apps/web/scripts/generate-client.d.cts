// Types for the generator script so TypeScript tests can import it.
export function generate(options: { args?: string[]; cwd?: string; env?: Record<string, string | undefined> }): { code: number; message: string };
