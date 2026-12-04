/** Pure validation: never trim a password or put it in a URL. */
export function passwordError(value: string): string {
  const length = Array.from(value).length;
  if (length < 6 || length > 128 || new TextEncoder().encode(value).length > 512 || /[\uD800-\uDBFF](?![\uDC00-\uDFFF])|(?<![\uD800-\uDBFF])[\uDC00-\uDFFF]/u.test(value))
    return 'Use 6–128 characters and at most 512 UTF-8 bytes.';
  return '';
}
export function unlockDestination(value: string): string {
  const destination = new URL(value);
  if (!['http:', 'https:'].includes(destination.protocol) || destination.username || destination.password)
    throw new Error('Invalid destination');
  return destination.href;
}
