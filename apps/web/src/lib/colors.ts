/** Theme colours read from CSS custom properties, for canvas drawing. */

/** A CSS colour token as 0–1 sRGB (resolved through the browser, so any CSS colour works). */
export function readColor(el: Element, token: string, fallback: string) {
  const raw = getComputedStyle(el).getPropertyValue(token).trim() || fallback;
  const probe = document.createElement("span");
  probe.style.color = raw;
  document.body.appendChild(probe);
  const rgb = getComputedStyle(probe).color.match(/[\d.]+/g)?.map(Number) ?? [255, 255, 255];
  probe.remove();
  return [rgb[0] / 255, rgb[1] / 255, rgb[2] / 255];
}

export function isDarkTheme() {
  const bg = readColor(document.documentElement, "--bg", "#ffffff");
  return 0.2126 * bg[0] + 0.7152 * bg[1] + 0.0722 * bg[2] < 0.5;
}
